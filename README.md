# CloudPulse | Multicloud FinOps

Switch between **AWS**, **Google Cloud**, **Azure** and **All clouds**. Review monthly costs, investigate changes and turn workload reviews into a personal savings plan. This edition reads local CSV exports. It has no cloud credentials and makes no infrastructure changes.

| Edition | GitHub branch | Local address |
|---|---|---|
| Multicloud | [feature/cloudpulse-multicloud](https://github.com/jayeshwadile44/finops_project/tree/feature/cloudpulse-multicloud) | http://127.0.0.1:8002 |
| Google Cloud | [feature/cloudpulse-gcp](https://github.com/jayeshwadile44/finops_project/tree/feature/cloudpulse-gcp) | http://127.0.0.1:8001 |
| AWS statement PDFs | [feature/finops-local-demo](https://github.com/jayeshwadile44/finops_project/tree/feature/finops-local-demo) | http://127.0.0.1:8000 |

## 1. Install on Windows

Use Git, Python 3.14 and Node.js 24 with npm. In PowerShell, clone this branch or skip cloning and start in the existing multicloud folder containing run.py.

```powershell
git clone --branch feature/cloudpulse-multicloud --single-branch https://github.com/jayeshwadile44/finops_project.git cloudpulse-multi
Set-Location cloudpulse-multi
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run build
```

For macOS/Linux, use python3, .venv/bin/python and npm. If platform versions differ, install requirements.txt in a clean environment.

## 2. Run the demo

```powershell
.\.venv\Scripts\python.exe run.py --demo
```

Open [the dashboard](http://127.0.0.1:8002/). Keep this terminal running. Press Ctrl+C to stop. You only need step 2 to restart. Change the port with `--port 8082` if required.

### Five-minute walkthrough

1. The initial demo has 12 synthetic months, 21 services and 12 scopes. Before extra imports, net spending is **$225,809.03**. Compare AWS ($93,666.95), Google Cloud ($73,926.70) and Azure ($58,215.38).
2. Select a provider card to switch the entire board. The cards show totals for the date range before workload filters. Switching preserves dates and grouping and clears workload filters. Click the CloudPulse logo to refresh and reset.
3. In **All clouds**, scroll to **Cross-cloud footprint**. Click the Azure / Compute cell to see the underlying services. Families are inferred from service names. Spend comparisons do not establish which provider has the cheapest equivalent machine.
4. Choose **Google Cloud**, November through December 2026, then BigQuery. Open **Usage** to inspect TiB by day. Use **More** to filter by team, service family, SKU and pricing unit. The Scope field represents the source account, project or subscription. Use a provider filter to distinguish repeated scope names.
5. Open **Cost drivers**. Compare changes due to volume, effective rate and credits. Move the reduction slider to estimate savings for one service across the selected period.
6. Switch to **AWS**, then open **Savings plan**. Sort by largest increase. Review a workload, set a reduction percentage, enter a ticket or note and select **Planned**. Click **Save action**. Review the monthly goal, modeled spend and annualized target. Switch back to **All clouds** for the combined plan.
7. In **Reports**, download CSV, JSON, PDF or PowerPoint. Reports follow the selected scope and date filters. Search and sorting inside the table affect only the display. Private action notes are excluded. PDF uses a Latin-1 font. Use CSV or JSON for other scripts.

### Savings assumptions

Workload prompts are rules based on the service name and billed spend. They do not establish idle capacity or guaranteed savings. Check the relevant utilization, commitments, tiers and service-level objectives before making changes.

Actions are private per username and keyed by provider, scope, service, team, SKU, region and unit. Status and target follow the same workload across months. The plan uses the latest selected month's positive-cost workloads. A saved 10% reduction against $500 models $50 per month. Only **Planned** and **In progress** contribute to targets. **Done** records progress without claiming verified savings. Annual projections assume identical monthly spend for 12 months. Save changes before navigating away.

## 3. Import your own billing data

Stop demo mode and run:

```powershell
.\.venv\Scripts\python.exe run.py
```

Visit [Import data](http://127.0.0.1:8002/upload). Use one currency per workspace. Test with either [sample-daily.csv](sample-daily.csv) or [sample-focus.csv](sample-focus.csv). Both represent the same **$470** December 2025 demonstration, so import just one. Use a fresh workspace for real data.

**Input A — normalized daily CSV.** Required header:

```csv
provider,usage_date,project,service,sku,region,team,unit,currency,quantity,cost,credits
```

Use AWS, GCP or Azure as provider. Map the AWS account ID, GCP project ID or Azure subscription ID to project. Use YYYY-MM-DD, signed credits (usually negative), pre-credit cost, a three-letter currency and a numeric usage quantity. Aggregate identical provider/date/scope/service/SKU/region/team/unit combinations before import. Use Unallocated for missing teams. For standard GCP BigQuery exports, adapt [billing_export.sql](billing_export.sql). It selects regular charges only.

**Input B — supported FOCUS CSV subset.** Use a provider's FinOps FOCUS cost export, not arbitrary native billing layouts. Required fields are ProviderName or ServiceProviderName, ChargePeriodStart, BillingCurrency, BilledCost, ServiceName and ChargeCategory. Optional fields include SubAccountId, BillingAccountId, SkuId, ChargeDescription, ConsumedQuantity, ConsumedUnit, RegionId, RegionName and a JSON Tags object with a team key. Use UTF-8 CSV and ISO dates. Provider aliases are in app/focus.py. Rows are attributed to the UTC start day. Category Credit is treated as signed credits. Other rows contribute BilledCost directly. Do not subtract already embedded discounts again. Charges can include taxes, purchases and adjustments. Align cost definitions across exports before comparing. See the [FOCUS specification](https://focus.finops.org/).

Files are limited to 10 MiB and 50,000 source rows. Import complete provider-months, including all intended accounts. Back up runtime/billing before replacing data. Replacement swaps every row for the affected **provider and month**, leaving other providers unchanged. Files with overlapping months are otherwise rejected. This app cannot verify export completeness. There is no automated synchronization, exchange-rate conversion or live resource telemetry.

For a repeatable CLI import:

```powershell
.\.venv\Scripts\python.exe run.py --import-csv "C:\exports\billing.csv"
```

Append `--replace` only when supplying complete replacement provider-months. Refresh the dashboard after importing. Set MULTI_HOME in a local .env file to put a different currency or workspace in a separate directory.

## 4. Understand the calculations

- Net spend equals cost plus signed credits. Quantities are grouped by unit. Equal unit names alone do not make two SKUs equivalent.
- The latest two available selected months drive the comparison. Months may be nonconsecutive. Check coverage warnings before attributing changes to workload behavior.
- For matched positive quantities, volume effect equals quantity change times previous effective pre-credit rate. Rate effect is the remaining gross change. Credit deltas are calculated separately. New and retired workload keys include credits. Unknown units, zero and negative quantities use the other category.
- Changing region, team, SKU or unit can introduce a new key. A missing row can represent an incomplete export rather than a retired service.
- Each provider and the combined view have separate monthly targets stored per browser username. The check uses the latest month within the active filters.

## 5. Profiles, access and privacy

Use the avatar for profile details, photo, appearance and team access. A new workspace starts as an automatic local owner. Before sharing, choose **Team access** and set a unique owner password. There is no email recovery. Assign members provider-qualified scopes such as AWS / storefront. Members can only view rows for granted scopes, even if an identical ID exists on another cloud. Viewers can explore costs and usage. Analysts can also review cost drivers and save plans. Only the owner manages users, imports and full report exports.

SQLite data and login records are stored under runtime/demo or runtime/billing. Keep these folders and any real CSV exports private. The local loopback app has no enterprise SSO, TLS or filesystem isolation. Do not expose the development server publicly.

## 6. Development checks

```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pytest
npm.cmd --prefix frontend run lint
npm.cmd --prefix frontend run build
```

With the API at port 8002, use `npm.cmd --prefix frontend run dev` for live reload on port 5175. Open [API docs](http://127.0.0.1:8002/docs). The frontend uses React, Recharts and Tailwind. FastAPI validates and filters data before aggregation. See app/billing.py, app/focus.py, app/analytics.py and app/optimization.py.
