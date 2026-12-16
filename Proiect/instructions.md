# PROJECT C — PHASE 2
# UiPath Implementation and Development Instructions

## 1. Your role

Act as my software development assistant and help me implement Project C — Procurement and Inventory Management.

The functional requirements are provided separately in the Project Specification.

This document defines the mandatory technical approach for implementing those requirements during Phase 2.

Inspect the existing repository, project files, templates and documentation before making changes.

Help me implement the actual UiPath project, not merely describe how it could be implemented.

The resulting project must be understandable, maintainable and suitable for university evaluation.

## 2. Mandatory technology

This project must be implemented as a classical UiPath RPA robot.

Use:

- UiPath Studio Desktop 2026.0 or newer.
- UiPath Process project type.
- Cross-platform project compatibility.
- XAML workflows.
- Standard UiPath activities.
- The provided university Phase 2 template.

The development environment requires Windows 10 or Windows 11 x64. ARM is not supported by the project instructions.

The student must use their own UiPath Community organization and Git repository.

Phase 2 is deterministic and rule-based.

Do not implement an AI agent, an LLM-based decision engine or a model that interprets the business rules at runtime.

AI tools such as Codex may be used to develop the robot, but AI must not participate in the robot's business decisions.

## 3. Starting template

The university provides two templates:

- Instrumente/SablonFaza2 — Visual Basic.
- Instrumente/SablonFaza2CS — C#.

Inspect the existing repository to identify which template and expression language are being used.

If the repository already contains a UiPath project, preserve its language and compatibility settings.

If no template has been initialized, identify the available university templates and explain what is needed before proceeding.

Do not change the project's expression language after creation.

The template contains:

- project.json
- Main.xaml
- HubRequest.xaml
- Supporting documentation and configuration.

Preserve the provided HubRequest.xaml infrastructure.

Read the template README before implementing API calls.

Do not replace the university template with a custom standalone application.

## 4. Mandatory entry point

The main entry point must be:

Main.xaml

It must accept the argument:

- Name: in_BaseUrl
- Direction: In
- Type: String

The automation must be executable by supplying only in_BaseUrl.

The professor will evaluate the project using the UiPath CLI and this argument.

Do not require additional mandatory arguments, interactive inputs, local configuration files, authentication prompts or manual decisions during execution.

Do not hardcode BASE_URL.

Do not commit a temporary sandbox BASE_URL as the default argument value.

## 5. Strict implementation restrictions

The following are prohibited inside the robot:

- UI automation.
- Selectors.
- Click activities.
- Type Into activities.
- Use Application/Browser activities.
- OCR.
- UiPath.UIAutomation.Activities.
- Business rules implemented through Invoke Code.
- Business rules implemented through coded workflows.
- Business rules implemented through Python.
- Invoke PowerShell for business logic.
- Start Process for executing business logic externally.
- Hardcoded business configuration values.
- Computer clock-based business decisions.
- Personal API keys or secrets stored in the repository.

Invoke Code and coded workflows are permitted only for small helper operations.

The combined limit is 40 lines of code across the entire project.

This limit is not 40 lines per workflow or per activity.

Do not bypass the restriction by moving business rules into helper scripts, external executables, libraries or other programming mechanisms.

Implement the business logic visibly using UiPath activities and expressions inside XAML workflows.

Using VB or C# expressions within normal UiPath activities is appropriate. The restriction concerns replacing UiPath workflows with procedural code.

Do not add an external Python, Node.js, C# or web application to perform the actual automation.

## 6. Workflow organization

The university requires one workflow per business rule, with the original rule identifier in the workflow filename.

Create a Rules directory.

Use the following proposed structure, adapting supporting directories to the existing template where necessary:

```text
ProjectC/
├── project.json
├── Main.xaml
├── HubRequest.xaml
├── Rules/
│   ├── C_R01_Discontinued.xaml
│   ├── C_R02_StockPosition.xaml
│   ├── C_R03_ReorderPoint.xaml
│   ├── C_R04_OrderQuantity.xaml
│   ├── C_R05_EligibleOffers.xaml
│   ├── C_R06_OfferPricing.xaml
│   ├── C_R07_SupplierSelection.xaml
│   ├── C_R08_PriceIncrease.xaml
│   ├── C_R09_BudgetValidation.xaml
│   ├── C_R10_CreatePurchaseOrders.xaml
│   ├── C_R11_ExistingOrders.xaml
│   ├── C_R12_PurchaseOrderFailure.xaml
│   ├── C_R13_RegisterDecisions.xaml
│   └── C_R14_Notifications.xaml
├── Workflows/
│   ├── LoadContext.xaml
│   ├── LoadBusinessData.xaml
│   ├── ProcessItems.xaml
│   └── SubmitReport.xaml
├── README.md
└── .gitignore
```

