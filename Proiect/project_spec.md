# Project C – Procurement and Inventory Automation

## 1. Project objective

Help me build a complete application that automates the procurement and inventory replenishment process for a manufacturing company.

The application must communicate with an existing REST API, analyze inventory levels, determine which products need replenishment, select the best suppliers, respect purchasing budgets, create purchase orders, send notifications and submit a final report.

The application must be deterministic, reliable, modular, testable and safe to restart at any point without creating duplicate records.

Inspect my existing project structure before implementing anything. Reuse existing code where appropriate.

## 2. General requirements

Every time the application runs:

- Process every item returned by the API.
- Assign exactly one final decision to each item:
  - `ORDER_CREATED` — a purchase order was successfully created.
  - `NO_ACTION` — replenishment is unnecessary.
  - `MANUAL_REVIEW` — human intervention is required.
- Create exactly one new purchase order per supplier that has approved items.
- Send only the required notifications, without duplicates.
- Submit a final report containing every item's outcome.
- Use the configurable `BASE_URL` for API communication.
- Use the business date returned by the API, never the computer's current date.
- Read business parameters dynamically from the API instead of hardcoding them.
- Produce the same final result after interruptions and restarts.

## 3. API integration

Create a reusable API client supporting GET requests, POST requests, retries, error handling and idempotency keys.

Read data from the following endpoints:

| Endpoint | Information |
|---|---|
| GET /context | Run ID and business date |
| GET /config | Business configuration |
| GET /items | All inventory items |
| GET /stock | Current and reserved stock |
| GET /demand | Average daily demand |
| GET /suppliers | Supplier information |
| GET /cost-centers | Available purchasing budgets |
| GET /fx-rates | EUR to RON exchange rates |
| GET /purchase-orders | Existing purchase orders |
| GET /offers?sku=SKU | Supplier offers for an item |

Write results using:

| Endpoint | Purpose |
|---|---|
| POST /purchase-orders | Create purchase orders |
| POST /replenishment-decisions | Save item decisions |
| POST /notifications | Send notifications |
| POST /report | Submit the final report |

Retrieve the following configuration values dynamically:

- `currency`
- `horizon_days`
- `price_increase_review_pct`
- `max_lead_time_days`
- `notification_recipients`

The public configuration uses a 30-day horizon, a 15% price increase threshold and maximum lead times of 7, 14 and 30 days for criticality A, B and C respectively. These values may change during testing, so do not hardcode them.

## 4. Application execution flow

Execute the following steps in order:

1. Retrieve the context and configuration.
2. Retrieve all necessary inventory, demand, supplier, budget, exchange rate and purchase order data.
3. Retrieve offers for relevant items.
4. Sort items by criticality (A first, then B, then C), followed by ascending SKU as text.
5. Calculate every item's preliminary decision in memory.
6. Group approved items by supplier.
7. Create purchase orders and handle any creation failures.
8. Save the final decision for every item.
9. Send the required notifications.
10. Submit the final report.
11. Exit with code 0 if processing completes successfully.

Do not perform POST requests until all preliminary item decisions have been calculated.

## 5. Business logic

Implement each business rule as a clearly identifiable function or code section. Include the original rule identifier in the code comments.

### C-R01 — Discontinued items

If `discontinued` is true:

- Outcome: `NO_ACTION`
- Reason: `ITEM_DISCONTINUED`

Stop processing this item.

### C-R02 — Calculate the inventory position

Calculate:

`incoming = sum(quantity - received_quantity)`

Include only purchase order lines that:

- Match the item's SKU.
- Belong to an `OPEN` purchase order.
- Have an ETA on or before `business_date + horizon_days`.
- Belong to another run or have a null `run_id`.

Include overdue deliveries.

Calculate:

`stock_position = on_hand - reserved + incoming`

If stock information is missing, use zero for both `on_hand` and `reserved`.

Negative stock positions are valid.

### C-R03 — Determine whether replenishment is necessary

Calculate:

`reorder_point = ceil(avg_daily_demand × reference_lead_time_days) + safety_stock`

If demand information is missing, use zero.

If `stock_position > reorder_point`:

- Outcome: `NO_ACTION`
- Reason: `ABOVE_REORDER_POINT`

Stop processing this item.

If the stock position is equal to or below the reorder point, continue with replenishment.

### C-R04 — Calculate the required purchase quantity

Calculate:

`need = max_stock - stock_position`

Round the required quantity up to a multiple of the item's packaging size:

