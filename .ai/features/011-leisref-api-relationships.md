# 011 — Add relationship_active / relationship_passive to LeisRef API

## Summary

Expose the relationships between legislation acts (`ActRelationship`) in the
`/api/leisref/` export output (list and detail). Add two fields,
`relationship_active` and `relationship_passive`, built in
`LeisrefResource.dehydrate()` (`src/api/legislation.py`). They follow the
same pattern as `related_resource` in `src/api/bibliographic.py`: a list of
JSON-encoded dicts with ISIS-style subfield keys.

## Background

- Model: `leisref.models.ActRelationship` (`src/leisref/models.py:587`)
  - `act_related` → the act that **holds** the relationship (source, `related_name='related'`)
  - `relation_type` → `ActRelationType` (has `label_present` / `label_past` + translations)
  - `act_referred` → the act being **referred to** (target, `related_name='referred'`)
  - `act_apparatus` (free text), `order` (int)
- The Solr index already builds the same information as `@`-separated strings in
  `src/leisref/search_indexes.py:134-165` (`prepare_relationship_active/passive`).
- Bibliographic reference: `src/api/bibliographic.py:222-236`. It uses `dict2json()`, which
  drops empty values and serializes with `json.dumps(..., ensure_ascii=False)`.

## Decisions (from interview)

| Topic | Decision |
|---|---|
| Output format | ISIS-style subfield dicts, each one encoded as a JSON string (like bibliographic `related_resource`) |
| Subfields | `_i`, `_y`, `_n`, `_d`, `_a`, `_t`, `_w` (see mapping below) |
| Translations | All translations joined: labels `lang~label\|...`, act type `lang^name\|...` (same as Solr and the existing `act_type` field) |
| Visibility | Leave out the relationship when the **other** act's status is not `-2` (Related) or `1` (Published) |
| Passive act type | Use `act.act_related.act_type` (correct). Do **not** change the Solr index in this feature |
| Empty | Always emit both keys; `[]` when there are none |
| Ordering | `order_by('order', 'id')` |
| Null FK | Skip rows where the other act (`act_referred` / `act_related`) is `None` |

## Subfield mapping

| Key | relationship_active (current act = `act_related`) | relationship_passive (current act = `act_referred`) |
|---|---|---|
| `_i` | `"\|".join(rel.relation_type.get_label_present_translations())` | `"\|".join(rel.relation_type.get_label_past_translations())` |
| `_y` | `"\|".join(rel.act_referred.act_type.get_translations())` | `"\|".join(rel.act_related.act_type.get_translations())` |
| `_n` | `rel.act_referred.act_number` | `rel.act_related.act_number` |
| `_d` | `rel.act_referred.issue_date.isoformat()` (when set) | `rel.act_related.issue_date.isoformat()` (when set) |
| `_a` | `rel.act_apparatus` | `rel.act_apparatus` |
| `_t` | `rel.act_referred.title` | `rel.act_related.title` |
| `_w` | `"leisref.act.{id}"` of `act_referred` | `"leisref.act.{id}"` of `act_related` |

Empty or None values are dropped from the dict (same as `dict2json`). Guard
`act_type` being None before calling `get_translations()`.

### Example output

```json
"relationship_active": [
  "{\"_i\": \"pt-br~Revoga|es~Deroga\", \"_y\": \"pt-br^Lei|es^Ley\", \"_n\": \"8080\", \"_d\": \"1990-09-19\", \"_a\": \"art. 2\", \"_t\": \"Lei 8080...\", \"_w\": \"leisref.act.123\"}"
],
"relationship_passive": []
```

## Implementation notes

- Add a `dict2json(raw_dict)` helper to `LeisrefResource`, the same as bibliographic, but
  return a `str` (no `.encode('utf8')`). The legislation resource uses the plain
  tastypie `Serializer`, so a str avoids depending on `force_str` to decode bytes.
- Queries:
  - active: `ActRelationship.objects.filter(act_related=bundle.obj, act_referred__status__in=[-2, 1]).select_related('relation_type', 'act_referred__act_type').order_by('order', 'id')`
  - passive: `ActRelationship.objects.filter(act_referred=bundle.obj, act_related__status__in=[-2, 1]).select_related('relation_type', 'act_related__act_type').order_by('order', 'id')`
  - The status filter already excludes null FKs, but keep a defensive `if other is None: continue`.
- Import `ActRelationship` from `leisref.models`.
- The `/api/leisref/search/` endpoint (Solr proxy) is **out of scope**; it already returns the index fields.

## Acceptance criteria

1. `GET /api/leisref/` and `GET /api/leisref/{id}/` include `relationship_active` and `relationship_passive` on every object (`[]` when empty).
2. An act A with an `ActRelationship(act_related=A, act_referred=B)`, where B is published:
   - A's `relationship_active` contains one JSON string whose decoded dict has `_i` (present-tense label translations), `_y`, `_n`, `_d`, `_t`, `_w == "leisref.act.{B.id}"` and `_a` when set.
   - B's `relationship_passive` contains one JSON string whose decoded dict has `_i` (past-tense label translations), `_y` (A's act type), and `_w == "leisref.act.{A.id}"`.
3. A relationship whose other act has status `-1`, `2` or `3` does not appear.
4. A relationship whose other act has status `-2` (Related) does appear.
5. Items are ordered by `order`, then `id`.
6. Empty fields (e.g. no apparatus, no issue date) are left out of the dict.
7. Existing leisref API tests keep passing.

## Tests

Add to `LeisrefApiTests` in `src/api/tests.py`:
- `test_relationship_fields_present_when_empty`
- `test_relationship_active_and_passive`, covering criterion 2 (decode with `json.loads`)
- `test_relationship_hides_non_public_acts`, covering criteria 3 and 4
- `test_relationship_ordering`

Run with `make dev_test_app app=api` (and `app=leisref` for regressions).

## Follow-ups (out of scope)

- `src/leisref/search_indexes.py:155`: `prepare_relationship_passive` uses
  `obj.act_type` (the current act) instead of `act.act_related.act_type`. Fixing it
  needs a reindex (`make dev_update_index`).
- The index keeps relationships to non-public acts and only blanks their link
  (`ref_lnk`). The API leaves them out entirely, so the two outputs differ slightly on purpose.
