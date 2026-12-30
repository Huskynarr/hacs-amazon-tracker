# Amazon Data Portability — experimental integration foundation

This branch adds an isolated Python client and an offline test suite. It does
not change IMAP, sensors, the existing configuration flow, or request any new
permission. There is no live API access yet. Amazon's identity/security review
and allowlisting must complete first.

## API workflow

- LWA authorization scope: `portability::physical_orders`.
- Data query scope ID: `portability-physical-orders`.
- The EU endpoints used by the client are the documented Dublin intake API and
  EU LWA token endpoint.
- Create one query per authorized customer/scope and retain its ID.
- Wait for a **verified** SNS notification with status `COMPLETED` for that
  query before listing results. Do not retry create while a query is pending.
- List records with pagination and download corresponding S3 JSON schema/data
  immediately; Amazon documents links that expire after five minutes and a
  one-hour list window after notification.
- Import physical order rows. The published schema has no shipment status,
  carrier, tracking number or estimated delivery date. Keep IMAP as the
  independent shipping data source; do not assume new orders are undelivered.

## Offline test

From the repository root, without Home Assistant or credentials:

```sh
python tests/test_portability.py -v
```

## Manual smoke test after approval

1. Configure the approved LWA return URL and consent flow. Obtain an authorized
   access token for the physical-orders scope using an approved client. Do not
   put tokens or client secrets in this repository, in screenshots or in shell
   history. The module supplies code-exchange and refresh helpers for use in a
   future server-side flow. It does not implement browser consent or token storage.
2. Run the following in a trusted local terminal. Enter the token at the hidden
   prompt. Store the returned query ID privately.
   ```sh
   python custom_components/amazon_tracker/portability.py create
   ```
3. In the approved notification receiver, validate the SNS signature and topic,
   match the notification to this customer and query, and confirm COMPLETED.
   Do not rely on an unverified payload. Then immediately run:
   ```sh
   python custom_components/amazon_tracker/portability.py fetch QUERY_ID --completed
   ```
   Use a valid access token for the same customer. This smoke test prints only
   an imported row count and does not persist order data.

## Before Home Assistant activation

- Confirm Amazon permits distributed self-hosted HACS clients and how
  app credentials and publicly reachable HTTPS callbacks must be configured.
- Implement secure OAuth state/PKCE as supported, secret/token storage and
  revocation, per-customer persistent query correlation, SNS signature and
  topic validation, replay protection, and subscription confirmation.
- Validate against the actual sandbox schema with a full JSON Schema validator,
  confirm S3 URL patterns and payload sizes; this prototype deliberately caps
  response size, pagination and record count. Schema/type checks are partial.
- Wire the API client through an async executor and the coordinator/config
  flow as an optional data source. Preserve IMAP behaviour and do not infer
  shipment status from order history. Add tests for merging repeated items,
  cancellations, refresh expiry, cleanup and failures before releasing.
- Align the privacy notice with the final architecture before production.

Official references: [API reference](https://developer.amazon.com/docs/amazon-data-portability/api-reference.html),
[sample queries](https://developer.amazon.com/docs/amazon-data-portability/sample-queries.html),
[authorization](https://developer.amazon.com/docs/amazon-data-portability/lwa-access-token.html),
[notification](https://developer.amazon.com/docs/amazon-data-portability/wait-notification.html),
[physical orders scope](https://developer.amazon.com/docs/amazon-data-portability/available-scopes-category-2.html#physical-orders).
