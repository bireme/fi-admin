# Current Feature: Add relationship_active / relationship_passive to LeisRef API

## Status

In Progress

## Goals

- `GET /api/leisref/` and `/api/leisref/{id}/` always include `relationship_active` and `relationship_passive` (`[]` when empty)
- Each item is a JSON-encoded ISIS-style dict (like bibliographic `related_resource`) with `_i`, `_y`, `_n`, `_d`, `_a`, `_t`, `_w`; empty values dropped
- `_i` = all label translations joined (present tense for active, past for passive); `_y` = act type translations joined; `_w` = `leisref.act.{id}`
- Only relationships whose other act has status `-2` (Related) or `1` (Published) are included
- Items ordered by `order`, then `id`; rows with a null other act are skipped
- Passive `_y` uses `act_related.act_type` (correct value; the Solr index is not changed)
- New tests in `LeisrefApiTests` (`src/api/tests.py`) pass via `make dev_test_app app=api`; existing leisref tests still pass

## Notes

- Spec: [011-leisref-api-relationships.md](.ai/features/011-leisref-api-relationships.md)
- Implement in `LeisrefResource.dehydrate()` (`src/api/legislation.py`); add a `dict2json` helper that returns `str` (plain tastypie Serializer, not ISIS)
- Use `select_related` + `act_referred__status__in` / `act_related__status__in` filters
- Out of scope: `/api/leisref/search/` (Solr proxy), and the Solr index `prepare_relationship_passive` act_type bug (follow-up, needs reindex)
- Intended difference: the index keeps relationships to non-public acts and only blanks their link; the API leaves them out entirely

## Detailed Plan

[025-leisref-api-relationships.md](.ai/plans/025-leisref-api-relationships.md)

## History

