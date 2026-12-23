from __future__ import annotations

import re
import sys
from dataclasses import asdict
from typing import Optional

import click

from foxreach import FoxReachError, LeadCreate, LeadUpdate

from ..client_factory import get_client
from ..output import print_detail, print_error, print_json, print_meta, print_success, print_table


INTEREST_STATUSES = ["interested", "not_interested", "out_of_office"]
LEAD_PROVIDERS = ["google", "microsoft", "zoho", "yahoo", "godaddy", "other", "gateway", "unresolved"]


@click.group()
def leads() -> None:
    """Manage leads."""


@leads.command("list")
@click.option("--search", default=None, help="Search by email, name, or company")
@click.option("--email", default=None, help="Exact email match (case-insensitive)")
@click.option("--status", default=None, type=click.Choice(["active", "bounced", "unsubscribed", "replied"]))
@click.option("--provider", default=None, type=click.Choice(LEAD_PROVIDERS), help="Recipient mail provider. gateway = behind a security gateway, unresolved = not checked yet")
@click.option("--interest-status", default=None, type=click.Choice(INTEREST_STATUSES), help="Interest status")
@click.option("--label-id", default=None, help="Only leads with this lead label (several ids comma separated)")
@click.option("--label-match", default=None, type=click.Choice(["any", "all"]), help="With several label ids: any (default) or all of them")
@click.option("--tags", default=None, help="Only leads with these tags (comma separated, a name with a comma in double quotes)")
@click.option("--tag-match", default=None, type=click.Choice(["any", "all"]), help="With several --tags: any (default) or all of them")
@click.option("--owner", "owner_user_id", default=None, help="Only leads assigned to this workspace member (user id), or unassigned")
@click.option("--stage", "pipeline_stage_id", default=None, help="Only leads in this CRM pipeline stage (stage id), or none for unstaged leads")
@click.option("--page", default=1, type=int, help="Page number")
@click.option("--limit", default=50, type=int, help="Results per page")
@click.option("--all", "fetch_all", is_flag=True, help="Fetch every matching lead, walking pages with cursor pagination (--page is ignored)")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def leads_list(search: Optional[str], email: Optional[str], status: Optional[str], provider: Optional[str], interest_status: Optional[str], label_id: Optional[str], label_match: Optional[str], tags: Optional[str], tag_match: Optional[str], owner_user_id: Optional[str], pipeline_stage_id: Optional[str], page: int, limit: int, fetch_all: bool, as_json: bool) -> None:
    """List leads."""
    client = get_client()
    filters = dict(search=search, status=status, email=email, provider=provider, interest_status=interest_status, label_id=label_id, label_match=label_match, tags=tags, tag_match=tag_match, owner_user_id=owner_user_id, pipeline_stage_id=pipeline_stage_id)
    try:
        if fetch_all:
            leads_out, cursor = [], ""
            while cursor is not None:
                result = client.leads.list(page_size=limit, cursor=cursor, **filters)
                leads_out.extend(result.data)
                cursor = result.meta.next_cursor
            result.data = leads_out
        else:
            result = client.leads.list(page=page, page_size=limit, **filters)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)

    if as_json:
        if fetch_all:
            print_json({"data": [asdict(l) for l in result.data], "meta": {"count": len(result.data)}})
        else:
            print_json({"data": [asdict(l) for l in result.data], "meta": asdict(result.meta)})
        return

    if not result.data:
        click.echo("No leads found.")
        return

    print_table(
        result.data,
        ["ID", "Email", "First Name", "Last Name", "Company", "Status"],
        {"ID": "id", "Email": "email", "First Name": "first_name", "Last Name": "last_name", "Company": "company", "Status": "status"},
    )
    if fetch_all:
        click.echo(f"\n{len(result.data)} leads")
    else:
        print_meta(result.meta)


@leads.command("set-interest")
@click.argument("lead_id")
@click.argument("status", type=click.Choice(INTEREST_STATUSES + ["clear"]))
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def leads_set_interest(lead_id: str, status: str, as_json: bool) -> None:
    """Set a lead's interest status by hand, or `clear` it. Requires write scope."""
    client = get_client()
    try:
        lead = client.leads.set_interest_status(lead_id, None if status == "clear" else status)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    if as_json:
        print_json(lead)
        return
    print_success(f"Interest status for {lead.email}: {lead.interest_status or 'cleared'}")


