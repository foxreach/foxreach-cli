# Changelog

## [0.8.0] - 2026-12-23

Requires `foxreach>=0.8.0`.

### Read before you update

- `leads import` takes off the `'` that FoxReach's CSV exports write before a value that starts with `=`, `+`, `-` or `@`, so a phone number such as `'+4420...` arrives as `+4420...`. 0.7.0 imported the `'` with it.
- `leads import` prints more keys: `blocked`, `error_details` and `skipped_no_email`. Rows whose email is only spaces are counted there and no longer sent.
- `campaigns list-leads` and `campaigns list-accounts` have the columns Lead ID and Account ID instead of ID.
- The `crm` commands answer "not found" in a workspace where the feature is switched off.

### Fixed

- `leads import` prints why rows failed (`error_details`, the API returns the first 100; `lines` has the line numbers of that address in the file), how many were skipped because the address or domain is on the block list (`blocked`), and how many rows of the file have no email (`skipped_no_email`, with their line numbers on stderr). Before, rows without an email were dropped without a word.
- `leads import` and `verification verify-bulk` lost the first column of a file saved by Excel as "CSV UTF-8" (byte order mark).
- `leads import --tag-existing` / `--fill-blank-fields` printed 0 for `tagged_existing`, `filled_existing` and `left_existing`.
- Values that were read under the wrong name now print: the lead and campaign counts `leads bulk-delete` shows before it asks (they were always 0), `campaigns count` per status, `inbox drafts list|get|send`, the text of `copy rewrite`, and the trial end date in `me`. `analytics campaigns` no longer stops with an error.
- `campaigns list-leads` and `campaigns list-accounts` printed empty rows. They now show the lead id or account id with the email.
- `lead-finder saved-searches` shows the matches of the last run (the column was always empty). `--json` has the number as `lastTotal`, and still as `lastCount`.

### Added

- `leads export --stage <stage id>` exports only leads in one CRM pipeline stage (`none` for leads in no stage), and `--owner <user id>` only leads assigned to one workspace member (`unassigned` for leads with no owner).
- `leads list --stage <stage id>` (`none` for leads in no pipeline stage).
- `campaigns list --search` and `campaigns update --sending-days`.
- `accounts reconnect ID --smtp-host --smtp-port --imap-host --imap-port`: new mail servers for an account.
- `accounts enable-warmup ID --current-per-day N` for an already warmed up mailbox: the ramp starts at N warmup emails a day instead of day 0.
- `workspace infra-issues`: sending problems across many inboxes of the workspace and how to fix them. It finds none while the feature is switched off.
- `workspace remove` also prints how many leads and open tasks the member had, now assigned to nobody.
- `crm stages list`, `crm pipeline [--search --owner --interest-status --limit-per-stage]`, `crm tasks list [--lead-id --status --assignee --limit --page --all]` (says how many tasks there are in all), `crm tasks create --lead-id --title [--due --assignee]` and `crm tasks complete <task id>` for the CRM pipeline.

## [0.7.0] - 2026-12-04

Needs `foxreach>=0.7.0`.

### Added

