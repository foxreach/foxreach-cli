from __future__ import annotations

import sys

import click

from foxreach import FoxReachError

from . import config as cfg
from .client_factory import set_workspace
from .output import console, print_error, print_success


@click.group()
@click.version_option(package_name="foxreach-cli")
@click.option(
    "--workspace",
    "workspace_id",
    envvar="FOXREACH_WORKSPACE_ID",
    default=None,
    help="Act as a client workspace (Agency keys). See: foxreach workspaces list",
)
def cli(workspace_id: str | None) -> None:
    """FoxReach CLI — manage your cold email outreach from the terminal."""
    set_workspace(workspace_id)


# ── Config ────────────────────────────────────────────────────────────────

@cli.group()
def config() -> None:
    """Manage CLI configuration."""


@config.command("set-key")
@click.option("--key", prompt="API Key", hide_input=True, help="Your FoxReach API key (otr_...)")
def config_set_key(key: str) -> None:
    """Save your API key."""
    if not key.startswith("otr_"):
        print_error('API key must start with "otr_"')
        sys.exit(1)
    cfg.set_api_key(key)
    print_success("API key saved.")


@config.command("set-url")
@click.argument("url")
def config_set_url(url: str) -> None:
    """Override the API base URL."""
    cfg.set_base_url(url)
    print_success(f"Base URL set to {url}")


@config.command("show")
def config_show() -> None:
    """Show current configuration."""
    data = cfg.get_all()
    key = data.get("api_key")
    if key:
        source = data.get("_api_key_source", "config file")
        console.print(f"API Key:  {cfg.mask_key(key)}  [dim]({source})[/dim]")
    else:
        console.print("API Key:  [dim]not set[/dim]")

    url = data.get("base_url")
    if url:
        source = data.get("_base_url_source", "config file")
        console.print(f"Base URL: {url}  [dim]({source})[/dim]")
    else:
        console.print("Base URL: [dim]default[/dim]")


# ── Register command groups ───────────────────────────────────────────────

from .commands.leads import leads
from .commands.lead_labels import lead_labels
from .commands.campaigns import campaigns
from .commands.sequences import sequences
from .commands.templates import templates
from .commands.accounts import accounts
from .commands.inbox import inbox
from .commands.analytics import analytics
from .commands.webhooks import webhooks
from .commands.verification import verification
from .commands.copy import copy
from .commands.warmup import warmup
from .commands.lead_finder import lead_finder
from .commands.managed_inboxes import managed_inboxes
from .commands.tracking_domains import tracking_domains
from .commands.workspaces import workspaces
from .commands.jobs import jobs
from .commands.me import me
from .commands.block_list import block_list
from .commands.events import events
from .commands.tags import tags
from .commands.lead_lists import lead_lists
from .commands.team import api_keys, workspace
from .commands.audit_log import audit_log
from .commands.notifications import notifications
from .commands.agency import agency
from .commands.crm import crm

cli.add_command(leads)
cli.add_command(lead_labels)
cli.add_command(campaigns)
cli.add_command(sequences)
cli.add_command(templates)
cli.add_command(accounts)
cli.add_command(inbox)
cli.add_command(analytics)
cli.add_command(webhooks)
cli.add_command(verification)
cli.add_command(copy)
cli.add_command(warmup)
cli.add_command(lead_finder)
cli.add_command(managed_inboxes)
cli.add_command(tracking_domains)
cli.add_command(workspaces)
cli.add_command(jobs)
cli.add_command(me)
cli.add_command(block_list)
cli.add_command(events)
cli.add_command(tags)
cli.add_command(lead_lists)
cli.add_command(workspace)
cli.add_command(api_keys)
cli.add_command(audit_log)
cli.add_command(notifications)
cli.add_command(agency)
cli.add_command(crm)


def main() -> None:
    try:
        cli()
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)


if __name__ == "__main__":
    main()
