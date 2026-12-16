"""Synthetic Hub records and hand-calculated expectations. Never imported by UiPath."""

from copy import deepcopy


def item(sku, criticality="B", **changes):
    return dict(sku=sku, criticality=criticality, pack_size=1, safety_stock=0,
                max_stock=10, reference_lead_time_days=2, discontinued=False,
                last_purchase_price_ron=None, cost_center="small") | changes


def offer(supplier="S10", price="1", **changes):
    return dict(supplier_id=supplier, currency="RON", moq=1, max_qty=10,
                lead_time_days=2, valid_from="2027-01-03", valid_to=None,
                price_tiers=[dict(min_qty=1, unit_price=price)]) | changes


def existing(number, run, status, *lines):
    return dict(po_number=number, supplier_id="S10", run_id=run, status=status,
                lines=[dict(sku=sku, quantity=q, received_quantity=r, eta=eta)
                       for sku, q, r, eta in lines])


INPUTS = {
    "/context": {"run_id": "test-run", "business_date": "2027-01-03"},
    "/config": {
        "currency": "RON", "horizon_days": 2, "price_increase_review_pct": "10.00",
        "max_lead_time_days": {"A": 2, "B": 4, "C": 6},
        "notification_recipients": {"PROCUREMENT_MANAGER": "buyer@example.test",
                                    "WAREHOUSE_MANAGER": "stock@example.test"},
    },
    "/items": [
        item("A-low", "C", pack_size=4),
        item("B-above"),
        item("C-retired", discontinued=True),
        item("D-invalid", "A"),
        item("E-euro", "A", max_stock=8, pack_size=3, cost_center="fx",
             last_purchase_price_ron="0.50", note="ignored"),
        item("F-both", "A", last_purchase_price_ron="1"),
        item("Z-first", "A", last_purchase_price_ron="1"),
    ],
    "/stock": [dict(sku="A-low", on_hand=0, reserved=3),
               dict(sku="B-above", on_hand=1, reserved=0),
               dict(sku="E-euro", on_hand=1, reserved=4)],
    "/demand": [dict(sku="E-euro", avg_daily_demand="1.0001")],
    "/suppliers": [
        dict(supplier_id=s, status=status, on_time_rate=rate, email=s+"@example.test")
        for s, status, rate in [("S10", "ACTIVE", "0.91"), ("S2", "ACTIVE", "0.9100"),
                                ("S1", "ACTIVE", "0.908"), ("S0", "ACTIVE", "1.0"),
                                ("S3", "ACTIVE", "1"), ("OFF", "INACTIVE", "1"), ("BAN", "BLOCKED", "1")]
    ],
    "/cost-centers": [dict(cost_center="small", budget_ron="11.00"),
                      dict(cost_center="fx", budget_ron="7.43")],
    "/fx-rates": [dict(date="2027-01-01", currency="EUR", rate_ron="5.0000"),
                  dict(date="2026-12-31", currency="EUR", rate_ron="4.7500")],
    "/purchase-orders": [
        existing("OLD", "prior", "OPEN", ("E-euro", 7, 3, "2027-01-05"),
                 ("E-euro", 99, 99, "2027-01-02"), ("E-euro", 100, 0, "2027-01-06")),
        existing("LEGACY", None, "OPEN", ("E-euro", 2, 0, "2026-12-27")),
        existing("DONE", None, "CLOSED", ("E-euro", 30, 0, "2027-01-04")),
        existing("VOID", None, "CANCELLED", ("E-euro", 30, 0, "2027-01-04")),
    ],
}

OFFERS = {
    "A-low": [offer(price="0.5", max_qty=16)],
    "B-above": [offer()],
    "C-retired": [],
    "D-invalid": [offer("OFF"), offer("BAN"), offer(valid_to="2027-01-02", valid_from="2026-01-01"),
                  offer(valid_from="2027-01-04"), offer(lead_time_days=3), offer(max_qty=9)],
    # Position -3 + 4 + 2 = 3, equal to ceil(1.0001 * 2). MOQ 13 rounds to 15.
    # 15 * 0.099 * 5 = 7.425. The cheaper unit price at 16 is out of reach.
    "E-euro": [offer(currency="EUR", moq=13, max_qty=15, valid_to="2027-01-03",
                     price_tiers=[dict(min_qty=1, unit_price="0.12"),
                                  dict(min_qty=15, unit_price="0.099"),
                                  dict(min_qty=16, unit_price="0.08")])],
    "F-both": [offer(price="1.101"), offer("S2", "1.2")],
    # Higher cost, slower lead, lower reliability, then ordinal S10 before S2.
    "Z-first": [offer("S0", "1.11", lead_time_days=1), offer("S1", "1.10", lead_time_days=1),
                offer("S3", "1.10"), offer("S2", "1.10", lead_time_days=1),
                offer("S10", "1.10", lead_time_days=1)],
}

PO = dict(supplier_id="S10", lines=[dict(sku="E-euro", quantity=15),
                                    dict(sku="Z-first", quantity=10)])


def decision(sku, outcome, reasons, price=None, total=None, qty=10, currency="RON", po=None):
    return dict(sku=sku, outcome=outcome, reason_codes=reasons, po_number=po,
                supplier_id="S10" if price else None, quantity=qty if price else None,
                unit_price=price, total_cost_ron=total, currency=currency if price else None)


REVIEW = "MANUAL_REVIEW"
DECISIONS = [
    decision("A-low", REVIEW, ["BUDGET_EXCEEDED"], "0.5", "8.00", 16),
    decision("B-above", "NO_ACTION", ["ABOVE_REORDER_POINT"]),
    decision("C-retired", "NO_ACTION", ["ITEM_DISCONTINUED"]),
    decision("D-invalid", REVIEW, ["NO_ELIGIBLE_SUPPLIER"]),
    decision("E-euro", "ORDER_CREATED", [], "0.099", "7.43", 15, "EUR", "NEW"),
    decision("F-both", REVIEW, ["PRICE_INCREASE_REVIEW", "BUDGET_EXCEEDED"], "1.101", "11.01"),
    decision("Z-first", "ORDER_CREATED", [], "1.10", "11.00", po="NEW"),
]


def expected_writes(failed_po=False):
    """Map each expected header to its endpoint and payload, in report order."""
    writes = {"S10:po": ("/purchase-orders", PO)}
    decisions = deepcopy(DECISIONS)
    review = ["A-low", "D-invalid", "F-both"]
    critical = ["D-invalid", "F-both"]
    if failed_po:
        for row in (decisions[4], decisions[6]):
            row.update(outcome=REVIEW, reason_codes=["PO_CREATION_FAILED"], po_number=None)
        review += ["E-euro", "Z-first"]
        critical += ["E-euro", "Z-first"]
    else:
        writes["NEW:po_created"] = ("/notifications", dict(
            template="po_created", recipient_role="SUPPLIER", recipient="S10@example.test", po_number="NEW"))
    for row in decisions:
        writes[row["sku"] + ":decision"] = ("/replenishment-decisions", row)
    for template, role, recipient, skus in [
        ("replenishment_review", "PROCUREMENT_MANAGER", "buyer@example.test", review),
        ("stockout_risk", "WAREHOUSE_MANAGER", "stock@example.test", critical),
    ]:
        for sku in skus:
            writes[sku+":"+template] = ("/notifications", dict(
                template=template, recipient_role=role, recipient=recipient, sku=sku))
    fields = ("sku", "outcome", "reason_codes", "po_number")
    writes["report"] = ("/report", {"items": [{f: row[f] for f in fields} for row in decisions]})
    return writes
