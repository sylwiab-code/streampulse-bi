# Business Questions for the StreamPulse Reports

The questions each report page answers, and the visual that answers each one. The owner decided the list on 2026-12-02 ([ADR-012](../adr/012-power-bi-reports.md)). The Phase 6 Definition of Done is that every question here is answered; `tests/powerbi/test_report_conventions.py` checks that every visual named in the **Visual** column exists (`page/visual`, as in the PBIR folders).

The questions use only the KPI definitions in [ADR-002](../adr/002-logic-split-between-dbt-and-power-bi.md) and the measures and fields of the semantic model ([ADR-011](../adr/011-power-bi-semantic-model.md), [`semantic/powerbi/`](../../semantic/powerbi/README.md)).

## Rules That Apply to Every Page

- **Period:** pages open on the last complete calendar month. Trend charts show the last 24 complete months and ignore the period slicer.
- **Snapshot KPIs** (Active Subscribers, Trialists, MRR, ARR, ARPU) show the last day of the selected period, capped at the last loaded day.
- **Monthly KPIs** (churn, trial conversion, cohort retention, CAC) exist per month; a longer period sums the components and recomputes the ratio.
- **Comparisons** (PY, YoY, YoY %) come from the `Time Intelligence` calculation group.
- **Currencies:** EUR everywhere; local-currency measures show a value only when one currency is selected.
- **Security:** a `Market` user sees only their own markets (RLS); a `Content Analyst` uses the Content report, which has no financial measures (OLS).
- **Known limits:** the churn rate is not meaningful in the launch month (November 2024); open trials lower the latest months' conversion rate; `Viewing Sessions` keeps two years, so from 2027-01-01 the 2024 sessions drop out and watch hours against 2024 are blank.

## StreamPulse Executive

### 1. Executive Overview

Headline KPIs for management, across all markets.

| ID | Question | Answered with | Visual | Notes |
|---|---|---|---|---|
| EX-01 | How many paid subscribers do we have, and how does that compare with the same point last year? | Active Subscribers; Time Intelligence Current, PY, YoY % | `executive_overview/kpi_cards`, `executive_overview/market_scorecard` | Trials are counted separately (EX-05) |
| EX-02 | What are MRR and ARR in EUR, and how have they changed year over year? | MRR (EUR), ARR (EUR); PY, YoY % | `executive_overview/kpi_cards`, `executive_overview/market_scorecard`, `executive_overview/mrr_trend` | |
| EX-03 | What moved MRR in the month: new, reactivation, expansion, contraction, churn, or exchange rates? | MRR Change (EUR) by Movement Type | `executive_overview/mrr_bridge`, `mrr_month_tooltip/tooltip_movements` | All movement types together, including fx_effect, equal closing minus opening MRR |
| EX-04 | Is ARPU rising or falling? | ARPU (EUR); ARPU by month in the KPI explorer | `executive_overview/kpi_cards`, `executive_overview/kpi_explorer` | MRR / active subscribers at the end of the period |
| EX-05 | How many people are in a free trial, and what share of trials convert to paid? | Trialists, Trial Conversion Rate | `executive_overview/kpi_cards` | |
| EX-06 | What is the monthly churn rate? | Monthly Churn Rate; by month in the KPI explorer | `executive_overview/kpi_cards`, `executive_overview/kpi_explorer` | Details on Churn and Payments |
| EX-07 | Which markets contribute most to subscribers and MRR? | Active Subscribers, MRR (EUR) by Market | `executive_overview/market_scorecard` | Drill through to Market Deep Dive |
| EX-08 | How does a selected KPI develop over time for a selected dimension? | KPI Selector (Active Subscribers, MRR, ARPU, churn rate, trial conversion, watch hours) by Dimension Selector (Market, Plan, Tier, Billing Period, Acquisition Channel) | `executive_overview/kpi_explorer` | A KPI and a dimension that are not related show one value for all members (for example churn rate by Plan) |

### 2. Subscriptions and Trials

Where subscribers and MRR come from: trials, MRR movements, and the plan mix.

| ID | Question | Answered with | Visual | Notes |
|---|---|---|---|---|
| SC-03 | How much MRR do we gain and lose per movement type, by market and acquisition channel? | MRR Change (EUR) by Movement Type and Acquisition Channel; market through the slicer | `subscriptions_trials/mrr_movements`, `subscriptions_trials/mrr_change_by_channel` | |
| SC-04 | How many customers had each type of MRR movement? | MRR Movement Customers by Movement Type | `subscriptions_trials/mrr_movements` | |
| SC-07 | How many trials start each month, and how many convert, expire, or are still open? | Trials Started, Trial Conversion Rate; Trials Converted, Trials Expired, Open Trials by trial start month | `subscriptions_trials/kpi_cards`, `subscriptions_trials/trials_by_outcome` | |
| SC-08 | Which acquisition channels and campaigns convert trials best? | Trials Started, Trial Conversion Rate by Acquisition Channel and Campaign | `subscriptions_trials/trial_conversion_by_channel` | Campaigns exist for paid channels only |
| SC-09 | What is the plan mix of our subscribers (tier and billing period)? | Active Subscribers by Tier and Billing Period | `subscriptions_trials/plan_mix` | |

### 3. Churn and Payments

Why subscribers leave: voluntary and involuntary churn, and the failed payments behind involuntary churn.

