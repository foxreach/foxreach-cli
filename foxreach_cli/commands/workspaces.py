from __future__ import annotations

import sys

import click

from foxreach import FoxReachError

from ..client_factory import get_client
from ..output import print_error, print_json


@click.group("workspaces")
def workspaces() -> None:
    """Workspaces this API key can act as."""


@workspaces.command("list")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def workspaces_list(as_json: bool) -> None:
    """List the key's own workspace and, for Agency keys, its client workspaces."""
    client = get_client()
    try:
        rows = client.workspaces.list()
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)

    if as_json:
        print_json(rows)
        return

    for w in rows:
        kind = "client" if w.get("is_agency_client") else "own"
        click.echo(f"  {w.get('id', '?')}  {w.get('name', '?')}  [{kind}]")


@workspaces.command("create")
@click.argument("name")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def workspaces_create(name: str, as_json: bool) -> None:
    """Create a workspace. Needs a key with the admin scope."""
    client = get_client()
    try:
        result = client.workspaces.create(name)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    if as_json:
        print_json(result)
        return
    click.echo(f"  {result.get('id', '?')}  {result.get('name', '?')}")


@workspaces.command("delete")
@click.argument("workspace_id")
@click.option("--yes", is_flag=True, help="Confirm: the workspace and all of its data are deleted for good")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def workspaces_delete(workspace_id: str, yes: bool, as_json: bool) -> None:
    """Delete a workspace and all of its data. Needs the admin scope and --yes."""
    if not yes:
        print_error("Pass --yes to delete the workspace and all of its data.")
        sys.exit(1)
    client = get_client()
    try:
        result = client.workspaces.delete(workspace_id, confirm=True)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    if as_json:
        print_json(result)
        return
    click.echo(f"  deleted {workspace_id}")
