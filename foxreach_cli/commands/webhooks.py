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


@webhooks.command("get")
@click.argument("webhook_id")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def webhooks_get(webhook_id: str, as_json: bool) -> None:
    """Show one webhook."""
    client = get_client()
    try:
        webhook = client.webhooks.get(webhook_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)

    if as_json:
        print_json(webhook)
    else:
        print_detail(webhook, ["id", "url", "is_active", "events", "reply_categories", "consecutive_failures", "paused_at", "last_delivered_at"])


@webhooks.command("create")
@click.option("--url", required=True, help="Webhook endpoint URL")
@click.option("--events", required=True, help="Comma-separated event types, or * for all")
@click.option("--reply-categories", default=None, help="Only send reply.categorized for these comma-separated categories")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def webhooks_create(url: str, events: str, reply_categories: Optional[str], as_json: bool) -> None:
    """Create a new webhook."""
    event_list = [e.strip() for e in events.split(",") if e.strip()]
    categories = [c.strip() for c in reply_categories.split(",") if c.strip()] if reply_categories else None
    client = get_client()
    try:
        webhook = client.webhooks.create(WebhookCreate(url=url, events=event_list, reply_categories=categories))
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


@webhooks.command("resume")
@click.argument("webhook_id")
def webhooks_resume(webhook_id: str) -> None:
    """Resume a webhook paused after repeated failed deliveries."""
    client = get_client()
    try:
        client.webhooks.resume(webhook_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_success(f"Webhook resumed: {webhook_id}")


@webhooks.command("test")
@click.argument("webhook_id")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def webhooks_test(webhook_id: str, as_json: bool) -> None:
    """Send a signed webhook.test event now (an outbound request from FoxReach). Shows the status code and timing, not the endpoint's reply."""
    client = get_client()
    try:
        result = client.webhooks.test(webhook_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    if as_json:
        print_json(result)
        return
    if result.get("success"):
        print_success(f"Test succeeded: HTTP {result.get('status_code')} in {result.get('duration_ms')} ms")
    else:
        detail = result.get("error") or f"HTTP {result.get('status_code')}"
        print_error(f"Test failed: {detail}")
        sys.exit(1)


@webhooks.command("deliveries")
@click.argument("webhook_id")
@click.option("--status", type=click.Choice(["pending", "success", "failed"]), default=None, help="Filter by delivery status")
@click.option("--page", default=1, type=int)
@click.option("--limit", default=20, type=int)
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def webhooks_deliveries(webhook_id: str, status: Optional[str], page: int, limit: int, as_json: bool) -> None:
    """List a webhook's delivery attempts, newest first."""
    client = get_client()
    try:
        result = client.webhooks.deliveries(webhook_id, status=status, page=page, page_size=limit)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    if as_json:
        print_json({"data": list(result.data), "meta": asdict(result.meta)})
        return
    if not result.data:
        click.echo("No deliveries.")
        return
    for d in result.data:
        event = d.get("event") or {}
        click.echo(
            f"  {d['id']}  {d.get('status', ''):8s}  HTTP {d.get('status_code') or '-':<4}  "
            f"{event.get('type', ''):24s}  {d.get('failure_reason') or ''}"
        )
    print_meta(result.meta)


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
