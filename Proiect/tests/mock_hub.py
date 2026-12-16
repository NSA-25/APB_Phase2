"""Loopback-only test double. Start the robot separately with the printed URL."""

import argparse
import json
import time
from collections import Counter
from copy import deepcopy
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlsplit

from scenarios import INPUTS, OFFERS, expected_writes, existing


FAULTS = {
    "normal": {},
    "lost-response": {"S10:po": [503, 429, 201]},
    "po-failure": {"S10:po": [500, 429, 500, 500]},
    "notification-failure": {"NEW:po_created": [500, 500, 500]},
    "ambiguous": {"S10:po": [503, 500, 500]},
    "timeout": {"S10:po": [0, 500, 500]},
    "mixed-notification": {"NEW:po_created": [503, 500, 500]},
    "validation": {"S10:po": [422]},
    "pause-po": {},
    "pause-decisions": {},
    "pause-notifications": {},
    "variation": {},
}
PAUSE_AFTER = {"pause-po": 1, "pause-decisions": 5, "pause-notifications": 10}
STAGES = ["/purchase-orders", "/replenishment-decisions", "/notifications", "/report"]
REQUIRED = set(INPUTS) | {"/offers?sku=" + s for s in OFFERS if s not in {"B-above", "C-retired"}}


class Hub:
    def __init__(self, mode):
        self.mode = mode
        self.expected = expected_writes(mode == "po-failure")
        self.inputs = deepcopy(INPUTS)
        self.offers = deepcopy(OFFERS)
        if mode == "variation":
            # Monday has a new FX rate. A shorter horizon excludes the partial
            # delivery. A second supplier wins the C item under a larger budget.
            self.inputs["/context"]["business_date"] = "2027-01-04"
            self.inputs["/config"].update(horizon_days=0, price_increase_review_pct="10.05")
            self.inputs["/fx-rates"].append(dict(date="2027-01-04", currency="EUR", rate_ron="4"))
            self.inputs["/cost-centers"][0]["budget_ron"] = "19.00"
            self.offers["E-euro"][0]["valid_to"] = None
            self.offers["A-low"][0]["supplier_id"] = "S2"
            self.offers["D-invalid"][3]["valid_from"] = "2027-01-05"
            self.expected["F-both:decision"][1]["reason_codes"] = ["PRICE_INCREASE_REVIEW"]
            self.expected["report"][1]["items"][5]["reason_codes"] = ["PRICE_INCREASE_REVIEW"]
            self.expected["E-euro:decision"][1]["total_cost_ron"] = "5.94"
            self.expected["A-low:decision"][1].update(outcome="ORDER_CREATED", reason_codes=[],
                                                      supplier_id="S2", po_number="SECOND")
            self.expected["S2:po"] = ("/purchase-orders", dict(
                supplier_id="S2", lines=[dict(sku="A-low", quantity=16)]))
            del self.expected["A-low:replenishment_review"]
            self.expected["SECOND:po_created"] = ("/notifications", dict(
                template="po_created", recipient_role="SUPPLIER", recipient="S2@example.test",
                po_number="SECOND"))
            self.expected["report"][1]["items"][0].update(
                outcome="ORDER_CREATED", reason_codes=[], po_number="SECOND")
        self.bodies = {}
        self.committed = set()
        self.starts = 0
        self.reset_attempts()

    def reset_attempts(self):
        self.reads = set()
        self.attempts = Counter()
        self.done = set()

    def get(self, url):
        if url == "/context":
            self.starts += 1
            self.reset_attempts()
        if self.attempts:
            raise ValueError("Unexpected read after writing: " + url)
        if url == "/config" and "/context" not in self.reads:
            raise ValueError("Read context first")
        if url not in ("/context", "/config") and "/config" not in self.reads:
            raise ValueError("Read config first")
        self.reads.add(url)
        if url == "/purchase-orders" and "S10:po" in self.committed:
            return self.inputs[url] + [existing("NEW", "test-run", "OPEN",
                                         ("E-euro", 15, 0, "2027-01-04"),
                                         ("Z-first", 10, 0, "2027-01-04"))]
        if urlsplit(url).path == "/offers":
            sku, = parse_qs(urlsplit(url).query)["sku"]
            return self.offers[sku]
        return self.inputs[url]

    def post(self, url, key, raw):
        missing = REQUIRED - self.reads
        if missing:
            raise ValueError(f"POST before mandatory reads: {sorted(missing)}")
        if key not in self.expected or self.expected[key][0] != url:
            raise ValueError(f"Unexpected endpoint or key: {url} {key}")
        if key in self.done:
            raise ValueError(f"Duplicate write in one execution: {key}")
        for earlier, (path, _) in self.expected.items():
            if STAGES.index(path) < STAGES.index(url) and earlier not in self.done:
                raise ValueError(f"{key} before {earlier}")
        if key in self.bodies and raw != self.bodies[key]:
            raise ValueError(f"Changed request bytes for {key}")
        actual = json.loads(raw)
        expected = self.expected[key][1]
        if url == "/replenishment-decisions" and isinstance(actual, dict):
            for name, value in expected.items():
                if value is None:
                    actual.setdefault(name, None)
        if json.dumps(actual, sort_keys=True) != json.dumps(expected, sort_keys=True):
            raise ValueError(f"Wrong body for {key}: expected {expected}, received {actual}")
        self.bodies[key] = raw
        if self.starts == 1 and len(self.committed) == PAUSE_AFTER.get(self.mode):
            if getattr(self, "paused", False):
                raise ValueError("Continued writing after RUN_PAUSED")
            self.paused = True
            return 503, {"error": {"code": "RUN_PAUSED"}}
        index = self.attempts[key]
        self.attempts[key] += 1
        sequence = FAULTS[self.mode].get(key, [200 if url == "/report" else 201])
        if index >= len(sequence):
            raise ValueError("Too many retries for " + key)
        code = sequence[index]
        if key in self.committed and index == 0:
            code = 200 if url == "/report" else 201
        if code in (0, 503):  # The Hub committed the write but its response was lost.
            self.committed.add(key)
        if code == 0:
            return 0, {}
        if code < 300:
            self.committed.add(key)
            self.done.add(key)
            number = "SECOND" if key == "S2:po" else "NEW"
            return code, {"po_number": number} if url == "/purchase-orders" else {}
        if index + 1 == len(sequence) and self.mode in ("po-failure", "notification-failure"):
            self.done.add(key)
        error = {429: "RATE_LIMITED", 422: "PACK_SIZE_VIOLATION"}.get(code, "TEST_FAILURE")
        return code, {"error": {"code": error}}

    def verify(self):
        if self.mode in PAUSE_AFTER and self.starts == 1:
            if not getattr(self, "paused", False) or len(self.committed) != PAUSE_AFTER[self.mode]:
                raise ValueError("Robot did not reach the simulated pause")
            return f"Expected pause after {len(self.committed)} committed writes"
        if self.mode == "mixed-notification" and self.starts == 1:
            if self.attempts["NEW:po_created"] != 3 or "report" in self.attempts:
                raise ValueError("An ambiguous notification must stop the run")
            return "Expected stop after ambiguous notification"
        if self.mode in ("validation", "ambiguous", "timeout") and self.starts == 1:
            if self.attempts != {"S10:po": len(FAULTS[self.mode]["S10:po"])}:
                raise ValueError("Expected the robot to stop immediately after the PO failure")
            return "Expected requests observed. Verify that UiPath exited unsuccessfully."
        if missing := self.expected.keys() - self.done:
            raise ValueError(f"Missing writes: {sorted(missing)}")
        return f"All expected writes observed. Executions: {self.starts}"