| ID | Question | Answered with | Visual | Notes |
|---|---|---|---|---|
| SC-01 | How many subscribers churn each month, and how many of them are voluntary and involuntary? | Churned Subscribers, Voluntary Churn, Involuntary Churn | `churn_payments/kpi_cards`, `churn_payments/churn_by_type` | Expired trials are not churn |
| SC-02 | How does the monthly churn rate develop, and how does it differ between markets? | Monthly Churn Rate by month and Market | `churn_payments/churn_rate_by_market` | Churn exists per market and month only |
| SC-05 | What share of payment attempts fail, and for which reasons? | Payment Failure Rate; Failed Payment Attempts by Failure Reason | `churn_payments/kpi_cards`, `churn_payments/failed_by_reason` | Failed payments lead to involuntary churn when retries fail |
| SC-06 | How often do retries recover a failed payment? | Payment Failure Rate by Attempt Number | `churn_payments/failure_by_attempt` | 1 = first attempt, 2-3 = retries |

### 4. Cohorts and Retention

How long customers stay, by the month of their first payment.

| ID | Question | Answered with | Visual | Notes |
|---|---|---|---|---|
| CR-01 | What share of each monthly cohort is still active k months after the first payment (k = 0-24)? | Retention Rate by cohort month and Months Since First Payment | `cohorts_retention/retention_heatmap` | |
| CR-02 | Do newer cohorts retain better or worse than older ones at the same month k? | Retention Rate down one column of the heatmap | `cohorts_retention/retention_heatmap` | Recent cohorts have fewer months of history |
| CR-03 | How large is each cohort? | Cohort Customers by cohort month | `cohorts_retention/cohort_size` | Counted at month 0 |
| CR-04 | What does the average retention curve look like, and how does it differ between markets? | Retention Rate by Months Since First Payment and Market | `cohorts_retention/retention_curve` | Weighted by cohort size; later months k rest on fewer, older cohorts |

### 5. Market Deep Dive

One market at a time, in its own currency, for market teams (row-level security shows a `Market` user only their markets).

| ID | Question | Answered with | Visual | Notes |
|---|---|---|---|---|
| MD-01 | How are subscribers, MRR, and ARPU developing in my market, in local currency and EUR? | Active Subscribers, MRR (Local Currency), MRR (EUR), ARPU (EUR) | `market_deep_dive/kpi_cards`, `market_deep_dive/mrr_local_trend`, `market_deep_dive/subscribers_trend`, `market_deep_dive/arpu_trend` | Local currency needs one market selected |
| MD-02 | How much of the EUR MRR change comes from exchange rates? | MRR Change (EUR) of the fx_effect movement by month | `market_deep_dive/fx_effect` | fx_effect is 0 in local currency |
| MD-03 | How much do we spend per paid channel, and what does a new paying customer cost? | Marketing Spend (EUR), New Paying Customers, CAC (EUR) by Acquisition Channel | `market_deep_dive/acquisition_by_channel` | Paid channels only |
| MD-04 | Is customer lifetime value high enough for the acquisition cost? | LTV (EUR), LTV to CAC | `market_deep_dive/kpi_cards`, `market_deep_dive/acquisition_by_channel` | LTV uses the market's ARPU and churn rate and does not change with the channel |

## StreamPulse Content

### 6. Content Engagement

What subscribers watch. The report uses no financial measures, so the `Content Analyst` role can use all of it.

| ID | Question | Answered with | Visual | Notes |
|---|---|---|---|---|
| CE-01 | How much do subscribers watch each month, and how does that compare with last year? | Watch Hours, Sessions, Viewers; Watch Hours by month, Current and PY | `content_engagement/kpi_cards`, `content_engagement/watch_hours_vs_last_year` | Last year is blank for 2024 from 2027-01-01 |
| CE-02 | Which genres get the most watch hours, absolute and per subscriber? | Watch Hours, Watch Hours per Subscriber, Viewers by Genre | `content_engagement/genres` | Per subscriber = genre hours / all active subscribers |
| CE-03 | Which titles reach the most viewers, and which are watched to the end? | Viewers, Average Completion Rate, Watch Hours by Title | `content_engagement/titles`, `title_detail/selected_title`, `title_detail/title_cards`, `title_detail/watch_hours_by_month`, `title_detail/completion_by_device`, `title_detail/viewers_by_market`, `title_detail/viewers_by_month` | Reach = distinct viewers; viewers do not add up across titles. Drill through to Title Detail |
| CE-04 | Do completion rates differ by content type? | Average Completion Rate by Content Type | `content_engagement/completion_by_type` | |
| CE-05 | On which devices do subscribers watch? | Watch Hours by Device Type, Sessions in the tooltip | `content_engagement/watch_hours_by_device` | |
| CE-06 | How does engagement differ between markets? | Watch Hours per Subscriber by Market, Viewers in the tooltip | `content_engagement/engagement_by_market` | |

## Out of Scope

Decided in ADR-012:

- Questions the model cannot answer were dropped: churn rate or retention by plan or acquisition channel, MRR movements by plan, viewing by time of day, the effect of the price increase, and a market compared with all markets for a `Market` user.
- The repeat-trial flag is not used or shown in the reports.
- German MRR net of VAT (former MD-05) was dropped after the owner's Desktop pass: the `DE MRR Net of VAT (EUR)` measure stays in the model as the example local extension (ADR-002), but no report shows it.
