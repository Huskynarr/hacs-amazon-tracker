"""Experimental Amazon Data Portability client; not enabled by Home Assistant.

Only physical orders are supported. No shipment state is inferred from orders.
All network operations are synchronous; use an executor in async applications.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from getpass import getpass
import json
import re
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from uuid import UUID

API = "https://intake.eu-west-1.portability.data.amazon"
TOKEN_URL = "https://api.amazon.co.uk/auth/o2/token"
SCOPE = "portability::physical_orders"
SCOPE_ID = "portability-physical-orders"
MAX_BYTES = 16 * 1024 * 1024  # deliberately bounded for local installations
MAX_PAGES = 100
MAX_RECORDS = 100_000


class PortabilityError(RuntimeError):
    """Sanitized failure; do not include tokens, URLs or response bodies."""

    def __init__(self, message: str, status: int | None = None) -> None:
        super().__init__(message)
        self.status = status


class NoRedirect(HTTPRedirectHandler):
    """Never forward tokens or signed URLs to a redirect target."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def request_json(method: str, url: str, *, token: str | None = None,
                 form: dict[str, str] | None = None) -> Any:
    """Perform a bounded TLS request without exposing credentials in errors."""
    headers = {"Accept": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = urlencode(form).encode() if form is not None else None
    if data is not None:
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    try:
        req = Request(url, data=data, headers=headers, method=method)
        with build_opener(NoRedirect()).open(req, timeout=30) as response:
            payload = response.read(MAX_BYTES + 1)
        if len(payload) > MAX_BYTES:
            raise PortabilityError("Response exceeds the local size limit")
        return json.loads(payload)
    except HTTPError as exc:
        raise PortabilityError(f"Amazon HTTP {exc.code}", exc.code) from None
    except (URLError, OSError, ValueError):
        raise PortabilityError("Network or JSON response error") from None


def signed_s3_url(value: Any) -> str:
    """Accept HTTPS Amazon S3 hosts only; never send an OAuth header here."""
    if not isinstance(value, str):
        raise PortabilityError("Missing record download URL")
    try:
        parsed = urlsplit(value)
        host = parsed.hostname or ""
        valid = re.fullmatch(
            r"(?:[a-z0-9][a-z0-9.-]*\.)?s3(?:[.-][a-z0-9-]+)*\.amazonaws\.com",
            host,
        )
        if (parsed.scheme != "https" or not valid or parsed.username
                or parsed.password or parsed.port not in (None, 443)
                or not parsed.query or parsed.fragment):
            raise PortabilityError("Untrusted record download URL")
    except ValueError:
        raise PortabilityError("Invalid record download URL") from None
    return value


@dataclass(frozen=True)
class Tokens:
    access_token: str = field(repr=False)
    expires_in: int
    refresh_token: str | None = field(default=None, repr=False)


@dataclass(frozen=True)
class PhysicalOrder:
    order_id: str
    marketplace: str
    order_date: str | None
    product_name: str | None
    asin: str | None
    quantity: int | None
    total_owed: Decimal | None
    currency: str | None

    @classmethod
    def from_record(cls, record: Any) -> PhysicalOrder:
        if not isinstance(record, dict):
            raise PortabilityError("Invalid order record")
        order_id, marketplace = record.get("orderId"), record.get("marketplace")
        if not isinstance(order_id, str) or not order_id or not isinstance(marketplace, str) or not marketplace:
            raise PortabilityError("Missing order identifier or marketplace")

        def optional_string(key: str) -> str | None:
            value = record.get(key)
            return value if isinstance(value, str) else None

        quantity = record.get("quantity")
        if not isinstance(quantity, int) or isinstance(quantity, bool) or quantity < 0:
            quantity = None
        total = record.get("totalOwed")
        try:
            amount = Decimal(str(total)) if total is not None else None
            if amount is not None and not amount.is_finite():
                amount = None
        except InvalidOperation:
            amount = None
        return cls(order_id, marketplace, optional_string("orderDate"),
                   optional_string("productName"), optional_string("asin"),
                   quantity, amount, optional_string("currencyCode"))


def _tokens(payload: Any) -> Tokens:
    if not isinstance(payload, dict):
        raise PortabilityError("Unexpected token response")
    access, expires, refresh = (payload.get(k) for k in ("access_token", "expires_in", "refresh_token"))
    if not isinstance(access, str) or not access or type(expires) is not int or expires <= 0:
        raise PortabilityError("Invalid token response")
    return Tokens(access, expires, refresh if isinstance(refresh, str) else None)


def exchange_code(client_id: str, client_secret: str, code: str, redirect_uri: str) -> Tokens:
    """Exchange an authorization code obtained from the approved OAuth flow."""
    return _tokens(request_json("POST", TOKEN_URL, form={
        "grant_type": "authorization_code", "client_id": client_id,
        "client_secret": client_secret, "code": code, "redirect_uri": redirect_uri,
    }))


def refresh_access(client_id: str, client_secret: str, refresh_token: str) -> Tokens:
    """Refresh after expiry; caller owns secure token persistence."""
    return _tokens(request_json("POST", TOKEN_URL, form={
        "grant_type": "refresh_token", "client_id": client_id,
        "client_secret": client_secret, "refresh_token": refresh_token,
    }))


def _query_id(value: Any) -> str:
    try:
        return str(UUID(value))
    except (ValueError, TypeError, AttributeError):
        raise PortabilityError("Missing or invalid data query ID") from None


class PortabilityClient:
    """One customer's explicitly authorized, physical-orders-only client."""

    def __init__(self, access_token: str) -> None:
        if not access_token:
            raise ValueError("Access token required")
        self._access_token = access_token
        self._pending: str | None = None

    def create_query(self) -> str:
        """Create once; retain the ID until completion or cancellation."""
        if self._pending:
            raise PortabilityError("An existing query is pending")
        result = request_json("POST", f"{API}/{SCOPE_ID}/data-queries", token=self._access_token)
        if not isinstance(result, dict):
            raise PortabilityError("Invalid create-query response")
        self._pending = _query_id(result.get("id"))
        return self._pending

    def import_completed(self, query_id: str) -> list[PhysicalOrder]:
        """Call only after a trusted COMPLETED notification for this customer.

        The caller must correlate and authenticate SNS messages, not just parse
        their contents. No polling or public webhook is provided by this module.
        """
        query_id = _query_id(query_id)
        if self._pending is not None and self._pending != query_id:
            raise PortabilityError("Query does not match pending request")
        path = f"{API}/{SCOPE_ID}/data-queries/{query_id}/records"
        page_token = ""
        seen: set[str] = set()
        orders: list[PhysicalOrder] = []
        for _ in range(MAX_PAGES):
            params: dict[str, str | int] = {"maxResults": 25}
            if page_token:
                params["nextPageToken"] = page_token
            page = request_json("GET", f"{path}?{urlencode(params)}", token=self._access_token)
            if not isinstance(page, dict) or not isinstance(page.get("records"), list):
                raise PortabilityError("Invalid list-records response")
            for entry in page["records"]:
                if not isinstance(entry, dict):
                    raise PortabilityError("Invalid record descriptor")
                schema = request_json("GET", signed_s3_url(entry.get("schema")))
                data = request_json("GET", signed_s3_url(entry.get("file")))
                # Fail closed on unexpected schemas. Full JSON Schema validation
                # is deferred until the sandbox response format can be verified.
                if not isinstance(schema, dict) or schema.get("type") != "array" or not isinstance(data, list):
                    raise PortabilityError("Unsupported physical-order file format")
                if len(orders) + len(data) > MAX_RECORDS:
                    raise PortabilityError("Local order count limit exceeded")
                orders.extend(PhysicalOrder.from_record(item) for item in data)
            page_token = page.get("nextPageToken") or ""
            if not page_token:
                self._pending = None
                return orders
            if not isinstance(page_token, str) or page_token in seen:
                raise PortabilityError("Invalid or repeated page token")
            seen.add(page_token)
        raise PortabilityError("Local page limit exceeded")


def main() -> int:
    """Manual smoke test; prompts for secrets and never prints personal orders."""
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("create", help="Create one data query")
    fetch = commands.add_parser("fetch", help="Import only after trusted COMPLETED notification")
    fetch.add_argument("query_id")
    fetch.add_argument("--completed", action="store_true", required=True)
    args = parser.parse_args()
    client = PortabilityClient(getpass("Authorized LWA access token: "))
    try:
        if args.command == "create":
            print("Query ID:", client.create_query())
            print("Keep this ID and wait for the verified COMPLETED notification.")
        else:
            orders = client.import_completed(args.query_id)
            print(f"Imported {len(orders)} physical order rows (no personal data printed).")
    except PortabilityError as exc:
        print(f"Data portability request failed: {exc}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
