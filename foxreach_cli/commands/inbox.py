from __future__ import annotations

import sys
from dataclasses import asdict
from typing import Optional

import click

from foxreach import FoxReachError, ThreadUpdate

from ..client_factory import get_client
from ..output import print_detail, print_error, print_json, print_meta, print_success, print_table


@click.group()
def inbox() -> None:
    """Manage inbox threads."""


@inbox.command("list")
@click.option("--category", default=None, help="Filter by category")
@click.option("--unread", is_flag=True, default=False, help="Show only unread")
@click.option("--starred", is_flag=True, default=False, help="Show only starred")
@click.option("--campaign", default=None, help="Filter by campaign ID")
@click.option("--account", default=None, help="Filter by account ID")
@click.option("--search", default=None, help="Search threads")
@click.option("--page", default=1, type=int)
@click.option("--limit", default=50, type=int)
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def inbox_list(
    category: Optional[str],
    unread: bool,
    starred: bool,
    campaign: Optional[str],
    account: Optional[str],
    search: Optional[str],
    page: int,
    limit: int,
    as_json: bool,
) -> None:
    """List inbox threads."""
    client = get_client()
    try:
        result = client.inbox.list_threads(
            page=page,
            page_size=limit,
            category=category,
            is_read=False if unread else None,
            is_starred=True if starred else None,
            campaign_id=campaign,
            account_id=account,
            search=search,
        )
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)

    if as_json:
        print_json({"data": [asdict(t) for t in result.data], "meta": asdict(result.meta)})
        return

    if not result.data:
        click.echo("No threads found.")
        return

    print_table(
        result.data,
        ["ID", "From", "Subject", "Category", "Read", "Starred", "Received"],
        {
            "ID": "id", "From": "from_email", "Subject": "subject",
            "Category": "category", "Read": "is_read",
            "Starred": "is_starred", "Received": "received_at",
        },
    )
    print_meta(result.meta)


@inbox.command("get")
@click.argument("reply_id")
@click.option("--mark-read", is_flag=True, default=False, help="Also mark the thread as read")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def inbox_get(reply_id: str, mark_read: bool, as_json: bool) -> None:
    """Get a thread by ID. Does not mark it read unless --mark-read is passed."""
    client = get_client()
    try:
        thread = client.inbox.get(reply_id, mark_read=mark_read)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)

    if as_json:
        print_json(thread)
        return

    print_detail(thread, [
        "id", "from_email", "to_email", "subject",
        "body_plain", "category", "is_read", "is_starred",
        "campaign_id", "lead_id", "received_at",
    ])


@inbox.command("update")
@click.argument("reply_id")
@click.option("--read/--unread", default=None, help="Mark as read or unread")
@click.option("--starred/--unstarred", default=None, help="Star or unstar")
@click.option("--category", default=None, help="Set category")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def inbox_update(reply_id: str, read: Optional[bool], starred: Optional[bool], category: Optional[str], as_json: bool) -> None:
    """Update a thread (read status, star, category)."""
    client = get_client()
    try:
        thread = client.inbox.update(reply_id, ThreadUpdate(
            is_read=read,
            is_starred=starred,
            category=category,
        ))
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)

    if as_json:
        print_json(thread)
    else:
        print_success(f"Thread updated: {reply_id}")


@inbox.command("delete")
@click.argument("reply_id")
@click.confirmation_option(prompt="Are you sure you want to delete this thread?")
def inbox_delete(reply_id: str) -> None:
    """Delete an inbox thread. Requires write scope."""
    client = get_client()
    try:
        client.inbox.delete(reply_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_success(f"Thread deleted: {reply_id}")


@inbox.command("conversation")
@click.argument("reply_id")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def inbox_conversation(reply_id: str, as_json: bool) -> None:
    """Get the full conversation thread for a reply."""
    client = get_client()
    try:
        result = client.inbox.get_conversation(reply_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)

    if as_json:
        print_json(result)
        return

    messages = result.get("messages", [])
    if not messages:
        click.echo("No messages in this conversation.")
        return

    for msg in messages:
        direction = msg.get("direction", "?")
        ts = msg.get("timestamp", "")[:19] if msg.get("timestamp") else "\u2014"
        from_email = msg.get("from_email", msg.get("fromEmail", ""))
        subject = msg.get("subject", "")
        click.echo(f"  [{direction:>8}] {ts}  {from_email}  {subject}")


@inbox.command("reply")
@click.argument("reply_id")
@click.option("--body", required=True, help="Reply body text")
@click.option("--subject", default=None, help="Override subject line")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def inbox_reply(reply_id: str, body: str, subject: Optional[str], as_json: bool) -> None:
    """Send a reply to an inbox thread."""
    client = get_client()
    try:
        result = client.inbox.send_reply(reply_id, body, subject=subject)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)

    if as_json:
        print_json(result)
    else:
        print_success(f"Reply sent (message ID: {result.get('message_id', result.get('messageId', 'unknown'))})")


