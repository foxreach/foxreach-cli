from __future__ import annotations

import sys
from dataclasses import asdict
from typing import Optional

import click

from foxreach import FoxReachError

from ..client_factory import get_client
from ..output import print_error, print_json, print_meta, print_success, print_table
from .leads import _print_job, _selection, _selection_options


def _run(call):
    try:
        return call()
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)


@click.group("lead-lists")
def lead_lists() -> None:
    """Lead lists: lead tags by id. To read a list's leads use `leads list --tags <name>`."""


@lead_lists.command("list")
@click.option("--search", default=None)
@click.option("--counts", is_flag=True, help="Show how many leads are on each list")
@click.option("--page", default=1, show_default=True)
@click.option("--limit", default=50, show_default=True)
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def lead_lists_list(search: Optional[str], counts: bool, page: int, limit: int, as_json: bool) -> None:
    """List lead lists."""
    result = _run(lambda: get_client().lead_lists.list(search=search, counts=counts, page=page, page_size=limit))
    if as_json:
        print_json({"data": list(result.data), "meta": asdict(result.meta)})
        return
    if not result.data:
        click.echo("No lead lists.")
        return
    print_table(
        list(result.data), ["ID", "Name", "Color", "Leads"],
        {"ID": lambda r: r.get("id"), "Name": lambda r: r.get("name"), "Color": lambda r: r.get("color"),
         "Leads": lambda r: r.get("lead_count", "")},
    )
    print_meta(result.meta)


@lead_lists.command("get")
@click.argument("list_id")
def lead_lists_get(list_id: str) -> None:
    """Show one lead list."""
    print_json(_run(lambda: get_client().lead_lists.get(list_id)))


@lead_lists.command("create")
@click.argument("name")
@click.option("--color", default=None, help="#RRGGBB")
def lead_lists_create(name: str, color: Optional[str]) -> None:
    """Create a lead list. The name is lowercased."""
    item = _run(lambda: get_client().lead_lists.create(name, color=color))
    print_success(f"Created lead list {item.get('name')} ({item.get('id')})")


@lead_lists.command("update")
@click.argument("list_id")
@click.option("--name", default=None)
@click.option("--color", default=None, help="#RRGGBB")
def lead_lists_update(list_id: str, name: Optional[str], color: Optional[str]) -> None:
    """Rename or recolor a lead list."""
    item = _run(lambda: get_client().lead_lists.update(list_id, name=name, color=color))
    print_success(f"Updated lead list {item.get('name')} ({item.get('id')})")


@lead_lists.command("delete")
@click.argument("list_id")
@click.option("--yes", is_flag=True, help="Skip the confirmation")
def lead_lists_delete(list_id: str, yes: bool) -> None:
    """Delete a lead list. The leads on it are kept."""
    if not yes:
        click.confirm(f"Delete lead list {list_id}? The leads stay.", abort=True)
    _run(lambda: get_client().lead_lists.delete(list_id))
    print_success(f"Deleted lead list {list_id}")


@lead_lists.command("add")
@click.argument("list_id")
@_selection_options
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def lead_lists_add(list_id: str, lead_ids: tuple, filter_search, filter_status, filter_tags, filter_tag_match, as_json: bool) -> None:
    """Add leads to a lead list. Requires write scope."""
    selection = _selection(lead_ids, filter_search, filter_status, filter_tags, filter_tag_match)
    job = _run(lambda: get_client().lead_lists.add_leads(list_id, **selection))
    _print_job(job, as_json, "Added")


@lead_lists.command("remove")
@click.argument("list_id")
@_selection_options
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def lead_lists_remove(list_id: str, lead_ids: tuple, filter_search, filter_status, filter_tags, filter_tag_match, as_json: bool) -> None:
    """Remove leads from a lead list (the leads are not deleted). Requires write scope."""
    selection = _selection(lead_ids, filter_search, filter_status, filter_tags, filter_tag_match)
    job = _run(lambda: get_client().lead_lists.remove_leads(list_id, **selection))
    _print_job(job, as_json, "Removed")


@lead_lists.command("verification-stats")
@click.argument("list_id")
def lead_lists_verification_stats(list_id: str) -> None:
    """How the list's leads verified: good, bad, unknown, unchecked, other."""
    print_json(_run(lambda: get_client().lead_lists.verification_stats(list_id)))
