from __future__ import annotations

import sys
from typing import Tuple

import click

from foxreach import FoxReachError

from ..client_factory import get_client
from ..output import print_error, print_json, print_success, print_table


@click.group("block-list")
def block_list() -> None:
    """Manage the workspace block list (emails and domains never contacted)."""


@block_list.command("list")
@click.option("--search", default=None, help="Substring of the email or domain")
@click.option("--kind", type=click.Choice(["email", "domain"]), default=None)
@click.option("--page", default=1, show_default=True)
@click.option("--page-size", default=50, show_default=True)
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def bl_list(search: str, kind: str, page: int, page_size: int, as_json: bool) -> None:
    """List blocked emails and domains."""
    client = get_client()
    try:
        result = client.block_list.list(page=page, page_size=page_size, search=search, kind=kind)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)

    if as_json:
        print_json([e.__dict__ for e in result.data])
        return
    if not result.data:
        click.echo("Nothing on the block list.")
        return
    print_table(result.data, ["ID", "Value", "Kind", "Source"], {"ID": "id", "Value": "value", "Kind": "kind", "Source": "source"})


@block_list.command("add")
@click.argument("values", nargs=-1, required=True)
@click.option("--note", default=None, help="Note stored on every new entry")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def bl_add(values: Tuple[str, ...], note: str, as_json: bool) -> None:
    """Block emails or domains (a domain also blocks its subdomains)."""
    client = get_client()
    try:
        result = client.block_list.bulk_add(list(values), note=note)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)

    if as_json:
        print_json(result)
        return
    print_success(f"Added {result.created}, {result.duplicates} already listed, {result.invalid} invalid.")


@block_list.command("remove")
@click.argument("entry_ids", nargs=-1, required=True)
def bl_remove(entry_ids: Tuple[str, ...]) -> None:
    """Remove entries by ID so those addresses can be emailed again."""
    client = get_client()
    try:
        deleted = client.block_list.bulk_remove(list(entry_ids))
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_success(f"Removed {deleted} entries.")


@block_list.command("export")
@click.option("--kind", type=click.Choice(["email", "domain"]), default=None)
@click.option("--output", "-o", type=click.Path(), default=None, help="Write to a file instead of stdout")
def bl_export(kind: str, output: str) -> None:
    """Export the block list as CSV."""
    client = get_client()
    try:
        text = client.block_list.export(kind=kind)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    if output:
        with open(output, "w", encoding="utf-8") as f:
            f.write(text)
        print_success(f"Wrote {output}")
    else:
        click.echo(text, nl=False)
