# 2026-12-01 — LeisRef API: relationship_active / relationship_passive

Spec: [011-leisref-api-relationships.md](../features/011-leisref-api-relationships.md) ·
Plan: [025-leisref-api-relationships.md](../plans/025-leisref-api-relationships.md) ·
Branch: `feature/add-relationship-active-relationship-passive-to-leisref-api`

## Changes

### `src/api/legislation.py`
- New module constant `PUBLIC_ACT_STATUS = [-2, 1]` (Related, Published).
- `LeisrefResource.dehydrate()` now adds:
  - `relationship_active`: relations where the current act is `act_related` (it points to `act_referred`)
  - `relationship_passive`: relations where the current act is `act_referred` (pointed to by `act_related`)
  - Both are always present (`[]` when empty). They only include relations whose other act has a public status, are ordered by `order, id`, and use `select_related` to avoid N+1 queries.
- New helpers:
  - `relationship_dict()` builds the ISIS-style dict:
    `_i` label translations (present tense for active, past for passive),
    `_y` act type translations, `_n` number, `_d` ISO issue date, `_a` apparatus, `_t` title,
    `_w` `leisref.act.{id}`.
  - `dict2json()` drops empty values and returns a JSON **str**. This differs from bibliographic, which returns bytes,
    because the legislation resource uses the plain tastypie serializer.
- Passive `_y` uses the type of the related act (`act_related.act_type`).

### `src/api/tests.py`
Added 6 tests to `LeisrefApiTests`: empty fields, active/passive content, passive act type,
hiding non-public acts (status -2 shown; -1/2/3 hidden), ordering, and dropping empty subfields.

## Verification
- `make dev_test_app app=api` → 59 tests OK
- `make dev_test_app app=leisref` → 32 tests OK
- `make dev_check` → no issues
- Dev data: `/api/leisref/{id}/?format=json` and `?format=xml` render both fields correctly.

## Follow-ups (not done)
- `src/leisref/search_indexes.py:155` `prepare_relationship_passive` uses `obj.act_type` instead of
  `act.act_related.act_type`. Fixing it needs a reindex.
