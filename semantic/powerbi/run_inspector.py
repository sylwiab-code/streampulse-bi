"""Check the Power BI reports with Fab Inspector and the rules in inspector-rules.json (ADR-012).

From the repository root, with Docker running:

    uv run python semantic/powerbi/run_inspector.py

Runs the Fab Inspector image (pinned by digest) offline against every *.Report folder next to
this script. The result is read from Fab Inspector's JSON output, because its exit code depends
on the output format. Exit code 1 when a rule with logType "error" fails, or when an enabled
rule produced no result for a report (a rule that matches nothing checks nothing). In GitHub
Actions, findings are also printed as annotations on the files.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
RULES = HERE / "inspector-rules.json"
REPO_PATH = "semantic/powerbi"

# Fab Inspector 4.0.1 (https://github.com/NatVanG/fab-inspector, MIT). The registry publishes
# only the tag `latest`, so the digest is the version pin: update both lines together.
IMAGE = (
    "ghcr.io/natvang/fab-inspector"
    "@sha256:6361bfbc6e65f96e057b99205b6ec73d4ae073130080134268432754fa348c8f"
)
LOG_TYPE_ERROR = 0  # LogType in the JSON results: 0 = error, 1 = warning


@dataclass(frozen=True)
class Finding:
    rule_id: str
    rule_name: str
    item_path: str
    error: bool
    actual: object

    @property
    def file(self) -> str:
        return f"{REPO_PATH}{self.item_path}"


def report_folders(folder: Path) -> list[str]:
    return sorted(path.name for path in folder.glob("*.Report") if path.is_dir())


def enabled_rules(rules: dict) -> list[str]:
    return [rule["id"] for rule in rules["rules"] if not rule.get("disabled", False)]


def report_of(item_path: str) -> str:
    """The report folder of a result: '/A.Report/definition/pages/p/page.json' -> 'A.Report'."""
    return item_path.strip("/").split("/", 1)[0]


def evaluate(
    results: dict, rule_ids: list[str], reports: list[str]
) -> tuple[list[Finding], list[str]]:
    """Failed rules, and the (rule, report) pairs without any result."""
    findings = [
        Finding(
            r["RuleId"], r["RuleName"], r["ItemPath"], r["LogType"] == LOG_TYPE_ERROR, r["Actual"]
        )
        for r in results["Results"]
        if not r["Pass"]
    ]
    ran = {(r["RuleId"], report_of(r["ItemPath"])) for r in results["Results"]}
    missing = [
        f"{rule} on {report}"
        for rule in rule_ids
        for report in reports
        if (rule, report) not in ran
    ]
    return findings, missing


def docker_command(source: Path, output: Path) -> list[str]:
    return [
        "docker", "run", "--rm",
        "-v", f"{source}:/src:ro",
        "-v", f"{output}:/out",
        IMAGE,
        "-fabricitem", "/src",
        "-rules", f"/src/{RULES.name}",
        "-formats", "JSON",
        "-verbose", "true",
        "-output", "/out",
    ]  # fmt: skip


def annotation(finding: Finding) -> str:
    level = "error" if finding.error else "warning"
    return f"::{level} file={finding.file}::{finding.rule_name}: {json.dumps(finding.actual)}"


def main() -> int:
    rules = json.loads(RULES.read_text(encoding="utf-8"))
    reports = report_folders(HERE)
    with tempfile.TemporaryDirectory() as tmp:
        # The image runs as a non-root user; on Linux it can write the results only to a folder
        # that others may write to (Docker Desktop on Windows does not check this).
        os.chmod(tmp, 0o777)
        run = subprocess.run(docker_command(HERE, Path(tmp)), capture_output=True, text=True)
        outputs = sorted(Path(tmp).glob("TestRun_*.json"))
        if not outputs:
            print(run.stdout, run.stderr, sep="\n")
            print(f"Fab Inspector wrote no results (exit code {run.returncode}).")
            return 1
        results = json.loads(outputs[0].read_text(encoding="utf-8-sig"))

    findings, missing = evaluate(results, enabled_rules(rules), reports)
    github = os.environ.get("GITHUB_ACTIONS") == "true"
    for finding in findings:
        print(annotation(finding) if github else f"{'ERROR' if finding.error else 'WARNING'} "
              f"{finding.rule_id} in {finding.file}: {json.dumps(finding.actual)}")  # fmt: skip
    for pair in missing:
        print(f"ERROR rule produced no result: {pair}")
    errors = sum(finding.error for finding in findings)
    print(
        f"Fab Inspector: {len(reports)} reports, {len(rules['rules'])} rules, "
        f"{errors} errors, {len(findings) - errors} warnings, "
        f"{len(missing)} rules without a result."
    )
    return 1 if errors or missing else 0


if __name__ == "__main__":
    sys.exit(main())
