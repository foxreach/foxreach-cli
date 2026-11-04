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
@click.option("--page", default=1, type=int)
@click.option("--limit", default=50, type=int)
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def accounts_list(page: int, limit: int, as_json: bool) -> None:
    """List email accounts."""
    client = get_client()
    try:
        result = client.email_accounts.list(page=page, page_size=limit)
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
@click.option("--daily-limit", default=None, type=int, help="Daily send limit")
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
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def accounts_reconnect(account_id: str, password: str, as_json: bool) -> None:
    """Reconnect an account with a new app password. Requires write scope."""
    client = get_client()
    try:
        account = client.email_accounts.reconnect(account_id, ReconnectRequest(password=password))
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)

    if as_json:
        print_json(asdict(account))
    else:
        print_success(f"Email account reconnected: {account_id}")


@accounts.command("enable-warmup")
@click.argument("account_id")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def accounts_enable_warmup(account_id: str, as_json: bool) -> None:
    """Enable warmup for an account. Requires write scope."""
    client = get_client()
    try:
        account = client.email_accounts.enable_warmup(account_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)

    if as_json:
        print_json(asdict(account))
    else:
        print_success(f"Warmup enabled: {account_id}")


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


@accounts.command("health")
@click.argument("account_id")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def accounts_health(account_id: str, as_json: bool) -> None:
    """Get deliverability and warmup health metrics for an account."""
    client = get_client()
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
    """Get warmup progress and pool stats for an account."""
    client = get_client()
    try:
        result = client.email_accounts.warmup_detail(account_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)


@accounts.command("google-oauth-start")
@click.option("--json", "as_json", is_flag=True, default=True, help="Output as JSON (default)")
def accounts_google_oauth_start(as_json: bool) -> None:
    """Start Google OAuth flow. Returns a browser redirect URL to complete the connection."""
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
