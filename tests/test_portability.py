"""Offline smoke tests for the experimental Data Portability client."""
from __future__ import annotations

import importlib.util
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

MODULE = Path(__file__).resolve().parents[1] / "custom_components/amazon_tracker/portability.py"
SPEC = importlib.util.spec_from_file_location("portability_under_test", MODULE)
assert SPEC and SPEC.loader
portability = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = portability
SPEC.loader.exec_module(portability)

QUERY = "a1111111-b222-c333-d444-e55555555555"
SCHEMA = "https://bucket.s3.eu-west-1.amazonaws.com/schema?signature=fake"
DATA = "https://bucket.s3.eu-west-1.amazonaws.com/data?signature=fake"
ROW = {
    "orderId": "test-order", "marketplace": "DE", "productName": "Test",
    "quantity": 2, "totalOwed": "21.30", "currencyCode": "EUR",
}


class PortabilityTests(unittest.TestCase):
    def test_create_id_and_pending_guard(self):
        with patch.object(portability, "request_json", return_value={"id": QUERY}) as call:
            client = portability.PortabilityClient("fake-access-token")
            self.assertEqual(client.create_query(), QUERY)
            with self.assertRaises(portability.PortabilityError):
                client.create_query()
            self.assertEqual(call.call_count, 1)

    def test_import_pagination_no_token_on_s3(self):
        pages = [
            {"records": [{"schema": SCHEMA, "file": DATA}], "nextPageToken": "next"},
            {"type": "array"}, [ROW], {"records": [], "nextPageToken": ""},
        ]
        with patch.object(portability, "request_json", side_effect=pages) as call:
            orders = portability.PortabilityClient("fake").import_completed(QUERY)
        self.assertEqual(len(orders), 1)
        self.assertEqual(orders[0].order_id, "test-order")
        self.assertEqual(str(orders[0].total_owed), "21.30")
        self.assertFalse(hasattr(orders[0], "shipment_status"))
        self.assertEqual(call.call_args_list[1].kwargs, {})
        self.assertEqual(call.call_args_list[2].kwargs, {})
        self.assertIn("nextPageToken=next", call.call_args_list[3].args[1])

    def test_reject_unsafe_download_hosts(self):
        for url in [
            "http://bucket.s3.amazonaws.com/file?sig=1",
            "https://evil.example.com/file?sig=1",
            "https://bucket.s3.amazonaws.com.evil.example/file?sig=1",
            "https://user@bucket.s3.amazonaws.com/file?sig=1",
        ]:
            with self.subTest(url=url), self.assertRaises(portability.PortabilityError):
                portability.signed_s3_url(url)

    def test_invalid_id_and_record(self):
        with self.assertRaises(portability.PortabilityError):
            portability.PortabilityClient("fake").import_completed("../malicious")
        with self.assertRaises(portability.PortabilityError):
            portability.PhysicalOrder.from_record({"productName": "no identifier"})

    def test_refresh_token_hidden_from_repr(self):
        with patch.object(portability, "request_json", return_value={
            "access_token": "SECRET_ACCESS", "expires_in": 3600, "refresh_token": "SECRET_REFRESH",
        }) as call:
            tokens = portability.refresh_access("client", "secret", "refresh")
        self.assertNotIn("SECRET_", repr(tokens))
        self.assertEqual(call.call_args.kwargs["form"]["grant_type"], "refresh_token")

    def test_repeated_page_token_rejected(self):
        with patch.object(portability, "request_json", return_value={"records": [], "nextPageToken": "loop"}):
            with self.assertRaises(portability.PortabilityError):
                portability.PortabilityClient("fake").import_completed(QUERY)

    def test_does_not_import_unknown_schema(self):
        with patch.object(portability, "request_json", side_effect=[
            {"records": [{"schema": SCHEMA, "file": DATA}]}, {"type": "object"}, [ROW],
        ]):
            with self.assertRaises(portability.PortabilityError):
                portability.PortabilityClient("fake").import_completed(QUERY)


if __name__ == "__main__":
    unittest.main()
