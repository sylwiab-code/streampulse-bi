---
status: accepted
date: 2026-12-02
decision-makers: Sylwia Berent
consulted: Claude Code (AI assistant; researched PBIR and Fab Inspector, proposed options and trade-offs, built the reports)
---

# ADR-012: Two PBIR reports by audience, written as text and saved by Power BI Desktop, checked by Fab Inspector in CI

## Context and Problem Statement

Phase 6 builds the reports on the semantic model from [ADR-011](011-power-bi-semantic-model.md): the five PLAN pages (Executive Overview, Subscriptions and Churn, Cohorts and Retention, Content Engagement, Market Deep Dive), a theme, report standards, and automated checks. The reports must answer the questions in [docs/guides/business-questions.md](../guides/business-questions.md). PBIR became generally available and the default report format in 2026, so the report files are reviewable JSON, one file per page and visual.

## Decision Drivers

- The reports answer a written list of business questions, and nothing in them invents a KPI rule.
- The reports respect the model's security: a `Content Analyst` never opens a visual that needs financial columns.
- Report changes are reviewable diffs, checked on each pull request like the model.
- The reports are readable and accessible (WCAG 2.1 contrast, no meaning by colour alone, alt text).
- Little to no new cost or tooling: the workspace is Power BI Pro without a capacity ([ADR-008](008-power-bi-and-fabric-licensing.md)).

## Considered Options

