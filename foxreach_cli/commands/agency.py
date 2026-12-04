from __future__ import annotations

import sys
from dataclasses import asdict

import click

from foxreach import FoxReachError

from ..client_factory import get_client
from ..output import print_error, print_json, print_meta, print_table


@click.group("agency")
def agency() -> None:
    """Agency client workspaces, team and branding settings (Agency keys only)."""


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


_INBOX_CATEGORIES = ["interested", "not_interested", "out_of_office", "bounce", "unsubscribe", "uncategorized"]


@agency.command("inbox")
@click.option("--page", default=1, type=click.IntRange(min=1), show_default=True)
@click.option("--page-size", "page_size", default=25, type=click.IntRange(1, 100), show_default=True)
@click.option("--client", "workspace_id", default=None, help="Only this client workspace id")
@click.option("--category", type=click.Choice(_INBOX_CATEGORIES), default=None)
@click.option("--unread", is_flag=True, default=False, help="Only unread replies")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def agency_inbox(page: int, page_size: int, workspace_id, category, unread: bool, as_json: bool) -> None:
    """Replies across every client workspace, newest first. Read only: nothing is marked read."""
    client = get_client()
    try:
        result = client.agency.list_inbox(
            page=page, page_size=page_size, workspace_id=workspace_id,
            category=category, unread=True if unread else None,
        )
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)

    if as_json:
        print_json({"data": result.data, "meta": asdict(result.meta)})
        return

    if not result.data:
        click.echo("No replies found.")
        return

    print_table(
        result.data,
        ["ID", "Client", "From", "Subject", "Category", "Read", "Received"],
        {
            "ID": lambda r: r.get("id"), "Client": lambda r: r.get("workspace_name"),
            "From": lambda r: r.get("from_email"), "Subject": lambda r: r.get("subject"),
            "Category": lambda r: r.get("category"), "Read": lambda r: r.get("is_read"),
            "Received": lambda r: r.get("received_at"),
        },
    )
    print_meta(result.meta)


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


@agency.command("set-send-cap")
@click.argument("client_id")
@click.argument("monthly_cap", required=False, type=click.IntRange(min=1))
@click.option("--remove", is_flag=True, help="Remove the cap")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def agency_set_send_cap(client_id, monthly_cap, remove: bool, as_json: bool) -> None:
    """Cap the campaign emails a client workspace may send per month."""
    if (monthly_cap is None) == (not remove):
        print_error("Give a monthly cap, or --remove to take it off")
        sys.exit(1)
    client = get_client()
    try:
        result = client.agency.set_client_send_cap(client_id, None if remove else monthly_cap)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)


@agency.command("set-copy-approval")
@click.argument("client_id")
@click.argument("state", type=click.Choice(["on", "off"]))
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def agency_set_copy_approval(client_id, state: str, as_json: bool) -> None:
    """Make a client's campaigns wait for the client to approve their copy (on), or stop that (off)."""
    client = get_client()
    try:
        result = client.agency.set_client_copy_approval(client_id, state == "on")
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
    """Read the branding shown inside the agency's workspaces. Requires read scope."""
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


@agency.group("team")
def agency_team() -> None:
    """Agency team members and pending invites."""


@agency_team.command("list")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def agency_team_list(as_json: bool) -> None:
    """List the agency team with the client workspaces each person can open. Requires read scope."""
    client = get_client()
    try:
        result = client.agency.list_team()
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)


@agency_team.command("invites")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def agency_team_invites(as_json: bool) -> None:
    """Invites sent to people with no FoxReach account, not accepted yet. Requires read scope."""
    client = get_client()
    try:
        result = client.agency.list_team_invites()
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)


@agency_team.command("invite")
@click.argument("email")
@click.option("--role", type=click.Choice(["manager", "member"]), default="member", show_default=True)
@click.option("--workspace", "workspace_ids", multiple=True, help="Client workspace id to open to them (repeatable)")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def agency_team_invite(email, role, workspace_ids, as_json: bool) -> None:
    """Add someone to the team, or email them an invite when they have no account.
    Needs a key with the admin scope created by the agency owner."""
    client = get_client()
    try:
        result = client.agency.invite_team_member(email, role=role, workspace_ids=list(workspace_ids))
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)


@agency_team.command("update")
@click.argument("member_id")
@click.option("--role", type=click.Choice(["manager", "member"]), default=None)
@click.option("--workspace", "workspace_ids", multiple=True, help="Client workspace id they keep (repeatable). Omit to keep the current set.")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def agency_team_update(member_id, role, workspace_ids, as_json: bool) -> None:
    """Change a teammate's role and/or the exact set of client workspaces. Dropped workspaces lose their keys.
    Needs a key with the admin scope created by the agency owner."""
    client = get_client()
    try:
        result = client.agency.update_team_member(member_id, role=role, workspace_ids=list(workspace_ids) or None)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)


@agency_team.command("remove")
@click.argument("member_id")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def agency_team_remove(member_id, as_json: bool) -> None:
    """Remove a teammate and the client access the agency gave them, revoking their keys there.
    Needs a key with the admin scope created by the agency owner."""
    client = get_client()
    try:
        result = client.agency.remove_team_member(member_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)


@agency_team.command("cancel-invite")
@click.argument("email")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def agency_team_cancel_invite(email, as_json: bool) -> None:
    """Withdraw every pending team invite to an email. Needs a key with the admin scope created by the agency owner."""
    client = get_client()
    try:
        result = client.agency.cancel_team_invite(email)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)