The exact supporting workflow names are suggestions, not university-mandated filenames.

However, every business rule must have a clearly identifiable individual workflow containing its rule ID.

Do not create empty or meaningless rule workflows merely to satisfy the naming requirement.

Each workflow must contain the actual relevant logic.

Main.xaml must orchestrate the application instead of containing every business calculation.

Use Invoke Workflow File activities to communicate between workflows.

Define clear input and output arguments for each workflow.

Keep variables scoped as narrowly as practical.

Use descriptive variable names, argument names, activity display names and annotations.

## 7. Standard UiPath activities

Prefer standard cross-platform activities, including:

- Sequence
- Assign
- Multiple Assign
- If
- Switch
- For Each
- While, when genuinely necessary
- Invoke Workflow File
- Append Item to List
- Log Message
- Try Catch
- Throw

Use only activities compatible with the project's Cross-platform configuration.

Do not assume that activities available in Windows-only projects are available in Cross-platform projects.

Do not introduce unavailable packages or activity types.

When generating or editing XAML directly, use the namespaces, activity types, package versions and serialization conventions already present in the template.

Ensure that generated workflows can be opened and edited visually in UiPath Studio.

## 8. All HTTP requests must use HubRequest.xaml

Every GET and POST request must pass through the provided HubRequest.xaml workflow.

Do not implement a separate HTTP client.

Do not place independent HTTP Request activities elsewhere in the project.

Read the template README and inspect HubRequest.xaml to determine the exact argument names, types and directions.

Do not invent arguments that do not exist in the provided template.

Use Invoke Workflow File to call HubRequest.xaml.

After every API call:

- Check out_StatusCode.
- Check out_Failed.
- Process the response only when appropriate.
- Apply the specific business failure behavior defined in the Project Specification.
- Terminate the robot unsuccessfully for unexpected unrecoverable errors.

out_Failed = True means that the supplied request retry policy has given up.

The provided workflow already implements the common university retry policy.

Preserve that behavior.

## 9. Retry restrictions

Do not add:

- Retry Scope.
- Activity-level retry mechanisms.
- Independent HTTP retry loops around HubRequest.xaml.

These mechanisms can incorrectly count HTTP 429 responses as retry attempts.

The supplied HubRequest.xaml is responsible for retries.

The business workflows must interpret the final request result according to the original project rules.

For purchase order creation, distinguish:

- HTTP 500 on all three attempts.
- A failed attempt sequence containing HTTP 503 or a timeout.
- HTTP 422 validation failures.

Do not classify an ambiguous purchase order failure as PO_CREATION_FAILED.

For notification failures, apply the special skip-and-log behavior only when the required three HTTP 500 responses have occurred.

Inspect the template to determine how retry history and failure categories are exposed.

If the supplied template does not expose enough information to make these distinctions, identify the issue rather than inventing an unsupported interpretation.

Never generate replacement idempotency keys after a failed request.

## 10. JSON handling

Use the Newtonsoft.Json types supported by the template, particularly:

- JObject
- JArray
- JToken

Use out_Json from HubRequest.xaml to access parsed response data.

Preserve decimal values as strings until converting them explicitly to Decimal.

For each POST request:

1. Construct the request body as a JObject.
2. Construct arrays using JArray.
3. Build the body once.
4. Serialize it using:

`body.ToString(Newtonsoft.Json.Formatting.None)`

5. Pass the serialized body to HubRequest.xaml with the correct idempotency key.

The same request must retain the same body and key across retries and restarts.

Do not construct JSON through fragile manual string concatenation.

Ignore unknown input JSON fields.

## 11. Decimal arithmetic

The Hub returns monetary values, exchange rates, demand and supplier performance rates as decimal strings.

Use System.Decimal for all exact numeric calculations.

Parse decimal values using CultureInfo.InvariantCulture.

For Visual Basic, use expressions such as:

```vb
Decimal.Parse(value, System.Globalization.CultureInfo.InvariantCulture)
```

For C#, use:

```csharp
decimal.Parse(value, System.Globalization.CultureInfo.InvariantCulture)
```

Do not use CDec directly on input strings.

In a Romanian locale, CDec("1234.50") may incorrectly produce 123450.

Do not use Single, Float or Double for monetary or other exact decimal calculations.

Be careful with integer division and implicit type conversions.

Use Decimal arithmetic before applying Math.Ceiling.

For monetary rounding, use:

```text
Math.Round(value, 2, MidpointRounding.AwayFromZero)
```

