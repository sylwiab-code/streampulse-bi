"""Tests for semantic/powerbi/run_inspector.py and the Fab Inspector rules file (ADR-012)."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "semantic" / "powerbi" / "run_inspector.py"
spec = importlib.util.spec_from_file_location("run_inspector", SCRIPT)
run_inspector = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = run_inspector
spec.loader.exec_module(run_inspector)

REPORTS = ["A.Report", "B.Report"]


def result(rule: str, item: str, passed: bool = True, log_type: int = 0, actual=None) -> dict:
    return {
        "RuleId": rule,
        "RuleName": rule.title(),
        "ItemPath": item,
        "Pass": passed,
        "LogType": log_type,
        "Actual": [] if actual is None else actual,
    }


def test_failed_error_rules_are_findings_and_warnings_are_not_errors():
    results = {
        "Results": [
            result("ALT", "/A.Report/definition/pages/p/page.json", passed=False, actual=["v1"]),
            result("ALT", "/B.Report/definition/pages/p/page.json"),
            result("TOPN", "/A.Report/definition/pages/p/page.json", passed=False, log_type=1),
            result("TOPN", "/B.Report/definition/pages/p/page.json"),
        ]
    }
    findings, missing = run_inspector.evaluate(results, ["ALT", "TOPN"], REPORTS)
    assert missing == []
    assert [(f.rule_id, f.error) for f in findings] == [("ALT", True), ("TOPN", False)]
    assert findings[0].file == "semantic/powerbi/A.Report/definition/pages/p/page.json"
    assert run_inspector.annotation(findings[0]).startswith(
        "::error file=semantic/powerbi/A.Report/"
    )


def test_a_rule_without_a_result_for_a_report_is_reported():
    results = {
        "Results": [
            result("ALT", "/A.Report"),
            result("TOPN", "/A.Report"),
            result("TOPN", "/B.Report"),
        ]
    }
    findings, missing = run_inspector.evaluate(results, ["ALT", "TOPN"], REPORTS)
    assert findings == []
    assert missing == ["ALT on B.Report"]


def test_disabled_rules_need_no_result():
    rules = {"rules": [{"id": "ON"}, {"id": "OFF", "disabled": True}]}
    assert run_inspector.enabled_rules(rules) == ["ON"]


def test_the_image_is_pinned_by_digest_and_runs_offline(tmp_path):
    command = run_inspector.docker_command(tmp_path / "src", tmp_path / "out")
    assert run_inspector.IMAGE.startswith("ghcr.io/natvang/fab-inspector@sha256:")
    assert run_inspector.IMAGE in command
    assert "-authmethod" not in command  # local mode: no sign-in, no network calls in the rules
    assert command[command.index("-rules") + 1] == "/src/inspector-rules.json"
    assert command[command.index("-verbose") + 1] == "true"  # passing rules appear in the results


def test_rules_file_targets_reports_with_a_known_log_type():
    rules = json.loads(run_inspector.RULES.read_text(encoding="utf-8"))["rules"]
    ids = [rule["id"] for rule in rules]
    assert len(ids) == len(set(ids))
    assert {rule["itemType"] for rule in rules} == {"Report"}
    assert {rule["logType"] for rule in rules} <= {"error", "warning"}
    assert all(rule["description"].strip() for rule in rules)
    remote = {"apiget", "dfsget", "daxquery", "sqlquery", "scannerapi"}
    assert not remote & set(json.dumps(rules).replace('"', " ").split())
