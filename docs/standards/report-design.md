# Report Design Standard (PBIR)

Conventions for the Power BI reports in [`semantic/powerbi/`](../../semantic/powerbi/README.md). The decisions behind them are in [ADR-012](../adr/012-power-bi-reports.md); the questions each page answers are in [business-questions.md](../guides/business-questions.md). Items marked **(Inspector)** are checked by Fab Inspector with [`inspector-rules.json`](../../semantic/powerbi/inspector-rules.json) in the `ci-semantic` workflow; items marked **(tested)** by `tests/powerbi/test_report_conventions.py` in the `pytest` job.

## Reports and Pages

| Report | Page (`name`) | Purpose |
|---|---|---|
| StreamPulse Executive | Executive Overview (`executive_overview`) | Headline KPIs, MRR bridge, markets, KPI explorer |
| | Subscriptions and Trials (`subscriptions_trials`) | Trials and trial conversion, MRR movements, plan mix |
| | Churn and Payments (`churn_payments`) | Voluntary and involuntary churn, failed payments and retries |
| | Cohorts and Retention (`cohorts_retention`) | Cohort heatmap, cohort size, retention curve |
| | Market Deep Dive (`market_deep_dive`) | One market in local currency; drillthrough target on Market |
| | MRR Month (`mrr_month_tooltip`, hidden) | Tooltip on the MRR trend: the month's movements |
| StreamPulse Content | Content Engagement (`content_engagement`) | Watch hours, genres, titles, devices, markets |
| | Title Detail (`title_detail`, hidden) | Drillthrough target on Title |

The Content report contains no measure that reads a financial column, so it works for the `Content Analyst` role **(tested)**.

## Layout

- Pages are 1280 x 720, **Fit to page** **(Inspector)**; tooltip pages are 320 x 240, **Actual size**, and hidden **(Inspector)**.
- Grid: 24 px margins and 12 columns of 88 px with 16 px gutters. A visual starts at `x = 24 + 104 * column` and is `104 * span - 16` px wide. Visuals do not overlap **(Inspector)**.

  | Band | y | Height | Content |
  |---|---|---|---|
  | Header | 0 | 80 | Page title text box (6 columns), period slicer and market slicer (3 columns each); on Title Detail, a card with the selected title and the back button |
  | KPI row | 96 | 88 | One card visual with up to 7 values |
  | Row 1 | 200 | 240 | 2 or 3 visuals |
  | Row 2 | 456 | 240 | 2 or 3 visuals |

- At most 12 data visuals per page (slicers, text boxes, and buttons not counted) and 8 fields per visual **(Inspector)**; aim for 4 to 6, so that each visual is wide enough to read. When a page needs more, split it by question, as Subscriptions and Churn was.
- Tab order follows the reading order: top to bottom, left to right **(tested)**. Every visual has one **(Inspector)**. Power BI Desktop tabs from the highest `tabOrder` number down, so in the JSON the first visual has the highest number.

## Colours

The theme is `StaticResources/RegisteredResources/StreamPulse.json`; both reports hold the same copy **(tested)**. Visuals take every colour from the theme: no hex values in `visual.json` **(Inspector, tested)**. The one exception is the cohort heatmap's gradient, whose two ends equal the theme's `minimum` and `maximum`, because Desktop writes gradient colours as literals.

| Role | Colours |
|---|---|
| Categories, in this fixed order | `#2a78d6` blue, `#d9622b` orange, `#bf4a86` magenta, `#a67800` ochre, `#6250d6` violet, `#0f8a62` green |
| Gains and losses (waterfall, `good` / `bad`) | blue `#2a78d6` / orange `#d9622b`; totals gray `#8a8986` |
| Sequential (heatmap) | `#cde2fb` to `#5598e7` |
| Text | `#1f1f1e` primary, `#52514e` secondary |
| Surfaces | `#ffffff` visuals, `#f5f5f4` canvas |

- The category order is the colour-vision safety mechanism: it was chosen with a palette validator (worst adjacent ΔE 13.7 under simulated colour-vision deficiency, 15.1 in normal vision). Do not reorder or add colours without validating again.
- Chart marks reach 3:1 against the white visual background (WCAG 2.1, 1.4.11) and text 4.5:1 against every background it sits on (1.4.3) **(tested)**.
- Gains are blue and losses orange; never green against red.
- Series colours are fixed. Power BI gives series values their colours across the whole report, in the order a viewer meets them, and from the seventh value on it falls back to its default palette, so a value's colour would depend on the pages opened before. A visual that splits by a column (legend) therefore sets each value's colour as a theme colour reference (`ThemeDataColor`, where `ColorId` 2 is the first data colour), in the category order above **(tested)**.
- Colour is never the only signal: series have a legend, lines have markers (theme default), and important values have labels.
- One value axis per chart: no secondary axis. Two measures of different scale go into two visuals.
- Light canvas only; no drop shadows **(Inspector)**, no borders.

## Text and Numbers

