# 2026-12-08 — Reports: add Legislation as a source

Spec: [013-reports-legislation-source.md](../features/013-reports-legislation-source.md) · Plan: [027-reports-legislation-source.md](../plans/027-reports-legislation-source.md) · Branch: `feature/reports-add-legislation-as-a-source`

## Changes

- `src/leisref/models.py`: `Act.thematics = GenericRelation(ResourceThematic)`. Acts already stored thematic areas in `ResourceThematic` (generic inline formset), but `thematics__` lookups were not possible. No migration (`make dev_makemigrations_check app=leisref` → "No changes detected"). Side effect: `Act.delete()` now cascades to its `ResourceThematic` rows. `ActDeleteView` already deleted them explicitly; admin/shell deletes are now covered too.
- `src/utils/templatetags/app_filters.py`: new `display_act_status` filter that returns the label from `leisref.models.STATUS_CHOICES`, or the raw value when unknown.
- `src/templates/reports/index.html`: new last Source option, `act` / "Legislation". Report rows use `display_act_status` for `status` when `source=act`. The JS guard is unchanged: Act now has thematics, and report 7 is still blocked for non-media sources.
- `src/reports/views.py`: no change needed for the Legislation source (see the follow-up below for the headers). `ContentType.objects.get(model='act')` resolves to `leisref.Act`, and the spec 012 `source_has_thematics` guard now detects Act's thematics.
- `src/reports/tests.py`: new `ReportsLegislationSourceTest` (8 tests; the report 6 label test checks `<td>` cells, since "Draft"/"Published" also appear in the Status filter) covering reports 1–6, the thematic filter, Act status labels, CSV export, the selected source option, the delete cascade, and the filter itself.

### Follow-up: translated report headers and Year filter

- `src/reports/views.py`: new `REPORT_COLUMN_LABELS` dict (`gettext_lazy`), keyed by report row keys. `get_context_data` builds `report_headers` from the first row's keys, reversed for report 10. Unknown keys fall back to the raw key. Existing msgids are reused where possible (`User`, `Cooperative center`, `Thematic area`, `Status`, `Collection`, `Shortened title`, `Indexer center code`, `Editor code`, `Country`, `ISSN`, `Pending`).
- `src/templates/reports/index.html`: `<thead>` renders `report_headers` instead of `{% trans key|capfirst %}`. That form could not be extracted by `makemessages`, so headers like "Total_created" were never translated.
- `src/locale/{pt_BR,es}/LC_MESSAGES/django.{po,mo}`: "Year" (empty before) → Ano / Año. New: "Total created" → Total criados / Total creados, "Total updated" → Total atualizados / Total actualizados, "Total", "Month" → Mês / Mes, "Journal" → Revista. Compiled with `make dev_compile_translations`.
- CSV export headers are unchanged (raw keys).
- Tests: `test_report_headers_are_translated` (pt-br headers and "Ano:" filter label) and `test_report_headers_follow_row_keys`.

## Verification

- `make dev_makemigrations_check app=leisref`: no changes
- `make dev_test_app app=reports`: 20 tests OK
- `make dev_test_app app=leisref`: 32 tests OK
- `make dev_test`: all apps OK
- `make dev_check`: no issues

## Pending

- Manual browser check at `/reports/`: Legislation with reports 1–6, the Thematic area filter, report 6 labels, and report 7 → "Combination not available".
