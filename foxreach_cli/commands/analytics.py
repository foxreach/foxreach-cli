from __future__ import annotations

import sys
from dataclasses import asdict

import click

from foxreach import FoxReachError

from ..client_factory import get_client
from ..output import print_detail, print_error, print_json, print_table


@click.group()
def analytics() -> None:
    """View analytics and stats."""


@analytics.command("overview")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def analytics_overview(as_json: bool) -> None:
    """Show dashboard overview stats."""
    client = get_client()
    try:
        stats = client.analytics.overview()
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)

    if as_json:
        print_json(stats)
        return

    print_detail(stats, [
        "total_accounts", "active_accounts",
        "total_campaigns", "active_campaigns",
        "total_leads", "total_sent", "total_replies",
        "reply_rate", "tracked_sent", "open_rate", "account_health_avg",
    ])


@analytics.command("campaigns")
@click.option("--ids", required=True, help="Comma-separated campaign ids (up to 50)")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def analytics_campaigns(ids: str, as_json: bool) -> None:
    """Stats for several campaigns in one call."""
    client = get_client()
    try:
        result = client.analytics.campaigns(ids)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)

    if as_json:
        print_json(result)
        return

    for c in result.get("campaigns", []):
        click.echo(f"{c['id']}  {c['name']}  sent={c['sent']} replied={c['replied']} replyRate={c['replyRate']}% openRate={c['openRate']}")
    for missing in result.get("notFound", []):
        click.echo(f"not found: {missing}")


@analytics.command("campaign")
@click.argument("campaign_id")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def analytics_campaign(campaign_id: str, as_json: bool) -> None:
    """Show campaign analytics."""
    client = get_client()
    try:
        stats = client.analytics.campaign(campaign_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)

    if as_json:
        print_json(stats)
        return

    print_detail(stats, [
        "sent", "delivered", "bounced", "replied", "opened", "tracked_sent", "open_rate",
        "reply_rate", "bounce_rate",
    ])

    if stats.daily_stats:
        click.echo("\nDaily Stats:")
        print_table(
            stats.daily_stats,
            ["Date", "Sent", "Delivered", "Bounced", "Replied", "Opened"],
            {"Date": "date", "Sent": "sent", "Delivered": "delivered", "Bounced": "bounced", "Replied": "replied", "Opened": "opened"},
        )


@analytics.command("account")
@click.argument("account_id")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def analytics_account(account_id, as_json: bool) -> None:
    """Sends, rates, health score and the last 14 days of sends for one email account. Requires read scope."""
    client = get_client()
    try:
        result = client.analytics.account(account_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)


@analytics.command("report")
@click.option("--start", "start", default=None)
@click.option("--end", "end", default=None)
@click.option("--campaign-ids", "campaign_ids", default=None)
@click.option("--account-ids", "account_ids", default=None)
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def analytics_report(start, end, campaign_ids, account_ids, as_json: bool) -> None:
    """Totals and daily, campaign, step and inbox breakdowns for a date range (up to 365 days). Requires read scope."""
    client = get_client()
    try:
        result = client.analytics.report(start=start, end=end, campaign_ids=campaign_ids, account_ids=account_ids)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)


@analytics.command("export-report")
@click.option("--type", "type", default=None)
@click.option("--start", "start", default=None)
@click.option("--end", "end", default=None)
@click.option("--campaign-ids", "campaign_ids", default=None)
@click.option("--account-ids", "account_ids", default=None)
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def analytics_export_report(type, start, end, campaign_ids, account_ids, as_json: bool) -> None:
    """Download a report as CSV text (type summary, daily, campaigns, steps, accounts or activity). Requires read scope."""
    client = get_client()
    try:
        result = client.analytics.export_report(type=type, start=start, end=end, campaign_ids=campaign_ids, account_ids=account_ids)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    click.echo(result)


@analytics.command("leaderboard")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def analytics_leaderboard(as_json: bool) -> None:
    """The five campaigns with the most replies. Requires read scope."""
    client = get_client()
    try:
        result = client.analytics.leaderboard()
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)


@analytics.command("activity")
@click.option("--limit", "limit", default=None)
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def analytics_activity(limit, as_json: bool) -> None:
    """The latest sent emails and replies, 1 to 100. Requires read scope."""
    client = get_client()
    try:
        result = client.analytics.activity(limit=limit)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)


@analytics.command("campaign-daily")
@click.argument("campaign_id")
@click.option("--start", "start", default=None)
@click.option("--end", "end", default=None)
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def analytics_campaign_daily(campaign_id, start, end, as_json: bool) -> None:
    """One campaign's day-by-day sends and replies, counted by the Reports rules. Requires read scope."""
    client = get_client()
    try:
        result = client.analytics.campaign_daily(campaign_id, start=start, end=end)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)


@analytics.command("campaign-steps")
@click.argument("campaign_id")
@click.option("--start", "start", default=None)
@click.option("--end", "end", default=None)
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def analytics_campaign_steps(campaign_id, start, end, as_json: bool) -> None:
    """One campaign's results per step and variant, counted by the Reports rules. Requires read scope."""
    client = get_client()
    try:
        result = client.analytics.campaign_steps(campaign_id, start=start, end=end)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)