@leads.command("providers")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def leads_providers(as_json: bool) -> None:
    """Show how your leads split across recipient mail providers."""
    client = get_client()
    try:
        result = client.leads.providers()
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    if as_json:
        print_json(result)
        return
    summary = result.get("data", {}) if isinstance(result, dict) else {}
    counts = summary.get("counts", {})
    rows = [
        {"provider": name, "leads": counts.get(key, 0)}
        for name, key in (
            ("Google", "google"),
            ("Microsoft", "microsoft"),
            ("Zoho", "zoho"),
            ("Yahoo", "yahoo"),
            ("GoDaddy", "godaddy"),
            ("Other", "other"),
            ("Not checked yet", "unresolved"),
        )
    ]
    print_table(rows, ["Provider", "Leads"], {"Provider": lambda r: r["provider"], "Leads": lambda r: r["leads"]})
    click.echo(f"{summary.get('gateway', 0)} behind a security gateway (also counted above)")
    click.echo(f"{summary.get('total', 0)} leads, {summary.get('resolved_pct', summary.get('resolvedPct', 0))}% checked")


@leads.command("get")
@click.argument("lead_id")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def leads_get(lead_id: str, as_json: bool) -> None:
    """Get a lead by ID."""
    client = get_client()
    try:
        lead = client.leads.get(lead_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)

    if as_json:
        print_json(lead)
        return

    print_detail(lead, [
        "id", "email", "first_name", "last_name", "company", "title",
        "phone", "linkedin_url", "website", "status", "interest_status", "source",
        "tags", "notes", "created_at", "updated_at",
    ])


def _parse_custom(pairs) -> dict:
    """--custom KEY=VALUE options -> {KEY: VALUE}. Exits on a malformed pair."""
    out: dict = {}
    for pair in pairs or ():
        key, sep, value = pair.partition("=")
        if not sep or not key.strip():
            print_error(f"--custom expects KEY=VALUE, got: {pair!r}")
            sys.exit(1)
        out[key.strip()] = value
    return out


@leads.command("create")
@click.option("--email", required=True, help="Lead email address")
@click.option("--first-name", default=None, help="First name")
@click.option("--last-name", default=None, help="Last name")
@click.option("--company", default=None, help="Company name")
@click.option("--title", default=None, help="Job title")
@click.option("--phone", default=None, help="Phone number")
@click.option("--linkedin", default=None, help="LinkedIn URL")
@click.option("--website", default=None, help="Website URL")
@click.option("--notes", default=None, help="Notes")
@click.option("--custom", "custom", multiple=True, metavar="KEY=VALUE", help="Custom field, repeatable, e.g. --custom p234=Q3")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def leads_create(
    email: str,
    first_name: Optional[str],
    last_name: Optional[str],
    company: Optional[str],
    title: Optional[str],
    phone: Optional[str],
    linkedin: Optional[str],
    website: Optional[str],
    notes: Optional[str],
    custom: tuple,
    as_json: bool,
) -> None:
    """Create a new lead."""
    custom_fields = _parse_custom(custom) or None
    client = get_client()
    try:
        lead = client.leads.create(LeadCreate(
            email=email,
            first_name=first_name,
            last_name=last_name,
            company=company,
            title=title,
            phone=phone,
            linkedin_url=linkedin,
            website=website,
            notes=notes,
            custom_fields=custom_fields,
        ))
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)

    if as_json:
        print_json(lead)
    else:
        print_success(f"Lead created: {lead.id}")


