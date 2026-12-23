from __future__ import annotations

import sys
from dataclasses import asdict
from typing import Optional

import click

from foxreach import EmailAccountCreate, EmailAccountUpdate, FoxReachError, ReconnectRequest

from ..client_factory import get_client
from ..output import print_detail, print_error, print_json, print_meta, print_success, print_table


@click.group()
def accounts() -> None:
    """Manage email accounts."""


@accounts.command("list")
@click.option("--tag-id", default=None, help="Only accounts carrying this email account tag")
@click.option("--page", default=1, type=int)
@click.option("--limit", default=50, type=int)
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def accounts_list(tag_id: Optional[str], page: int, limit: int, as_json: bool) -> None:
    """List email accounts."""
    client = get_client()
    extra = {"tag_id": tag_id} if tag_id else {}
    try:
        result = client.email_accounts.list(page=page, page_size=limit, **extra)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)

    if as_json:
        print_json({"data": [asdict(a) for a in result.data], "meta": asdict(result.meta)})
        return

    if not result.data:
        click.echo("No email accounts found.")
        return

    print_table(
        result.data,
        ["ID", "Email", "Display Name", "Active", "Daily Limit", "Sent Today", "Health"],
        {
            "ID": "id", "Email": "email", "Display Name": "display_name",
            "Active": "is_active", "Daily Limit": "daily_limit",
            "Sent Today": "sent_today", "Health": "health_score",
        },
    )
    print_meta(result.meta)


@accounts.command("get")
@click.argument("account_id")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def accounts_get(account_id: str, as_json: bool) -> None:
    """Get an email account by ID."""
    client = get_client()
    try:
        account = client.email_accounts.get(account_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)

    if as_json:
        print_json(account)
        return

    print_detail(account, [
        "id", "email", "display_name", "provider", "is_active",
        "daily_limit", "sent_today", "warmup_enabled",
        "health_score", "bounce_rate", "reply_rate",
        "connection_status", "created_at",
    ])


@accounts.command("delete")
@click.argument("account_id")
@click.confirmation_option(prompt="Are you sure you want to delete this email account?")
def accounts_delete(account_id: str) -> None:
    """Delete an email account."""
    client = get_client()
    try:
        client.email_accounts.delete(account_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_success(f"Email account deleted: {account_id}")


@accounts.command("create")
@click.option("--email", required=True, help="Email address")
@click.option("--password", required=True, hide_input=True, help="App password")
@click.option("--smtp-host", required=True, help="SMTP host")
@click.option("--smtp-port", required=True, type=int, help="SMTP port")
@click.option("--imap-host", required=True, help="IMAP host")
@click.option("--imap-port", required=True, type=int, help="IMAP port")
@click.option("--provider", default="other", help="Provider (gmail/outlook/other)")
@click.option("--display-name", default=None, help="Display name")
@click.option("--daily-limit", default=None, type=int, help="Daily send limit (default 15, the recommended limit; up to 30 for a highly warmed inbox)")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def accounts_create(
    email: str,
    password: str,
    smtp_host: str,
    smtp_port: int,
    imap_host: str,
    imap_port: int,
    provider: str,
    display_name: Optional[str],
    daily_limit: Optional[int],
    as_json: bool,
) -> None:
    """Create a new email account. Requires write scope."""
    client = get_client()
    try:
        account = client.email_accounts.create(EmailAccountCreate(
            email=email,
            password=password,
            smtp_host=smtp_host,
            smtp_port=smtp_port,
            imap_host=imap_host,
            imap_port=imap_port,
            provider=provider,
            display_name=display_name,
            daily_limit=daily_limit,
        ))
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)

    if as_json:
        print_json(asdict(account))
    else:
        print_success(f"Email account created: {account.id} ({account.email})")


@accounts.command("update")
@click.argument("account_id")
@click.option("--display-name", default=None, help="Display name")
@click.option("--daily-limit", default=None, type=int, help="Daily send limit")
@click.option("--timezone", default=None, help="Timezone")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def accounts_update(
    account_id: str,
    display_name: Optional[str],
    daily_limit: Optional[int],
    timezone: Optional[str],
    as_json: bool,
) -> None:
    """Update an email account's settings. Requires write scope."""
    client = get_client()
    try:
        account = client.email_accounts.update(account_id, EmailAccountUpdate(
            display_name=display_name,
            daily_limit=daily_limit,
            timezone=timezone,
        ))
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)

    if as_json:
        print_json(asdict(account))
    else:
        print_success(f"Email account updated: {account_id}")


