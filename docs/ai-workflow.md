# AI-Assisted Workflow

Claude Code proposes options and implements; Sylwia Berent decides (see `CLAUDE.md`, section Roles). This document grows with the project: the guardrails are added in Phase 0 and the full workflow description in Phase 10.

## Guardrails

The shared settings in `.claude/settings.json` add two guardrails (ADR-001, D10). Phase 10 extends them.

- **Deny rules:** Claude Code may not read `.env` files or private keys (`*.p8`, `*.pem`, `*.key`). The rules also cover shell file commands such as `cat`.
- **Command guard:** `.claude/hooks/guard_command.py` checks every Bash and PowerShell command before it runs and blocks:
  - data tool commands (dbt, snow, liquibase, uv, python, and others) or environment variables that mention PROD;
  - skipping git hooks with `--no-verify`;
  - force pushes and pushes to `main`;
  - Liquibase changes without an explicit DEV target, and Liquibase `drop-all`.

  Claude sees the reason for a blocked command and asks the user. The tests in `tests/claude_hooks/` run in the `ci-python` workflow.

These guardrails catch mistakes; they are not a security boundary, because string checks can be bypassed. The protection that matters is structural: no PROD credentials on developer machines, Snowflake roles such as `AI_READONLY` (Phase 2), and the ruleset on `main`.

## Rejected or Changed AI Suggestions

Notable suggestions from Claude Code that were rejected or significantly changed, with the reason.

| Date | Phase | AI suggestion | Decision | Reason |
|---|---|---|---|---|
| 2026-11-12 | 0 | Keep the repository private on GitHub Pro and make it public before Phase 7 | Public from day one | Rulesets, environment approvals, and push protection are free on public repositories, and the full history stays visible. See [ADR-001](adr/001-overall-architecture-and-tool-choices.md), D1 |
| 2026-11-12 | 0 | Add an MIT license in the first commit | No license file (all rights reserved) | Owner preference |
| 2026-11-13 | 0 | A separate PR for the blocked-lint demo, a postmortem for the skipped history scan (fixed in #5), and separate approvals for each diff and each merge | One review stop per PR; the demo is a step in the governance PR; no postmortem | The overhead did not match the value for a one-person project |
| 2026-11-18 | 5 | Write TMDL descriptions as a `description:` property, as `CLAUDE.md` said | `///` directly above the object | The TMDL parser rejects the property; `///` is the description syntax. `CLAUDE.md` was reworded. See [ADR-011](adr/011-power-bi-semantic-model.md) |
| 2026-11-19 | 5 | Run the post-refresh DAX checks in Airflow as the service principal | Postponed to Phase 7; the queries are kept and were run by hand | The Execute Queries API does not accept a service principal on a model with RLS |
| 2026-11-19 | 5 | A hidden column `trialists` next to the measure `Trialists` | Column renamed to `daily_trialists`; a test checks name clashes | Power BI names are case-insensitive; Desktop refused to load the model |
| 2026-11-19 | 5 | The Market role also filters `Campaign` by market | Filter and column removed; a test limits the role to Market and its mapping | The filter hid every customer without a campaign (about 41% of sessions). Found by the owner with "View as" |
| 2026-12-02 | 6 | Ask which business question the repeat-trial flag (ADR-002) should answer in the reports | Not used or shown in the reports; dbt and the model unchanged for now | Owner: repeat trials should not be something the system tracks. See [ADR-012](adr/012-power-bi-reports.md) |
| 2026-12-02 | 6 | Subscriptions and Churn as one page with 10 data visuals | Split into Subscriptions and Trials, and Churn and Payments | Owner, after the Desktop pass: too many visuals on one page. See [ADR-012](adr/012-power-bi-reports.md) |
| 2026-12-02 | 6 | A Market Deep Dive chart for German MRR net of VAT (business question MD-05) | Chart removed and MD-05 dropped; the measure stays in the model | Owner, after the Desktop pass |
| 2026-12-02 | 6 | A phone layout for Executive Overview (decision 7 in ADR-012) | No phone layout | Owner, after the Desktop pass |
