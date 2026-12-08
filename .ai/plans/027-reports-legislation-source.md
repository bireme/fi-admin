# 027 — Reports: add Legislation as a source

Spec: [013-reports-legislation-source.md](../features/013-reports-legislation-source.md)

## Context

The Reports module (`/reports/`) offers Bibliographic Record, Resources, Events, Multimedia and Journals as sources. Legislation (`leisref.Act`) is missing. Acts already have every field that reports 1–4 and 6 use, and they already store thematic areas in `ResourceThematic` (`src/leisref/forms.py:196`). The `Act` model just has no `thematics` GenericRelation, so the spec 012 guard (`source_has_thematics` in `src/reports/views.py`) would treat Act as a source without thematics. The goal is to make "Legislation" a full source: reports 1–6 and the Thematic area filter, with Act's own status labels in report 6.

## Findings that shape the plan

- `ReportsListView.get_queryset` resolves the model with `ContentType.objects.get(model=source_name)`. Only `leisref.Act` uses the `act` model name, so **no view change is needed**.
- `main.models.ResourceThematic` (`src/main/models.py:163`) is the target of `thematics = GenericRelation(ResourceThematic)` on `Resource`, `Event` and `Media`. `leisref/models.py` already imports from `main.models` (`SourceLanguage`), so there is no circular-import risk.
- A GenericRelation adds no column, is not tracked by migrations, and has `editable=False`, so `ActForm` and the tastypie `LegislationResource` won't pick it up.
- `ActDeleteView.form_valid` (`src/leisref/views.py:322`) already deletes `ResourceThematic` explicitly. The new cascade only matters for other delete paths (admin, shell). The existing `test_delete_act` (`src/leisref/tests.py:160`) covers the view path.
- The Makefile already has `dev_makemigrations_check` (`makemigrations --check --dry-run $(app)`), so no new target is needed.
- Test fixture pattern: `make_act` in `src/api/tests.py:239` (baker + `ActCountryRegion`/`ActType`). Reports tests use `BaseTestCase.login_editor()` (cc `BR1.1`) and `cache.clear()` in `setUp`.

## Changes

### 1. `src/leisref/models.py`
- Change the import to `from main.models import SourceLanguage, ResourceThematic`.
- In `Act`, next to `collection = GenericRelation(Relationship)`, add:
  ```python
  # thematic areas (stored by ResourceThematicFormSet); enables thematics__ lookups (e.g. reports)
  thematics = GenericRelation(ResourceThematic)
  ```

### 2. `src/utils/templatetags/app_filters.py`
- New filter next to `display_status`:
  ```python
  @register.filter
  def display_act_status(status):
      from leisref.models import STATUS_CHOICES  # local import: avoid app-loading cycles
      return dict(STATUS_CHOICES).get(status, status)
  ```

### 3. `src/templates/reports/index.html`
- Source select: after the Journals option, add
  `<option value="act" {% if params.source == 'act' %}selected="true"{% endif %}>{% trans "Legislation" %}</option>`
- Row cells: add a branch before `{% elif params.source == 'reference' and key == 'status' %}`:
  `{% elif params.source == 'act' and key == 'status' %}{{ value|display_act_status }}`
- JS guard: **no change** (Act has thematics; report 7 is already blocked when the source isn't `media`).

### 4. `src/reports/tests.py`: new `ReportsLegislationSourceTest(BaseTestCase)`
`setUp`: `cache.clear()`, `login_editor()`, two `ThematicArea`s, and a local `make_act` helper (same as `api/tests.py`) to create:
- act 1: `status=1`, cc `BR1.1`, `created_by=user`, thematic A
- act 2: `status=-1`, cc `BR1.1`, `created_by=user`, thematic B
- act 3: `status=-2`, cc `BR1.1`, `created_by=user`, no thematic

Tests:
- `test_reports_run_for_legislation`: reports 1, 2, 3, 4, 6 with `source=act` → 200, `combination_not_available` is False, rows present. Report 2 total is 3; report 1 `total_created` is 3.
- `test_thematic_report_for_legislation`: report 5 → 2 rows, each total 1.
- `test_thematic_filter_for_legislation`: reports 1, 2, 3, 4, 6 with `filter_thematic=A` → totals of 1.
- `test_status_report_uses_act_labels`: report 6 → response contains "Published", "Draft" and "Related", and not "Admitted".
- `test_csv_export_for_legislation`: report 2 with `export=csv` → `text/csv` containing `BR1.1`.
- `test_source_option_selected`: response contains `value="act" selected="true"`.
- `test_act_delete_cascades_thematics`: `act.delete()` removes its `ResourceThematic` rows. Assert with a query filtered by object_id and content_type. The MyISAM dev DB does not matter here, because the assertion runs in the same test.
- `test_display_act_status_filter`: `display_act_status(-2) == 'Related'`, `display_act_status(99) == 99`.

## Verification

1. `make dev_makemigrations_check app=leisref` → "No changes detected".
2. `make dev_test_app app=reports` → all tests pass (the existing spec 012 tests and the new ones).
3. `make dev_test_app app=leisref` → CRUD and delete tests still pass.
4. `make dev_test` → the full suite stays green.
5. Manual browser check at `/reports/`: pick "Legislation" with each of reports 1–6, the Thematic area filter, and report 6 labels. Report 7 shows "Combination not available".
6. Write a log at `.ai/logs/2026-12-08-reports-legislation-source.md` (CLAUDE.md rule).
