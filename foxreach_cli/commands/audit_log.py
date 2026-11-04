from __future__ import annotations

import sys

import click

from foxreach import FoxReachError

from ..client_factory import get_client
from ..output import print_error, print_json


@click.group("audit-log")
def audit_log() -> None:
    """Read the workspace audit log (who or what changed state)."""


@audit_log.command("list")
@click.option("--page-size", "page_size", default=None)
@click.option("--cursor", "cursor", default=None)
@click.option("--source", "source", default=None)
@click.option("--since", "since", default=None)
@click.option("--until", "until", default=None)
@click.option("--actor", "actor", default=None)
@click.option("--campaign-id", "campaign_id", default=None)
@click.option("--account-id", "account_id", default=None)
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def audit_log_list(page_size, cursor, source, since, until, actor, campaign_id, account_id, as_json: bool) -> None:
    """One page of the audit log, newest first. Pass meta.next_cursor as cursor for the next page. Requires read scope."""
    client = get_client()
    try:
        result = client.audit_log.list(page_size=page_size, cursor=cursor, source=source, since=since, until=until, actor=actor, campaign_id=campaign_id, account_id=account_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)
