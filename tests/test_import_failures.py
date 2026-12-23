"""Backlog 82: `leads import` printed only how many rows failed, and dropped rows without an email without a word."""
import json
import os
import sys
from unittest.mock import patch

from click.testing import CliRunner

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from foxreach.resources.leads import BulkImportResult  # noqa: E402
from foxreach_cli.main import cli  # noqa: E402


def _run(tmp_path, text, result):
    src = tmp_path / "leads.csv"
    src.write_text(text)
    with patch("foxreach_cli.commands.leads.get_client") as gc:
        gc.return_value.leads.bulk_import.return_value = result
        return CliRunner().invoke(cli, ["leads", "import", "--file", str(src), "--mapping", '{"email": "email", "name": "first_name"}'])


def test_reasons_of_failed_rows_are_printed(tmp_path):
    details = [{"email": "bad@x.io", "reason": "status must be active"}]
    res = _run(tmp_path, "email,name\na@x.io,A\nbad@x.io,B\n",
               BulkImportResult(created=1, errors=1, blocked=2, error_details=details))
    assert res.exit_code == 0, res.output
    out = json.loads(res.stdout)
    assert out["error_details"] == [{**details[0], "lines": [3]}]
    assert out["blocked"] == 2
    assert out["skipped_no_email"] == 0
    assert res.stderr == ""


def test_more_failures_than_reasons_says_so(tmp_path):
    res = _run(tmp_path, "email,name\na@x.io,A\n",
               BulkImportResult(errors=250, error_details=[{"email": "x", "reason": "y"}] * 100))
    assert "first 100 of 250" in " ".join(res.stderr.split())


def test_rows_without_an_email_are_counted_and_named(tmp_path):
    res = _run(tmp_path, "email,name\na@x.io,A\n,B\n  ,C\nd@x.io,D\n", BulkImportResult(created=2))
    assert json.loads(res.stdout)["skipped_no_email"] == 2
    assert "2 rows without an email were skipped: line 3, 4" in " ".join(res.stderr.split())


def test_only_rows_without_an_email(tmp_path):
    res = _run(tmp_path, "email,name\n,B\n", BulkImportResult())
    assert res.exit_code == 1
    assert "No valid rows" in res.stderr


def test_failed_rows_carry_the_line_of_the_file(tmp_path):
    """The API sees only the rows that were sent, so its own order is no help
    once rows without an email were left out."""
    details = [{"email": "Bad@x.io ", "reason": "status must be active"}, {"email": "twice@x.io", "reason": "bad date"},
               {"email": "gone", "reason": "?"}]
    res = _run(tmp_path, "email,name\n,A\n  ,B\nBad@x.io ,C\ntwice@x.io,D\nok@x.io,E\nTwice@x.io,F\n",
               BulkImportResult(created=1, errors=3, error_details=details))
    assert [d.get("lines") for d in json.loads(res.stdout)["error_details"]] == [[4], [5, 7], None]
