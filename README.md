# CloudPulse | Multicloud FinOps

Upload monthly cloud bills, see where the money goes, plan savings and hand out reports. It runs on your own computer and never connects to your cloud account.

## Run it (Windows PowerShell)

```powershell
git clone --branch multicloud --single-branch https://github.com/jayeshwadile44/finops_project.git
Set-Location finops_project

python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run build

.\.venv\Scripts\python.exe run.py --demo
```

Open http://127.0.0.1:8002/ and stop with Ctrl+C. Leave out `--demo` to use your own bills. Demo data is fictional and kept apart from real data.

On macOS or Linux use `.venv/bin/python` and `npm`.

## Use it

1. **Upload bills.** Drop several months at once. To try it in the demo, upload the three December 2026 files from `runtime/demo/samples`.
2. **Overview.** This month, the last 3, 6 or 12 months, next month estimate, budget line and unusual increases. Pick the month and window at the top right of the filter bar.
3. **Cost explorer** and **Bill history.** Break costs down by account, service, team and region, and compare months in the heatmap.
4. **Action plan.** Each item says what the issue is, how to reduce it, a command to start with and how to verify. Set status, owner, due date and target.
5. **Reports.** Management PowerPoint (6-month review) and technical Excel workbook. PDF, CSV and JSON are also available.
6. **Light or dark.** The button at the top right of every page.

| Cloud | What to upload |
|---|---|
| AWS | Monthly bill **PDF** (Billing and Cost Management → Bills). A Cost Explorer CSV grouped by service also works. |
| Google Cloud | **Cost table CSV** (Billing → Cost table → pick the invoice month → Download CSV), or the output of `billing_export.sql` run on a BigQuery billing export. |
| Azure | **Cost and usage details CSV** from Cost Management. |
| Any | A FOCUS CSV. |

Each file is limited to 25 MB and one workspace holds one currency. Uploading a month twice is refused unless you tick **Replace existing months**.

## Team access

The app opens without a login until you set a password under your avatar → Profile. After that, **Team access** lets you add viewers (costs only) and analysts (costs and action plan), limited to the projects you choose.

## Know the limits

- Savings are planning ranges from rules applied to billed cost. Check real utilisation before changing anything.
- The next month estimate is a straight line through past months, not a promise.
- Google Cloud and Azure parsers follow the published column names but were tested with sample files, not real exports.
- It is a local, single-workspace tool. Do not expose it to a network.

## Code

`app/importers.py` reads the files, `app/analytics.py` builds the figures, `app/advisor.py` holds the optimisation rules, `app/reports.py` writes the reports and `frontend/src` is the React interface. `app/edition.py` is the only file that differs between the AWS, Google Cloud and multicloud branches.

```powershell
.\.venv\Scripts\python.exe -m pytest
```
