from __future__ import annotations

import sys
from dataclasses import asdict
from typing import Optional

import click

from foxreach import FoxReachError, WebhookCreate, WebhookUpdate

from ..client_factory import get_client
from ..output import print_detail, print_error, print_json, print_meta, print_success, print_table


@click.group()
def webhooks() -> None:
    """Manage webhooks."""


@webhooks.command("list")
@click.option("--page", default=1, type=int)
@click.option("--limit", default=20, type=int)
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def webhooks_list(page: int, limit: int, as_json: bool) -> None:
    """List webhooks."""
    client = get_client()
    try:
        result = client.webhooks.list(page=page, page_size=limit)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)

    if as_json:
        print_json({"data": [asdict(w) for w in result.data], "meta": asdict(result.meta)})
        return

    if not result.data:
        click.echo("No webhooks found.")
        return

    print_table(
        result.data,
        ["ID", "URL", "Active", "Events", "Failures"],
        {
            "ID": "id", "URL": "url", "Active": "is_active",
            "Events": lambda w: ", ".join(w.events[:3]) + ("..." if len(w.events) > 3 else ""),
            "Failures": "consecutive_failures",
        },
    )
    print_meta(result.meta)


@webhooks.command("create")
@click.option("--url", required=True, help="Webhook endpoint URL")
@click.option("--events", required=True, help="Comma-separated event types")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def webhooks_create(url: str, events: str, as_json: bool) -> None:
    """Create a new webhook."""
    event_list = [e.strip() for e in events.split(",") if e.strip()]
    client = get_client()
    try:
        webhook = client.webhooks.create(WebhookCreate(url=url, events=event_list))
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)

    if as_json:
        print_json(webhook)
    else:
        print_success(f"Webhook created: {webhook.id}")
        if webhook.secret:
            click.echo(f"  Secret: {webhook.secret}")
            click.echo("  (Save this secret - it won't be shown again)")


@webhooks.command("update")
@click.argument("webhook_id")
@click.option("--url", default=None, help="New endpoint URL")
@click.option("--events", default=None, help="Comma-separated event types")
@click.option("--active/--inactive", default=None, help="Enable or disable")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def webhooks_update(webhook_id: str, url: Optional[str], events: Optional[str], active: Optional[bool], as_json: bool) -> None:
    """Update a webhook."""
    event_list = [e.strip() for e in events.split(",") if e.strip()] if events else None
    client = get_client()
    try:
        webhook = client.webhooks.update(webhook_id, WebhookUpdate(
            url=url,
            events=event_list,
            is_active=active,
        ))
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)

    if as_json:
        print_json(webhook)
    else:
        print_success(f"Webhook updated: {webhook.id}")


@webhooks.command("delete")
@click.argument("webhook_id")
@click.confirmation_option(prompt="Are you sure you want to delete this webhook?")
def webhooks_delete(webhook_id: str) -> None:
    """Delete a webhook."""
    client = get_client()
    try:
        client.webhooks.delete(webhook_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_success(f"Webhook deleted: {webhook_id}")


@webhooks.command("events")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def webhooks_events(as_json: bool) -> None:
    """List available webhook event types."""
    client = get_client()
    try:
        events = client.webhooks.list_events()
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)

    if as_json:
        print_json(events)
        return

    click.echo("Available webhook event types:")
    for event in events:
        click.echo(f"  - {event}")