`base = ceil(need / pack_size) × pack_size`

For each supplier offer, calculate:

`quantity = max(base, ceil(moq / pack_size) × pack_size)`

The quantity must respect both packaging size and minimum order quantity (MOQ).

Do not reduce the calculated quantity to fit a supplier's maximum quantity. Do not split an item between suppliers.

### C-R05 — Filter eligible supplier offers

An offer is eligible only when all these conditions are satisfied:

- The supplier's status is `ACTIVE`.
- `valid_from` is on or before the business date.
- `valid_to` is null or on or after the business date.
- `lead_time_days` does not exceed the configured limit for the item's criticality.
- The calculated quantity does not exceed `max_qty`.

If no eligible offers exist:

- Outcome: `MANUAL_REVIEW`
- Reason: `NO_ELIGIBLE_SUPPLIER`

Stop processing this item.

### C-R06 — Calculate the cost of each eligible offer

Select the price tier with the highest `min_qty` that is less than or equal to the calculated quantity.

Determine the exchange rate:

- For RON, use 1.
- For EUR, use the exchange rate on the business date.
- If no exchange rate exists for that date, use the most recent earlier exchange rate.

Calculate:

`total_cost_ron = round2(quantity × unit_price × exchange_rate)`

Use exact decimal arithmetic and round half-up to two decimal places.

Do not round intermediate values.

### C-R07 — Select the best supplier offer

Sort eligible offers using the following priorities:

1. Lowest total cost in RON.
2. Shortest lead time.
3. Highest supplier `on_time_rate`.
4. Lowest `supplier_id`, compared as text.

Select the first offer after sorting.

Do not select a different offer if the chosen offer subsequently fails a price or budget check.

### C-R08 — Check for excessive price increases

If `last_purchase_price_ron` is not null, calculate:

`current_price_ron = unit_price × exchange_rate`

`maximum_allowed_price = last_purchase_price_ron × (1 + price_increase_review_pct / 100)`

If the current price exceeds the maximum allowed price, add the reason:

`PRICE_INCREASE_REVIEW`

Use exact decimal arithmetic without rounding.

A price exactly equal to the threshold is acceptable.

### C-R09 — Check the available budget

Maintain an in-memory dictionary called `spent`, containing the amount allocated to each cost center.

Initialize every cost center's spent amount to zero at the beginning of each execution.

If:

`spent[cost_center] + total_cost_ron > budget_ron`

Add the reason:

`BUDGET_EXCEEDED`

Evaluate both C-R08 and C-R09 even if one of them fails.

If either check fails:

- Outcome: `MANUAL_REVIEW`
- Preserve all applicable reason codes.
- Preserve the selected offer information.
- Do not increase the spent amount.

If both checks fail, use both reason codes in rule order.

If neither check fails:

- Preliminary outcome: `ORDER_CREATED`
- Increase the cost center's spent amount by `total_cost_ron`.

Using exactly the available budget is acceptable.

### C-R10 — Create purchase orders

After processing all items, group items with the preliminary outcome `ORDER_CREATED` by `supplier_id`.

Create exactly one purchase order per supplier.

Sort the order lines by ascending SKU.

The POST /purchase-orders request body must follow this structure:

```json
{
  "supplier_id": "S1",
  "lines": [
    {
      "sku": "ITEM-001",
      "quantity": 100
    },
    {
      "sku": "ITEM-002",
      "quantity": 200
    }
  ]
}
```

Use the idempotency key:

`{supplier_id}:po`

Store the returned `po_number` and assign it to every item included in that purchase order.

A purchase order may contain items belonging to different cost centers.

### C-R11 — Handle existing purchase orders correctly

Purchase orders from previous runs must be included in the incoming inventory calculation when otherwise eligible.

Purchase orders belonging to the current `run_id` must be excluded from this calculation.

Identify orders using `run_id`, never their order number or creation date.

Do not subtract existing purchase orders from available budgets. Previous spending is already accounted for by the API.

This rule is essential for restart safety.

### C-R12 — Handle purchase order creation failures

If POST /purchase-orders returns HTTP 500 on all three attempts:

- Change every item in that purchase order to `MANUAL_REVIEW`.
- Replace its reason codes with `PO_CREATION_FAILED`.
- Preserve its selected supplier, quantity, unit price, currency and total cost.
- Set `po_number` to null.
- Do not send a purchase order confirmation notification.
- Do not restore the allocated budget.
- Do not recalculate other item decisions.