Round only the final total cost in RON.

Do not round intermediate exchange rate conversions or price increase thresholds.

Serialize monetary totals using two decimal places and invariant culture.

For example:

```text
totalCostRon.ToString("F2", CultureInfo.InvariantCulture)
```

Ensure expressions match the project's selected VB or C# language.

## 12. Date handling

Use business_date from GET /context as the sole source of the current business date.

Parse dates using DateTime.ParseExact and CultureInfo.InvariantCulture.

For example:

```text
DateTime.ParseExact(value, "yyyy-MM-dd", CultureInfo.InvariantCulture)
```

Use calendar-day arithmetic for the incoming delivery horizon.

Do not use:

- DateTime.Now
- DateTime.Today
- Now
- Today

for business decisions.

Handle null valid_to values correctly.

When the business date has no EUR exchange rate, select the most recent earlier available exchange rate.

## 13. Visual Basic expression restrictions and common mistakes

If the project uses the VB template, respect the following UiPath-specific expression considerations.

### JSON property access

Use:

```vb
item.Value(Of String)("sku")
```

A null field returns Nothing when read using the appropriate string accessor.

### LINQ on JSON objects

JToken.First and JToken.Last are properties.

Do not use expressions such as:

```vb
tokens.First(Function(t) ...)
```

Use:

```vb
tokens.FirstOrDefault(Function(t) ...)
```

Apply the same caution to Last and JArray.Count.

### Division

Integer / Integer in VB produces Double.

Convert operands appropriately to Decimal before division when exact arithmetic is required.

### Collection modification

Use Append Item to List for adding items to lists or JArray collections where appropriate.

Do not rely on Invoke Method because it is unavailable in Cross-platform projects.

For C# projects, follow the corresponding SablonFaza2CS README instructions instead.

Do not mix VB expressions into a C# project or C# expressions into a VB project.

## 14. In-memory application state

Use suitable .NET collections supported by UiPath.

Recommended structures include:

- Dictionary(Of String, Decimal), or the equivalent C# type, for spent per cost center.
- Dictionaries indexed by SKU for stock and demand.
- A dictionary indexed by supplier_id for supplier data.
- Dictionaries indexed by cost_center for budgets.
- Lists or JArrays for supplier offers.
- Dictionaries or lists for preliminary and final item decisions.
- A dictionary indexed by supplier_id for grouped purchase order lines.
- A dictionary indexed by supplier_id for returned purchase order numbers.

These are recommended implementation structures, not additional business requirements.

Do not use a local database to store execution state.

Do not depend on files containing previous-run decisions.

All required state must be reconstructed from the Hub after each restart.

## 15. Main.xaml orchestration

Implement Main.xaml as a clear deterministic sequence.

### Stage 1 — Initialization

- Receive in_BaseUrl.
- Call GET /context through HubRequest.xaml.
- Extract run_id and business_date.
- Call GET /config.
- Initialize the required in-memory collections.
- Initialize spent to zero for each cost center.
- Log the run ID and business date.

### Stage 2 — Data retrieval

Retrieve:

- Items.
- Stock.
- Demand.
- Suppliers.
- Cost centers.
- Exchange rates.
- Existing purchase orders.
- Relevant supplier offers.

Preserve the original item ordering for the final report.

Offers do not need to be retrieved for discontinued items or items that are above their reorder point.

### Stage 3 — Business decision processing

Sort items by criticality and SKU.

Use a For Each activity to process items.

Invoke the rule workflows as necessary.

Apply C-R11 when evaluating incoming stock in C-R02.

Respect the early termination behavior of C-R01, C-R03 and C-R05.

Always evaluate both C-R08 and C-R09 when a supplier has been selected.

Maintain spending per cost center in canonical processing order.

Store each item's preliminary decision in memory.

Do not make any POST requests during this stage.

### Stage 4 — Purchase order creation

Invoke C_R10_CreatePurchaseOrders.xaml.

Group approved items by supplier.

Sort purchase order lines by SKU.

Create one purchase order per supplier using HubRequest.xaml.

Handle failures through C_R12_PurchaseOrderFailure.xaml.

Assign returned purchase order numbers to the corresponding final decisions.

Do not restore budget or recalculate other items following a purchase order creation failure.

### Stage 5 — Decision registration

Invoke C_R13_RegisterDecisions.xaml.

Register exactly one final decision for every item.

Use the required deterministic idempotency keys.

### Stage 6 — Notifications

Invoke C_R14_Notifications.xaml.

Generate notifications from final decisions and successfully created purchase orders.

Do not generate notifications from preliminary decisions.

### Stage 7 — Final report

