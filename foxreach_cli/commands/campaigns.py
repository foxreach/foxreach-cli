from __future__ import annotations

import sys
from dataclasses import asdict
from typing import Optional

import click

from foxreach import CampaignCreate, CampaignUpdate, FoxReachError

from ..client_factory import get_client
from ..output import print_detail, print_error, print_json, print_meta, print_success, print_table


@click.group()
def campaigns() -> None:
    """Manage campaigns."""


@campaigns.command("list")
@click.option("--status", default=None, type=click.Choice(["draft", "active", "paused", "completed"]))
@click.option("--page", default=1, type=int)
@click.option("--limit", default=50, type=int)
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def campaigns_list(status: Optional[str], page: int, limit: int, as_json: bool) -> None:
    """List campaigns."""
    client = get_client()
    try:
        result = client.campaigns.list(page=page, page_size=limit, status=status)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)

    if as_json:
        print_json({"data": [asdict(c) for c in result.data], "meta": asdict(result.meta)})
        return

    if not result.data:
        click.echo("No campaigns found.")
        return

    print_table(
        result.data,
        ["ID", "Name", "Status", "Sent", "Replied", "Leads", "Daily Limit"],
        {
            "ID": "id", "Name": "name", "Status": "status",
            "Sent": "total_sent", "Replied": "total_replied",
            "Leads": "total_leads", "Daily Limit": "daily_limit",
        },
    )
    print_meta(result.meta)


@campaigns.command("get")
@click.argument("campaign_id")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def campaigns_get(campaign_id: str, as_json: bool) -> None:
    """Get a campaign by ID."""
    client = get_client()
    try:
        campaign = client.campaigns.get(campaign_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)

    if as_json:
        print_json(campaign)
        return

    print_detail(campaign, [
        "id", "name", "status", "timezone", "sending_days",
        "sending_start_hour", "sending_end_hour", "daily_limit", "esp_matching",
        "total_leads", "total_sent", "total_delivered",
        "total_bounced", "total_replied", "total_opened",
        "created_at", "started_at", "completed_at",
    ])


@campaigns.command("create")
@click.option("--name", required=True, help="Campaign name")
@click.option("--timezone", default=None, help="IANA timezone (e.g. America/New_York)")
@click.option("--daily-limit", default=None, type=int, help="Max emails per day")
@click.option("--start-hour", default=None, type=int, help="Sending start hour (0-23)")
@click.option("--end-hour", default=None, type=int, help="Sending end hour (0-23)")
@click.option("--esp-matching/--no-esp-matching", default=None, help="Send first emails from a mailbox on the recipient's provider")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def campaigns_create(
    name: str,
    timezone: Optional[str],
    daily_limit: Optional[int],
    start_hour: Optional[int],
    end_hour: Optional[int],
    esp_matching: Optional[bool],
    as_json: bool,
) -> None:
    """Create a new campaign."""
    client = get_client()
    try:
        campaign = client.campaigns.create(CampaignCreate(
            name=name,
            timezone=timezone or "UTC",
            daily_limit=daily_limit,
            sending_start_hour=start_hour,
            sending_end_hour=end_hour,
            esp_matching=esp_matching,
        ))
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)

    if as_json:
        print_json(campaign)
    else:
        print_success(f"Campaign created: {campaign.id}")


@campaigns.command("update")
@click.argument("campaign_id")
@click.option("--name", default=None, help="Campaign name")
@click.option("--timezone", default=None, help="IANA timezone")
@click.option("--daily-limit", default=None, type=int, help="Max emails per day")
@click.option("--start-hour", default=None, type=int, help="Sending start hour")
@click.option("--end-hour", default=None, type=int, help="Sending end hour")
@click.option("--esp-matching/--no-esp-matching", default=None, help="Send first emails from a mailbox on the recipient's provider")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def campaigns_update(
    campaign_id: str,
    name: Optional[str],
    timezone: Optional[str],
    daily_limit: Optional[int],
    start_hour: Optional[int],
    end_hour: Optional[int],
    esp_matching: Optional[bool],
    as_json: bool,
) -> None:
    """Update a campaign."""
    client = get_client()
    try:
        campaign = client.campaigns.update(campaign_id, CampaignUpdate(
            name=name,
            timezone=timezone,
            daily_limit=daily_limit,
            sending_start_hour=start_hour,
            sending_end_hour=end_hour,
            esp_matching=esp_matching,
        ))
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)

    if as_json:
        print_json(campaign)
    else:
        print_success(f"Campaign updated: {campaign.id}")