@accounts.command("reconnect")
@click.argument("account_id")
@click.option("--password", required=True, hide_input=True, help="New app password")
@click.option("--smtp-host", help="New SMTP host, if it changed")
@click.option("--smtp-port", type=int, help="New SMTP port, if it changed")
@click.option("--imap-host", help="New IMAP host, if it changed")
@click.option("--imap-port", type=int, help="New IMAP port, if it changed")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def accounts_reconnect(account_id: str, password: str, smtp_host: Optional[str], smtp_port: Optional[int],
                       imap_host: Optional[str], imap_port: Optional[int], as_json: bool) -> None:
    """Reconnect an account with a new app password, and new mail servers if they changed. Requires write scope."""
    servers = {"smtp_host": smtp_host, "smtp_port": smtp_port, "imap_host": imap_host, "imap_port": imap_port}
    client = get_client()
    try:
        account = client.email_accounts.reconnect(account_id, ReconnectRequest(
            password=password, **{k: v for k, v in servers.items() if v is not None}))
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)

    if as_json:
        print_json(asdict(account))
    else:
        print_success(f"Email account reconnected: {account_id}")


@accounts.command("enable-warmup")
@click.argument("account_id")
@click.option("--restart", is_flag=True, help="Start the ramp over at day 0 instead of resuming it")
@click.option("--current-per-day", type=click.IntRange(1, 50), default=None,
              help="Already warmed up: warmup emails per day the mailbox sends now. The ramp starts there")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def accounts_enable_warmup(account_id: str, restart: bool, current_per_day: Optional[int], as_json: bool) -> None:
    """Enable warmup for an account. An account that warmed before resumes its
    ramp where it stopped; --restart starts over; --current-per-day N starts the
    ramp at N a day. Requires write scope."""
    client = get_client()
    try:
        kwargs = {}
        if restart:
            kwargs["restart"] = True
        if current_per_day is not None:
            kwargs["current_per_day"] = current_per_day
        account = client.email_accounts.enable_warmup(account_id, **kwargs)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)

    if as_json:
        print_json(asdict(account))
    else:
        outcome = getattr(account, "warmup_start", None) or {}
        what = {
            "unchanged": "already warming, day {day}",
            "started": "started at day 0",
            "resumed": "resumed at day {day}",
            "restarted": "started over at day 0",
            "preset": "started at day {day} of the ramp",
        }.get(outcome.get("action"))
        if what and outcome.get("action") == "resumed" and outcome.get("step_back"):
            what += " (stepped back after more than 30 days without warmup sends)"
        suffix = f" ({what.format(day=outcome.get('day'))})" if what else ""
        print_success(f"Warmup enabled: {account_id}{suffix}")


@accounts.command("disable-warmup")
@click.argument("account_id")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def accounts_disable_warmup(account_id: str, as_json: bool) -> None:
    """Disable warmup for an account. Requires write scope."""
    client = get_client()
    try:
        account = client.email_accounts.disable_warmup(account_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)

    if as_json:
        print_json(asdict(account))
    else:
        print_success(f"Warmup disabled: {account_id}")


@accounts.command("pause")
@click.argument("account_id")
@click.option("--reason", default=None, help="Why sending is paused (up to 200 characters, kept in the audit log)")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def accounts_pause(account_id: str, reason: Optional[str], as_json: bool) -> None:
    """Stop campaign email from an account. Its queued sends go out from the
    campaign's other accounts; replies and warmup carry on. Requires write scope."""
    client = get_client()
    try:
        account = client.email_accounts.pause_sending(account_id, reason=reason)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)

    if as_json:
        print_json(asdict(account))
    else:
        print_success(f"Sending paused: {account_id}")