Invoke SubmitReport.xaml.

Build the report using the original GET /items ordering.

Submit the report using the idempotency key report.

Finish the workflow successfully only after all required operations have completed.

## 16. Restart implementation

The project must be able to restart from Main.xaml after an interruption.

Do not implement manual checkpoint recovery.

Instead:

- Reload all data.
- Reset the spending dictionary.
- Recalculate all decisions.
- Exclude purchase orders belonging to the current run.
- Reproduce the original request bodies.
- Reuse the same idempotency keys.
- Recover existing purchase order numbers through idempotent replay or permitted retrieval.

The supplied template handles RUN_PAUSED according to its documented behavior.

Do not catch and silently ignore an interruption or unrecoverable failure.

A failed execution must terminate in a manner recognized as unsuccessful by the runner.

Do not use a successful exit to hide incomplete execution.

## 17. Logging

Use UiPath Log Message activities.

Recommended log information:

- run_id
- business_date
- Current execution stage.
- SKU being processed.
- Criticality.
- Applicable rule identifier.
- Inventory position.
- Reorder point.
- Required quantity.
- Selected supplier.
- Selected price.
- Total cost in RON.
- Cost center spending.
- Final outcome.
- Reason codes.
- Purchase order number.
- API failures.
- Notification failures.
- Final report status.

Use clear messages that will help diagnose failed public or private test scenarios.

Never log personal API keys or secrets.

Ensure the public execution log contains run_id because it is a required submission deliverable.

## 18. Sandbox checkpoint

The first-week checkpoint requires running the supplied Phase 2 template against a sandbox execution using manual mode.

Use the provided runner and follow its documentation.

Do not skip the template checkpoint.

Verify that Main.xaml receives BASE_URL correctly and can communicate with the Hub through HubRequest.xaml.

## 19. Manual execution from UiPath Studio

For Project C, adapt the example runner command to:

```bash
python bpa_runner.py --project C --suite public --manual
```

Verify the command against the supplied runner documentation.

The runner displays BASE_URL.

Then:

1. Copy the displayed BASE_URL.
2. Open Main.xaml in UiPath Studio.
3. Temporarily set the default value of in_BaseUrl.
4. Run Main.xaml.
5. Wait for the robot to finish.
6. Press Enter in the runner to complete evaluation.
7. Inspect the evaluation results and logs.
8. Remove the temporary argument default before committing.

The committed project must not contain a sandbox BASE_URL.

Python is permitted here because bpa_runner.py is an external evaluation tool, not an implementation of the robot's business rules.

## 20. UiPath CLI execution

The project must also support automated execution using the UiPath CLI.

The supplied instructions include:

```bash
npm install -g @uipath/cli
uip login
```

Read the university template README to obtain the exact runner integration command.

Do not invent undocumented CLI arguments.

The professor will evaluate the submitted Git tag using uip rpa run and provide only in_BaseUrl.

Ensure that no Studio interaction is needed during this automated execution.

## 21. Restart testing

Test interrupted executions using the runner's:

`--kill-after-writes 5`

option.

For example, the adapted manual public-suite command is:

```bash
python bpa_runner.py --project C --suite public --manual --kill-after-writes 5
```

Verify the exact syntax against the supplied runner.

For manual restart testing:

1. Start the runner.
2. Execute Main.xaml.
3. Allow the Hub to pause execution after the configured number of writes.
4. The template stops the robot when it encounters RUN_PAUSED.
5. Press Enter in the runner.
6. Restart Main.xaml using the same BASE_URL.
7. Complete the evaluation according to the runner instructions.

For automated CLI restart testing, use the documented --stop-command integration.

Verify that restarting does not cause:

- Duplicate purchase orders.
- Duplicate decisions.
- Duplicate notifications.
- Changed quantities.
- Changed selected suppliers.
- Changed budget allocations.
- Changed report contents.
- IDEMPOTENCY_KEY_REUSED errors.

## 22. Testing strategy

Test the robot using the public suite before submission.

Also test the individual rule workflows or their calculations independently where practical.

Cover:

- Discontinued items.
- Missing stock and demand.
- Negative stock positions.
- Stock exactly equal to the reorder point.
- Existing purchase orders.
- Partial deliveries.
- Current-run order exclusion.
- Delivery horizon boundaries.
- Packaging and MOQ rounding.
- Invalid supplier statuses.
- Expired offers.
- Lead time boundaries.
- Quantity limits.
- Price tier selection.
- EUR conversion.
- Weekend exchange rate fallback.
- Exact monetary rounding.
- Supplier selection tie-breakers.
- Price increase thresholds.
- Budget boundaries.
- Simultaneous price and budget failures.
- Criticality-based budget allocation.
- Grouped purchase orders.
- Purchase order failures.
- Lost responses.
- Notification failures.
- Restart behavior.
- Modified business dates.
- Modified configuration values.
- Final report accuracy.

