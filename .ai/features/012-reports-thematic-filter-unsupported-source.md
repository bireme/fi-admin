# 012 — Reports: thematic filter on sources without thematic areas

## Summary

The Reports module (`/reports/`) crashes with `django.core.exceptions.FieldError: Cannot resolve keyword 'thematics' into field` when the user sets the **Thematic area** filter and picks a source that has no thematic areas: **Bibliographic Record** (`reference`) or **Journals** (`title`). Instead, the page should show the existing "Combination (Source x Report / Filter) not available" message, and the UI should block the combination before it is submitted.

## Current state

- `ReportsListView.get_queryset` (`src/reports/views.py`) runs `.filter(thematics__thematic_area=filter_thematic)` whenever `filter_thematic` is set, in reports 1, 2, 3/4, 6 and 7.
- Only `Resource` (`main`), `Event` (`events`) and `Media` (`multimedia`) define a `thematics` GenericRelation to `ResourceThematic`. `Reference` (`biblioref`) and `Title` (`title`) do not, so those queries raise `FieldError` (HTTP 500).
- Report 5 (by Thematic Area) also uses `thematics`, but the JS submit guard in `src/templates/reports/index.html` already blocks it for `reference`/`title`. That guard does not look at the thematic *filter*.
- Report 7 always queries `Media`, whatever the source, so it is not affected.
- Related bug: reports 3/4 filter with `thematics__thematic_area=filter_status` (`src/reports/views.py:134`) instead of `filter_thematic`.
- `CSVResponseMixin.render_to_response` (`src/utils/views.py`) writes `data[0].keys()` without checking, so `?export=csv` with no rows raises `IndexError`. `ReportsListView` is its only user.
- The module has no tests (`src/reports/tests.py` does not exist).

## Decisions

| Topic | Decision |
| --- | --- |
| Server behavior | When `filter_thematic` is set and the source model has no `thematics` field, **skip the query**, return no rows, and show "Combination (Source x Report / Filter) not available". Don't ignore the filter silently, because unfiltered counts would look filtered |
| Detection | Check the model, not a hardcoded list: `'thematics' in {f.name for f in source._meta.get_fields()}` (works for GenericRelation). Applies only to reports that use the source model (1, 2, 3/4, 5, 6); 7–10 use fixed models and are unchanged |
| Report 5 | Same guard (source without `thematics` → "not available"), so it also works without JS |
| Frontend | Extend the existing JS submit guard: if `filter_thematic` has a value and the source is `reference` or `title`, show the "not available" message and block the submit |
| Reports 3/4 bug | Fix it here: use `filter_thematic` |
| Reports 3/4 `TypeError` | Found while planning: `connection.ops.date_trunc_sql(truncate_by, 'created_time')` uses the pre-Django-4.1 2-argument form, so reports 3/4 crash for every source on Django 5.2. Replace `.extra()` with `Trunc('created_time', kind, output_field=DateField(), tzinfo=UTC)` |
| CSV export | Guard `CSVResponseMixin`: when `report_rows` is empty, fall through to the normal HTML response instead of crashing |
| i18n | No new strings; reuse "Combination (Source x Report / Filter) not available" (already in the template) |

## Requirements

### View (`src/reports/views.py`)

- After resolving `source`, compute `source_has_thematics` from `source._meta.get_fields()`.
- If (`filter_thematic` is set **or** `report == '5'`) **and** the report uses the source model (1, 2, 3, 4, 5, 6) **and** `not source_has_thematics`:
  - set `self.combination_not_available = True` and return `[]` without running any query.
- Reports 3/4: change `thematics__thematic_area=filter_status` to `thematics__thematic_area=filter_thematic`.
- `get_context_data`: add `context['combination_not_available']` (default `False`; set the attribute default on the class or in `get_queryset`).

### Template (`src/templates/reports/index.html`)

- Result area: when `combination_not_available` is true, show an alert with `{% trans "Combination (Source x Report / Filter) not available" %}` instead of "No data for these criteria".
- JS submit guard: also block when `$("select[name=filter_thematic]").val()` is not empty and the source is `reference` or `title`.

### CSV mixin (`src/utils/views.py`)

- In `CSVResponseMixin.render_to_response`, run the CSV branch only when `context['report_rows']` is not empty; otherwise use the default template response.

### Tests (`src/reports/tests.py`, new)

- Logged-in user requests to `/reports/` with `source=reference` and with `source=title` plus `filter_thematic=<id>` for reports 1, 2, 3, 4, 6: HTTP 200, `combination_not_available` is true, no rows.
- `source=reference`, `report=5`, without a filter: HTTP 200, `combination_not_available` is true.
- `source=resource` (has thematics), `report=2`, `filter_thematic`: HTTP 200, counts only resources tagged with that thematic area.
- Reports 3/4 with `filter_thematic` on `resource` filter by the thematic area (regression test for the `filter_status` bug).
- `source=reference`, `filter_thematic`, `export=csv`: HTTP 200 HTML (no `IndexError`).
- Run with `make dev_test_app app=reports`. Note: the dev DB is MyISAM, so build fixtures in the test DB through `setUp`; don't rely on transaction rollback.

## Acceptance criteria

- [ ] Bibliographic Record or Journals + any report 1–6 + Thematic area filter returns HTTP 200 with "Combination (Source x Report / Filter) not available", not a 500 `FieldError`.
- [ ] Report 5 with Bibliographic Record or Journals shows the same message server-side, even with JS disabled.
- [ ] Resources, Events and Multimedia + Thematic area filter still filter correctly in reports 1, 2, 3, 4, 6.
- [ ] Reports 3/4 run on Django 5.2 for every source (no `TypeError`) and show the correct year/month.
- [ ] Reports 3/4 filter by the selected thematic area, not by the status value.
- [ ] In the browser, submitting Bibliographic Record or Journals with a Thematic area selected shows the message without a request.
- [ ] `?export=csv` with no rows returns the HTML page instead of raising `IndexError`.
- [ ] New tests in `src/reports/tests.py` pass via `make dev_test_app app=reports`; `make dev_test` stays green.

## Out of scope

- Adding thematic areas to `Reference` or `Title`.
- Other source x filter combinations (for example `status`/`cooperative_center_code` on `title`) unless they also raise errors while testing; if they do, record them as follow-ups.
