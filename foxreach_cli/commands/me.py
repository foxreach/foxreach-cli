from __future__ import annotations

import sys

import click

from foxreach import FoxReachError

from ..client_factory import get_client
from ..output import print_error, print_json


@click.command("me")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def me(as_json: bool) -> None:
    """Show the API key in use: workspace, plan, rate limit and credits."""
    client = get_client()
    try:
        result = client.me()
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)

    if as_json:
        print_json(result)
        return

    key = result.key
    click.echo(f"Key:        {key.get('name', '?')} ({key.get('prefix', '?')}) scopes: {', '.join(key.get('scopes', []))}")
    click.echo(f"Workspace:  {result.workspace.get('name', '?')} ({result.workspace.get('id', '?')})")
    click.echo(f"Plan:       {result.plan.get('name', '?')}")
    trial = result.plan.get("trial")
    if trial:
        ends = (trial.get("ends_at") or "")[:10]
        click.echo(f"Trial:      {trial.get('plan', '?')} ({trial.get('interval', '?')}, {'card' if trial.get('kind') == 'card' else 'no card'}){f', ends {ends}' if ends else ''}")
    buckets = result.rate_limit.get("buckets", {})
    click.echo("Rate limits (per minute, per workspace):")
    for name, bucket in buckets.items():
        click.echo(f"  {name}: {bucket.get('limit_per_minute', '?')}")
    for label, name in (("Verification credits", "verification"), ("Lead Finder credits", "lead_finder")):
        credit = result.credits.get(name, {})
        click.echo(f"{label}: {credit.get('balance', 0)}")
