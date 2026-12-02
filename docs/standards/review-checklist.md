# Review Checklist

Use this list when reviewing a pull request, in addition to the checklist in the PR template. Not every item applies to every PR. Conventions are in [CLAUDE.md](../../CLAUDE.md).

## Every PR

- One logical change; the title is a Conventional Commit and reads well as the squash commit message.
- The description explains what, why, and how it was tested.
- No secrets, keys, tokens, or real personal data in code, docs, logs, or test fixtures.
- Nothing runs against PROD outside the CD workflow.
- Docs and ADRs are updated in the same PR; no unused boilerplate is added.

## Python

- Type hints, small modules, and pytest tests for new behavior.
- New dependencies were agreed before they were added.

## SQL and dbt

- The model name follows the layer prefix; one model per file, CTE style ([dbt.md](dbt.md), [naming.md](naming.md)).
- Column names are not SQL keywords (`date`, `value`, `name`, `type`, ...): descriptive, suffixed names; no quoted identifiers.
- The YAML entry has a description; primary keys are tested for unique and not_null.
- Marts have contracts; KPI models carry `meta` (owner, definition, grain, formula, scope).
- Business rules come from an agreed definition, not from assumptions.

## Database changes (Liquibase)

- One logical change per changeset, with a rollback where possible.
- The `updateSQL` preview was reviewed.
- Changes that drop objects were agreed before they were made.

## CI and automation

- Actions are pinned to commit SHAs; permissions are as narrow as possible.
- Untrusted input (PR titles, branch names) reaches scripts only through environment variables.
- Airflow DAGs only orchestrate; tasks are idempotent.

## Power BI

- Measures have business names, display folders, descriptions, and format strings ([semantic-model.md](semantic-model.md)).
- BPA is clean, or the exception is documented in the standard.
- RLS changes were tested with "View as" for a mapped user, an unmapped user, and a user with several markets, against Snowflake numbers.
- The Snowflake host in `expressions.tmdl` is the placeholder.
- Report changes follow [report-design.md](report-design.md): saved once by Power BI Desktop, Fab Inspector clean, every new visual answers a question in [business-questions.md](../guides/business-questions.md).
- The accessibility walkthrough ([report-accessibility-check.md](../guides/report-accessibility-check.md)) was done for changed report pages.
- Screenshots are attached for report changes.
