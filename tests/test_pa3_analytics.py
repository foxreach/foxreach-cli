import os, sys
from unittest.mock import MagicMock, patch

from click.testing import CliRunner

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from foxreach_cli.main import cli


def test_analytics_account_calls_the_sdk():
    with patch("foxreach_cli.commands.analytics.get_client") as gc:
        client = MagicMock()
        client.analytics.account.return_value = {"ok": True}
        gc.return_value = client
        result = CliRunner().invoke(cli, ["analytics", "account", "id_1"])
    assert result.exit_code == 0, result.output
    client.analytics.account.assert_called_once()


def test_analytics_report_calls_the_sdk():
    with patch("foxreach_cli.commands.analytics.get_client") as gc:
        client = MagicMock()
        client.analytics.report.return_value = {"ok": True}
        gc.return_value = client
        result = CliRunner().invoke(cli, ["analytics", "report"])
    assert result.exit_code == 0, result.output
    client.analytics.report.assert_called_once()


def test_analytics_export_report_calls_the_sdk():
    with patch("foxreach_cli.commands.analytics.get_client") as gc:
        client = MagicMock()
        client.analytics.export_report.return_value = "csv"
        gc.return_value = client
        result = CliRunner().invoke(cli, ["analytics", "export-report"])
    assert result.exit_code == 0, result.output
    client.analytics.export_report.assert_called_once()


def test_analytics_leaderboard_calls_the_sdk():
    with patch("foxreach_cli.commands.analytics.get_client") as gc:
        client = MagicMock()
        client.analytics.leaderboard.return_value = {"ok": True}
        gc.return_value = client
        result = CliRunner().invoke(cli, ["analytics", "leaderboard"])
    assert result.exit_code == 0, result.output
    client.analytics.leaderboard.assert_called_once()


def test_analytics_activity_calls_the_sdk():
    with patch("foxreach_cli.commands.analytics.get_client") as gc:
        client = MagicMock()
        client.analytics.activity.return_value = {"ok": True}
        gc.return_value = client
        result = CliRunner().invoke(cli, ["analytics", "activity"])
    assert result.exit_code == 0, result.output
    client.analytics.activity.assert_called_once()


def test_analytics_campaign_daily_calls_the_sdk():
    with patch("foxreach_cli.commands.analytics.get_client") as gc:
        client = MagicMock()
        client.analytics.campaign_daily.return_value = {"ok": True}
        gc.return_value = client
        result = CliRunner().invoke(cli, ["analytics", "campaign-daily", "id_1"])
    assert result.exit_code == 0, result.output
    client.analytics.campaign_daily.assert_called_once()


def test_analytics_campaign_steps_calls_the_sdk():
    with patch("foxreach_cli.commands.analytics.get_client") as gc:
        client = MagicMock()
        client.analytics.campaign_steps.return_value = {"ok": True}
        gc.return_value = client
        result = CliRunner().invoke(cli, ["analytics", "campaign-steps", "id_1"])
    assert result.exit_code == 0, result.output
    client.analytics.campaign_steps.assert_called_once()
