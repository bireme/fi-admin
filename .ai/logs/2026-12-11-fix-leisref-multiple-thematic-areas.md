# Fix: leisref create/edit with two or more thematic areas

## Problem
Saving a legislation act with more than one thematic area failed silently: the form
re-rendered with the thematic row marked as error and no visible message.

## Root cause
`leisref.forms.ThematicForm` declared `status` explicitly as a required hidden
`IntegerField`. In Django, `exclude=('status',)` on the formset only removes
model-generated fields, not declared ones, so `status` stayed in the form.

In `templates/leisref/act_form.html` the hidden fields of the thematic formset are
rendered *outside* the `<tr class="thematic-row">`. The "Add thematic area" button
(`jquery.formset.js`) clones only the row, so new rows were posted without `status`
→ "This field is required" on a hidden field, which the template never displays.

Events (and other modules) use the plain `ModelForm` with `exclude=['status']`
and rely on the model default (`ResourceThematic.status` default = 1), so they do
not have this problem.

## Changes
- `src/leisref/forms.py`: removed the declared `status` field from `ThematicForm`
  (status is still forced to 1/admitted in `save()`); `save()` now honours `commit`
  and returns the object (it previously returned `None`).
- `src/leisref/tests.py`: added `test_add_act_with_multiple_thematic_areas`, which
  posts two thematic rows without `status` (as the browser does) and checks both are
  saved as admitted. Fails before the fix, passes after.

## Verification
`make dev_test_app app=leisref` → 33 tests OK.
