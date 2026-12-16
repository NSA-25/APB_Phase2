# Project C — Procurement and inventory replenishment

This robot checks factory inventory, selects suppliers under departmental
budgets, and submits orders, decisions, notifications and a final report.
All business decisions run in visual UiPath workflows.

## Open and run the robot

Open [SablonFaza2CS/project.json](SablonFaza2CS/project.json) in UiPath Studio
Desktop 2026.0 or newer. This is the university's **C# cross-platform Process**
template. The separate Windows/VB project in the parent folder is a blank process.
Keep the two projects separate. The C# manifest records Studio 26.10.0.0, .NET 10,
UiPath.System.Activities 26.10.0 and UiPath.WebAPI.Activities 2.5.2.
Allow Studio to restore these exact packages when opening the template.

Open [Main.xaml](SablonFaza2CS/Main.xaml). Its only input is the string
`in_BaseUrl`. Supply the URL of an active course or local test run. Keep the
default blank in the saved project. To run from PowerShell in this folder,
use the following commands with the UiPath CLI installed and signed in.

```powershell
$project = (Resolve-Path .\SablonFaza2CS).Path
uip.cmd rpa validate --project-dir "$project" --output json
uip.cmd rpa build "$project" --output json
$baseUrl = Read-Host "Active run URL"
uip.cmd rpa run --project-dir "$project" --file-path Main.xaml --input-arguments "in_BaseUrl=$baseUrl"
```

Only the launch example prompts for the URL. The runner supplies it directly.
Use normal execution so the CLI builds the execution assembly. On this machine
`--skip-build` after a standalone build could not load that assembly.

## How the workflows fit together

1. Main reads the run ID, business date and configuration through HubRequest.
2. LoadBusinessData and ReadArray retrieve inventory, stock, demand, suppliers,
   budgets, FX, orders and offers for non-discontinued items. C-R11 filters
   incoming lines once. Delivery dates belong to individual lines.
3. ProcessItems evaluates A, B and C items in order, sorting each priority by
   ordinal SKU. A fresh `Dictionary<string, decimal>` tracks spending. A
   decision returned by C-R01, C-R03 or C-R05 ends evaluation for that SKU.
   The workflow produces all decisions before the first POST.
4. C-R10 groups approvals by supplier. C-R12 handles confirmed order failures.
   C-R13 saves decisions, C-R14 sends notifications and SubmitReport follows
   the original item order. All writes use SubmitWrite and HubRequest.

### Rule map under SablonFaza2CS/Rules

Each row describes a separate visual workflow. Use named In and Out arguments
with the indicated data, and Invoke Workflow File for each call. JSON records
are JObject, arrays are JArray, dates are DateTime, quantities are integers,
and monetary values are Decimal until serialization.

| Rule | Workflow | Inputs → result |
|---|---|---|
| C-R01 | C_R01_Discontinued.xaml | Item → stop with ITEM_DISCONTINUED if retired |
| C-R02 | C_R02_StockPosition.xaml | SKU, stock, incoming from C-R11 → on hand minus reserved plus incoming |
| C-R03 | C_R03_ReorderPoint.xaml | Item, demand, position → ceiling of demand × reference days plus safety stock, stop only above it |
| C-R04 | C_R04_OrderQuantity.xaml | Item, position, MOQ → larger of need and MOQ rounded up to whole packs |
| C-R05 | C_R05_EligibleOffers.xaml | Offers, quantities, suppliers, date, lead limit → active, valid offers within lead and quantity limits |
| C-R06 | C_R06_OfferPricing.xaml | Offer, quantity, rates, date → applicable price tier, rate and rounded RON total |
| C-R07 | C_R07_SupplierSelection.xaml | Priced offers → minimum cost, then lead time, descending reliability and ordinal supplier ID |
| C-R08 | C_R08_PriceIncrease.xaml | Item, exact selected RON unit price, configured percentage → price violation flag |
| C-R09 | C_R09_BudgetValidation.xaml | Cost center, budget, spent, total, price flag → both reasons in rule order, allocate only on approval |
| C-R10 | C_R10_CreatePurchaseOrders.xaml | Base URL, decisions → one PO per supplier with SKU-sorted lines, updated decisions and PO numbers |
| C-R11 | C_R11_ExistingOrders.xaml | Orders, run ID, horizon date → other-run or null-run open lines through cutoff for C-R02 |
| C-R12 | C_R12_PurchaseOrderFailure.xaml | Confirmed three 500s, affected decisions → PO_CREATION_FAILED with offer details retained, spending unchanged |
| C-R13 | C_R13_RegisterDecisions.xaml | Base URL, final decisions → one acknowledged write per SKU |
| C-R14 | C_R14_Notifications.xaml | Base URL, final decisions and snapshot → supplier confirmations, review and critical risk alerts |

