from __future__ import annotations

import sys
from typing import Optional

import click

from foxreach import FoxReachError

from ..client_factory import get_client
from ..output import print_error, print_json, print_table


@click.group()
def warmup() -> None:
    """Warmup pool management."""


@warmup.command("pool")
@click.option("--tag", default=None, help="Filter by warmup tag ID")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def warmup_pool(tag: Optional[str], as_json: bool) -> None:
    """List warmup-enabled accounts with pool stats."""
    client = get_client()
    try:
        entries = client.warmup.get_pool(tag=tag)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)

    if as_json:
        print_json([
            {
                "accountId": e.account_id,
                "email": e.email,
                "displayName": e.display_name,
                "healthScore": e.health_score,
                "warmupEnabled": e.warmup_enabled,
            }
            for e in entries
        ])
        return

    if not entries:
        click.echo("No warmup accounts found.")
        return

    print_table(
        entries,
        ["Account ID", "Email", "Health Score", "Warmup"],
        {
            "Account ID": "account_id",
            "Email": "email",
            "Health Score": "health_score",
            "Warmup": "warmup_enabled",
        },
    )


@warmup.command("stats")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def warmup_stats(as_json: bool) -> None:
    """Show aggregate warmup statistics."""
    client = get_client()
    try:
        stats = client.warmup.get_stats()
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)

    if as_json:
        print_json({
            "totalAccounts": stats.total_accounts,
            "activeWarmupAccounts": stats.active_warmup_accounts,
            "totalSent": stats.total_sent,
            "totalReplied": stats.total_replied,
            "averageHealthScore": stats.average_health_score,
            "healthMeasuredAccounts": stats.health_measured_accounts,
        })
        return

    click.echo(f"  Total Accounts:        {stats.total_accounts}")
    click.echo(f"  Active Warmup:         {stats.active_warmup_accounts}")
    click.echo(f"  Total Sent:            {stats.total_sent}")
    click.echo(f"  Total Replied:         {stats.total_replied}")
    avg = stats.average_health_score if stats.average_health_score is not None else "—"
    click.echo(f"  Avg Health Score:      {avg}")
    click.echo(f"  Measured Accounts:     {stats.health_measured_accounts}")


@warmup.command("logs")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def warmup_logs(as_json: bool) -> None:
    """Show the workspace's last 50 warmup logs."""
    client = get_client()
    try:
        logs = client.warmup.get_logs()
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)

    if as_json:
        print_json([
            {
                "id": log.id,
                "senderEmail": log.sender_email,
                "receiverEmail": log.receiver_email,
                "status": log.status,
                "createdAt": log.created_at,
            }
            for log in logs
        ])
        return

    if not logs:
        click.echo("No warmup logs found.")
        return

    print_table(
        logs,
        ["ID", "From", "To", "Status", "Created"],
        {
            "ID": "id",
            "From": "sender_email",
            "To": "receiver_email",
            "Status": "status",
            "Created": "created_at",
        },
    )


@warmup.command("tags")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def warmup_tags(as_json: bool) -> None:
    """List warmup pool tags."""
    client = get_client()
    try:
        tags = client.warmup.get_tags()
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)

    if as_json:
        print_json([{"id": t.id, "name": t.name, "color": t.color} for t in tags])
        return

    if not tags:
        click.echo("No warmup tags found.")
        return

    print_table(tags, ["ID", "Name", "Color"], {"ID": "id", "Name": "name", "Color": "color"})


@warmup.command("create-tag")
@click.argument("name")
@click.option("--color", "color", default=None)
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def warmup_create_tag(name, color, as_json: bool) -> None:
    """Create a warmup pool tag. Requires write scope."""
    client = get_client()
    try:
        result = client.warmup.create_tag(name, color=color)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)


@warmup.command("update-tag")
@click.argument("tag_id")
@click.option("--name", "name", default=None)
@click.option("--color", "color", default=None)
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def warmup_update_tag(tag_id, name, color, as_json: bool) -> None:
    """Rename or recolor a warmup pool tag. Requires write scope."""
    client = get_client()
    try:
        result = client.warmup.update_tag(tag_id, name=name, color=color)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)


@warmup.command("delete-tag")
@click.argument("tag_id")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def warmup_delete_tag(tag_id, as_json: bool) -> None:
    """Delete a warmup pool tag; it comes off every account. Requires write scope."""
    client = get_client()
    try:
        result = client.warmup.delete_tag(tag_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)


@warmup.command("assign-tag")
@click.argument("account_id")
@click.argument("tag_id")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def warmup_assign_tag(account_id, tag_id, as_json: bool) -> None:
    """Put a tag on an email account. Safe to repeat. Requires write scope."""
    client = get_client()
    try:
        result = client.warmup.assign_tag(account_id, tag_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)


@warmup.command("unassign-tag")
@click.argument("account_id")
@click.argument("tag_id")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def warmup_unassign_tag(account_id, tag_id, as_json: bool) -> None:
    """Take a tag off an email account. Safe to repeat. Requires write scope."""
    client = get_client()
    try:
        result = client.warmup.unassign_tag(account_id, tag_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)