| # | Topic | Chosen | Alternatives |
|---|---|---|---|
| 1 | Report split | Two reports by audience: **StreamPulse Executive** (Executive Overview, Subscriptions and Churn, Cohorts and Retention, Market Deep Dive) and **StreamPulse Content** (Content Engagement). The Phase 5 "Model check" page is removed | One report with five pages; five reports |
| 2 | Authoring | Hybrid: theme, pages, and visuals are written as PBIR text with readable names and positions on a grid; formatting lives in the theme; the owner opens the report in Desktop, adjusts the layout, and saves; Desktop's save is canonical | Desktop only with diff review; hand-written PBIR only |
| 3 | Theme | Custom theme `StreamPulse.json` in `RegisteredResources`, light canvas only | A built-in theme with small overrides |
| 4 | Language | English report text; field and measure names come from the model's `pl-PL` translations in the service | Translated titles through `USERCULTURE()` label measures; a separate Polish report |
| 5 | Navigation | Drillthrough Market → Market Deep Dive and Title → Title Detail; one report-page tooltip (the month's MRR movements) on the MRR trend; modern tooltips on; no bookmarks | Bookmarks for view switching; no drillthrough |
| 6 | Report checks | Fab Inspector (formerly PBI Inspector V2) through its Docker image pinned by digest, with project rules in `semantic/powerbi/inspector-rules.json`, in a new workflow `ci-semantic.yml` as a normal check, not a required one in the ruleset; offline pytest checks next to it | Release zip pinned by SHA-256 (needs the .NET 10 runtime); pytest only; local only until Phase 7 |
| 7 | Mobile and accessibility | No phone layout: every page opens in its desktop layout on phones (changed after the Desktop pass, see below); accessibility checklist in the standard, alt text and theme-only colours checked by Fab Inspector, theme contrast checked by pytest, one keyboard and screen-reader walkthrough per report before merge | Phone layout for Executive Overview (decided first); phone layout for all pages; checklist only |

The business questions were decided in the same round:

- **Default period:** the last complete month.
- **Trial conversion:** on page 2, Subscriptions and Churn.
- **Repeat-trial flag:** not used or shown in the reports. dbt and the model are not changed in Phase 6.
- **Questions the model cannot answer** (churn or retention by plan or channel, MRR movements by plan, viewing by time of day, the price increase, a market against all markets for a `Market` user): dropped.

## Decision Outcome

All options marked "Chosen" above, decided together on 2026-12-02.

**Reports.** Both reports bind to `../StreamPulse.SemanticModel` by path and open through their own `.pbip` file. The Executive report keeps the Phase 5 report's logical id.

| Report | Pages | Audience |
|---|---|---|
| StreamPulse Executive | Executive Overview, Subscriptions and Trials, Churn and Payments, Cohorts and Retention, Market Deep Dive (also a drillthrough target), MRR Month (tooltip, hidden) | Management (`Global`) and market teams (`Market`) |
| StreamPulse Content | Content Engagement, Title Detail (drillthrough, hidden) | Content team (`Content Analyst`, `Global`) |

**Period.** "Last complete month" is a relative date slicer on `'Date'[Date]` set to the last calendar month, so the default moves with the calendar without a model change. Cards, breakdowns, and the MRR bridge follow the slicer. Trend visuals ignore it (visual interactions set to no filter) and show the last 24 complete months through a visual-level relative date filter, which also leaves out the launch month and the partial current month. The slicer is relative to today, not to the last loaded day: if a load is late, the last month shows the data loaded so far, and the snapshot KPIs show the last loaded day.

**Theme.** Six categorical colours, validated for colour-vision deficiency (worst adjacent ΔE 13.7) and at least 3:1 against the white visual background; blue and orange for gains and losses (never green and red); a one-hue blue gradient for the cohort heatmap; Segoe UI; no shadows; markers on lines. The values and the rules are in [docs/standards/report-design.md](../standards/report-design.md).

**Update after the owner's Desktop pass (2026-12-02).** The PLAN page Subscriptions and Churn had too many visuals, so the owner split it into two pages: **Subscriptions and Trials** (trial conversion, MRR movements, plan mix; it stays page 2, as decided for trial conversion) and **Churn and Payments** (churn by type and market, failed payments). The business question IDs are unchanged. The header band of every page is 80 px high, from the owner's layout. On Market Deep Dive the owner removed the DE net-of-VAT chart, so the question on German MRR net of VAT (MD-05) was dropped; the measure stays in the model. The owner also decided not to build a phone layout.

### Consequences

- Good, because a `Content Analyst` only gets a report that works under their object-level security, and every drillthrough stays inside one report.
- Good, because the visual files stay small and readable: formatting comes from the theme, and names say what a page or visual is.
- Good, because the report rules run on every pull request on a Linux runner, unlike BPA.
- Bad, because the theme file exists in both reports; a test keeps the two copies identical.
- Bad, because every text edit needs a Desktop round trip (open, check, save), and Desktop may add properties on save.
- Bad, because Polish viewers see Polish field names next to English titles, and translations can only be checked in the service (`?language=pl-PL`), not in Desktop.
- Bad, because Fab Inspector is a community project that Microsoft does not support, and its image (about 940 MB) comes from a third-party registry that publishes only the tag `latest`; the digest is the version pin, so updates are manual.
- Bad, because phone users see the desktop layout scaled down; a phone layout can only be built in Desktop (`mobileState.json` does not support external editing).

### Confirmation

- `ci-semantic.yml` runs `semantic/powerbi/run_inspector.py`: Fab Inspector with the 15 rules in `inspector-rules.json` (alt text, titles, tab order, theme colours, page size, hidden tooltip and drillthrough pages, overlaps, drop shadows, visual and field counts). Fab Inspector's exit code depends on the output format, so the script reads its JSON results and also fails when an enabled rule produced no result for a report. Each rule was shown to fail on a deliberately broken copy of the report.
- `tests/powerbi/test_report_conventions.py` in the `pytest` job: every field exists in the model and is visible, filter values of calculation items and field parameters exist, names match their folders, the Content report uses no measure that reads a secured column, trend visuals ignore the period slicer, the theme copies are identical and meet the contrast targets, no colours outside the theme, and every business question names a visual that exists (and every data visual answers one). `tests/powerbi/test_run_inspector.py` tests the script.
- The owner's Desktop pass and the accessibility walkthrough before merge (pull request description).

## More Information

- [docs/standards/report-design.md](../standards/report-design.md): layout grid, colours, number formats, naming, accessibility, and the authoring workflow.
- [docs/guides/business-questions.md](../guides/business-questions.md): the questions and the visuals that answer them.
- Microsoft Learn: [Power BI Desktop project report folder](https://learn.microsoft.com/power-bi/developer/projects/projects-report), [external editing](https://learn.microsoft.com/power-bi/developer/projects/projects-external-editing), [report themes](https://learn.microsoft.com/power-bi/create-reports/desktop-report-themes), [accessibility](https://learn.microsoft.com/power-bi/create-reports/desktop-accessibility-creating-reports), [multiple-language reports](https://learn.microsoft.com/power-bi/guidance/multiple-language-locale).
- Schemas: [report definition](https://github.com/microsoft/json-schemas/tree/main/fabric/item/report/definition), [report theme](https://github.com/microsoft/powerbi-desktop-samples/tree/main/Report%20Theme%20JSON%20Schema). Power BI Desktop 2.159 (October 2026) writes `visualContainer` schema 2.14.0, which was not yet published; text edits use the newest published version and Desktop upgrades it on save.
- [Fab Inspector](https://github.com/NatVanG/fab-inspector) (MIT).
