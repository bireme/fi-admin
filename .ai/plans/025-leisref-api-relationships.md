# Plan 025 — LeisRef API: relationship_active / relationship_passive

## Context

The `/api/leisref/` export lists legislation acts but leaves out how acts relate to each other (revokes, amends, …).
That data lives in `leisref.ActRelationship` and is already indexed in Solr (`src/leisref/search_indexes.py:134-165`),
but API export consumers can't see it. This feature adds two fields to every exported act. They follow the
`related_resource` pattern in `src/api/bibliographic.py:222-236`.
Spec: `.ai/features/011-leisref-api-relationships.md`, where every design decision was already settled.

## Step 0 — Housekeeping (after plan approval)

- Copy this plan to `.ai/plans/025-leisref-api-relationships.md`.
- Add `## Detailed Plan` → `[025-leisref-api-relationships.md](.ai/plans/025-leisref-api-relationships.md)` to `.ai/current-feature.md` (between Notes and History).

## Step 1 — `src/api/legislation.py`

1. Imports: add `import json`, and add `ActRelationship` to the `leisref.models` import.
2. Add helpers to `LeisrefResource`:

```python
PUBLIC_ACT_STATUS = [-2, 1]   # Related, Published (module-level constant)

def dict2json(self, raw_dict):
    clean_dict = {k: v for k, v in raw_dict.items() if v}
    return json.dumps(clean_dict, ensure_ascii=False)   # str, not bytes (plain Serializer)

def relationship_dict(self, rel, other_act, label_translations):
    return {
        '_i': "|".join(label_translations),
        '_y': "|".join(other_act.act_type.get_translations()) if other_act.act_type else '',
        '_n': other_act.act_number,
        '_d': other_act.issue_date.isoformat() if other_act.issue_date else '',
        '_a': rel.act_apparatus,
        '_t': other_act.title,
        '_w': 'leisref.act.{}'.format(other_act.id),
    }
```

3. In `dehydrate()`, after `indexed_database`:

```python
active = (ActRelationship.objects
          .filter(act_related=bundle.obj, act_referred__status__in=PUBLIC_ACT_STATUS)
          .select_related('relation_type', 'act_referred__act_type')
          .order_by('order', 'id'))
passive = (ActRelationship.objects
           .filter(act_referred=bundle.obj, act_related__status__in=PUBLIC_ACT_STATUS)
           .select_related('relation_type', 'act_related__act_type')
           .order_by('order', 'id'))

bundle.data['relationship_active'] = [
    self.dict2json(self.relationship_dict(rel, rel.act_referred, rel.relation_type.get_label_present_translations()))
    for rel in active if rel.act_referred is not None]
bundle.data['relationship_passive'] = [
    self.dict2json(self.relationship_dict(rel, rel.act_related, rel.relation_type.get_label_past_translations()))
    for rel in passive if rel.act_related is not None]
```

Reuses `ActRelationType.get_label_present_translations()` / `get_label_past_translations()` (`src/leisref/models.py:276-281`)
and `ActType.get_translations()`, the same calls the Solr index makes. Passive `_y` uses `rel.act_related.act_type`, which is correct;
the index is not changed.

## Step 2 — Tests in `src/api/tests.py` (`LeisrefApiTests`)

Add a helper that builds acts with a shared `ActCountryRegion`/`ActType` (pattern from `src/leisref/tests.py:645-649`), plus
`ActRelationType.objects.create(name=..., language='pt-br', label_present='Revoga', label_past='Revogado por')`.

- `test_relationship_fields_present_when_empty`: detail of `self.act` has both keys equal to `[]`.
- `test_relationship_active_and_passive`: A → B (both status 1, B with number/date/title, apparatus `art. 2`). A's active item decoded with `json.loads` has
  `_i == 'pt-br~Revoga'`, `_n`, `_d == 'YYYY-MM-DD'`, `_a`, `_t`, `_w == 'leisref.act.{B.id}'`. B's passive item has `_i == 'pt-br~Revogado por'`, `_y` = A's type translations, `_w == 'leisref.act.{A.id}'`.
- `test_relationship_hides_non_public_acts`: targets with status -1, 2 and 3 are left out; status -2 is included.
- `test_relationship_ordering`: two relations with `order=2` and `order=1` come out in order 1, 2.
- `test_relationship_drops_empty_subfields`: no apparatus/date means no `_a`/`_d` keys.

Note: `self.act` from `setUp` is status 1, so the existing `total_count == 1` test is unaffected. New tests use detail URLs, or ids within list results.

## Step 3 — Log

Create `.ai/logs/2026-12-01-leisref-api-relationships.md` summarizing the changes (CLAUDE.md rule).

## Verification

- `make dev_test_app app=api` — new and existing API tests pass.
- `make dev_test_app app=leisref` — regression check.
- Manual: with `make dev_up`, `curl '<host>/api/leisref/<id>/?format=json&...'` for an act known to have relationships, and confirm both fields appear with decodable JSON strings.
- XML output (`?format=xml`) still renders, since the fields are plain string lists.
