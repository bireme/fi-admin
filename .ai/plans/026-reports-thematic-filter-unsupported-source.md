# Plan 026 — Reports: thematic filter on sources without thematic areas

Spec: `.ai/features/012-reports-thematic-filter-unsupported-source.md`

## Context

`/reports/` returns HTTP 500 (`FieldError: Cannot resolve keyword 'thematics'`) when the Thematic area filter is set and the source is Bibliographic Record (`reference`) or Journals (`title`). Only `Resource` (`main/models.py:319`), `Event` (`events/models.py:108`) and `Media` (`multimedia/models.py:134`) have a `thematics = GenericRelation(ResourceThematic)`. The page should instead show the existing message "Combination (Source x Report / Filter) not available" (already translated in pt_BR/es, so no new i18n).

Bugs found in the same code, fixed here as agreed:
- Reports 3/4 filter with `thematics__thematic_area=filter_status` (`reports/views.py:134`).
- Reports 3/4 crash for **every** source on Django 5.2: `connection.ops.date_trunc_sql(truncate_by, 'created_time')` uses the pre-4.1 two-argument form (now `(lookup_type, sql, params, tzname=None)`), so it raises `TypeError`.
- `CSVResponseMixin` (`utils/views.py:94`) reads `data[0]` without checking, so `?export=csv` with no rows raises `IndexError`.

## Changes

### 1. `src/reports/views.py`

- Class attribute `combination_not_available = False`.
- After `source = source_ctype.model_class()`:
  ```python
  source_has_thematics = 'thematics' in {f.name for f in source._meta.get_fields()}
  if report in ('1', '2', '3', '4', '5', '6') and not source_has_thematics \
          and (filter_thematic or report == '5'):
      self.combination_not_available = True
      return []
  ```
  Reports 7–10 use fixed models (`Media`, `Title`, `ReferenceAnalytic`) and are not affected.
- Reports 3/4: replace `.extra()` + `date_trunc_sql` with an ORM expression, and fix the variable:
  ```python
  from django.db.models.functions import Trunc
  from django.db.models import DateField
  from datetime import timezone as dt_timezone

  source_list = source.objects.annotate(**{
      truncate_by: Trunc('created_time', truncate_by, output_field=DateField(), tzinfo=dt_timezone.utc)
  })
  ...
  if filter_thematic:
      source_list = source_list.filter(thematics__thematic_area=filter_thematic)
  ```
  - `tzinfo=UTC` makes the MySQL backend skip `CONVERT_TZ` (connection tz is UTC). The old raw SQL did no conversion either, and this avoids NULLs when the MySQL tz tables are not loaded.
  - `output_field=DateField()` returns `date` values, so the template's `|date:"Y"` / `|date:"m/Y"` doesn't shift aware datetimes to America/Sao_Paulo (that would show 2025 for 2026-01-01 00:00 UTC).
  - The rest stays the same: `.values(truncate_by).annotate(total=Count('pk')).order_by('-<truncate_by>')`.
- `get_context_data`: `context['combination_not_available'] = self.combination_not_available`.

### 2. `src/templates/reports/index.html`

- Result block: add a branch before `{% elif params.report %}`:
  ```django
  {% elif combination_not_available %}
      <div class="alert" style="margin-top: 30px">
          <h2>{% trans "Combination (Source x Report / Filter) not available" %}</h2>
      </div>
  ```
- JS submit guard: add
  `|| ( (report_source == 'reference' || report_source == 'title') && $("select[name=filter_thematic]").val() && ['1','2','3','4','5','6'].indexOf(report_type) >= 0 )`.
  Note: the current guard writes into `#report_result`, which only exists when rows were rendered. Write the message into a container that always exists (add `<div id="report_message"></div>` above the result block) so the message also shows on the first submit.

### 3. `src/utils/views.py` — `CSVResponseMixin.render_to_response`

- Run the CSV branch only when `'csv' in export` **and** `context.get('report_rows')` is not empty. Otherwise use the normal template response, which shows "not available" or "No data".

### 4. `src/reports/tests.py` (new)

`ReportsThematicFilterTest(BaseTestCase)` (`utils/tests.py`), `setUp`: `cache.clear()`, `login_editor()`, create `ThematicArea` A and B, and two `Resource`s (`status=1`, `created_by=user`, `cooperative_center_code='BR1.1'`, required text fields filled), one tagged with A and one with B through `ResourceThematic(content_object=..., thematic_area=...)`. URL: `reverse('reports:list_reports')`.

Tests:
- `reference` and `title` × reports 1, 2, 3, 4, 6 with `filter_thematic=A`: 200, `combination_not_available` True, no rows (subTest loop).
- `reference`, report 5, no filter: 200, `combination_not_available` True.
- `resource`, report 2, `filter_thematic=A`: one row, `total == 1`.
- `resource`, report 3 and report 4 without a filter: 200, rows present (regression for the `TypeError`).
- `resource`, report 3, `filter_thematic=A`: total 1 (regression for the `filter_status` bug; use `status=1` so a status-based filter would give a different result).
- `resource`, report 6, `filter_thematic=A`: total 1.
- `reference`, report 2, `filter_thematic=A`, `export=csv`: 200, `text/html` (not CSV, no `IndexError`).

Tests run on SQLite (`settings.py:406` forces it under `test`), so the MyISAM caveat doesn't apply. The `Trunc` change is backend-neutral.

### 5. Docs

- Update spec 012: add the reports 3/4 `TypeError` fix to Decisions and Acceptance criteria.
- Copy this plan to `.ai/plans/026-reports-thematic-filter-unsupported-source.md` and link it under `## Detailed Plan` in `.ai/current-feature.md`.
- After implementation: log `.ai/logs/2026-12-08-reports-thematic-filter-unsupported-source.md` (per CLAUDE.md).

## Verification

1. `make dev_test_app app=reports`: all new tests pass.
2. `make dev_test_app app=multimedia` and `app=main`: unchanged.
3. `make dev_test`: green.
4. Manual check in the dev container (`/reports/`):
   - Bibliographic Record + "Documents by Cooperative Center" + Thematic area → the JS message, no request.
   - Same URL typed directly (`?source=reference&report=2&filter_thematic=1`) → server-side message, 200.
   - Resources + "Documents by Entry Year/Month" → rows with correct years/months.
   - Resources + report 2 + Thematic area → filtered counts.