- Report text is English (ADR-012). Field and measure names come from the model, so viewers with a Polish browser see the `pl-PL` captions in the service; check them with `?language=pl-PL` in the report URL (Desktop does not show translations).
- Page titles: a text box with the page name (16 pt bold) and one line on what the page covers (10 pt). Visual titles: sentence case, saying what is shown and the unit, for example "MRR (EUR), last 24 complete months". Every chart and table has a title **(Inspector)**; card rows, slicers, text boxes, and buttons carry their own labels.
- Visible page names are meaningful **(Inspector)**; page and visual `name` values are lowercase snake case and equal their folder names **(tested)**. Names of pages, visuals, filters, and page bindings have at most 50 characters, and filter names are unique in a report: Desktop refuses to open a report otherwise, although the published schema does not say so **(tested)**. A visual-level filter is named after its visual, for example `mrr_trend_last_24_months`.
- Number formats come from the measures ([semantic-model.md](semantic-model.md)); visuals do not override them.
- Segoe UI: 12 pt Semibold titles, 20 pt Semibold card values, 10 pt labels (theme text classes). The Market Deep Dive card row uses 16 pt values: it has seven cards, and the local-currency value carries a currency code ("261 tys. PLN"), which does not fit at 20 pt.

## Period and Filters

- Pages open on the **last complete calendar month**: a relative date slicer on `'Date'[Date]` ("last 1 calendar month"), synchronized across the pages of a report. Cards, breakdowns, and the MRR bridge follow it.
- Trend visuals show the **last 24 complete months** through a visual-level relative date filter and ignore the period slicer (interaction "None") **(tested)**.
- The market slicer is a multi-select dropdown, synchronized across pages, except on Market Deep Dive, where it is single-select, so that local-currency values appear.
- Filters on calculation items and field parameters name values that exist in the model **(tested)**. Every field a visual uses exists in the model and is visible **(tested)**.
- No "Show items with no data" **(Inspector)**, no report-level measures (logic stays in the model, ADR-002).

## Navigation

- Drillthrough: Market (from any market visual in the Executive report to Market Deep Dive) and Title (from the titles table to Title Detail). Title Detail does not keep the source page's filters and covers the last 24 complete months; it has a back button. A drillthrough page shows the value it was opened for: the title in a header card on Title Detail, the market in the slicer on Market Deep Dive **(tested)**.
- One report-page tooltip: MRR Month, on the MRR trend of Executive Overview.
- Modern tooltips are on. No bookmarks: the KPI and dimension selectors (field parameters) and the `Time Intelligence` calculation group cover view switching.
- Tooltip and drillthrough pages are hidden; Market Deep Dive is the exception, because it is also a normal page **(Inspector)**.

## Accessibility

Power BI has no built-in accessibility checker. Before a report change is merged (step by step: [report-accessibility-check.md](../guides/report-accessibility-check.md)):

- Every visual except text boxes has alt text that says what it shows (at most 250 characters) **(Inspector)**.
- Contrast, markers, and no colour-only meaning follow from the theme (see Colours).
- Tooltips never carry the only copy of a piece of information.
- Walk through each changed report once with the keyboard and a screen reader (Narrator): `Ctrl+F6` to reach the canvas, `Tab` through the visuals in reading order, `Ctrl+Right Arrow` into a visual, `Alt+Shift+F11` to show a visual as a table. Check Windows high-contrast mode too. Record the walkthrough in the pull request.

## Mobile

There is no phone layout (ADR-012): every page opens in its desktop layout on phones and tablets. A phone layout added later has to be built in Desktop (**View** > **Mobile layout**), because `mobileState.json` does not support external editing.

## Authoring Workflow

Reports are written as PBIR text and saved once by Power BI Desktop, whose save is canonical (ADR-012).

1. Close Desktop. Edit the JSON: readable names, positions on the grid, formatting only in the theme.
2. Run `uv run pytest tests/powerbi` and `uv run python semantic/powerbi/run_inspector.py` (Docker).
3. Run `uv run python semantic/powerbi/connection.py set`, open the report's `.pbip` in Desktop, check every changed page, adjust the layout, and save. Close Desktop.
4. Review the diff Desktop made, keep what was intended, and run the checks again.
5. Save with the first page active: the service opens a report on the page that was active when it was saved **(tested)**.

Notes:

- If you change files while Desktop has the project open, close it **without saving**, or it overwrites them.
- Desktop writes the newest `visualContainer` schema version, which can be newer than the published one; text edits use the newest published version and Desktop upgrades it on save.
- Desktop may add a copy of its base theme under `StaticResources/SharedResources/BaseThemes`; keep it.
- Desktop may add Q&A linguistic metadata to `cultures/en-US.tmdl` (thousands of lines); the project does not use Q&A, so restore that file before committing.
- Desktop writes theme values it already has (for example the white background) as literal colours when a visual's formatting is reset; remove them, so that the theme stays the only source of colours.
- After renaming a page or visual folder, restart Desktop.
- A new visual needs a row in [business-questions.md](../guides/business-questions.md): every data visual answers a question **(tested)**.

## Accepted Exceptions

| Object | Rule | Reason |
|---|---|---|
| Market Deep Dive | Drillthrough pages are hidden | A normal page that is also the Market drillthrough target |
| `cohorts_retention/retention_heatmap` | No hex colours in visuals | Desktop writes gradient colours as literals; they equal the theme's `minimum` and `maximum` |
| `executive_overview/kpi_explorer` | Series colours are fixed | Its breakdown follows the Dimension selector (a field parameter), so Power BI assigns the colours. Markets get the same colours as elsewhere, because they are the first values met; with Acquisition Channel (seven values), the seventh line takes a colour from Power BI's default palette |
