# Plan 024 — Multimedia list "Medias of my center" tab

## Context

The multimedia list (`/multimedia/`) has only "My medias" and "All medias" tabs. The bibliographic list also has "Records of my center", which filters by the user's cooperative center (CC). This plan adds the same tab to the multimedia list, following spec `.ai/features/010-multimedia-list-my-center-tab.md`. These decisions are already made: label "Medias of my center", tab order My / Center / All, default tab stays "My medias", a user with no CC gets an empty list, and only the media list changes.

After approval, this plan is copied to `.ai/plans/024-multimedia-list-my-center-tab.md` and linked from `## Detailed Plan` in `.ai/current-feature.md`. Plan mode only lets me write this file, so those steps come after.

## Changes

### 1. View: `src/multimedia/views.py`, `MultimediaListView.get_queryset`

Replace the owner block (around lines 71–75):

```python
if self.restrict_by_user and self.actions['filter_owner'] != "*":
    object_list = object_list.filter(created_by=self.request.user)
elif self.actions['filter_owner'] == "*":
    object_list = object_list.all()
```

with:

```python
filter_owner = self.actions['filter_owner']
if self.restrict_by_user and filter_owner == 'center':
    user_cc = additional_user_info(self.request).get('user_cc')
    if user_cc:
        object_list = object_list.filter(cooperative_center_code=user_cc)
    else:
        object_list = object_list.none()
elif self.restrict_by_user and filter_owner != '*':
    object_list = object_list.filter(created_by=self.request.user)
```

- The old `elif ... == "*": .all()` branch did nothing, so it goes.
- `additional_user_info` (`src/utils/context_processors.py`) is already imported; it returns `user_cc` from the cached profile data.
- `MediaTypeListView` and `MediaCollectionListView` set `restrict_by_user=False`, so they don't change.

### 2. Template: `src/templates/multimedia/media_list.html`

- Add a tab between "My medias" and "All medias", copied from `src/templates/biblioref/reference_list.html` (lines 54–61):
  ```django
  <li class="{% if actions.filter_owner == 'center' %}active{% endif %}">
      <a href="#tab-center" onclick="filter_owner('center')" data-toggle="tab">
          <strong>{% trans "Medias of my center" %}</strong>
          {% if actions.filter_owner == 'center' %}
              <span class="badge badge-info">{{ paginator.count }}</span>
          {% endif %}
      </a>
  </li>
  ```
- In the search form's hidden `filter_owner` block, add `{% elif actions.filter_owner == 'center' %}<input type="hidden" name="filter_owner" value="center"/>`. Without it, searching from the center tab drops back to "My medias".
- `filter_owner()` in `src/static/js/actions.js` and the `actions` form already handle pagination and ordering, so neither changes.

### 3. i18n

- `make dev_update_translations` adds the msgid to both `.po` files.
- Fill in `src/locale/pt_BR/LC_MESSAGES/django.po` "Mídias do meu centro" and `src/locale/es/LC_MESSAGES/django.po` "Medios de mi centro". Check that the new entries aren't marked `#, fuzzy`.
- `make dev_compile_translations`.
- Review the `.po` diff: `makemessages` can also churn other entries, so commit only the relevant changes if the rest is noise.

### 4. Tests: `src/multimedia/tests.py`, `MultimediaListViewTest`

Follow the existing owner-filter tests. `login_editor()` (`src/utils/tests.py`) gives the user CC `BR1.1`. `additional_user_info` caches user info per user id, so call `cache.clear()` in `setUp`.

- `test_media_list_filter_owner_center`: the editor plus a second user with records in `BR1.1`, and a third in `PY3.1`. `?filter_owner=center` returns both BR1.1 records and not the PY3.1 one.
- `test_media_list_filter_owner_center_user_without_cc`: create and log in a user whose `profile.data` has no `cc`; create a media with `cooperative_center_code=''`. The list is empty (count 0).
- `test_media_list_filter_owner_center_with_status`: center combined with `filter_status=1` returns only the admitted BR1.1 record.
- `test_media_list_center_tab_rendered`: the response contains "Medias of my center" (or the active tab markup) and the search form's hidden `filter_owner` value `center`.

### 5. Log and tracking

- `.ai/logs/2026-11-30-multimedia-list-my-center-tab.md` with a summary of the changes.
- Update `.ai/current-feature.md` notes with the result.

## Verification

1. `make dev_test_app` for `multimedia`, then `make dev_test` for the whole suite: everything green.
2. Manual check (`make dev_up`): open `/multimedia/`, click "Medias of my center", and confirm the tab is active, the badge count is right, it shows other users' media from the same CC, and searching or filtering by status stays on the tab. Paging and ordering keep the tab. Switch the language to pt_BR/es to check the labels.
