# 013 — Reports: add Legislation as a source

## Summary

Add **Legislation** (`leisref.Act`) to the **Source** dropdown of the Reports module (`/reports/`), so the source-based reports (1–6) and the Thematic area filter work for legislation the same way they work for Resources, Events and Multimedia.

## Current state

- The Source dropdown in `src/templates/reports/index.html` offers `reference`, `resource`, `event`, `media`, `title`. `ReportsListView.get_queryset` (`src/reports/views.py`) resolves the model with `ContentType.objects.get(model=source_name)`. `act` is unique among ContentTypes, so `source=act` resolves to `leisref.Act`.
- `Act` (`src/leisref/models.py`) has all the fields reports 1–4 and 6 use: `status`, `cooperative_center_code`, `created_by`/`updated_by`, `created_time`/`updated_time`.
- Acts **do** have thematic areas. They are saved in `ResourceThematic` through `ResourceThematicFormSet` (`src/leisref/forms.py:196`) and read by the API (`src/api/legislation.py:112`). But `Act` declares no `thematics = GenericRelation(ResourceThematic)`, unlike `Resource`, `Event` and `Media`. As a result, the spec 012 guard (`source_has_thematics`) would treat Act as a source without thematics.
- `Act` status values (`leisref.models.STATUS_CHOICES`): `-2 Related`, `-1 Draft`, `1 Published`, `2 Refused`, `3 Deleted`. In report 6, statuses for sources other than `reference` go through a legacy `0 Pending / 1 Admitted / 2 Refused / 3 Deleted` block, so `-2` and `-1` would show as empty cells and `1` as "Admitted".
- The Legislation module is labeled "Legislation" in the UI (`templates/menu.html`).

## Decisions

| Topic | Decision |
| --- | --- |
| Source value / label | `<option value="act">{% trans "Legislation" %}</option>`, appended **last** (after Journals). Reuses the existing "Legislation" msgid |
| Thematic areas | Add `thematics = GenericRelation(ResourceThematic)` to `Act`. This needs no DB migration, because GenericRelation adds no column. Reports 1–6 and the Thematic area filter then work for Act, and the server-side guard picks it up automatically |
| Delete side effect (accepted) | With the GenericRelation, deleting an Act cascades to its `ResourceThematic` rows. Before, they were left orphaned. This is desirable |
| JS submit guard | No change. Act has thematics, so `source_without_thematics` stays `reference`/`title`. Report 7 is already blocked for any source other than `media` |
| Report 6 status labels | Show Act's own labels (Related, Draft, Published, Refused, Deleted) from `leisref.models.STATUS_CHOICES`, through a template filter, for example `display_act_status` in `utils/templatetags/app_filters.py` |
| Status filter dropdown | Unchanged. No "Related" (-2) option is added |
| Reports 7–10 | Unchanged (fixed models) |
| CSV export | No special handling; exports raw values as for other sources |

## Requirements

### Model (`src/leisref/models.py`)

- Import `ResourceThematic` from `main.models` and add `thematics = GenericRelation(ResourceThematic)` to `Act`.
- `makemigrations --check leisref` (run through the Makefile; add a target if none exists) must report **no changes**.

### Template (`src/templates/reports/index.html`)

- Add `<option value="act" {% if params.source == 'act' %}selected="true"{% endif %}>{% trans "Legislation" %}</option>` after the Journals option.
- In the result rows, add a branch before the generic `key == 'status'` branch: `{% elif params.source == 'act' and key == 'status' %}{{ value|display_act_status }}`.

### Template filter (`src/utils/templatetags/app_filters.py`)

- `display_act_status(value)`: returns the label from `leisref.models.STATUS_CHOICES`, or the raw value if it is unknown. Import inside the function if a module-level import would cause a circular import.

### Tests (`src/reports/tests.py`)

- Fixture: create `Act` records with `baker`, following the `make_act` pattern in `src/api/tests.py:243` (`ActType`, `ActCountryRegion`), with different `status`/`cooperative_center_code` values and `ResourceThematic` rows for two thematic areas.
- `source=act` for reports 1, 2, 3, 4, 6: HTTP 200, `combination_not_available` is false, and the rows/counts are as expected.
- `source=act`, `report=5`: HTTP 200, one row per thematic area with the right totals.
- `source=act`, `report=2`, `filter_thematic=<A>`: counts only acts tagged with thematic A.
- `source=act`, `report=6`: the response contains "Draft" and "Published" (Act labels), not "Admitted".
- `source=act`, `export=csv`: HTTP 200 CSV.
- Update `test_thematic_*_not_available` only if they change (they shouldn't; they cover `reference`/`title`).
- Unit test for `display_act_status` (known value → label; unknown → raw value).
- Run with `make dev_test_app app=reports` (and `app=leisref` to check that the GenericRelation doesn't break the Act CRUD/delete tests). The dev DB is MyISAM, so build fixtures in `setUp`.

## Acceptance criteria

- [ ] "Legislation" appears as the last option of the Source dropdown and stays selected after submit.
- [ ] Legislation + reports 1, 2, 3, 4, 6 return HTTP 200 with correct counts (no `FieldError`/`TypeError`).
- [ ] Legislation + report 5 lists the totals per thematic area.
- [ ] Legislation + Thematic area filter restricts results in reports 1, 2, 3, 4, 6.
- [ ] Report 6 for Legislation shows Related/Draft/Published/Refused/Deleted labels.
- [ ] Legislation + report 7 is still blocked by the JS guard (not media).
- [ ] No new migration is generated for `leisref`.
- [ ] Deleting an Act still works and removes its `ResourceThematic` rows.
- [ ] `make dev_test_app app=reports` and `app=leisref` pass; `make dev_test` stays green.

## Out of scope

- A "Related" (-2) option in the Status filter.
- Filtering reports by `indexed_database` or `act_collection`.
- Cleaning up existing orphaned `ResourceThematic` rows for already-deleted Acts.
- Thematic areas for `Reference` / `Title`.