@accounts.command("resume")
@click.argument("account_id")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def accounts_resume(account_id: str, as_json: bool) -> None:
    """Let campaigns send from a paused account again. Requires write scope."""
    client = get_client()
    try:
        account = client.email_accounts.resume_sending(account_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)

    if as_json:
        print_json(asdict(account))
    else:
        print_success(f"Sending resumed: {account_id}")


def _print_bulk(result, as_json: bool, verb: str) -> None:
    if as_json:
        print_json(asdict(result))
    else:
        for r in result.results:
            click.echo(f"  {r.id}  {'ok' if r.ok else 'failed: ' + (r.error or '')}")
        print_success(f"{verb}: {result.succeeded} of {result.succeeded + result.failed}")
    if result.failed:
        sys.exit(1)


def _bulk_ids(ids: str) -> list:
    return [i.strip() for i in ids.split(",") if i.strip()]


@accounts.command("bulk-warmup-enable")
@click.option("--ids", required=True, help="Comma-separated account ids (up to 100)")
@click.option("--restart", is_flag=True, help="Start each ramp over at day 0")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def accounts_bulk_warmup_enable(ids: str, restart: bool, as_json: bool) -> None:
    """Enable warmup on several accounts, one at a time, with the single-account rules. Requires write scope."""
    client = get_client()
    try:
        result = client.email_accounts.bulk_enable_warmup(_bulk_ids(ids), restart=restart)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    _print_bulk(result, as_json, "Warmup enabled")


@accounts.command("bulk-warmup-disable")
@click.option("--ids", required=True, help="Comma-separated account ids (up to 100)")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def accounts_bulk_warmup_disable(ids: str, as_json: bool) -> None:
    """Disable warmup on several accounts. Requires write scope."""
    client = get_client()
    try:
        result = client.email_accounts.bulk_disable_warmup(_bulk_ids(ids))
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    _print_bulk(result, as_json, "Warmup disabled")


@accounts.command("bulk-pause")
@click.option("--ids", required=True, help="Comma-separated account ids (up to 100)")
@click.option("--reason", default=None, help="Why sending is paused (up to 200 characters, kept in the audit log)")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def accounts_bulk_pause(ids: str, reason: Optional[str], as_json: bool) -> None:
    """Stop campaign email from several accounts; their queued sends are released. Requires write scope."""
    client = get_client()
    try:
        result = client.email_accounts.bulk_pause_sending(_bulk_ids(ids), reason=reason)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    _print_bulk(result, as_json, "Sending paused")


@accounts.command("bulk-resume")
@click.option("--ids", required=True, help="Comma-separated account ids (up to 100)")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def accounts_bulk_resume(ids: str, as_json: bool) -> None:
    """Let campaigns send from several paused accounts again. Requires write scope."""
    client = get_client()
    try:
        result = client.email_accounts.bulk_resume_sending(_bulk_ids(ids))
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    _print_bulk(result, as_json, "Sending resumed")


@accounts.command("move")
@click.option("--ids", required=True, help="Comma-separated account ids (up to 100)")
@click.option("--to", "target", required=True, help="Target workspace id (the agency workspace or one of its clients)")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def accounts_move(ids: str, target: str, as_json: bool) -> None:
    """Move accounts between an agency workspace and its client workspaces.
    Needs a key with the admin and write scopes. Campaign assignments in the old
    workspace are removed, queued sends cancelled and tags dropped; warmup state
    travels with the account."""
    client = get_client()
    try:
        result = client.email_accounts.move(_bulk_ids(ids), target)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    if as_json:
        print_json(result)
        return
    for item in result.get("results", []):
        if item.get("ok"):
            dropped = item.get("tags_dropped") or []
            print_success(f"{item.get('id')}: moved" + (f" (tags dropped: {', '.join(dropped)})" if dropped else ""))
        else:
            print_error(f"{item.get('id')}: {item.get('error')}")
    click.echo(f"{result.get('succeeded', 0)} moved, {result.get('failed', 0)} failed")
    if result.get("failed"):
        sys.exit(1)


