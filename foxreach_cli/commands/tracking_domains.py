from __future__ import annotations

import sys

import click

from foxreach import FoxReachError

from ..client_factory import get_client
from ..output import print_error, print_json, print_success, print_table


@click.group("tracking-domains")
def tracking_domains() -> None:
    """Manage custom tracking domains."""


@tracking_domains.command("list")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def td_list(as_json: bool) -> None:
    """List tracking domains for the workspace."""
    client = get_client()
    try:
        result = client.tracking_domains.list()
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)

    if as_json:
        print_json(result)
        return

    domains = result.get("domains", [])
    if not domains:
        click.echo("No tracking domains found.")
        click.echo(f"  Shared domain: {result.get('default_domain', result.get('defaultDomain', '—'))}")
        return

    # Each email uses the domain on its sender's domain; others use the default.
    for d in domains:
        mark = "  (default)" if d.get("isDefault", d.get("is_default")) else ""
        click.echo(f"  {d.get('id', '?')}  {d.get('domain', '?')}  [{d.get('status', '?')}]{mark}")
    click.echo(f"\n  Shared domain (when no domain is active): "
               f"{result.get('default_domain', result.get('defaultDomain', '—'))}")


@tracking_domains.command("add")
@click.argument("domain")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def td_add(domain: str, as_json: bool) -> None:
    """Register a new custom tracking domain. Requires write scope."""
    client = get_client()
    try:
        td = client.tracking_domains.add(domain)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)

    if as_json:
        print_json({"id": td.id, "domain": td.domain, "status": td.status, "cnameTarget": td.cname_target})
        return

    print_success(f"Tracking domain added: {td.domain} (ID: {td.id})")
    if td.cname_target:
        click.echo(f"  Point CNAME to: {td.cname_target}")
    click.echo(f"  Status: {td.status}")


@tracking_domains.command("verify")
@click.argument("domain_id")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def td_verify(domain_id: str, as_json: bool) -> None:
    """Trigger CNAME verification for a tracking domain. Requires write scope."""
    client = get_client()
    try:
        td = client.tracking_domains.verify(domain_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)

    if as_json:
        print_json({"id": td.id, "domain": td.domain, "status": td.status})
        return

    click.echo(f"  Domain: {td.domain}  Status: {td.status}")
    if td.failure_reason:
        click.echo(f"  Failure: {td.failure_reason}")


@tracking_domains.command("delete")
@click.argument("domain_id")
@click.confirmation_option(prompt="Are you sure you want to delete this tracking domain?")
def td_delete(domain_id: str) -> None:
    """Delete a tracking domain. Requires write scope."""
    client = get_client()
    try:
        client.tracking_domains.delete(domain_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_success(f"Tracking domain deleted: {domain_id}")
