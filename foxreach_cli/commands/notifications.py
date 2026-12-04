from __future__ import annotations

import sys

import click

from foxreach import FoxReachError

from ..client_factory import get_client
from ..output import print_error, print_json


@click.group("notifications")
def notifications() -> None:
    """Read and mark the in-app notifications of the API key's user."""


@notifications.command("list")
@click.option("--page", "page", default=None, type=int)
@click.option("--page-size", "page_size", default=None, type=int)
@click.option("--unread", "unread", is_flag=True, default=None, help="Only unread notifications")
@click.option("--category", "category", default=None, help="Comma-separated: replies, campaigns, inboxes, imports, billing, workspace, setup")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def notifications_list(page, page_size, unread, category, as_json: bool) -> None:
    """One page of notifications, newest first. Requires read scope."""
    client = get_client()
    try:
        result = client.notifications.list(page=page, page_size=page_size, unread=unread, category=category)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)


@notifications.command("counts")
@click.option("--unread", "unread", is_flag=True, default=None, help="Count only unread notifications")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def notifications_counts(unread, as_json: bool) -> None:
    """Notifications per category. Requires read scope."""
    client = get_client()
    try:
        result = client.notifications.category_counts(unread=unread)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)


@notifications.command("unread-count")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def notifications_unread_count(as_json: bool) -> None:
    """How many notifications are not read yet. Requires read scope."""
    client = get_client()
    try:
        result = client.notifications.unread_count()
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)


@notifications.command("read")
@click.argument("notification_id", required=False)
@click.option("--all", "read_all", is_flag=True, help="Mark every unread notification as read")
@click.option("--category", default=None, help="With --all: only these categories (comma-separated: replies, campaigns, inboxes, imports, billing, workspace, setup)")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def notifications_read(notification_id, read_all: bool, category, as_json: bool) -> None:
    """Mark one notification (or --all) as read. Requires write scope."""
    if bool(notification_id) == bool(read_all):
        print_error("Pass a notification id or --all, not both")
        sys.exit(1)
    if category and not read_all:
        print_error("--category only works with --all")
        sys.exit(1)
    client = get_client()
    try:
        result = client.notifications.mark_all_read(category=category) if read_all else client.notifications.mark_read(notification_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)
