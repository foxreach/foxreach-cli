from __future__ import annotations

import sys

import click

from foxreach import FoxReachError

from ..client_factory import get_client
from ..output import print_error, print_json


@click.group("agency")
def agency() -> None:
    """Agency client workspaces and stored branding settings (Agency keys only)."""


@agency.command("overview")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def agency_overview(as_json: bool) -> None:
    """Totals across every client workspace. Requires read scope on an Agency key."""
    client = get_client()
    try:
        result = client.agency.overview()
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)


@agency.command("clients")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def agency_clients(as_json: bool) -> None:
    """List the agency owner's workspaces with health and usage. Requires read scope."""
    client = get_client()
    try:
        result = client.agency.list_clients()
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)


@agency.command("create-client")
@click.argument("name")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def agency_create_client(name, as_json: bool) -> None:
    """Create a client workspace. Needs a key created by the agency owner."""
    client = get_client()
    try:
        result = client.agency.create_client(name)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)


@agency.command("rename-client")
@click.argument("client_id")
@click.argument("name")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def agency_rename_client(client_id, name, as_json: bool) -> None:
    """Rename a client workspace. Needs a key created by the agency owner."""
    client = get_client()
    try:
        result = client.agency.rename_client(client_id, name)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)


@agency.command("delete-client")
@click.argument("client_id")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def agency_delete_client(client_id, as_json: bool) -> None:
    """Permanently delete a client workspace and its data. Irreversible."""
    client = get_client()
    try:
        result = client.agency.delete_client(client_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)


@agency.command("branding")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def agency_branding(as_json: bool) -> None:
    """Read the stored branding settings (not applied to client workspaces yet). Requires read scope."""
    client = get_client()
    try:
        result = client.agency.get_branding()
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)


@agency.command("set-branding")
@click.option("--brand-name", "brand_name", default=None)
@click.option("--logo-url", "logo_url", default=None)
@click.option("--favicon-url", "favicon_url", default=None)
@click.option("--primary-color", "primary_color", default=None)
@click.option("--accent-color", "accent_color", default=None)
@click.option("--hide-watermark", "hide_watermark", default=None)
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def agency_set_branding(brand_name, logo_url, favicon_url, primary_color, accent_color, hide_watermark, as_json: bool) -> None:
    """Change the branding fields you pass. Needs a key created by the agency owner."""
    client = get_client()
    try:
        result = client.agency.update_branding(brand_name=brand_name, logo_url=logo_url, favicon_url=favicon_url, primary_color=primary_color, accent_color=accent_color, hide_watermark=hide_watermark)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)
