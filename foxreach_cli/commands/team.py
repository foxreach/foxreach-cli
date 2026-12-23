from __future__ import annotations

import sys
from dataclasses import asdict
from typing import Optional

import click

from foxreach import FoxReachError

from ..client_factory import get_client
from ..output import print_error, print_json, print_meta, print_success


def _call(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)


@click.group()
def workspace() -> None:
    """The workspace you work in: profile, team, invites and defaults. Team changes need an API key with the admin scope."""


@workspace.command("show")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def workspace_show(as_json: bool) -> None:
    """Show the workspace and the role of the person who created the key."""
    data = _call(get_client().workspace.get)
    if as_json:
        print_json(data)
        return
    click.echo(f"  {data.get('name')}  ({data.get('slug')})  role={data.get('role')}  members={data.get('member_count')}")


@workspace.command("rename")
@click.option("--name", default=None, help="New name")
@click.option("--slug", default=None, help="New slug")
def workspace_rename(name: Optional[str], slug: Optional[str]) -> None:
    """Rename the workspace or change its slug."""
    _call(get_client().workspace.update, name=name, slug=slug)
    print_success("Workspace updated.")


@workspace.command("members")
@click.option("--page", default=1, type=int)
@click.option("--limit", default=50, type=int)
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def workspace_members(page: int, limit: int, as_json: bool) -> None:
    """List members."""
    result = _call(get_client().workspace.members, page=page, page_size=limit)
    if as_json:
        print_json({"data": list(result.data), "meta": asdict(result.meta)})
        return
    for m in result.data:
        click.echo(f"  {m['id']}  {m.get('role', ''):7s}  {m.get('email', '')}  {m.get('name') or ''}")
    print_meta(result.meta)


@workspace.command("member")
@click.argument("member_id")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def workspace_member(member_id: str, as_json: bool) -> None:
    """Show one member (the id that `workspace members` lists)."""
    m = _call(get_client().workspace.member, member_id)
    if as_json:
        print_json(m)
        return
    click.echo(f"  {m['id']}  {m.get('role', ''):7s}  {m.get('email', '')}  {m.get('name') or ''}")


@workspace.command("invite")
@click.argument("email")
@click.option("--role", type=click.Choice(["member", "admin"]), default="member")
def workspace_invite(email: str, role: str) -> None:
    """Invite by email. Sends a real email. Needs the admin scope."""
    invite = _call(get_client().workspace.invite, email, role=role)
    print_success(f"Invited {invite.get('email')} as {invite.get('role')} (invite {invite.get('id')}).")


@workspace.command("set-role")
@click.argument("member_id")
@click.argument("role", type=click.Choice(["member", "admin"]))
def workspace_set_role(member_id: str, role: str) -> None:
    """Make a member an admin or a plain member. Needs the admin scope and a key created by the owner."""
    _call(get_client().workspace.update_member_role, member_id, role)
    print_success(f"Role set to {role}.")


@workspace.command("remove")
@click.argument("member_id")
@click.confirmation_option(prompt="Remove this member and revoke the API keys they created here?")
def workspace_remove(member_id: str) -> None:
    """Remove a member. Revokes the API keys they created in this workspace and unassigns their leads and open tasks here."""
    result = _call(get_client().workspace.remove_member, member_id)
    print_success(
        f"Member removed; {result.get('revoked_keys', 0)} API key(s) revoked, "
        f"{result.get('unassigned_leads', 0)} lead(s) and {result.get('unassigned_tasks', 0)} open task(s) now unassigned."
    )


@workspace.command("invites")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def workspace_invites(as_json: bool) -> None:
    """List invitations that have not been accepted."""
    invites = _call(get_client().workspace.invites)
    if as_json:
        print_json(invites)
        return
    if not invites:
        click.echo("No pending invitations.")
        return
    for i in invites:
        click.echo(f"  {i['id']}  {i.get('role', ''):7s}  {i.get('email', '')}  expires {(i.get('expires_at') or '')[:10]}")


