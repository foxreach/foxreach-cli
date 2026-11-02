from __future__ import annotations

import sys
from typing import Optional

import click

from foxreach import FoxReachError

from ..client_factory import get_client
from ..output import print_error, print_json, print_table


@click.group("managed-inboxes")
def managed_inboxes() -> None:
    """Managed inbox orders, domains, and mailboxes."""


@managed_inboxes.command("config")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def mi_config(as_json: bool) -> None:
    """Show managed inbox configuration (platforms, limits, pricing)."""
    client = get_client()
    try:
        cfg = client.managed_inboxes.config()
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)

    if as_json:
        print_json({
            "platforms": cfg.platforms,
            "maxMailboxesPerDomain": cfg.max_mailboxes_per_domain,
            "maxDomainsPerOrder": cfg.max_domains_per_order,
            "registrationYears": cfg.registration_years,
            "defaultDailyLimit": cfg.default_daily_limit,
        })
        return

    click.echo(f"  Max mailboxes per domain: {cfg.max_mailboxes_per_domain}")
    click.echo(f"  Max domains per order:    {cfg.max_domains_per_order}")
    click.echo(f"  Registration years:       {cfg.registration_years}")
    click.echo(f"  Default daily limit:      {cfg.default_daily_limit}")
    for p in cfg.platforms:
        label = p.get("label", p.get("id", "?"))
        cents = p.get("monthly_cents", p.get("monthlyCents", 0))
        click.echo(f"  Platform: {label} — ${cents / 100:.2f}/mo")


@managed_inboxes.command("check-domain")
@click.argument("domain")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def mi_check_domain(domain: str, as_json: bool) -> None:
    """Check if a domain is available for managed inbox registration."""
    client = get_client()
    try:
        result = client.managed_inboxes.check_domain(domain)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)


@managed_inboxes.command("orders")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def mi_orders(as_json: bool) -> None:
    """List managed inbox orders."""
    client = get_client()
    try:
        orders = client.managed_inboxes.list_orders()
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)

    if as_json:
        print_json([{"id": o.id, "status": o.status, "platform": o.platform, "createdAt": o.created_at} for o in orders])
        return

    if not orders:
        click.echo("No orders found.")
        return

    print_table(orders, ["ID", "Status", "Platform", "Created"], {
        "ID": "id", "Status": "status", "Platform": "platform", "Created": "created_at",
    })


@managed_inboxes.command("mailboxes")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def mi_mailboxes(as_json: bool) -> None:
    """List managed mailboxes."""
    client = get_client()
    try:
        mailboxes = client.managed_inboxes.list_mailboxes()
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)

    if as_json:
        print_json([{"id": m.id, "email": m.email, "domain": m.domain, "status": m.status} for m in mailboxes])
        return

    if not mailboxes:
        click.echo("No mailboxes found.")
        return

    print_table(mailboxes, ["ID", "Email", "Domain", "Status"], {
        "ID": "id", "Email": "email", "Domain": "domain", "Status": "status",
    })


@managed_inboxes.command("domains-search")
@click.argument("query")
@click.option("--json", "as_json", is_flag=True, default=True, help="Output as JSON (default)")
def mi_domains_search(query: str, as_json: bool) -> None:
    """Search available domains by keyword."""
    client = get_client()
    try:
        result = client.managed_inboxes.search_domains(query)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)


@managed_inboxes.command("domains-suggest")
@click.argument("domain")
@click.option("--limit", default=10, type=int, help="Max suggestions")
@click.option("--json", "as_json", is_flag=True, default=True, help="Output as JSON (default)")
def mi_domains_suggest(domain: str, limit: int, as_json: bool) -> None:
    """Get domain name suggestions based on a seed domain."""
    client = get_client()
    try:
        result = client.managed_inboxes.suggest_domains(domain, limit=limit)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)


@managed_inboxes.command("quote")
@click.option("--data", "order_data", required=True, help='JSON OrderBody: {"redirectUrl": "...", "domains": [...]}')
@click.option("--json", "as_json", is_flag=True, default=True, help="Output as JSON (default)")
def mi_quote(order_data: str, as_json: bool) -> None:
    """Get a price quote for a managed inbox order."""
    import json as _json
    client = get_client()
    try:
        parsed = _json.loads(order_data)
        result = client.managed_inboxes.quote_order(parsed)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    except _json.JSONDecodeError as e:
        print_error(f"Invalid JSON in --data: {e}")
        sys.exit(1)
    print_json(result)


@managed_inboxes.command("get-order")
@click.argument("order_id")
@click.option("--json", "as_json", is_flag=True, default=True, help="Output as JSON (default)")
def mi_get_order(order_id: str, as_json: bool) -> None:
    """Get a managed inbox order by ID."""
    client = get_client()
    try:
        order = client.managed_inboxes.get_order(order_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json({"id": order.id, "status": order.status})