- `accounts move --ids a,b --to <workspace id>` moves accounts between an agency workspace and its client workspaces. Needs the `admin` scope.
- `leads merge PRIMARY SECONDARY` merges one lead into another and deletes the secondary.
- `lead-lists list|get|create|update|delete|add|remove|verification-stats`. Lead lists are lead tags.
- `leads bulk-assign --owner <user id> | --unassign` and `leads list --owner <user id>`.
- `lead-labels test --body ...`: the reply categorizer's built-in category for pasted text. Costs 1 AI credit.
- `campaigns list --tag-id` and `accounts list --tag-id`: only resources carrying one tag.
- `tags list|get|create|update|delete|assign|unassign|mappings` for lead, campaign and email account tags by id.
- `campaigns export <id> [--out file]` and `campaigns import <file> [--name]`: move a campaign's settings, steps and variants between workspaces.
- `campaigns sending-status <id>`: why a campaign is or is not sending right now.
- `verification check <email>`: the last stored verification result, no credit spent.
- `events summary` and `events summary-by-date`: event counts by type and delivery counts by status.
- `events get <id>`: one stored event with its payload.
- `workspaces create <name>` and `workspaces delete <id> --yes`. Both need a key with the admin scope.
- `agency team list|invite|update|remove`. Writes need a key with the admin scope created by the agency owner.
- `inbox unread-count`: the unread reply count.
- `analytics campaigns --ids a,b,c`: stats for several campaigns in one call.
- `campaigns list --lead-email` and `campaigns count`.
- `campaigns leads-export <id> [--status] [--search] [--tags] [--tag-match] [--out file]`: a campaign's leads as CSV.
- `accounts health --ids a,b,c`: health for up to 100 accounts in one call.
- `accounts bulk-warmup-enable|bulk-warmup-disable|bulk-pause|bulk-resume --ids a,b,c`: up to 100 accounts per call; prints each id's result and exits 1 when any failed.
- `workspace member <id>`: show one workspace member.
- `lead-labels get <id>`: show one lead label.
- `block-list get <id>`, `block-list note <id> <text>|--clear` and `block-list clear [--yes]` (removes every entry; asks first).
- `webhooks get <id>`: show one webhook.
- `campaigns approval ID`, `request-approval ID`, `approve ID [--note]` and `request-changes ID --note`: read and decide a campaign's copy approval. `agency set-copy-approval CLIENT_ID on|off` makes a client's campaigns wait for that approval. Needs the Python SDK with the copy approval methods.
- `agency inbox --page --page-size --client --category --unread`: replies across every client workspace, newest first, with the client name on each row. Read only, nothing is marked read. Needs the Python SDK with `agency.list_inbox`.
- `agency team invites` and `agency team cancel-invite EMAIL`: pending invites to people with no FoxReach account. `agency team invite EMAIL` now emails an invite when no account uses the email (it used to refuse). Team writes need a key with the admin scope created by the agency owner.
- `leads import --tag-existing` and `--fill-blank-fields`: add each row's tags to leads that are already active (they keep their tags), and fill their empty fields from the file without overwriting anything. With either flag the output also shows `tagged_existing`, `filled_existing` and `left_existing` (always 0 in 0.7.0, fixed in 0.8.0). Needs the Python SDK with these options.

### Changed

- `tracking-domains list` marks the workspace default with `(default)`: the domain used by senders whose domain has no tracking domain of its own. A workspace can now have several, one per sending domain. The shared fallback line reads "Shared domain".
- `accounts enable-warmup` says what happened: already warming, started at day 0, resumed at day N (and whether it stepped back), or started over.
- `accounts enable-warmup ACCOUNT_ID` resumes the ramp of an account that warmed before instead of restarting it, and leaves an account that is already warming alone. `--restart` starts over at day 0.
- Open rate is over the emails that carried the open pixel. `sequences variants stats` gains a Tracked column and shows "Not tracked" for a variant with no tracked email; `analytics overview`, `analytics campaign` and `campaigns get` show the tracked count and the open rate.

- `campaigns test-email` fills the variables as `--lead-id`, or as the campaign's first lead, and says which lead it used. That lead is not emailed or changed.

### Added

- `accounts campaigns ACCOUNT_ID`: the campaigns an account is assigned to. `accounts warmup` output now includes `last7_days` (per-day warmup sent, spam, received and rescued).
- `me` prints a `Trial:` line while an admin-offered plan trial is running.
- `accounts recheck ID`: check an account with a connection error again now.
- `campaigns move-leads ID --to ID --lead-ids ...`: move leads from a campaign that is not active into another campaign. Needs the SDK release that adds `move_leads`.
- `accounts microsoft-oauth-start [--login-hint EMAIL]`: get the Microsoft sign-in URL for connecting a Microsoft 365 or Outlook.com mailbox.
- `accounts pause ID [--reason TEXT]` and `accounts resume ID`: stop or restart campaign email from one account. Needs the SDK release that adds `pause_sending`.
- `leads list --all`: every matching lead, read page by page with cursor pagination (`--limit` is the page size). Needs the SDK release that adds cursor pagination.
- `agency set-send-cap CLIENT_ID MONTHLY_CAP | --remove`: cap the campaign emails a client workspace may send per month. Needs a key created by the agency owner.
- `notifications list|counts|unread-count|read` for the in-app notification feed.
- `--track-opens`, `--track-opens-first-step` and `--track-clicks` (each with a `--no-` form) on `campaigns create` and `update`.
- `--tags`, `--tag-match` and `--label-match` on `leads list`; `--status`, `--provider`, `--interest-status`, `--label-id`, `--label-match` and `--tag-match` on `leads export`; `--tags` and `--tag-match` on `campaigns list-leads`; `--filter-tag-match` on the bulk lead commands.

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