@accounts.command("recheck")
@click.argument("account_id")
def accounts_recheck(account_id: str) -> None:
    """Check an account with a connection error again now. Requires write scope."""
    client = get_client()
    try:
        client.email_accounts.recheck(account_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_success(f"Check started for {account_id}. Run 'foxreach accounts get {account_id}' in a few seconds.")


@accounts.command("health")
@click.argument("account_id", required=False)
@click.option("--ids", default=None, help="Comma-separated account ids (up to 100) instead of one account")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def accounts_health(account_id: Optional[str], ids: Optional[str], as_json: bool) -> None:
    """Get deliverability and warmup health metrics for an account, or for several with --ids."""
    if bool(account_id) == bool(ids):
        print_error("Give one account id, or --ids.")
        sys.exit(1)
    client = get_client()
    if ids:
        try:
            result = client.email_accounts.health_bulk(_bulk_ids(ids))
        except FoxReachError as e:
            print_error(str(e))
            sys.exit(1)
        if as_json:
            print_json(result)
            return
        for a in result.get("accounts", []):
            score = a.get("health_score")
            click.echo(f"  {a.get('id', '')}  score {score if score is not None else '-'}  {a.get('connection_status', '')}")
        for missing in result.get("not_found", []):
            click.echo(f"  {missing}  not found")
        return
    try:
        h = client.email_accounts.health(account_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)

    if as_json:
        print_json({
            "healthScore": h.health_score,
            "warmupEnabled": h.warmup_enabled,
        })
        return

    score = h.health_score if h.health_score is not None else "—"
    click.echo(f"  Health Score:  {score}")
    click.echo(f"  Warmup:        {h.warmup_enabled}")


@accounts.command("warmup")
@click.argument("account_id")
@click.option("--json", "as_json", is_flag=True, default=True, help="Output as JSON (default)")
def accounts_warmup(account_id: str, as_json: bool) -> None:
    """Get warmup progress, pool stats and the last 7 days of warmup activity for an account."""
    client = get_client()
    try:
        result = client.email_accounts.warmup_detail(account_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)


@accounts.command("campaigns")
@click.argument("account_id")
@click.option("--json", "as_json", is_flag=True, default=True, help="Output as JSON (default)")
def accounts_campaigns(account_id: str, as_json: bool) -> None:
    """List the campaigns an account is assigned to."""
    client = get_client()
    try:
        result = client.email_accounts.campaigns(account_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)


@accounts.command("microsoft-oauth-start")
@click.option("--login-hint", default=None, help="Mailbox address to pre-fill on Microsoft's sign-in page")
@click.option("--json", "as_json", is_flag=True, default=True, help="Output as JSON (default)")
def accounts_microsoft_oauth_start(login_hint: str | None, as_json: bool) -> None:
    """Start Microsoft sign-in for a Microsoft 365 or Outlook.com mailbox. Returns a URL to open in a browser."""
    client = get_client()
    try:
        result = client.email_accounts.microsoft_oauth_start(login_hint=login_hint)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)


@accounts.command("google-oauth-start")
@click.option("--json", "as_json", is_flag=True, default=True, help="Output as JSON (default)")
def accounts_google_oauth_start(as_json: bool) -> None:
    """Start Google Workspace OAuth flow (admin must trust FoxReach first; personal Gmail uses an app password). Returns a browser redirect URL to complete the connection."""
    client = get_client()
    try:
        result = client.email_accounts.google_oauth_start()
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)


@accounts.command("test-connection")
@click.argument("email")
@click.argument("password")
@click.argument("smtp_host")
@click.argument("imap_host")
@click.option("--smtp-port", "smtp_port", default=None)
@click.option("--imap-port", "imap_port", default=None)
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def accounts_test_connection(email, password, smtp_host, imap_host, smtp_port, imap_port, as_json: bool) -> None:
    """Check SMTP and IMAP login for a mailbox without saving anything. The password goes to the mail provider only. Requires write scope."""
    client = get_client()
    try:
        result = client.email_accounts.test_connection(email, password, smtp_host, imap_host, smtp_port=smtp_port, imap_port=imap_port)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)


@accounts.command("check-domain-auth")
@click.argument("account_id")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def accounts_check_domain_auth(account_id, as_json: bool) -> None:
    """Run a fresh SPF, DKIM and DMARC check for an account's sending domain. Requires write scope."""
    client = get_client()
    try:
        result = client.email_accounts.check_domain_auth(account_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)
