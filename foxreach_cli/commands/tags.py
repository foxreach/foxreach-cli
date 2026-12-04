from __future__ import annotations

import sys
from dataclasses import asdict
from typing import Optional

import click

from foxreach import FoxReachError

from ..client_factory import get_client
from ..output import print_error, print_json, print_meta, print_success, print_table

RESOURCE_TYPES = click.Choice(["lead", "campaign", "email_account"])


def _run(call):
    try:
        return call()
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)


@click.group()
def tags() -> None:
    """Lead, campaign and email account tags (warmup tags are `warmup tags`)."""


@tags.command("list")
@click.option("--type", "tag_type", type=click.Choice(["lead", "campaign", "account"]), default=None)
@click.option("--search", default=None)
@click.option("--counts", is_flag=True, help="Show how many resources carry each tag")
@click.option("--page", default=1, show_default=True)
@click.option("--limit", default=50, show_default=True)
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def tags_list(tag_type: Optional[str], search: Optional[str], counts: bool, page: int, limit: int, as_json: bool) -> None:
    """List tags."""
    result = _run(lambda: get_client().tags.list(type=tag_type, search=search, counts=counts, page=page, page_size=limit))
    if as_json:
        print_json({"data": list(result.data), "meta": asdict(result.meta)})
        return
    if not result.data:
        click.echo("No tags.")
        return
    print_table(
        list(result.data), ["ID", "Name", "Type", "Color", "Count"],
        {"ID": lambda r: r.get("id"), "Name": lambda r: r.get("name"), "Type": lambda r: r.get("type"),
         "Color": lambda r: r.get("color"), "Count": lambda r: r.get("resource_count", "")},
    )
    print_meta(result.meta)


@tags.command("get")
@click.argument("tag_id")
def tags_get(tag_id: str) -> None:
    """Show one tag."""
    print_json(_run(lambda: get_client().tags.get(tag_id)))


@tags.command("create")
@click.argument("name")
@click.option("--type", "tag_type", type=click.Choice(["lead", "campaign", "account"]), required=True)
@click.option("--color", default=None, help="#RRGGBB")
def tags_create(name: str, tag_type: str, color: Optional[str]) -> None:
    """Create a tag. A lead tag's name is lowercased."""
    tag = _run(lambda: get_client().tags.create(name, tag_type, color=color))
    print_success(f"Created {tag.get('type')} tag {tag.get('name')} ({tag.get('id')})")


@tags.command("update")
@click.argument("tag_id")
@click.option("--name", default=None)
@click.option("--color", default=None, help="#RRGGBB")
def tags_update(tag_id: str, name: Optional[str], color: Optional[str]) -> None:
    """Rename or recolor a tag."""
    tag = _run(lambda: get_client().tags.update(tag_id, name=name, color=color))
    print_success(f"Updated tag {tag.get('name')} ({tag.get('id')})")


@tags.command("delete")
@click.argument("tag_id")
@click.option("--yes", is_flag=True, help="Skip the confirmation")
def tags_delete(tag_id: str, yes: bool) -> None:
    """Delete a tag and detach it from everything it was on."""
    if not yes:
        click.confirm(f"Delete tag {tag_id} and detach it from every resource?", abort=True)
    _run(lambda: get_client().tags.delete(tag_id))
    print_success(f"Deleted tag {tag_id}")


def _toggle(assign: bool, tag_ids: str, resource_type: str, resource_ids: str) -> None:
    tags_ = [i.strip() for i in tag_ids.split(",") if i.strip()]
    resources = [i.strip() for i in resource_ids.split(",") if i.strip()]
    client = get_client()
    call = client.tags.assign if assign else client.tags.unassign
    result = _run(lambda: call(tags_, resource_type, resources))
    changed = result.get("assigned" if assign else "unassigned", 0)
    print_success(f"{'Attached' if assign else 'Detached'} {changed}; matched {result.get('matched', 0)}")
    missing = result.get("not_found") or []
    if missing:
        click.echo(f"  Not found: {', '.join(missing)}")


@tags.command("assign")
@click.argument("resource_type", type=RESOURCE_TYPES)
@click.option("--tags", "tag_ids", required=True, help="Comma-separated tag ids (up to 10)")
@click.option("--ids", "resource_ids", required=True, help="Comma-separated resource ids (up to 1000)")
def tags_assign(resource_type: str, tag_ids: str, resource_ids: str) -> None:
    """Attach tags to leads, campaigns or email accounts."""
    _toggle(True, tag_ids, resource_type, resource_ids)


@tags.command("unassign")
@click.argument("resource_type", type=RESOURCE_TYPES)
@click.option("--tags", "tag_ids", required=True, help="Comma-separated tag ids (up to 10)")
@click.option("--ids", "resource_ids", required=True, help="Comma-separated resource ids (up to 1000)")
def tags_unassign(resource_type: str, tag_ids: str, resource_ids: str) -> None:
    """Detach tags from leads, campaigns or email accounts."""
    _toggle(False, tag_ids, resource_type, resource_ids)


@tags.command("mappings")
@click.argument("resource_type", type=RESOURCE_TYPES)
@click.option("--tags", "tag_ids", default=None, help="Comma-separated tag ids")
@click.option("--ids", "resource_ids", default=None, help="Comma-separated resource ids (required for leads)")
@click.option("--page", default=1, show_default=True)
@click.option("--limit", default=50, show_default=True)
def tags_mappings(resource_type: str, tag_ids: Optional[str], resource_ids: Optional[str], page: int, limit: int) -> None:
    """Which tags are on which resources."""
    split = lambda v: [i.strip() for i in v.split(",") if i.strip()] if v else None
    result = _run(lambda: get_client().tags.mappings(
        resource_type, tag_ids=split(tag_ids), resource_ids=split(resource_ids), page=page, page_size=limit))
    print_json({"data": list(result.data), "meta": asdict(result.meta)})
