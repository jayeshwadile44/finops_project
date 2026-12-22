# CloudPulse | AWS statement dashboard

Review monthly AWS costs, compare services and download management reports on your own computer. The demo creates fictional PDF statements and processes them with the same parser as real bills. No AWS credentials or cloud connection are needed.

## 1. Get the code

Use Git, Python 3.14 and Node.js 24 with npm. These are the versions used for the Windows walkthrough. Run the commands in PowerShell. If you already have this checkout, skip cloning and open the folder containing `run.py`.

```powershell
git clone --branch feature/finops-local-demo --single-branch https://github.com/jayeshwadile44/finops_project.git
Set-Location finops_project
```

The branch command applies once the feature branch is published. If this version has since been merged into the default branch, omit `--branch feature/finops-local-demo --single-branch`.

```powershell
python --version
node --version
npm.cmd --version
```

## 2. Install and build once

Run from the repository root. Installation requires internet access. Using the virtual environment executable directly avoids PowerShell activation policy changes.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run build
```

On macOS or Linux use `python3 -m venv .venv`, replace `.\.venv\Scripts\python.exe` with `.venv/bin/python` and use `npm` instead of `npm.cmd`. The lock file captures the Windows environment. Use `requirements.txt` if a platform needs a separate dependency resolution.

## 3. Launch the demo

```powershell
.\.venv\Scripts\python.exe run.py --demo
```

Wait for the Uvicorn startup message. Leave that terminal running and open [the dashboard](http://127.0.0.1:8000/) in your browser. FastAPI serves both the React build and the API. No second server is required.

To launch the browser from a second PowerShell window:

```powershell
Start-Process 'http://127.0.0.1:8000/'
```

Stop the server with **Ctrl+C** in its terminal. On subsequent visits repeat only step 3. To change ports use `run.py --demo --port 8080` and open http://127.0.0.1:8080/.

## 4. Try the dashboard

1. Select **2026-03** on the Dashboard. You should see **$381.00**, **Rs 32,385.00** and a **$66.00** increase from February. Compare January and February using the period selector.
2. Enter **350** in Monthly budget. March shows **$31.00 over budget**. The same monthly limit is stored in this browser for this site. Clear the field to remove it.
3. Open **Analysis**. Check EC2 at $180.00 and the other four service charges.
4. Open **Recommendations** for the EC2 review checklist. Suggestions are rule-based and require verification against actual resource metrics.
5. Open **Reports** and download a management PDF, PowerPoint deck, Markdown file or JSON. All four are generated during processing.
6. Open **Settings** to switch between dark blue, slate and light mode.
7. Choose **Upload Bill** and select the generated file `runtime\samples\demo-2026-04.pdf` from this project. Confirm **2026-04**, then click **Analyze AWS Statement**. The dashboard returns with **$362.00**, a $19 decrease. The sample stays on disk between runs. Repeating the same upload is deliberately blocked.

To locate the sample from a second terminal in the project root:

```powershell
Resolve-Path .\runtime\samples\demo-2026-04.pdf
```

### Profile and appearance

Click **CloudPulse** in the sidebar to reload reports and return to the latest dashboard. Open the **CP** avatar to switch dark/light mode or choose **My profile**. Upload a JPEG, PNG or WebP up to 2 MiB and 16 megapixels. Save changes to update the avatar, contact details, organization, cost center, bio and social links. The avatar shows initials or your photo after saving.

GitHub Preview sends only the username you enter to the public GitHub API from your browser. Review the result, choose to fill blank fields, then save. The other networks are manual links. Links do not verify ownership or grant account access.

### Give someone access to specific services

1. Each new workspace opens as the local owner until you set a password. Before sharing, choose **CP > Team access**. Set a unique owner password of at least 12 characters. Keep it safe. There is no email recovery.
2. Add a username starting with a lowercase letter or digit and set an initial password. Choose a role and at least one service from existing reports. Select **Create account**. No email is sent.
3. Open a private browser window at the same address and sign in as the member. Change the initial password under My profile. Use the avatar to sign out. Sessions expire after eight hours.
4. Owners can edit permissions or remove a member, which deletes the local profile and invalidates their sessions. Changes are checked on each API request. Open pages check permissions every 15 seconds.

| Role | Access |
|---|---|
| Owner | All reports, uploads, exports and account management |
| Analyst | Assigned service costs, trends and scoped recommendations |
| Viewer | Assigned service costs and trends |

Permissions apply to all periods containing the chosen service names. Restricted views recalculate totals and percentages and estimate INR from the statement rate. They exclude full-invoice observations and downloads. Profile information and password hashes live in the output directory's private .accounts.sqlite3 file. Keep this file with your workspace and protect it. A fresh output directory starts with a fresh owner. Themes and budgets are browser preferences keyed by username.

## 5. Use your own bills

Stop the demo first. Run without the demo flag to open a separate workspace. For an optional local password, copy the example once, set a unique value for FINOPS_PASSWORD in .env and restart. The username is **finops**. An empty password disables the prompt.

```powershell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
notepad .env
.\.venv\Scripts\python.exe run.py
```

Open [Upload Bill](http://127.0.0.1:8000/upload). Upload the oldest statement first, then continue chronologically. A filename such as `aws-2025-12.pdf` fills in the month. You can also enter it manually. The billing period must match the document.

- Use one account and one statement per month in each workspace. Use separate INPUT_DIR and OUTPUT_DIR folders for a different account.
- Supported input is an English, text-based full-month AWS statement with USD totals, INR equivalent, conversion rate and a Detail section with Charges and GST. Maximum 10 MiB and 50 pages. Scans, CSV, credits, other layouts and other currencies may be rejected or require manual review.
- Reports are snapshots. Adding an earlier month later does not rebuild previously exported observations. To correct reports, use fresh input and output directories and process chronologically.
- The app checks the USD service sum and charge breakdown before publishing. Compare the results with your statement before relying on them. Only the final four account digits appear in newly generated reports.
- Real inputs and outputs default to `runtime/input` and `runtime/output`. Demo files use `runtime/demo`. Original PDFs remain sensitive on disk. Keep the project and backups private. Older checkouts may have tracked invoices in Git history.
- This is a local workspace with individual sign-in. Keep it on 127.0.0.1. FINOPS_PASSWORD is an optional additional HTTP Basic gate, separate from workspace sign-in. This local demo does not provide TLS, tenant isolation or protection against direct filesystem access. Do not expose it on a public server.

## 6. Optional batch processing

Place a single PDF per folder, for example `runtime/input/2025-12/bill.pdf`. Pick one command. The CLI skips months with existing reports.

```powershell
.\.venv\Scripts\python.exe -m app.main --process-all
.\.venv\Scripts\python.exe -m app.main --process-latest
.\.venv\Scripts\python.exe -m app.main --process-month 2025-12
```

The parser extracts statement metadata and service costs. The analyzer ranks spend and flags a service exceeding 70% of total cost. The history engine compares earlier published reports and checks changes over 5% overall and 20% per service. Each successful run publishes analysis.json, analysis.md, manager_report.pdf and manager_presentation.pptx together under the month folder.

## 7. Development and checks

```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pytest
npm.cmd --prefix frontend run lint
npm.cmd --prefix frontend run build
```

For React live reload, leave the API on port 8000 and run `npm.cmd --prefix frontend run dev` in another terminal. Visit http://localhost:5173/. Vite proxies /api to the local backend. Rebuild after changing frontend code before using the combined server again.

- [API explorer](http://127.0.0.1:8000/docs) shows the FastAPI routes and request formats.
- [Health](http://127.0.0.1:8000/api/health) shows the running mode.
- [History](http://127.0.0.1:8000/api/history) lists the available monthly totals.
- The browser submits a multipart POST to /api/upload with file, month and analyze=true. A separate upload and /api/process flow is also available.

## Troubleshooting

| Symptom | What to check |
|---|---|
| Browser cannot connect | Keep the server terminal open, check the port and visit /api/health. |
| Empty dashboard | Start with --demo or upload a supported PDF. Demo and personal reports are separate. |
| Missing frontend or stale page | Run the frontend build again, restart the server and refresh the tab. |
| Duplicate month | Check Reports and the input folder. Previously published reports are protected from replacement. |
| PDF rejected | Verify month, selectable text, GST lines, INR totals, file size and page count. |
| Missing Python package | Repeat step 2 using the project virtual environment. |