@leads.command("update")
@click.argument("lead_id")
@click.option("--first-name", default=None, help="First name")
@click.option("--last-name", default=None, help="Last name")
@click.option("--company", default=None, help="Company name")
@click.option("--title", default=None, help="Job title")
@click.option("--phone", default=None, help="Phone number")
@click.option("--linkedin", default=None, help="LinkedIn URL")
@click.option("--website", default=None, help="Website URL")
@click.option("--notes", default=None, help="Notes")
@click.option("--custom", "custom", multiple=True, metavar="KEY=VALUE", help="Set a custom field, repeatable. Other custom fields are kept.")
@click.option("--unset-custom", "unset_custom", multiple=True, metavar="KEY", help="Remove a custom field, repeatable")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def leads_update(
    lead_id: str,
    first_name: Optional[str],
    last_name: Optional[str],
    company: Optional[str],
    title: Optional[str],
    phone: Optional[str],
    linkedin: Optional[str],
    website: Optional[str],
    notes: Optional[str],
    custom: tuple,
    unset_custom: tuple,
    as_json: bool,
) -> None:
    """Update a lead."""
    to_set = _parse_custom(custom)
    client = get_client()
    custom_fields = None
    try:
        if to_set or unset_custom:
            # The API replaces customFields as a whole, so start from the
            # lead's current fields and change only the named ones.
            current = client.leads.get(lead_id)
            custom_fields = dict(getattr(current, "custom_fields", None) or {})
            custom_fields.update(to_set)
            for key in unset_custom:
                custom_fields.pop(key, None)
        lead = client.leads.update(lead_id, LeadUpdate(
            first_name=first_name,
            last_name=last_name,
            company=company,
            title=title,
            phone=phone,
            linkedin_url=linkedin,
            website=website,
            notes=notes,
            custom_fields=custom_fields,
        ))
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)

    if as_json:
        print_json(lead)
    else:
        print_success(f"Lead updated: {lead.id}")


@leads.command("delete")
@click.argument("lead_id")
@click.confirmation_option(prompt="Are you sure you want to delete this lead?")
def leads_delete(lead_id: str) -> None:
    """Delete a lead."""
    client = get_client()
    try:
        client.leads.delete(lead_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    print_success(f"Lead deleted: {lead_id}")


@leads.command("activity")
@click.argument("lead_id")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def leads_activity(lead_id: str, as_json: bool) -> None:
    """Get activity timeline for a lead."""
    client = get_client()
    try:
        result = client.leads.activity(lead_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)

    if as_json:
        print_json(result)
        return

    activities = result.get("activities", [])
    if not activities:
        click.echo("No activity found for this lead.")
        return

    for a in activities:
        ts = a.get("timestamp", "")[:19] if a.get("timestamp") else "\u2014"
        atype = a.get("type", "unknown")
        subject = a.get("subject", "")
        campaign = a.get("campaign_name", a.get("campaignName", ""))
        click.echo(f"  {ts}  {atype:<16}  {subject[:50]:<50}  {campaign}")


@leads.command("tags")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def leads_tags(as_json: bool) -> None:
    """List all tags used across leads."""
    client = get_client()
    try:
        tags = client.leads.list_tags()
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)

    if as_json:
        print_json([{"name": t.name, "count": t.count} for t in tags])
        return

    if not tags:
        click.echo("No tags found.")
        return

    print_table(tags, ["Name", "Count"], {"Name": "name", "Count": "count"})


def _with_lines(detail: dict, lines_of: dict) -> dict:
    """A failed row with its line in the file; all of them when the address is there more than once."""
    lines = lines_of.get(str(detail.get("email") or "").strip().lower())
    return {**detail, "lines": lines} if lines else detail