@workspace.command("revoke-invite")
@click.argument("invite_id")
def workspace_revoke_invite(invite_id: str) -> None:
    """Revoke an invitation."""
    _call(get_client().workspace.revoke_invite, invite_id)
    print_success("Invitation revoked.")


@workspace.command("resend-invite")
@click.argument("invite_id")
def workspace_resend_invite(invite_id: str) -> None:
    """Send an invitation again. Sends a real email."""
    _call(get_client().workspace.resend_invite, invite_id)
    print_success("Invitation sent again.")


@workspace.command("defaults")
@click.option("--daily-limit", type=int, default=None)
@click.option("--start-hour", type=int, default=None)
@click.option("--start-minute", type=int, default=None)
@click.option("--end-hour", type=int, default=None)
@click.option("--end-minute", type=int, default=None)
@click.option("--ramp-up-days", type=int, default=None)
@click.option("--warmup-daily-limit", type=int, default=None)
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def workspace_defaults(daily_limit, start_hour, start_minute, end_hour, end_minute, ramp_up_days, warmup_daily_limit, as_json: bool) -> None:
    """Show the workspace defaults, or change the ones you pass."""
    client = get_client()
    changes = dict(
        daily_limit=daily_limit, sending_start_hour=start_hour, sending_start_minute=start_minute,
        sending_end_hour=end_hour, sending_end_minute=end_minute, warmup_ramp_up_days=ramp_up_days,
        warmup_daily_limit=warmup_daily_limit,
    )
    if any(v is not None for v in changes.values()):
        data = _call(client.workspace.update_defaults, **changes)
    else:
        data = _call(client.workspace.defaults)
    if as_json:
        print_json(data)
        return
    for key, value in data.items():
        click.echo(f"  {key}: {value}")


@workspace.command("infra-issues")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def workspace_infra_issues(as_json: bool) -> None:
    """Problems across many inboxes at once: a crowded sending IP, a blocklist listing, a spam-rate jump, a changed IP."""
    data = _call(get_client().workspace.infra_issues)
    if as_json:
        print_json(data)
        return
    if not data:
        click.echo("  No workspace-wide sending problems found. Spamhaus is not checked.")
        return
    for item in data:
        click.echo(f"  [{item.get('severity')}] {item.get('title')}")
        click.echo(f"    {item.get('message')}")
        click.echo(f"    Fix: {item.get('how_to_fix') or item.get('howToFix')}")


@click.group("api-keys")
def api_keys() -> None:
    """Manage the workspace's API keys. Needs an API key with the admin scope."""


@api_keys.command("list")
@click.option("--page", default=1, type=int)
@click.option("--limit", default=50, type=int)
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def api_keys_list(page: int, limit: int, as_json: bool) -> None:
    """List live keys (name, prefix, scopes)."""
    result = _call(get_client().api_keys.list, page=page, page_size=limit)
    if as_json:
        print_json({"data": list(result.data), "meta": asdict(result.meta)})
        return
    for k in result.data:
        click.echo(f"  {k['id']}  {k.get('prefix', ''):8s}  {','.join(k.get('scopes') or []):18s}  {k.get('name', '')}")
    print_meta(result.meta)


@api_keys.command("create")
@click.argument("name")
@click.option("--scope", "scopes", multiple=True, type=click.Choice(["read", "write", "admin"]), help="Repeat for several. Must be within this key's own scopes.")
def api_keys_create(name: str, scopes) -> None:
    """Create a key. The secret is printed once."""
    created = _call(get_client().api_keys.create, name, scopes=list(scopes) or None)
    print_success(f"Created {created.get('name')} ({created.get('id')}) with scopes {', '.join(created.get('scopes') or [])}.")
    click.echo("")
    click.echo(f"  {created.get('key')}")
    click.echo("")
    click.echo("This is the only time the key is shown.")


@api_keys.command("revoke")
@click.argument("key_id")
@click.confirmation_option(prompt="Revoke this API key? It stops working at once.")
def api_keys_revoke(key_id: str) -> None:
    """Revoke a key."""
    _call(get_client().api_keys.revoke, key_id)
    print_success(f"Key revoked: {key_id}")
