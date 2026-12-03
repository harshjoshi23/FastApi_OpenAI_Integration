"""Order validation without provider credentials or network calls."""

import sys
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from App.main import app


class OrderValidationTest(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_both_order_routes_reject_nonpositive_quantities(self):
        for units in (0, -1):
            with self.subTest(units=units):
                query = self.client.post("/orders", params={"product": "book", "units": units})
                body = self.client.post("/orders_pydantic", json={"product": "book", "units": units})
                self.assertEqual(query.status_code, 422)
                self.assertEqual(body.status_code, 422)

    def test_positive_orders_preserve_success_response(self):
        for response in (
            self.client.post("/orders", params={"product": "book", "units": 2}),
            self.client.post("/orders_pydantic", json={"product": "book", "units": 2}),
        ):
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json(), {"message": "Order for 2 units of book placed successfully."})