### Precision and restart safety

Use invariant decimal parsing and exact yyyy-MM-dd dates. Round only the total
with `Math.Round(total, 2, MidpointRounding.AwayFromZero)` and format with
`ToString("F2", CultureInfo.InvariantCulture)`. Build each POST once as a JObject,
then use `ToString(Newtonsoft.Json.Formatting.None)`. Check both `out_Failed`
and `out_StatusCode` after every Hub call. Use `out_Json` for JSON responses.

On restart reload everything, exclude current-run POs, reset spent and replay
identical bodies using `{supplier_id}:po`, `{sku}:decision`, `{po_number}:po_created`,
`{sku}:replenishment_review`, `{sku}:stockout_risk` and `report`. Put only
`sku`, `outcome`, `reason_codes` and `po_number` in each report row.

The original HubRequest exposes only the last status. It now counts HTTP 500
responses inside its existing retry branch. A final 500 after a timeout, 503
or another mixed sequence throws before the caller can interpret it as three
500s. The argument list, request activities, retry counts, Retry-After delays,
429 wait policy and RUN_PAUSED handling are unchanged. Retry logs omit the run URL.
Exactly three 500s give a PO failure or a skipped notification. Every other
unrecoverable write, including a 422, stops the robot. No checkpoint is saved.

Course data guarantees RON budgets, EUR or RON offers, at least one usable price
tier, a current or earlier EUR rate, and non-overlapping validity periods for a
supplier's offers on one SKU. Fields for an unselected offer are omitted.

**Helper code total is 0 of 40 lines.** There are zero Invoke Code activities
and zero coded workflows. The Python utilities below run outside UiPath and
provide only test data, execution and assertions.

## Course runner

### Check the setup offline

Open PowerShell in the folder containing this README. Use Python 3.10+.

```powershell
py -3 .\hub.py
```

This checks the supplied runner's Python syntax, three Project C API operations,
the manifest, the two main workflow XML files and the input argument. It makes
no network requests and does not ask for a key or start UiPath.

### Start a live session later

Each command below starts a **separate university run** after you enter your
personal key at the hidden prompt. Choose one command at a time. The launcher
passes `BPA_KEY` and the student guide's `BPA_HUB` address
(`https://apb.majordom.tech`, page 1) to the supplied
[runner](SablonFaza2CS/bpa_runner.py) in a child process. It leaves the
PowerShell environment unchanged. Keep your key out of chat, files, commands
and UiPath. The OpenAPI example address is a placeholder.

```powershell
py -3 .\hub.py --start sandbox
py -3 .\hub.py --start public
py -3 .\hub.py --start restart
```

