# 2026-12-08 — Reports: thematic filter on sources without thematic areas

Spec: [012-reports-thematic-filter-unsupported-source.md](../features/012-reports-thematic-filter-unsupported-source.md) · Plan: [026-reports-thematic-filter-unsupported-source.md](../plans/026-reports-thematic-filter-unsupported-source.md)
Branch: `feature/reports-thematic-filter-on-sources-without-thematic-areas`

## Problem

`/reports/` returned HTTP 500 `FieldError: Cannot resolve keyword 'thematics'` when the Thematic area filter was used with Bibliographic Record (`reference`) or Journals (`title`). Only `Resource`, `Event` and `Media` have a `thematics` GenericRelation.

While planning, two more bugs turned up in the same code:
- Reports 3/4 (by Entry Year/Month) crashed for **every** source on Django 5.2: `connection.ops.date_trunc_sql(truncate_by, 'created_time')` used the pre-4.1 two-argument signature (`TypeError`).
- Reports 3/4 filtered thematics with `filter_status` instead of `filter_thematic`.

## Changes

- `src/reports/views.py`
  - New `combination_not_available` flag. For reports 1–6, if the source model has no `thematics` field and the thematic filter (or report 5) is used, return `[]` without querying and set the flag. Detection: `'thematics' in {f.name for f in source._meta.get_fields()}`.
  - Reports 3/4: `.extra()` + `date_trunc_sql` replaced by `Trunc('created_time', kind, output_field=DateField(), tzinfo=UTC)`. UTC skips MySQL `CONVERT_TZ` (as the old raw SQL did), and `DateField` keeps the template `|date` filter from shifting values to America/Sao_Paulo. Thematic filter now uses `filter_thematic`.
  - `combination_not_available` is added to the context. The unused `connection` import was removed.
- `src/templates/reports/index.html`
  - Server-side alert "Combination (Source x Report / Filter) not available" (existing translated string).
  - JS submit guard also blocks `reference`/`title` + thematic area on reports 1–4 and 6. It now writes into an always-present `#report_message` container (the old target `#report_result` only existed when rows were rendered) and removes stale results/alerts.
- `src/utils/views.py`: `CSVResponseMixin` only exports CSV when there are rows; otherwise it renders the HTML page (no `IndexError` on `data[0]`).
- `src/reports/tests.py` (new): 10 tests covering unavailable combinations for `reference`/`title`, thematic filtering on `resource` (reports 2, 3, 5, 6), reports 3/4 running again, and CSV export with and without rows.
- `src/run_tests.sh`: added `reports` to the app list so `make dev_test` runs the new tests.

## Verification

- `make dev_test_app app=reports`: 10/10 OK. Against the old `views.py`, the same tests fail with `FieldError`/`TypeError`.
- `make dev_test`: all apps OK.
- The `Trunc` year/month query was checked against the MySQL dev DB (Resource and Reference). It returns correct dates and no NULLs.

## Pending

- Manual browser check of `/reports/` (JS guard message, report 3/4 display).