@campaigns.command("delete")
@click.argument("campaign_id")
@click.confirmation_option(prompt="Are you sure you want to delete this campaign?")
def campaigns_delete(campaign_id: str) -> None:
    """Delete a campaign (must be in draft status)."""
    client = get_client()
    try:
        client.campaigns.delete(campaign_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_success(f"Campaign deleted: {campaign_id}")


@campaigns.command("start")
@click.argument("campaign_id")
def campaigns_start(campaign_id: str) -> None:
    """Start a campaign."""
    client = get_client()
    try:
        campaign = client.campaigns.start(campaign_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_success(f"Campaign started: {campaign.name} ({campaign.id})")


@campaigns.command("pause")
@click.argument("campaign_id")
def campaigns_pause(campaign_id: str) -> None:
    """Pause a running campaign."""
    client = get_client()
    try:
        campaign = client.campaigns.pause(campaign_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_success(f"Campaign paused: {campaign.name} ({campaign.id})")


@campaigns.command("resume")
@click.argument("campaign_id")
def campaigns_resume(campaign_id: str) -> None:
    """Resume a paused campaign."""
    client = get_client()
    try:
        campaign = client.campaigns.resume(campaign_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_success(f"Campaign resumed: {campaign.name} ({campaign.id})")


@campaigns.command("remove-lead")
@click.argument("campaign_id")
@click.argument("lead_id")
def campaigns_remove_lead(campaign_id: str, lead_id: str) -> None:
    """Remove a lead from a campaign."""
    client = get_client()
    try:
        client.campaigns.remove_lead(campaign_id, lead_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_success(f"Removed lead {lead_id} from campaign {campaign_id}")


@campaigns.command("remove-account")
@click.argument("campaign_id")
@click.argument("account_id")
def campaigns_remove_account(campaign_id: str, account_id: str) -> None:
    """Remove an email account from a campaign."""
    client = get_client()
    try:
        client.campaigns.remove_account(campaign_id, account_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_success(f"Removed account {account_id} from campaign {campaign_id}")


@campaigns.command("add-leads")
@click.argument("campaign_id")
@click.option("--lead-ids", required=True, help="Comma-separated lead IDs")
def campaigns_add_leads(campaign_id: str, lead_ids: str) -> None:
    """Add leads to a campaign."""
    ids = [i.strip() for i in lead_ids.split(",") if i.strip()]
    client = get_client()
    try:
        result = client.campaigns.add_leads(campaign_id, ids)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_success(f"Added {result.get('added', len(ids))} leads to campaign {campaign_id}")


@campaigns.command("add-accounts")
@click.argument("campaign_id")
@click.option("--account-ids", required=True, help="Comma-separated account IDs")
def campaigns_add_accounts(campaign_id: str, account_ids: str) -> None:
    """Assign email accounts to a campaign."""
    ids = [i.strip() for i in account_ids.split(",") if i.strip()]
    client = get_client()
    try:
        result = client.campaigns.add_accounts(campaign_id, ids)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_success(f"Added {result.get('added', len(ids))} accounts to campaign {campaign_id}")


@campaigns.command("list-leads")
@click.argument("campaign_id")
@click.option("--page", default=1, type=int)
@click.option("--limit", default=50, type=int)
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def campaigns_list_leads(campaign_id: str, page: int, limit: int, as_json: bool) -> None:
    """List leads enrolled in a campaign."""
    client = get_client()
    try:
        result = client.campaigns.list_leads(campaign_id, page=page, page_size=limit)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    if as_json:
        print_json(result)
        return
    data = result.get("data", []) if isinstance(result, dict) else result
    if not data:
        click.echo("No leads found.")
        return
    print_table(data, ["ID", "Email", "Status"], {"ID": "id", "Email": "email", "Status": "status"})


@campaigns.command("list-accounts")
@click.argument("campaign_id")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def campaigns_list_accounts(campaign_id: str, as_json: bool) -> None:
    """List email accounts assigned to a campaign."""
    client = get_client()
    try:
        result = client.campaigns.list_accounts(campaign_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    if as_json:
        print_json(result)
        return
    data = result.get("data", []) if isinstance(result, dict) else result
    if not data:
        click.echo("No accounts found.")
        return
    print_table(data, ["ID", "Email"], {"ID": "id", "Email": "email"})


@campaigns.command("esp-mix")
@click.argument("campaign_id")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def campaigns_esp_mix(campaign_id: str, as_json: bool) -> None:
    """Show how a campaign's mailboxes and leads split across mail providers."""
    client = get_client()
    try:
        result = client.campaigns.get_esp_mix(campaign_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    if as_json:
        print_json(result)
        return
    mix = result.get("data", {}) if isinstance(result, dict) else {}
    senders = mix.get("senders", {})
    leads = mix.get("leads", {})
    click.echo(f"Provider matching: {'on' if mix.get('enabled') else 'off'}")
    rows = [
        {"provider": name, "mailboxes": senders.get(key, 0), "leads": leads.get(key, 0)}
        for name, key in (("Google", "google"), ("Microsoft", "microsoft"), ("Other", "other"))
    ]
    rows.append({"provider": "Not looked up yet", "mailboxes": "", "leads": leads.get("unresolved", 0)})
    print_table(rows, ["Provider", "Mailboxes", "Leads"], {"Provider": lambda r: r["provider"], "Mailboxes": lambda r: r["mailboxes"], "Leads": lambda r: r["leads"]})
    # The SDK returns snake_case keys (total_leads), the raw API camelCase.
    total = mix.get("total_leads", mix.get("totalLeads", 0))
    pct = mix.get("resolved_pct", mix.get("resolvedPct", 0))
    click.echo(f"{total} leads, {pct}% looked up")


def _run(call):
    try:
        return call()
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)


@campaigns.command("duplicate")
@click.argument("campaign_id")
def campaigns_duplicate(campaign_id: str) -> None:
    """Copy a campaign (settings, steps, variants, accounts; no leads) into a new draft."""
    copy = _run(lambda: get_client().campaigns.duplicate(campaign_id))
    print_success(f"Created draft: {copy.name} ({copy.id})")


@campaigns.command("share")
@click.argument("campaign_id")
@click.option("--off", is_flag=True, help="Turn the public report page off instead")
def campaigns_share(campaign_id: str, off: bool) -> None:
    """Turn the public report page on (name, totals and rates only) or off."""
    client = get_client()
    if off:
        _run(lambda: client.campaigns.unshare(campaign_id))
        print_success("Sharing is off. The old link no longer works.")
        return
    result = _run(lambda: client.campaigns.share(campaign_id))
    click.echo(result.get("share_url", ""))


@campaigns.command("preview")
@click.argument("campaign_id")
@click.option("--subject", required=True)
@click.option("--body", required=True)
@click.option("--lead-id", default=None, help="Fill merge tags from this lead")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def campaigns_preview(campaign_id: str, subject: str, body: str, lead_id: Optional[str], as_json: bool) -> None:
    """Render a subject and body with spin syntax and merge tags filled in. Sends nothing."""
    result = _run(lambda: get_client().campaigns.preview(campaign_id, subject, body, lead_id=lead_id))
    if as_json:
        print_json(result)
        return
    click.echo(f"Subject: {result.get('subject', '')}\n\n{result.get('body', '')}")


@campaigns.command("test-email")
@click.argument("campaign_id")
@click.option("--to", "to_email", required=True, help="Recipient. A real email is sent to this address")
@click.option("--account-id", required=True, help="A sending account assigned to the campaign")
@click.option("--subject", required=True)
@click.option("--body", required=True)
@click.option("--html", "is_html", is_flag=True, help="Send as HTML")
@click.option("--lead-id", default=None)
@click.option("--yes", is_flag=True, help="Skip the confirmation")
def campaigns_test_email(
    campaign_id: str, to_email: str, account_id: str, subject: str, body: str, is_html: bool,
    lead_id: Optional[str], yes: bool,
) -> None:
    """Send one REAL email through a campaign account. Counts against sending limits."""
    if not yes:
        click.confirm(f"Send a real email to {to_email}? It counts against your sending limits.", abort=True)
    result = _run(lambda: get_client().campaigns.send_test_email(
        campaign_id, to_email=to_email, account_id=account_id, subject=subject, body=body,
        is_html=is_html, lead_id=lead_id,
    ))
    if result.get("success"):
        print_success(f"Sent ({result.get('message_id')})")
    else:
        print_error(f"Not delivered: {result.get('error')}")
        sys.exit(1)


@campaigns.command("bulk-remove-leads")
@click.argument("campaign_id")
@click.option("--lead-ids", required=True, help="Comma-separated lead IDs (up to 5,000)")
@click.option("--yes", is_flag=True, help="Skip the confirmation")
def campaigns_bulk_remove_leads(campaign_id: str, lead_ids: str, yes: bool) -> None:
    """Remove leads from a campaign that is not active. They stay in the lead list."""
    ids = [i.strip() for i in lead_ids.split(",") if i.strip()]
    if not yes:
        click.confirm(f"Remove up to {len(ids)} leads from campaign {campaign_id}?", abort=True)
    result = _run(lambda: get_client().campaigns.bulk_remove_leads(campaign_id, ids))
    print_success(f"Removed {result.get('removed', 0)} leads")


@campaigns.command("activity")
@click.argument("campaign_id")
@click.option("--type", "event_type", default=None, help="Comma-separated: sent, reply, open, bounce, click, error")
@click.option("--account-id", default=None)
@click.option("--step", default=None, help="Comma-separated step numbers")
@click.option("--search", default=None)
@click.option("--page", default=1, show_default=True)
@click.option("--limit", default=50, show_default=True)
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def campaigns_activity(
    campaign_id: str, event_type: Optional[str], account_id: Optional[str], step: Optional[str],
    search: Optional[str], page: int, limit: int, as_json: bool,
) -> None:
    """Recent sends, opens, replies and bounces for a campaign."""
    result = _run(lambda: get_client().campaigns.activity(
        campaign_id, type=event_type, account_id=account_id, step=step, search=search, page=page, page_size=limit,
    ))
    if as_json:
        print_json(result)
        return
    items = result.get("items", [])
    if not items:
        click.echo("No activity found.")
        return
    print_table(
        items, ["Time", "Type", "Lead", "Step", "Subject"],
        {"Time": lambda r: r.get("timestamp"), "Type": lambda r: r.get("type"),
         "Lead": lambda r: (r.get("lead") or {}).get("email"), "Step": lambda r: r.get("sequence_step"),
         "Subject": lambda r: r.get("subject")},
    )
    click.echo(f"{result.get('total', 0)} events, page {result.get('page', page)}")


@campaigns.command("cohorts")
@click.argument("campaign_id")
@click.option("--days", default=30, show_default=True, help="1 to 90")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def campaigns_cohorts(campaign_id: str, days: int, as_json: bool) -> None:
    """Sent, opened, replied and bounced per UTC day."""
    rows = _run(lambda: get_client().campaigns.cohorts(campaign_id, days=days))
    if as_json:
        print_json(rows)
        return
    if not rows:
        click.echo("No sends in this period.")
        return
    print_table(
        rows, ["Date", "Sent", "Opened", "Replied", "Bounced"],
        {col: (lambda r, k=k: r.get(k)) for col, k in (("Date", "date"), ("Sent", "sent"), ("Opened", "opened"), ("Replied", "replied"), ("Bounced", "bounced"))},
    )


@campaigns.command("cohort-detail")
@click.argument("campaign_id")
@click.argument("date")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def campaigns_cohort_detail(campaign_id: str, date: str, as_json: bool) -> None:
    """Emails and replies of one UTC day (YYYY-MM-DD). Each side is cut at 200 rows."""
    detail = _run(lambda: get_client().campaigns.cohort_detail(campaign_id, date))
    if as_json:
        print_json(detail)
        return
    rows = (detail or {}).get("emails") or []
    if not rows:
        click.echo(f"No emails or replies on {date}.")
        return
    print_table(
        rows, ["Time", "Type", "Lead", "Step", "Status", "Subject"],
        {col: (lambda r, k=k: r.get(k)) for col, k in (
            ("Time", "created_at"), ("Type", "type"), ("Lead", "lead_email"), ("Step", "sequence_step"),
            ("Status", "status"), ("Subject", "subject"),
        )},
    )


@campaigns.command("lead-emails")
@click.argument("campaign_id")
@click.argument("lead_id")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def campaigns_lead_emails(campaign_id: str, lead_id: str, as_json: bool) -> None:
    """The newest 20 emails and replies for one lead in a campaign."""
    rows = _run(lambda: get_client().campaigns.lead_emails(campaign_id, lead_id))
    if as_json:
        print_json(rows)
        return
    if not rows:
        click.echo("No emails found.")
        return
    print_table(
        rows, ["Time", "Type", "Status", "Subject"],
        {col: (lambda r, k=k: r.get(k)) for col, k in (("Time", "created_at"), ("Type", "type"), ("Status", "status"), ("Subject", "subject"))},
    )