- 2026-04-13: Completed "Add indexed_database filter to LeisRef API" — filter legislation by database acronym via ?indexed_database param
- 2026-04-14: Completed "Add User-Agent header to EmailModelBackend" — hardcoded `fi-admin/2.3` UA in `src/biremelogin/authenticate.py` to avoid proxy blocks
- 2026-05-27: Starting "Django Upgrade Phase 2 — Deprecation Fixes" — following spec [003-upgrade-django-phase2-deprecation-fixes.md](.ai/features/003-upgrade-django-phase2-deprecation-fixes.md)
- 2026-07-17: Completed "Django Upgrade Phase 2 — Deprecation Fixes" — merged into `rc/3.2` flow; commit `4ee052a`
- 2026-07-17: Starting "Django Upgrade Phase 3 — Django 2.2 → 3.2 LTS" — following spec [004-upgrade-django-phase3-django-3.2.md](.ai/features/004-upgrade-django-phase3-django-3.2.md)
- 2026-08-27: Completed "Django Upgrade Phase 3 — Django 2.2 → 3.2 LTS" — merged to `main`; commit `c0ba51a`
- 2026-08-27: Starting "Django Upgrade Phase 4 — Django 3.2 → 4.2 LTS" — following plan [018-upgrade-django-phase4-django-4.2.md](.ai/plans/018-upgrade-django-phase4-django-4.2.md)
- 2026-09-28: Phase 4 "Django 3.2 → 4.2 LTS" implemented; commit `5d2e234a` is on `validation` (not yet merged to `main`)
- 2026-09-28: Loaded "Django Upgrade Phase 5.0 — Fix Django 5.x Deprecations on 4.2" — following spec [006-upgrade-django-phase5.0-fix-deprecations.md](.ai/features/006-upgrade-django-phase5.0-fix-deprecations.md)
- 2026-09-28: Starting "Django Upgrade Phase 5.0 — Fix Django 5.x Deprecations on 4.2" on `setup/django-5.2` — following spec [006-upgrade-django-phase5.0-fix-deprecations.md](.ai/features/006-upgrade-django-phase5.0-fix-deprecations.md)
- 2026-10-06: Completed "Django Upgrade Phase 5.0 — Fix Django 5.x Deprecations on 4.2" — merged to `main` (PR #1578); commit `cf369f75`
- 2026-10-06: Loaded "Django Upgrade Phase 5.1 — Keep jsonfield" — following plan [001-upgrade-django-to-5.2.md](.ai/plans/001-upgrade-django-to-5.2.md) task 5.1
- 2026-10-06: Starting "Django Upgrade Phase 5.1 — Keep jsonfield" — following plan [019-keep-jsonfield-django-5.2.md](.ai/plans/019-keep-jsonfield-django-5.2.md)
- 2026-10-06: Loaded "Django Upgrade Phases 5.2 & 5.3 — Python 3.14 + Django 5.2 dependency bumps" — following plan [001-upgrade-django-to-5.2.md](.ai/plans/001-upgrade-django-to-5.2.md) tasks 5.2 and 5.3
- 2026-10-06: Starting "Django Upgrade Phases 5.2 & 5.3 — Python 3.14 + Django 5.2 dependency bumps" — following plan [020-upgrade-python-3.14-django-5.2-deps.md](.ai/plans/020-upgrade-python-3.14-django-5.2-deps.md)
- 2026-10-06: Phases 5.2 & 5.3 "Python 3.14 + Django 5.2 dependency bumps" implemented; commit `39b95b46` on `feature/django-upgrade-phase-5.2-5.3` (not yet merged)
- 2026-10-06: Loaded "Django Upgrade Phases 5.4, 5.5 & 5.6 — Django 5.x breaking changes, tastypie checks, migrations" — following plan [001-upgrade-django-to-5.2.md](.ai/plans/001-upgrade-django-to-5.2.md) tasks 5.4–5.6
- 2026-10-06: Starting "Django Upgrade Phases 5.4, 5.5 & 5.6 — Django 5.x breaking changes, tastypie checks, migrations" — following plan [021-django-5.2-breaking-changes-tastypie-migrations.md](.ai/plans/021-django-5.2-breaking-changes-tastypie-migrations.md)
- 2026-10-06: Phases 5.4–5.6 "Django 5.x breaking changes, tastypie checks, migrations" implemented; commit `2f3d95a3` on `validation` (pending manual checks: `rebuild_index`, browser smoke)
- 2026-10-06: Loaded "Replace pip with uv as package manager" — following spec [007-replace-pip-with-uv.md](.ai/features/007-replace-pip-with-uv.md)
- 2026-10-07: Starting "Replace pip with uv as package manager" — following plan [022-replace-pip-with-uv.md](.ai/plans/022-replace-pip-with-uv.md)
- 2026-10-07: Completed "Replace pip with uv as package manager" — merged to `main` (PR #1584); commit `ab7f7bb5`
- 2026-10-28: Loaded "Cache-busting version parameter for screen.css" — inline description
- 2026-10-28: Starting "Cache-busting version parameter for screen.css" on `feature/cache-busting-version-parameter-for-screen-css` (from `feature/sidebar-menu-and-dashboard-polish`) — following plan [023-versioned-static-screen-css.md](.ai/plans/023-versioned-static-screen-css.md)
- 2026-11-11: Completed "Cache-busting version parameter for screen.css" — `{% versioned_static %}` tag on `main`; log [2026-10-28-versioned-static-screen-css.md](.ai/logs/2026-10-28-versioned-static-screen-css.md)
- 2026-11-11: Loaded "Conditional HTTP Basic Auth for Staging" — following spec [008-conditional-basic-auth-staging.md](.ai/features/008-conditional-basic-auth-staging.md)
- 2026-11-11: Starting "Conditional HTTP Basic Auth for Staging" on `feature/conditional-http-basic-auth-for-staging` — following spec [008-conditional-basic-auth-staging.md](.ai/features/008-conditional-basic-auth-staging.md)
- 2026-11-11: "Conditional HTTP Basic Auth for Staging" implemented; commit `12cb3c48`, PR #1587 opened (pending merge and staging curl check); log [2026-11-11-conditional-basic-auth-staging.md](.ai/logs/2026-11-11-conditional-basic-auth-staging.md)
- 2026-11-11: Loaded "Conditional Robots noindex for Staging" — following spec [009-conditional-robots-noindex-staging.md](.ai/features/009-conditional-robots-noindex-staging.md)
- 2026-11-11: Starting "Conditional Robots noindex for Staging" on `feature/conditional-robots-noindex-for-staging` (from `feature/conditional-http-basic-auth-for-staging`) — following spec [009-conditional-robots-noindex-staging.md](.ai/features/009-conditional-robots-noindex-staging.md)
- 2026-11-11: Completed "Conditional HTTP Basic Auth for Staging" — squash-merged to `main` (PR #1587); commit `8903aad8`
- 2026-11-11: Completed "Conditional Robots noindex for Staging" — commits `ee9d038f`, `0961f8f3` on `main`; follow-up `f439ca82` removed the header from `www-docs` (PR #1590)
- 2026-11-30: Loaded "Multimedia List 'Medias of my center' Tab" — following spec [010-multimedia-list-my-center-tab.md](.ai/features/010-multimedia-list-my-center-tab.md)
- 2026-11-30: Starting "Multimedia List 'Medias of my center' Tab" on `feature/multimedia-list-medias-of-my-center-tab` — following plan [024-multimedia-list-my-center-tab.md](.ai/plans/024-multimedia-list-my-center-tab.md)
- 2026-11-30: Completed "Multimedia List 'Medias of my center' Tab" — `filter_owner=center` tab on `/multimedia/`; merged to `main` (PR #1594); merge commit `41e06353`; log [2026-11-30-multimedia-list-my-center-tab.md](.ai/logs/2026-11-30-multimedia-list-my-center-tab.md) (pending: manual browser check)
- 2026-12-01: Loaded "Add relationship_active / relationship_passive to LeisRef API" — following spec [011-leisref-api-relationships.md](.ai/features/011-leisref-api-relationships.md)
- 2026-12-01: Starting "Add relationship_active / relationship_passive to LeisRef API" on `feature/add-relationship-active-relationship-passive-to-leisref-api` — following plan [025-leisref-api-relationships.md](.ai/plans/025-leisref-api-relationships.md)
