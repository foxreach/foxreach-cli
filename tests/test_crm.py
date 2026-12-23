import json
import os
import sys
from unittest.mock import MagicMock, patch

from click.testing import CliRunner

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from foxreach.types import CrmTask, Lead, PaginationMeta, Pipeline, PipelineStage, PipelineSummary  # noqa: E402

from foxreach_cli.main import cli  # noqa: E402


def _run(setup, args, module="crm"):
    with patch(f"foxreach_cli.commands.{module}.get_client") as gc:
        client = MagicMock()
        setup(client)
        gc.return_value = client
        result = CliRunner().invoke(cli, args)
    return client, result


STAGE = PipelineStage(id="s1", name="Qualified", kind="open", lead_count=2, total_value=1500.0, value_by_currency={"USD": 1500.0})
TASK = CrmTask(id="t1", lead_id="l1", title="Call back", due_at="2026-12-12T09:00:00Z", lead={"email": "jane@acme.com"})


def test_crm_stages_list_prints_and_emits_json():
    client, result = _run(lambda c: setattr(c.crm.stages.list, "return_value", [STAGE]), ["crm", "stages", "list"])
    assert result.exit_code == 0, result.output
    assert "Qualified" in result.output and "1,500.00 USD" in result.output
    client, result = _run(lambda c: setattr(c.crm.stages.list, "return_value", [STAGE]), ["crm", "stages", "list", "--json"])
    assert json.loads(result.output)[0]["lead_count"] == 2


def test_crm_pipeline_passes_filters_and_prints_leads():
    lead = Lead(id="l1", email="jane@acme.com", first_name="Jane", company="Acme", deal_value=1200.0, deal_currency="EUR")
    board = Pipeline(
        stages=[PipelineStage(id="s1", name="Qualified", leads=[lead])],
        summary=PipelineSummary(open_count=1, open_value=1200.0, unstaged_count=3, open_value_by_currency={"EUR": 1200.0}),
    )
    client, result = _run(
        lambda c: setattr(c.crm.pipeline, "return_value", board),
        ["crm", "pipeline", "--search", "acme", "--owner", "u1", "--interest-status", "interested", "--limit-per-stage", "5"],
    )
    assert result.exit_code == 0, result.output
    client.crm.pipeline.assert_called_once_with(search="acme", owner_user_id="u1", interest_status="interested", limit_per_stage=5)
    assert "Jane" in result.output and "1,200.00 EUR" in result.output and "Unstaged leads: 3" in result.output
    assert "Open: 1 (1,200.00 EUR)" in result.output


def _page(tasks, total, pages=1):
    page = MagicMock(data=tasks, meta=PaginationMeta(page=1, page_size=100, total=total, total_pages=pages))
    page.auto_paging_iter.return_value = iter(tasks * total)
    return page


def test_crm_tasks_list_says_when_there_are_more_and_all_fetches_them():
    setup = lambda c: setattr(c.crm.tasks.list_page, "return_value", _page([TASK], 3, 3))  # noqa: E731
    client, result = _run(setup, ["crm", "tasks", "list", "--limit", "1", "--page", "1"])
    assert result.exit_code == 0, result.output
    client.crm.tasks.list_page.assert_called_once_with(lead_id=None, status=None, assigned_user_id=None, limit=1, page=1)
    assert "Page 1 of 3, 3 tasks in all" in result.output

    client, result = _run(setup, ["crm", "tasks", "list", "--all", "--json"])
    assert [r["id"] for r in json.loads(result.output)] == ["t1", "t1", "t1"]

    client, result = _run(setup, ["crm", "tasks", "list", "--all"])
    assert "in all" not in result.output


def test_crm_tasks_list_create_complete():
    def setup(c):
        c.crm.tasks.list_page.return_value = _page([TASK], 1)
        c.crm.tasks.create.return_value = TASK
        c.crm.tasks.complete.return_value = TASK

    client, result = _run(setup, ["crm", "tasks", "list", "--status", "overdue", "--lead-id", "l1"])
    assert result.exit_code == 0, result.output
    client.crm.tasks.list_page.assert_called_once_with(lead_id="l1", status="overdue", assigned_user_id=None, limit=None, page=None)
    assert "jane@acme.com" in result.output and "in all" not in result.output

    client, result = _run(setup, ["crm", "tasks", "create", "--lead-id", "l1", "--title", "Call back", "--due", "2026-12-12T09:00:00Z"])
    assert result.exit_code == 0, result.output
    client.crm.tasks.create.assert_called_once_with("l1", "Call back", due_at="2026-12-12T09:00:00Z", assigned_user_id=None)

    client, result = _run(setup, ["crm", "tasks", "complete", "t1"])
    assert result.exit_code == 0, result.output
    client.crm.tasks.complete.assert_called_once_with("t1")


def test_crm_tasks_create_requires_lead_and_title():
    client, result = _run(lambda c: None, ["crm", "tasks", "create", "--title", "x"])
    assert result.exit_code != 0
    client.crm.tasks.create.assert_not_called()


def test_leads_list_stage_filter():
    def setup(c):
        c.leads.list.return_value = MagicMock(data=[], meta=MagicMock(total=0, page=1, total_pages=0))

    client, result = _run(setup, ["leads", "list", "--stage", "none"], module="leads")
    assert result.exit_code == 0, result.output
    assert client.leads.list.call_args.kwargs["pipeline_stage_id"] == "none"