@inbox.command("stats")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def inbox_stats(as_json: bool) -> None:
    """Get inbox statistics."""
    client = get_client()
    try:
        result = client.inbox.stats()
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)

    if as_json:
        print_json(result)
        return

    click.echo(f"  Total:          {result.get('total', 0)}")
    click.echo(f"  Unread:         {result.get('unread', 0)}")
    click.echo(f"  Interested:     {result.get('interested', 0)}")
    click.echo(f"  Not Interested: {result.get('not_interested', result.get('notInterested', 0))}")
    click.echo(f"  Out of Office:  {result.get('out_of_office', result.get('outOfOffice', 0))}")
    click.echo(f"  Uncategorized:  {result.get('uncategorized', 0)}")
    click.echo(f"  Total Sent:     {result.get('total_sent', result.get('totalSent', 0))}")


@inbox.command("unread-count")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def inbox_unread_count(as_json: bool) -> None:
    """Unread replies (warmup and unrelated excluded)."""
    client = get_client()
    try:
        count = client.inbox.unread_count()
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    if as_json:
        print_json({"unread": count})
        return
    click.echo(str(count))


@inbox.command("categorize-stats")
@click.option("--campaign", "campaign_id", help="Scope to one campaign")
@click.option("--step", "sequence_step", type=int, help="Scope to one sequence step")
@click.option("--variant", "variant_id", help="Scope to one variant")
@click.option(
    "--group-by",
    type=click.Choice(["variant", "step", "day"]),
    help="Bucket counts by variant / step / day",
)
@click.option("--from", "from_date", help="ISO 8601 date (UTC)")
@click.option("--to", "to_date", help="ISO 8601 date (UTC)")
@click.option("--json", "as_json", is_flag=True, default=True, help="JSON output (default)")
def inbox_categorize_stats(
    campaign_id, sequence_step, variant_id, group_by, from_date, to_date, as_json
):
    """Per-variant/step/day reply categorization stats. Used by the cold.md autoresearch loop."""
    client = get_client()
    try:
        result = client.inbox.categorize_stats(
            campaign_id=campaign_id,
            sequence_step=sequence_step,
            variant_id=variant_id,
            group_by=group_by,
            from_date=from_date,
            to_date=to_date,
        )
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_json(result)


@inbox.group("drafts")
def inbox_drafts() -> None:
    """Review AI reply drafts: list, edit, send, regenerate, dismiss."""


def _draft_call(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)


@inbox_drafts.command("list")
@click.option("--campaign", default=None, help="Filter by campaign ID")
@click.option("--category", default=None, help="Filter by reply category")
@click.option("--account", default=None, help="Filter by account ID")
@click.option("--page", default=1, type=int)
@click.option("--limit", default=20, type=int)
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def inbox_drafts_list(campaign: Optional[str], category: Optional[str], account: Optional[str], page: int, limit: int, as_json: bool) -> None:
    """List drafts waiting for a decision."""
    client = get_client()
    result = _draft_call(
        client.inbox.drafts.list, page=page, page_size=limit,
        campaign_id=campaign, category=category, account_id=account,
    )
    if as_json:
        print_json({"data": list(result.data), "meta": asdict(result.meta)})
        return
    if not result.data:
        click.echo("No drafts waiting.")
        return
    for d in result.data:
        click.echo(f"  {d['id']}  {d.get('from_email') or '':32s}  {d.get('subject') or ''}")
    print_meta(result.meta)


@inbox_drafts.command("get")
@click.argument("reply_id")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def inbox_drafts_get(reply_id: str, as_json: bool) -> None:
    """Show the draft on a thread."""
    draft = _draft_call(get_client().inbox.drafts.get, reply_id)
    if as_json:
        print_json(draft)
        return
    click.echo(f"  Status:  {draft.get('draft_reply_status')}  action={draft.get('draft_reply_action')}")
    click.echo("")
    click.echo(draft.get("draft_reply") or "")


@inbox_drafts.command("edit")
@click.argument("reply_id")
@click.option("--body", required=True, help="New draft text")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def inbox_drafts_edit(reply_id: str, body: str, as_json: bool) -> None:
    """Replace the draft text. Sends nothing."""
    draft = _draft_call(get_client().inbox.drafts.update, reply_id, body)
    if as_json:
        print_json(draft)
        return
    print_success("Draft updated.")


@inbox_drafts.command("send")
@click.argument("reply_id")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def inbox_drafts_send(reply_id: str, as_json: bool) -> None:
    """Send the draft to the lead as a real email. A draft already sent is not sent again."""
    result = _draft_call(get_client().inbox.drafts.send, reply_id)
    if as_json:
        print_json(result)
        return
    if result.get("already_sent"):
        print_success(f"Already sent ({result.get('message_id')}). Nothing was sent now.")
    else:
        print_success(f"Sent ({result.get('message_id')}).")