@leads.command("import")
@click.option("--file", "file_path", required=True, type=click.Path(exists=True), help="Path to CSV file")
@click.option("--mapping", required=True, help='JSON mapping of CSV columns to lead fields, e.g. {"Email": "email", "z123": "custom:p234"}. "custom:<name>" saves the column as a custom field with that name.')
@click.option("--tag-existing", is_flag=True, default=False, help="Also add each row's tags to leads that are already active (they keep their tags)")
@click.option("--fill-blank-fields", is_flag=True, default=False, help="Also fill the empty fields of leads that are already active from the file (never overwrites)")
@click.option("--json", "as_json", is_flag=True, default=True, help="Output as JSON (default)")
def leads_import(file_path: str, mapping: str, tag_existing: bool, fill_blank_fields: bool, as_json: bool) -> None:
    """Bulk import leads from a CSV file. Requires write scope."""
    import csv
    import json as _json
    from foxreach import LeadCreate
    client = get_client()
    try:
        col_map = _json.loads(mapping)
    except _json.JSONDecodeError as e:
        print_error(f"Invalid JSON in --mapping: {e}")
        sys.exit(1)

    lead_objects = []
    no_email: list = []  # line numbers in the file
    lines_of: dict = {}  # address -> its line numbers in the file
    try:
        with open(file_path, newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            for row in reader:
                kwargs: dict = {}
                custom: dict = {}
                for csv_col, sdk_field in col_map.items():
                    if csv_col in row and row[csv_col]:
                        # FoxReach exports write "'" before + - = @ so a spreadsheet does not run the cell.
                        value = re.sub(r"^'(?=[=+\-@\t\r])", "", row[csv_col])
                        if str(sdk_field).startswith("custom:"):
                            custom[sdk_field[len("custom:"):].strip()] = value
                        else:
                            kwargs[sdk_field] = value
                if custom:
                    kwargs["custom_fields"] = custom
                if not kwargs.get("email", "").strip():
                    no_email.append(reader.line_num)
                    continue
                lead_objects.append(LeadCreate(**kwargs))
                lines_of.setdefault(kwargs["email"].strip().lower(), []).append(reader.line_num)
    except Exception as e:
        print_error(f"Error reading CSV: {e}")
        sys.exit(1)

    if not lead_objects:
        print_error("No valid rows with an email column found in CSV.")
        sys.exit(1)

    try:
        extra: dict = {}
        if tag_existing:
            extra["tag_existing"] = True
        if fill_blank_fields:
            extra["fill_blank_fields"] = True
        result = client.leads.bulk_import(lead_objects, **extra)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    out = {
        "created": result.created,
        "restored": result.restored,
        "duplicates": result.duplicates,
        "errors": result.errors,
        "blocked": result.blocked,
        "error_details": [_with_lines(d, lines_of) for d in result.error_details],
        "skipped_no_email": len(no_email),
    }
    if tag_existing or fill_blank_fields:
        out["tagged_existing"] = result.tagged_existing
        out["filled_existing"] = result.filled_existing
        out["left_existing"] = result.left_existing
    print_json(out)
    if no_email:
        lines = ", ".join(map(str, no_email[:20])) + (" and more" if len(no_email) > 20 else "")
        what = "1 row without an email was" if len(no_email) == 1 else f"{len(no_email)} rows without an email were"
        click.echo(f"{what} skipped: line {lines}", err=True)
    if result.errors > len(result.error_details):
        click.echo(f"error_details has the first {len(result.error_details)} of {result.errors} failed rows.", err=True)


def _selection_options(f):
    f = click.option("--filter-search", default=None, help="Select leads matching this text (email, name, company)")(f)
    f = click.option("--filter-status", default=None, type=click.Choice(["active", "bounced", "unsubscribed", "replied"]), help="Select leads with this status")(f)
    f = click.option("--filter-tags", default=None, help="Select leads carrying all of these tags (comma separated)")(f)
    f = click.option("--filter-tag-match", default=None, type=click.Choice(["any", "all"]), help="With --filter-tags: all (default) or any of them")(f)
    f = click.option("--lead-id", "lead_ids", multiple=True, help="Lead ID, repeatable. Or use the --filter-* options, not both")(f)
    return f


def _selection(lead_ids: tuple, filter_search: Optional[str], filter_status: Optional[str], filter_tags: Optional[str],
               filter_tag_match: Optional[str] = None) -> dict:
    flt = {k: v for k, v in {"search": filter_search, "status": filter_status, "tags": filter_tags}.items() if v}
    if flt.get("tags") and filter_tag_match:
        flt["tagMatch"] = filter_tag_match
    if bool(lead_ids) == bool(flt):
        print_error("Pass --lead-id (repeatable) or at least one --filter-* option, not both")
        sys.exit(1)
    return {"lead_ids": list(lead_ids)} if lead_ids else {"filter": flt}


def _print_job(job, as_json: bool, done: str) -> None:
    if as_json:
        print_json(job)
        return
    if job.status == "completed":
        print_success(f"{done} {job.result or ''}".strip())
    else:
        print_success(f"Queued as job {job.id}. Check it with: foxreach jobs get {job.id}")


@leads.command("bulk-delete")
@_selection_options
@click.option("--yes", is_flag=True, help="Skip the confirmation prompt")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def leads_bulk_delete(lead_ids: tuple, filter_search, filter_status, filter_tags, filter_tag_match, yes: bool, as_json: bool) -> None:
    """Delete many leads and stop them in every campaign. Requires write scope.

    Irreversible for campaign membership: importing a lead again does not put
    it back in a campaign. Shows the campaigns affected first."""
    selection = _selection(lead_ids, filter_search, filter_status, filter_tags, filter_tag_match)
    client = get_client()
    try:
        impact = client.leads.bulk_delete_impact(**selection)
        if not as_json:
            click.echo(f"{impact.get('lead_count', 0)} leads selected, {impact.get('leads_in_campaigns', 0)} still running in campaigns:")
            for c in impact.get("campaigns", []):
                click.echo(f"  {c.get('name')} ({c.get('status')}): {c.get('leads')} leads")
        if not yes:
            click.confirm("Delete these leads?", abort=True)
        job = client.leads.bulk_delete(**selection)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    _print_job(job, as_json, "Deleted")


@leads.command("bulk-tag")
@click.argument("tags", nargs=-1, required=True)
@_selection_options
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def leads_bulk_tag(tags: tuple, lead_ids: tuple, filter_search, filter_status, filter_tags, filter_tag_match, as_json: bool) -> None:
    """Add TAGS to many leads. Requires write scope."""
    selection = _selection(lead_ids, filter_search, filter_status, filter_tags, filter_tag_match)
    client = get_client()
    try:
        job = client.leads.bulk_tag(list(tags), **selection)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    _print_job(job, as_json, "Tagged")


@leads.command("bulk-untag")
@click.argument("tags", nargs=-1, required=True)
@_selection_options
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def leads_bulk_untag(tags: tuple, lead_ids: tuple, filter_search, filter_status, filter_tags, filter_tag_match, as_json: bool) -> None:
    """Remove TAGS from many leads. Requires write scope."""
    selection = _selection(lead_ids, filter_search, filter_status, filter_tags, filter_tag_match)
    client = get_client()
    try:
        job = client.leads.bulk_untag(list(tags), **selection)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    _print_job(job, as_json, "Untagged")


@leads.command("bulk-assign")
@click.option("--owner", "owner_user_id", default=None, help="Workspace member (user id) to assign the leads to")
@click.option("--unassign", is_flag=True, help="Clear the owner instead of setting one")
@_selection_options
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def leads_bulk_assign(owner_user_id: Optional[str], unassign: bool, lead_ids: tuple, filter_search, filter_status, filter_tags, filter_tag_match, as_json: bool) -> None:
    """Assign many leads to a workspace member, or clear the owner with
    --unassign. The owner is not the user who created the lead. Requires write scope."""
    if bool(owner_user_id) == unassign:
        print_error("Pass --owner <user id> or --unassign, not both")
        sys.exit(1)
    selection = _selection(lead_ids, filter_search, filter_status, filter_tags, filter_tag_match)
    client = get_client()
    try:
        job = client.leads.bulk_assign(None if unassign else owner_user_id, **selection)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    _print_job(job, as_json, "Unassigned" if unassign else "Assigned")


@leads.command("merge")
@click.argument("primary_lead_id")
@click.argument("secondary_lead_id")
@click.option("--yes", is_flag=True, help="Skip the confirmation prompt")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def leads_merge(primary_lead_id: str, secondary_lead_id: str, yes: bool, as_json: bool) -> None:
    """Merge SECONDARY_LEAD_ID into PRIMARY_LEAD_ID and delete the secondary. Requires write scope.

    Campaign memberships, email history, replies, tags and labels move to the
    primary; blank fields are filled from the secondary. Refused while a send
    to either lead is in progress."""
    if not yes:
        click.confirm(f"Merge {secondary_lead_id} into {primary_lead_id} and delete {secondary_lead_id}?", abort=True)
    client = get_client()
    try:
        result = client.leads.merge(primary_lead_id, secondary_lead_id)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    if as_json:
        print_json(result)
        return
    moved = result.get("moved", {})
    print_success(f"Merged into {primary_lead_id}: {moved.get('campaign_leads', 0)} campaign memberships moved, {result.get('dropped', {}).get('campaign_leads', 0)} dropped")


@leads.command("bulk-verify")
@_selection_options
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def leads_bulk_verify(lead_ids: tuple, filter_search, filter_status, filter_tags, filter_tag_match, as_json: bool) -> None:
    """Verify up to 10,000 leads in the background. Spends verification credits
    (one per good or bad verdict). Requires write scope."""
    selection = _selection(lead_ids, filter_search, filter_status, filter_tags, filter_tag_match)
    client = get_client()
    try:
        job = client.leads.bulk_verify(**selection)
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    _print_job(job, as_json, "Verified")


@leads.command("export")
@click.option("--search", default=None, help="Match email, name or company")
@click.option("--tags", default=None, help="Comma separated; a lead must carry all of them")
@click.option("--tag-match", default=None, type=click.Choice(["any", "all"]), help="With several --tags: all (default) or any of them")
@click.option("--status", default=None, type=click.Choice(["active", "bounced", "unsubscribed", "replied"]), help="Only leads with this status")
@click.option("--provider", default=None, type=click.Choice(LEAD_PROVIDERS), help="Only leads on this mail provider")
@click.option("--interest-status", default=None, type=click.Choice(INTEREST_STATUSES), help="Only leads with this interest status")
@click.option("--label-id", default=None, help="Only leads with this lead label (several ids comma separated)")
@click.option("--label-match", default=None, type=click.Choice(["any", "all"]), help="With several label ids: any (default) or all")
@click.option("--owner", "owner_user_id", default=None, help="Only leads assigned to this workspace member (user id), or unassigned")
@click.option("--stage", "pipeline_stage_id", default=None, help="Only leads in this pipeline stage (stage id), or none for leads in no stage")
@click.option("-o", "--output", type=click.Path(), default=None, help="Write the CSV to this file once the export is ready")
@click.option("--wait/--no-wait", default=True, help="Wait for the export job and download it (default)")
@click.option("--json", "as_json", is_flag=True, help="Output the job as JSON")
def leads_export(search: Optional[str], tags: Optional[str], tag_match: Optional[str], status: Optional[str], provider: Optional[str], interest_status: Optional[str], label_id: Optional[str], label_match: Optional[str], owner_user_id: Optional[str], pipeline_stage_id: Optional[str], output: Optional[str], wait: bool, as_json: bool) -> None:
    """Export leads to CSV (up to 100,000). Requires read scope."""
    import time

    client = get_client()
    try:
        job = client.leads.export(search=search, tags=tags, tag_match=tag_match, status=status, provider=provider, interest_status=interest_status, label_id=label_id, label_match=label_match, owner_user_id=owner_user_id, pipeline_stage_id=pipeline_stage_id)
        if wait:
            for _ in range(120):
                if job.status in ("completed", "failed"):
                    break
                time.sleep(2)
                job = client.jobs.get(job.id)
            if job.status == "failed":
                print_error(job.error or "Export failed")
                sys.exit(1)
            if job.status == "completed":
                text = client.leads.download_export(job.id)
                if output:
                    with open(output, "w", encoding="utf-8") as fh:
                        fh.write(text)
                    print_success(f"Wrote {output}")
                else:
                    click.echo(text, nl=False)
                return
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    if as_json:
        print_json(job)
    else:
        print_success(f"Export queued as job {job.id}. Download with the SDK once it completes.")


@leads.command("variables")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def leads_variables(as_json: bool) -> None:
    """List merge-tag variables for sequence copy."""
    client = get_client()
    try:
        data = client.leads.variables()
    except FoxReachError as e:
        print_error(str(e))
        sys.exit(1)
    if as_json:
        print_json(data)
        return
    for group in ("standard", "custom", "account"):
        for v in data.get(group, []):
            click.echo(f"{{{{{v.get('name')}}}}}  {v.get('label')}  [{group}]")
