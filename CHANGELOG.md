# Changelog

## [Unreleased]

## [0.6.0] - 2026-11-04

Requires `foxreach>=0.6.0` (the commands below import names and call methods that SDK 0.6.0 adds).

### Added

- `campaigns duplicate|share|preview|test-email|bulk-remove-leads|activity|cohorts|lead-emails`: copy a campaign, turn its public report page on or off, render copy, send one real test email (asks first), remove many leads, and read the activity feed and daily cohorts.
- `sequences variants list|add|update|delete|stats --campaign ID --step ID`: A/B variants of a sequence step and a per-variant comparison.
- `leads bulk-delete|bulk-tag|bulk-untag|bulk-verify|export|variables`: bulk lead actions by `--lead-id` or `--filter-*`, a CSV export that waits and downloads, and the merge-tag list. `bulk-delete` shows the campaigns affected and asks first; `bulk-verify` spends verification credits.
- `workspace show|rename|members|invite|set-role|remove|invites|revoke-invite|resend-invite|defaults` and `api-keys list|create|revoke`. Team changes and key management need a key with the opt-in `admin` scope.
- `webhooks test`, `webhooks deliveries` and `events list`.
- `inbox mark-read`, `mark-all-read`, `bulk-update`, `bulk-delete`, `notes list|add|delete` and `sent`.
- `agency overview|clients|create-client|rename-client|delete-client|branding|set-branding`, `audit-log list`, `analytics account|report|export-report|leaderboard|activity|campaign-daily|campaign-steps`, `lead-finder create-list|get-list|rename-list|delete-list|list-items|add-items|remove-items|reveal-list|add-list-to-leads|export-list|create-saved-search|get-saved-search|update-saved-search|delete-saved-search|run-saved-search`, `warmup create-tag|update-tag|delete-tag|assign-tag|unassign-tag`, `accounts test-connection|check-domain-auth`, `templates publish|unpublish|clone`. Each prints the API's JSON. `lead-finder reveal-list` spends reveal credits; `agency delete-client` is irreversible.

- `--workspace ID` (or `FOXREACH_WORKSPACE_ID`): run any command as a client workspace of an Agency key.
- `workspaces list`: show the workspaces the key can act as.
- `me`: show the API key in use, its workspace, the plan, the rate limit and the credit balances.
- `jobs list [--type T] [--status S] [--page N] [--limit N]` and `jobs get JOB_ID`: read the status, progress and result counters of background jobs (lead imports, verification runs).
- `block-list list|add|remove|export`: manage the workspace block list. `add` takes any number of emails or domains and `--note`; `remove` takes entry IDs; `export` writes CSV to stdout or `-o FILE`.

- `campaigns cohort-detail CAMPAIGN_ID DATE`: the emails and replies of one UTC day (each side cut at 200 rows).
- `inbox drafts list|get|edit|send|regenerate|dismiss`: AI reply drafts. `send` sends the stored draft as a real email.
- `lead-labels list|create|update|delete|assign|unassign`, `leads set-interest LEAD_ID STATUS|clear`, and `leads list --interest-status` / `--label-id`.
- `copy judge` (free) and `copy rewrite` (1 AI credit): score or rewrite a subject and body (`--body` or `--body-file`).
- `webhooks resume ID` (turn a webhook paused after 10 failed deliveries back on) and `webhooks create --reply-categories`.

### Fixed

- `lead-finder reveal` revealed nothing: it posted `{"id": ...}` for each `--person-ids` value, and the API looks a person up by name plus company or domain, so every person came back `unsearchable`. It now takes `--from-file` (the JSON printed by `lead-finder search`, a JSON list of person rows, or `-` for stdin) and posts those rows; `--person-ids` picks rows from that file. `--person-ids` without `--from-file` now exits with an error instead of spending a request.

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