External test utilities may be used to verify calculations, provided they are not used to perform the robot's business logic.

Do not hardcode the public test scenario answers.

Do not claim that a test has passed unless it has actually been executed successfully.

If UiPath Studio or the CLI is unavailable in the current development environment, explicitly identify the workflows or tests that still require validation on my computer.

## 23. Git repository requirements

The repository must contain the actual UiPath project.

Include:

- project.json
- All required XAML workflows.
- Relevant .cs files, if legitimately required.
- README.md
- Required execution logs.
- Other necessary project files.

Add:

`.local/`

to .gitignore.

Do not commit:

- Personal API keys.
- Secrets or credentials.
- Temporary sandbox BASE_URL values.
- Unnecessary generated local files.

Required Git tags:

- phase2-submission
- phase2-cr

The first tag identifies the submitted Phase 2 implementation.

The second identifies the implementation following the subsequent change request.

Do not create final submission tags prematurely.

## 24. Mandatory README content

Create or update README.md to document:

1. Project purpose.
2. UiPath Studio version.
3. Project compatibility.
4. Expression language.
5. Required activity packages and versions.
6. How to open the project.
7. How to run Main.xaml.
8. How to supply in_BaseUrl.
9. How to execute the public runner.
10. How to run using the UiPath CLI.
11. How restart testing works.
12. The workflow implementing each rule C-R01 through C-R14.
13. Every Invoke Code activity and its line count.
14. Any coded workflows and their line counts.
15. Technical assumptions.
16. Known limitations.
17. Actual test results.

Include a rule-to-workflow mapping table.

Document the combined helper code line count so compliance with the 40-line restriction is easy to verify.

## 25. Maintainability and university evaluation

The professor may ask me to:

- Identify the workflow implementing a specific rule.
- Explain the rule.
- Modify the rule during the evaluation.
- Explain how the robot handles interruptions.
- Explain how budgets are allocated.
- Explain how duplicate records are prevented.

Therefore:

- Keep each rule isolated and understandable.
- Avoid unnecessarily complex expressions.
- Prefer readable sequences of UiPath activities over large expressions containing an entire business algorithm.
- Use annotations for important calculations.
- Use descriptive workflow and argument names.
- Keep shared calculations consistent.
- Avoid unnecessary dependencies.
- Make the robot easy to modify when a change request arrives.

Correctness, transparency and maintainability are more important than minimizing the number of UiPath activities.

## 26. Development procedure for Codex

Follow this development procedure:

1. Inspect the repository and university template.
2. Read project.json, Main.xaml, HubRequest.xaml and the template README.
3. Identify the existing expression language, compatibility settings and package versions.
4. Identify missing files or documentation.
5. Create an implementation plan based on the Project Specification.
6. Establish the individual business rule workflows.
7. Implement initialization and API data retrieval.
8. Implement exact decimal and date handling.
9. Implement the inventory and supplier selection rules.
10. Implement spending and budget allocation.
11. Implement purchase order creation and failure handling.
12. Implement final decision registration.
13. Implement notifications.
14. Implement final reporting.
15. Review restart safety and idempotency.
16. Validate the XAML files and workflow argument mappings.
17. Execute available tests.
18. Identify and fix implementation problems.
19. Complete the README.
20. Verify submission requirements.

Make actual repository changes when possible.

After each significant implementation step, explain:

- Which files were created or modified.
- Which business rules were implemented.
- Why the implementation respects the Phase 2 restrictions.
- What has been tested.
- What still requires validation.

Do not replace the UiPath implementation with another technology simply because generating normal source code is easier than generating XAML.

If a UiPath workflow cannot be generated or validated reliably in the current environment, provide the exact Studio activities, expressions, variables and argument mappings needed to complete it manually.

Do not fabricate successful execution results.

## 27. Requirement precedence

Use the following documents together:

- Project C functional specification.
- Phase 2 UiPath implementation specification.
- 01 Ghid student.
- The supplied Phase 2 template README.
- The existing university template and runner documentation.

The Project C specification defines WHAT the automation must do.

The Phase 2 specification defines HOW it must be implemented.

The common student guide and template documentation define shared technical conventions, retry behavior and evaluation procedures.

If required documentation is missing, identify the missing information instead of inventing mandatory requirements.

Ignore Phase 3 agent implementation instructions for the current task.

The final deliverable must be a working, deterministic, classical UiPath Phase 2 robot.
