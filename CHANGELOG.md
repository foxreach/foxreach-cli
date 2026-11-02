# Changelog

## [0.5.0] - 2026-11-03

### Added

- `leads create --custom KEY=VALUE` (repeatable) sets custom fields on a new lead.
- `leads update --custom KEY=VALUE` and `--unset-custom KEY` change or remove individual custom fields; the lead's other custom fields are kept.
- `leads import --mapping` accepts `"custom:<name>"` as a target: `{"z123": "custom:p234"}` saves the `z123` column as the custom field `p234`. Columns not in the mapping are still left out.
- `leads list --provider VALUE`: filter leads by recipient mail provider (google, microsoft, zoho, yahoo, godaddy, other, gateway, unresolved).
- `leads providers`: show how your leads split across mail providers, how many sit behind a security gateway, and how much has been checked.
- `campaigns esp-mix CAMPAIGN_ID`: show how a campaign's mailboxes and leads split across mail providers.

### Fixed

- Table output of `inbox stats`, `inbox conversation`, `leads activity`, `verification` credits and `tracking-domains` read camelCase keys the SDK no longer returns, so counts showed 0 and sender or campaign showed blank. They now read the SDK's snake_case keys.

## [0.4.2] - 2026-10-21

Requires `foxreach>=0.4.2`.

### Added

- `leads list --email ADDRESS`: exact, case-insensitive email match.
- `inbox get --mark-read`: mark the thread read while fetching it.
- `sequences create --name`.
- `templates create --category` and `templates update --category` (for example `email` or `reply_macro`).

### Changed

- `inbox get` no longer marks the thread read. The API stopped marking threads read on read; pass `--mark-read` (or use `inbox update ID --read`) to mark it.
- `sequences create --subject` is now required, matching the API.
- `sequences create --step` is removed. The API assigns the step number and ignored the value.
- `sequences list` shows a Name column instead of Type (sequences have no type); `templates list` and `templates get` show the template's category.

### Fixed

- `foxreach_cli/__init__.py` said 0.4.0 while `pyproject.toml` said 0.4.1. Both now say 0.4.2, and `tests/test_request_shapes.py::test_version_sources_agree` asserts it.

## [0.4.1] - 2026-10-21

### Added

- `campaigns list-leads <id>` — paginated leads enrolled in a campaign (`GET /campaigns/{id}/leads`)
- `campaigns list-accounts <id>` — email accounts assigned to a campaign (`GET /campaigns/{id}/accounts`)
- `accounts google-oauth-start` — start Google Workspace OAuth flow; returns a redirect URL (`POST /email-accounts/google-oauth/start`)
- `lead-finder filter-options` — available filter keys, industries, and countries (`GET /lead-finder/filter-options`)
- `lead-finder count` — count people matching filters without using a search page (`POST /lead-finder/count`)
- `lead-finder companies-count` — count companies matching filters (`POST /lead-finder/companies/count`)
- `lead-finder companies-search` — search companies by filters (`POST /lead-finder/companies/search`)
- `lead-finder add-to-leads` — move revealed contacts into leads workspace (`POST /lead-finder/add-to-leads`)
- `lead-finder reveals-get <batch_id>` — get a single reveal batch (`GET /lead-finder/reveals/{batch_id}`)
- `leads import` — bulk import leads from a CSV file with column mapping (`POST /leads/import`)
- `managed-inboxes domains-search <query>` — search available domains by keyword (`GET /managed-inboxes/domains/search`)
- `managed-inboxes domains-suggest <domain>` — get domain name suggestions (`GET /managed-inboxes/domains/suggest`)
- `managed-inboxes quote` — get a price quote for a managed inbox order (`POST /managed-inboxes/orders/quote`)
- `managed-inboxes get-order <order_id>` — get a managed inbox order by ID (`GET /managed-inboxes/orders/{id}`)

### Changed

- CLI test mocks are now spec'd with `create_autospec` on resource classes so a renamed SDK method call fails the test with `AttributeError` instead of silently passing.

## [0.4.0] - 2026-10-21

### Added
- New command groups: `warmup` (pool/stats/logs/tags), `lead-finder` (credits/search/reveal/reveals/lists/saved-searches), `managed-inboxes` (config/check-domain/orders/mailboxes), `tracking-domains` (list/add/verify/delete)
- New commands on `accounts`: `create`, `update`, `reconnect`, `enable-warmup`, `disable-warmup`, `health`, `warmup`
- New command on `inbox`: `delete`
- New command on `leads`: `tags`

### Fixed
- Single version source: `__version__` in `foxreach_cli/__init__.py`; `pyproject.toml` aligned to 0.4.0
- Dependency bumped from `foxreach>=0.2.0` to `foxreach>=0.4.0`

### Notes
- PyPI publishing is pending; not yet published to pypi.org