If any exhausted attempt sequence includes HTTP 503 or a timeout, the order may already exist. Exit with a nonzero exit code instead of marking it as `PO_CREATION_FAILED`.

An HTTP 422 response indicates an implementation or validation bug. Log the error and exit with a nonzero code.

### C-R13 — Save item decisions

After all purchase orders have been processed, submit exactly one final decision per item.

Use POST /replenishment-decisions with the following structure:

```json
{
  "sku": "ITEM-001",
  "outcome": "ORDER_CREATED",
  "reason_codes": [],
  "supplier_id": "S1",
  "quantity": 100,
  "unit_price": "4.2500",
  "currency": "EUR",
  "total_cost_ron": "2114.38",
  "po_number": "PO-261116-001"
}
```

Use the idempotency key:

`{sku}:decision`

Apply these field rules:

- `ORDER_CREATED`: empty reason codes, selected offer fields and valid purchase order number.
- `NO_ACTION`: appropriate reason code, null purchase order number and null offer fields.
- `MANUAL_REVIEW` with `NO_ELIGIBLE_SUPPLIER`: null purchase order number and null offer fields.
- `MANUAL_REVIEW` caused by price, budget or purchase order failure: preserve selected offer fields but set purchase order number to null.

Null fields may be omitted, but serialization must remain consistent across retries and restarts.

### C-R14 — Send notifications

Send notifications only after the final outcomes are known.

**Purchase order confirmation**

For every successfully created purchase order:

- Template: `po_created`
- Recipient role: `SUPPLIER`
- Recipient: supplier's email
- Include `po_number`
- Idempotency key: `{po_number}:po_created`

Send one notification per purchase order, not per item.

**Procurement manager review**

For every item with a final outcome of `MANUAL_REVIEW`:

- Template: `replenishment_review`
- Recipient role: `PROCUREMENT_MANAGER`
- Recipient: configured procurement manager email
- Include `sku`
- Idempotency key: `{sku}:replenishment_review`

**Critical stock risk**

For every item with a final outcome of `MANUAL_REVIEW` and criticality A:

- Template: `stockout_risk`
- Recipient role: `WAREHOUSE_MANAGER`
- Recipient: configured warehouse manager email
- Include `sku`
- Idempotency key: `{sku}:stockout_risk`

Example notification body:

```json
{
  "template": "replenishment_review",
  "recipient_role": "PROCUREMENT_MANAGER",
  "recipient": "manager@example.com",
  "sku": "ITEM-001"
}
```

If a notification fails with HTTP 500 on all three attempts, log the failure, skip that notification and continue.

Do not send additional notifications, summaries or confirmations for previous runs.

## 6. Final report

Submit POST /report after processing all decisions and notifications.

Use the idempotency key `report`.

The report must follow this structure:

```json
{
  "items": [
    {
      "sku": "ITEM-001",
      "outcome": "ORDER_CREATED",
      "reason_codes": [],
      "po_number": "PO-261116-001"
    },
    {
      "sku": "ITEM-002",
      "outcome": "NO_ACTION",
      "reason_codes": [
        "ABOVE_REORDER_POINT"
      ],
      "po_number": null
    }
  ]
}
```

Requirements:

- Include every item exactly once.
- Preserve the original order returned by GET /items.
- Include exactly the four specified fields per item.
- Ensure every report entry matches its final saved decision.
- Use the same report key and body after a restart.
- Never generate alternative keys such as `report-2`.

## 7. Restart safety and idempotency

This is a critical project requirement.

The application may be interrupted at any moment and restarted using the same BASE_URL.

After a restart:

1. Retrieve all API data again.
2. Reset all locally calculated spending to zero.
3. Exclude current-run purchase orders from incoming stock calculations.
4. Recalculate every item, including items already processed.
5. Reproduce the same decisions and request bodies.
6. Reuse the original idempotency keys.

Do not depend on locally stored progress, checkpoints or previously calculated decisions.

Prefer replaying POST requests with the same idempotency keys and identical bodies. The API supports replaying previously successful operations.

If a purchase order was successfully created but its response was lost, retrying with the same key must recover the original purchase order number.

Never generate a random idempotency key or a replacement key after a failure.

Use the following keys exactly:

| Operation | Key |
|---|---|
| Purchase order | `{supplier_id}:po` |
| Item decision | `{sku}:decision` |
| Supplier notification | `{po_number}:po_created` |
| Procurement notification | `{sku}:replenishment_review` |
| Warehouse notification | `{sku}:stockout_risk` |
| Final report | `report` |