1. For the first sandbox checkpoint open the original, unchanged
   `Instrumente/SablonFaza2CS` template in Studio. For public and restart
   runs open the implemented [C# project](SablonFaza2CS/project.json).
2. Leave the runner open. Copy its private `BASE_URL` into the default value of
   `Main.xaml` → Data Manager → Arguments → `in_BaseUrl` as a quoted C# string.
   The Hub address and your personal key do not belong in this field.
3. Use Run File on `Main.xaml`. Wait for the robot to finish before pressing
   Enter in PowerShell. For `restart`, the public run pauses after five writes.
   Follow the runner prompts and restart Main on the **same URL** after resume.
4. Compare the runner's ID with `run_id=` in Studio's Output panel and inspect
   the evaluation. Save the public robot output with its ID for submission.
   Remove any private run URLs and secrets before sharing. Clear the temporary
   argument default and save the workflow.

### Direct runner and automated evaluation

For direct commands, supply `BPA_HUB` and `BPA_KEY` privately in the runner
environment. From this folder, use the bundled runner for Project C.

```powershell
$runner = (Resolve-Path .\SablonFaza2CS\bpa_runner.py).Path
py -3 $runner --project C --suite public --manual
```

For automated evaluation, install the UiPath CLI and sign in with `uip login`.
The following PowerShell commands follow the template README. Each launches
the robot. Automated restart testing pauses after five committed writes.

```powershell
$project = (Resolve-Path .\SablonFaza2CS).Path
py -3 $runner --project C --suite public -- uip rpa run --file-path Main.xaml --project-dir "$project" --input-arguments "in_BaseUrl={base_url}"
py -3 $runner --project C --suite public --kill-after-writes 5 --invocations 2 --stop-command "uip rpa execution cancel --project-dir '$project'" -- uip rpa run --file-path Main.xaml --project-dir "$project" --input-arguments "in_BaseUrl={base_url}"
```

## Offline testing

The files in [tests](tests/) are independent test utilities outside the robot.
They serve fixed synthetic records and compare requests with hand-calculated
expectations. They perform no procurement calculations for UiPath and need
only the Python standard library.

```powershell
python -B -m unittest discover -s tests -v
python -B tests/run_local.py normal variation lost-response po-failure notification-failure ambiguous validation
python -B tests/run_local.py pause-po pause-decisions pause-notifications mixed-notification timeout
python -B tests/mock_hub.py normal
```

The first command checks the test double. The next two launch the actual robot
through the CLI with temporary loopback endpoints and check both request data and
exit status. The last command starts the standalone mock server for manual testing.
Supply the printed URL to a separate
robot execution. Use the same URL again to check replay, then press Ctrl+C
in the test server to verify the requests. Restart the server for each mode.

| Mode | Expected behavior |
|---|---|
| normal | Seven decisions, one two-line PO, six notifications, one report |
| lost-response | Recover the committed PO after 503 and 429 with identical body and key |
| po-failure | Three 500s with an intervening 429, two PO failure reviews, no supplier confirmation |
| notification-failure | Skip the failed confirmation after three 500s and submit the report |
| ambiguous | Stop unsuccessfully after 503/500/500. A second execution recovers the committed PO |
| validation | Stop unsuccessfully after one 422 |
| variation | Changed date, budget, horizon, percentage, FX rate and two successful suppliers |
| pause-po, pause-decisions, pause-notifications | Interrupt after 1, 5 or 10 writes and recover on the same URL |
| mixed-notification | A 503 followed by two 500s must stop the run and replay safely |
| timeout | Withhold the first PO response for 12 seconds, then return two 500s and test recovery |

The server checks requests. Verify exit codes and log messages separately.
It expects this project's replay strategy, including identical request bytes.
It does not replace the university sandbox or public suite.

### Verified so far

Ten test-server self-tests passed on Python 3.12.14, including loopback HTTP,
duplicate detection, four restart points and invalid report ordering. All 33
expected POST payloads across the two outcome sets passed schema validation
against the supplied Project C OpenAPI 1.2.1 document. Runner help confirmed
the documented restart flags.

All 21 workflows passed UiPath validation. The project build succeeded with
one ST-USG-034 warning about an unset Automation Hub URL. The tenant governance
lookup also reported HTTP 404. Neither prevented local execution.

The starter passed a local context/config smoke test. The implemented robot
passed all 12 local scenarios in the table, including an actual client timeout,
a mixed notification failure and the three pause scenarios. The local suite
made 19 robot starts. Seven intentionally ended with nonzero status, as required
for ambiguous responses, HTTP 422 and paused runs. See the [local test log](tests/local-execution.log)
for the synthetic run IDs, decisions, retry outcomes and scenario verdicts.
The original C# template passed the [university sandbox connection checkpoint](tests/sandbox-template-checkpoint.log)
on 2026-12-16. The manual runner and UiPath both reported run ID
`run_1609d3cdc59181d1`. The template retrieved context and configuration and
exited successfully. The sandbox scored 0/12 because the starter submits no
business results.

The completed C# robot earned **12/12** on the university public suite on
2026-12-16. The [public execution log and runner report](tests/public-run_17cd35e18e054ea3.log)
record `run_id=run_17cd35e18e054ea3`. The Hub accepted 44 decisions and the
final report. The repeated HTTP 500 responses for one purchase order are
expected in C-P12, which passed.

The [university restart test](tests/restart-run_7d2248d30051d039-report.log)
also earned **12/12** on 2026-12-16. The Hub paused after five committed writes.
The [first execution](tests/restart-run_7d2248d30051d039-first.log) stopped
with `RUN_PAUSED` and exit code 1. The [second execution](tests/restart-run_7d2248d30051d039-resumed.log)
used the same run ID and returned the same five purchase order numbers before
finishing with exit code 0. The Hub recorded 94 committed writes, matching
17 distinct orders, 44 decisions, 32 notifications and one final report.
No submission or change-request tag has been created.

The offline launcher check passed with the Windows Python 3.13.5 launcher.
With the runner's network calls replaced by simulated responses, the sandbox,
public and restart modes selected Project C and completed the expected sequence.
An empty key was rejected before starting the runner.