class Handler(BaseHTTPRequestHandler):
    def respond(self, write):
        try:
            if write:
                raw = self.rfile.read(int(self.headers["Content-Length"]))
                status, body = self.server.hub.post(self.path, self.headers.get("Idempotency-Key"), raw)
            else:
                status, body = 200, self.server.hub.get(self.path)
        except (KeyError, ValueError, TypeError) as error:
            self.server.errors.append(str(error))
            print("FAIL:", error, flush=True)
            status, body = 422, {"error": {"code": "TEST_MISMATCH"}}
        if status == 0:
            # Withhold the first response beyond the template's 10-second timeout.
            time.sleep(12)
            self.close_connection = True
            return
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        if status in (429, 500, 503):
            self.send_header("Retry-After", "1")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        self.respond(False)

    def do_POST(self):
        self.respond(True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=FAULTS, default="normal", nargs="?")
    args = parser.parse_args()
    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        server.hub = Hub(args.mode)
        server.errors = []
        print(f"in_BaseUrl = http://127.0.0.1:{server.server_port}", flush=True)
        print("Press Ctrl+C after the final execution to check results.", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            if server.errors:
                raise SystemExit("\n".join(server.errors))
            try:
                print(server.hub.verify())
            except ValueError as error:
                raise SystemExit(str(error))
