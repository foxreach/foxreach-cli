from __future__ import annotations

import sys
from dataclasses import asdict
from typing import Optional

import click

from foxreach import FoxReachError

from ..client_factory import get_client
from ..output import print_error, print_json, print_meta


@click.group()
def events() -> None:
    """The workspace event log."""


@events.command("list")
@click.option("--type", "event_type", default=None, help="Only this event type, for example lead.created")
@click.option("--from", "start_date", default=None, help="ISO 8601 time; events at or after it")
@click.option("--to", "end_date", default=None, help="ISO 8601 time; events at or before it")
@click.option("--page", default=1, type=int)
@click.option("--limit", default=20, type=int)
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def events_list(event_type: Optional[str], start_date: Optional[str], end_date: Optional[str], page: int, limit: int, as_json: bool) -> None:
    """List stored events, newest first. For the types you can subscribe to, use `webhooks events`."""
    client = get_client()
    try:
        result = client.events.list(type=event_type, start_date=start_date, end_date=end_date, page=page, page_size=limit)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    if as_json:
        print_json({"data": list(result.data), "meta": asdict(result.meta)})
        return
    if not result.data:
        click.echo("No events.")
        return
    for e in result.data:
        click.echo(f"  {(e.get('created_at') or '')[:19]}  {e.get('type', ''):32s}  {e['id']}")
    print_meta(result.meta)
