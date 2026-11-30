# 010 — Multimedia list: "Medias of my center" tab

## Summary

Add a "Medias of my center" tab to the multimedia list (`/multimedia/`). It shows media whose `cooperative_center_code` matches the logged-in user's cooperative center, like the "Records of my center" tab in the bibliographic records list (`biblioref`).

## Current state

- `MultimediaListView.get_queryset` (`src/multimedia/views.py`) handles only two `filter_owner` values:
  - `"*"`: all records
  - anything else (default `""` / `"user"`): `created_by=request.user`. This branch runs only when `restrict_by_user=True`, i.e. on `MediaListView`.
- `src/templates/multimedia/media_list.html` has two tabs, "My medias" (`filter_owner('user')`) and "All medias" (`filter_owner('*')`).
- The search form keeps `filter_owner` in a hidden input only for `*` and `network`, so searching from any other tab resets to "My medias".
- Reference implementation: `BiblioRefGenericListView.get_queryset` (`src/biblioref/views.py`), branch `filter_owner == 'center'`, which filters by `cooperative_center_code=additional_user_info(request)['user_cc']`.
- The log middleware (`src/log/middleware.py`) fills `Media.cooperative_center_code` from the creator's profile `cc` on save, so the data is already there.

## Decisions

| Topic | Decision |
| --- | --- |
| Tab label | **"Medias of my center"**, a new i18n string: pt_BR "Mídias do meu centro", es "Medios de mi centro" |
| Tab order / default | My medias / Medias of my center / All medias; the default tab is still "My medias" |
| `filter_owner` value | `center` (same as biblioref) |
| User without CC code | "Medias of my center" shows an **empty list** (`.none()`), not records with a blank CC |
| Scope | **Media list only**. The MediaType and MediaCollection lists have `restrict_by_user=False` and no owner tabs, so they stay as they are |
| Other filters | Status, search, thematic, collection, cooperative center (advanced), and ordering all work on the new tab (AND with the center filter) |

## Requirements

### View (`src/multimedia/views.py`)

- In `MultimediaListView.get_queryset`, when `restrict_by_user` is set:
  - `filter_owner == "center"`: get `user_cc` from `additional_user_info(self.request)['user_cc']` and filter `cooperative_center_code=user_cc`. If `user_cc` is empty, return `object_list.none()`.
  - `filter_owner == "*"`: no change (all records).
  - Any other value (`""`, `"user"`): no change (`created_by=request.user`).
- `MediaTypeListView` and `MediaCollectionListView` (`restrict_by_user=False`) don't change.

### Template (`src/templates/multimedia/media_list.html`)

- Add a tab between "My medias" and "All medias":
  - `<li class="{% if actions.filter_owner == 'center' %}active{% endif %}">`, with `onclick="filter_owner('center')"`
  - label `{% trans "Medias of my center" %}`, plus a `paginator.count` badge when the tab is active
- In the search form, keep `filter_owner=center` with a hidden input so searching or applying filters stays on the tab.

### i18n

- Add `"Medias of my center"` to `src/locale/pt_BR` and `src/locale/es` using `make dev_update_translations`, fill in the translations, then run `make dev_compile_translations`.

## Acceptance criteria

- [ ] `/multimedia/?filter_owner=center` lists only media whose `cooperative_center_code` equals the user's CC, including media created by other users of that center.
- [ ] Media from other centers don't appear on that tab.
- [ ] A user with no CC gets an empty list on that tab (count badge shows 0).
- [ ] The tab is highlighted as active and shows the count badge; "My medias" is still the default with no `filter_owner`.
- [ ] Searching or applying status/advanced filters from the center tab keeps `filter_owner=center`.
- [ ] Pagination and ordering keep the tab (they already do through the `actions` form).
- [ ] MediaType and MediaCollection lists are unchanged.
- [ ] pt_BR and es translations are present and compiled.
- [ ] New tests in `src/multimedia/tests.py` (`MultimediaListViewTest`) cover: center filter including other users from the same CC, excluding other CCs, a user without a CC getting an empty list, and center combined with a status filter.
- [ ] `make dev_test` is green.
- [ ] Log written to `.ai/logs/`.

## Out of scope

- Network tab or `filter_network` for multimedia.
- Owner tabs on the MediaCollection or MediaType lists.
- Changing the default tab.