@inbox_drafts.command("regenerate")
@click.argument("reply_id")
def inbox_drafts_regenerate(reply_id: str) -> None:
    """Discard the draft and have a new one written."""
    _draft_call(get_client().inbox.drafts.regenerate, reply_id)
    print_success("Regenerating. List drafts again in a moment.")


@inbox_drafts.command("dismiss")
@click.argument("reply_id")
def inbox_drafts_dismiss(reply_id: str) -> None:
    """Mark the draft as not wanted. Sends nothing."""
    _draft_call(get_client().inbox.drafts.dismiss, reply_id)
    print_success("Draft dismissed.")


@inbox.command("mark-read")
@click.argument("reply_id")
def inbox_mark_read(reply_id: str) -> None:
    """Mark one thread as read."""
    _draft_call(get_client().inbox.mark_read, reply_id)
    print_success(f"Marked read: {reply_id}")


@inbox.command("mark-all-read")
@click.option("--category", default=None, help="Only threads in this category")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def inbox_mark_all_read(category: Optional[str], as_json: bool) -> None:
    """Mark every unread thread read."""
    result = _draft_call(get_client().inbox.mark_all_read, category=category)
    if as_json:
        print_json(result)
        return
    print_success(f"Marked {result.get('updated', 0)} threads read.")


@inbox.command("bulk-update")
@click.argument("reply_ids", nargs=-1, required=True)
@click.option("--read/--unread", default=None, help="Mark as read or unread")
@click.option("--starred/--unstarred", default=None, help="Star or unstar")
@click.option("--category", default=None, help="Set category")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def inbox_bulk_update(reply_ids, read: Optional[bool], starred: Optional[bool], category: Optional[str], as_json: bool) -> None:
    """Update up to 100 threads at once."""
    result = _draft_call(
        get_client().inbox.bulk_update, list(reply_ids), is_read=read, is_starred=starred, category=category,
    )
    if as_json:
        print_json(result)
        return
    print_success(f"Updated {result.get('updated', 0)} threads.")


@inbox.command("bulk-delete")
@click.argument("reply_ids", nargs=-1, required=True)
@click.confirmation_option(prompt="Delete these threads permanently?")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def inbox_bulk_delete(reply_ids, as_json: bool) -> None:
    """Delete up to 100 threads at once."""
    result = _draft_call(get_client().inbox.bulk_delete, list(reply_ids))
    if as_json:
        print_json(result)
        return
    print_success(f"Deleted {result.get('deleted', 0)} threads.")


@inbox.group("notes")
def inbox_notes() -> None:
    """Internal notes on a thread."""


@inbox_notes.command("list")
@click.argument("reply_id")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def inbox_notes_list(reply_id: str, as_json: bool) -> None:
    """List a thread's notes."""
    notes = _draft_call(get_client().inbox.list_notes, reply_id)
    if as_json:
        print_json(notes)
        return
    if not notes:
        click.echo("No notes.")
        return
    for n in notes:
        author = (n.get("author") or {}).get("name") or (n.get("author") or {}).get("email") or ""
        click.echo(f"  {n['id']}  {author}: {n['content']}")


@inbox_notes.command("add")
@click.argument("reply_id")
@click.option("--content", required=True, help="Note text")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def inbox_notes_add(reply_id: str, content: str, as_json: bool) -> None:
    """Add a note. It is credited to the user who owns the API key."""
    note = _draft_call(get_client().inbox.add_note, reply_id, content)
    if as_json:
        print_json(note)
        return
    print_success(f"Note added: {note.get('id')}")


@inbox_notes.command("delete")
@click.argument("note_id")
def inbox_notes_delete(note_id: str) -> None:
    """Delete a note you wrote."""
    _draft_call(get_client().inbox.delete_note, note_id)
    print_success(f"Note deleted: {note_id}")


@inbox.command("sent")
@click.option("--campaign", default=None, help="Filter by campaign ID")
@click.option("--account", default=None, help="Filter by account ID")
@click.option("--type", "email_type", default=None, help="Email type, for example campaign or warmup")
@click.option("--search", default=None, help="Match recipient or subject")
@click.option("--page", default=1, type=int)
@click.option("--limit", default=50, type=int)
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def inbox_sent(campaign, account, email_type, search, page: int, limit: int, as_json: bool) -> None:
    """List sent emails, newest first."""
    result = _draft_call(
        get_client().inbox.list_sent, page=page, page_size=limit, campaign_id=campaign,
        account_id=account, email_type=email_type, search=search,
    )
    if as_json:
        print_json({"data": list(result.data), "meta": asdict(result.meta)})
        return
    if not result.data:
        click.echo("No sent emails.")
        return
    for e in result.data:
        click.echo(f"  {e['id']}  {(e.get('created_at') or '')[:19]}  {e.get('to_email') or '':32s}  {e.get('subject') or ''}")
    print_meta(result.meta)