Treat `IDEMPOTENCY_KEY_REUSED` errors as implementation bugs.

## 8. Data types and precision

Follow these requirements strictly:

- Use exact decimal arithmetic for monetary values, exchange rates, average demand and supplier performance rates.
- Never use floating-point arithmetic for these calculations.
- Quantities, stock levels, pack sizes and lead times are integers.
- Parse dates as calendar dates in YYYY-MM-DD format.
- Compare identifiers as text.
- Round only the final total cost in RON, using half-up rounding.
- Serialize `total_cost_ron` as a decimal string with exactly two decimal places.
- Serialize `unit_price` as a decimal string.
- Ignore unknown API fields.
- Handle null values and missing stock or demand records as specified.

All eligibility limits are inclusive unless explicitly stated otherwise.

## 9. Suggested application architecture

Organize the application into independent components:

- **Configuration:** BASE_URL and runtime configuration.
- **API client:** HTTP communication, retries and idempotency.
- **Data models:** Items, suppliers, offers, purchase orders and decisions.
- **Inventory service:** Incoming stock and reorder point calculations.
- **Procurement service:** Quantity calculation, offer filtering, pricing and supplier selection.
- **Budget service:** Cost center spending and budget checks.
- **Purchase order service:** Grouping and creating purchase orders.
- **Notification service:** Sending the required notifications.
- **Report service:** Building and submitting the final report.
- **Main orchestrator:** Managing the complete execution flow.
- **Tests:** Unit and integration tests.

Keep business calculations separate from HTTP requests so they can be tested independently.

Do not introduce unnecessary infrastructure, databases or frontend frameworks unless required by the existing project.

## 10. Testing requirements

Create automated tests for at least the following scenarios:

- Discontinued items.
- Stock above and exactly equal to the reorder point.
- Missing stock and demand records.
- Negative stock positions.
- Existing incoming purchase orders.
- Partially and fully received orders.
- Purchase orders outside the replenishment horizon.
- Purchase orders belonging to the current run.
- Packaging and MOQ rounding.
- Maximum quantity violations.
- Inactive and blocked suppliers.
- Expired offers and open-ended validity dates.
- Lead time limits.
- Multiple price tiers.
- EUR conversion and weekend exchange rate fallback.
- Half-up monetary rounding.
- All supplier selection tie-breakers.
- Excessive price increases.
- Insufficient and exactly sufficient budgets.
- Simultaneous price and budget violations.
- Budget allocation in criticality order.
- Grouping multiple items into one supplier purchase order.
- Purchase order failures after three HTTP 500 responses.
- Lost responses and HTTP 503 errors.
- Notification failures.
- Duplicate prevention.
- Interruptions and restarts at different execution stages.
- Changes to the business date and configuration values.
- Final report accuracy and ordering.

Use mocked API responses where appropriate.

## 11. Logging and documentation

Add readable logs showing:

- Current run ID and business date.
- The SKU being processed.
- Inventory position and reorder point.
- Calculated quantities.
- Selected supplier and total cost.
- Budget consumption.
- Final outcomes and reason codes.
- Purchase order numbers.
- Retry attempts and API errors.
- Notification results.
- Final execution status.

Create a README explaining:

- How the application works.
- How to install dependencies.
- How to configure BASE_URL.
- How to run the application.
- How to run automated tests.
- Where each business rule C-R01 through C-R14 is implemented.
- How idempotency and restart recovery work.

The code must be understandable enough that I can explain and modify individual business rules during my university project evaluation.

## 12. Implementation instructions

Act as my software development assistant.

Start by inspecting the existing repository and identifying the technology stack.

Then:

1. Create an implementation plan.
2. Identify any missing API documentation or technical requirements.
3. Establish an appropriate project structure.
4. Implement the API client and data models.
5. Implement the business rules.
6. Implement purchase order creation.
7. Implement decision persistence.
8. Implement notifications and reporting.
9. Implement retry and restart handling.
10. Write and execute automated tests.
11. Fix identified problems.
12. Complete the README.

Do not merely describe the implementation. Create and modify the actual project files.

Do not simplify or skip business rules to make implementation easier.

Do not hardcode the public test scenarios or their expected results.

If a technical requirement is unspecified, inspect the existing repository and available documentation before making assumptions. Clearly explain any necessary assumptions.

The final application must work against both public and private test scenarios, including executions interrupted and restarted multiple times.
