"""Self-tests for the offline double. These tests do not start UiPath."""

import json
import threading
import unittest
from http.client import HTTPConnection
from http.server import HTTPServer

from mock_hub import Handler, Hub, REQUIRED, STAGES


def load(hub):
    hub.get("/context")
    hub.get("/config")
    for path in sorted(REQUIRED - {"/context", "/config"}):
        hub.get(path)


def submit(hub, key="S10:po"):
    path, body = hub.expected[key]
    return hub.post(path, key, json.dumps(body).encode())


def complete(hub):
    for stage in STAGES:
        for key, (path, _) in hub.expected.items():
            if path == stage and key not in hub.done:
                submit(hub, key)
    hub.verify()


class MockTests(unittest.TestCase):
    def setUp(self):
        self.hub = Hub("normal")
        load(self.hub)

    def test_write_order_and_duplicate(self):
        with self.assertRaisesRegex(ValueError, "before"):
            submit(self.hub, "A-low:decision")
        submit(self.hub)
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            submit(self.hub)

    def test_incomplete_reads_and_wrong_quantity(self):
        with self.assertRaisesRegex(ValueError, "mandatory reads"):
            submit(Hub("normal"))
        with self.assertRaisesRegex(ValueError, "Wrong body"):
            self.hub.post("/purchase-orders", "S10:po",
                          b'{"supplier_id":"S10","lines":[{"sku":"E-euro","quantity":14},'
                          b'{"sku":"Z-first","quantity":10}]}')

    def test_restart_after_po_decisions_notifications_and_report(self):
        for count in (1, 5, 9, len(self.hub.expected)):
            with self.subTest(count=count):
                hub = Hub("normal")
                load(hub)
                ordered = [k for stage in STAGES for k, (p, _) in hub.expected.items() if p == stage]
                for key in ordered[:count]:
                    submit(hub, key)
                load(hub)
                self.assertEqual(hub.get("/purchase-orders")[-1]["run_id"], "test-run")
                complete(hub)
                self.assertEqual(len(hub.committed), 15)

    def test_byte_change_on_replay(self):
        submit(self.hub)
        load(self.hub)
        with self.assertRaisesRegex(ValueError, "Changed request bytes"):
            self.hub.post("/purchase-orders", "S10:po", self.hub.bodies["S10:po"] + b" ")

    def test_lost_response(self):
        hub = Hub("lost-response")
        load(hub)
        self.assertEqual([submit(hub)[0] for _ in range(3)], [503, 429, 201])
        complete(hub)
        self.assertIn("NEW:po_created", hub.committed)

    def test_po_failure_with_rate_limit(self):
        hub = Hub("po-failure")
        load(hub)
        self.assertEqual([submit(hub)[0] for _ in range(4)], [500, 429, 500, 500])
        complete(hub)
        self.assertNotIn("NEW:po_created", hub.committed)
        self.assertIn("E-euro:stockout_risk", hub.committed)
        self.assertEqual(hub.expected["A-low:decision"][1]["reason_codes"], ["BUDGET_EXCEEDED"])

    def test_notification_skip(self):
        hub = Hub("notification-failure")
        load(hub)
        submit(hub)
        for key in hub.expected:
            if key.endswith(":decision"):
                submit(hub, key)
        self.assertEqual([submit(hub, "NEW:po_created")[0] for _ in range(3)], [500]*3)
        complete(hub)
        self.assertNotIn("NEW:po_created", hub.committed)

    def test_ambiguous_and_invalid_po_must_stop(self):
        for mode, codes in [("ambiguous", [503, 500, 500]), ("validation", [422])]:
            with self.subTest(mode=mode):
                hub = Hub(mode)
                load(hub)
                self.assertEqual([submit(hub)[0] for _ in codes], codes)
                hub.verify()
                with self.assertRaisesRegex(ValueError, "before"):
                    submit(hub, "E-euro:decision")
                if mode == "ambiguous":
                    load(hub)
                    complete(hub)

    def test_report_order(self):
        for key, (path, _) in self.hub.expected.items():
            if path != "/report":
                self.hub.done.add(key)
        rows = self.hub.expected["report"][1]["items"]
        with self.assertRaisesRegex(ValueError, "Wrong body"):
            self.hub.post("/report", "report", json.dumps({"items": rows[::-1]}).encode())

    def test_loopback_transport(self):
        with HTTPServer(("127.0.0.1", 0), Handler) as server:
            server.hub = self.hub
            server.errors = []
            worker = threading.Thread(target=server.serve_forever, daemon=True)
            worker.start()
            client = HTTPConnection(*server.server_address, timeout=3)
            try:
                client.request("GET", "/offers?sku=E-euro")
                self.assertEqual(json.load(client.getresponse())[0]["currency"], "EUR")
                path, body = self.hub.expected["S10:po"]
                client.request("POST", path, json.dumps(body), {"Idempotency-Key": "S10:po"})
                response = client.getresponse()
                self.assertEqual(response.status, 201)
                self.assertEqual(json.load(response), {"po_number": "NEW"})
                self.assertFalse(server.errors)
            finally:
                client.close()
                server.shutdown()
                worker.join()
