# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.2.6] - 2027-01-01

### Added
- Publish `amazon_tracker.zip` as a release asset for the Home Assistant Marketplace and manual installation.

### Changed
- Update both installation guides to use the Marketplace, with a legacy HACS link for older Home Assistant versions.

## [1.2.5] - 2027-01-01

### Fixed
- Load CA certificates outside the Home Assistant event loop during setup and reconnect. TLS certificate validation stays enabled.

## [1.2.4] - 2026-10-17

### Fixed
- The estimated delivery date was filled once and never changed, so a later mail that moves it ("Now arriving Friday") was ignored. It now follows the newest mail (by the mail's own `Date`) that states a date; an older mail only fills a missing one.
- `last_updated` was overwritten by whichever mail was merged last. A rescan re-reads old mails after newer ones, which rolled it back (and with it the package age) and marked every package as changed on every scan. It now only moves forward.

## [1.2.3] - 2026-10-17

### Fixed
- Relative delivery words ("Arriving tomorrow", "Delivery Friday") and year-less dates were resolved against the day the mail was *parsed*, not the day it was *sent*. Every rescan of an old mail (start-up, reconnect, `scan_now`) moved its estimated delivery forward again, so a parcel delivered on 5 Oct showed as "arriving today" on 17 Oct. The mail's own `Date` header (as a local calendar day) is the reference now.

## [1.2.2] - 2026-10-07

### Fixed
- UK-English subjects ("Dispatched: ...", used by amazon.nl and amazon.co.uk) were not recognised as shipped, so the package stayed "ordered".
- Product names longer than 150 characters failed the bulleted-item pattern and the parser fell back to a quoted phrase from the legal footer ("Verkauf und Versand durch Amazon"). The cap is 400 characters now; the stored name is still cut at 100.

## [1.2.1] - 2026-09-14

### Fixed
- **aioimaplib 2.x compatibility** (Home Assistant 2025.x/2026.x ship 2.0.1): the IDLE loop awaited the synchronous `idle_done()` and crashed with `'NoneType' object can't be awaited` on every server push, so new mails were never picked up; it now uses the future returned by `idle_start()` and calls `idle_done()` synchronously.
- SEARCH/FETCH were issued while an IDLE was pending; the server does not answer until DONE, so `scan_now` and reconnect scans failed with an empty `CommandTimeout`. Commands now wake the IDLE loop (`stop_wait_server_push()` — `idle_done()` alone never wakes `wait_server_push()`), the loop sends DONE and stays out of IDLE until the command has finished; a lock serialises the connection.
- **No mail was ever parsed on aioimaplib 2.x**: the RFC822 literal in a FETCH response is a `bytearray`, and the `isinstance(line, bytes)` filter skipped it. `bytearray` is accepted now.
- Once a real mail was stored, every setup failed with `TypeError: can't subtract offset-naive and offset-aware datetimes` (mail dates carry a timezone, the store compared them with naive `datetime.now()`). Timestamps are normalised to aware UTC.
- `services.yaml` added (`scan_now`, `remove_package`), which also removes the "Failed to load services.yaml" error at startup.
- Config and options flows could not be rendered by Home Assistant's form serializer (`vol.All([vol.In(...)])`) → "Unknown error occurred" after the IMAP step. Both flows now use `cv.multi_select` and validate that at least one domain is selected.

### Changed
- Notification mails from every non-marketing sender on a configured domain are accepted — Amazon localises the local part per marketplace (`order-update@amazon.de`, `verzending-volgen@amazon.nl`, `shipment-tracking@amazon.com`, …) — and the IMAP search matches the domain; language is derived from the sender's domain.
- Error logs use `%r` so exceptions without a message (e.g. `CommandTimeout`) are still identifiable.
- Delivery date: relative phrases ("Arriving today/tomorrow/<weekday>", German/Dutch equivalents) are understood — the amazon.nl/.com notification mails carry no absolute date. Product name: bulleted item lines (`* <product>` / `Quantity:`) are recognised.
- `requirements`: `aioimaplib>=2.0.0`.

## [1.2.0] - 2026-08-08

### Added
- 7 new Amazon domains: amazon.com.au, amazon.nl, amazon.pl, amazon.se, amazon.com.mx, amazon.in, amazon.co.jp
- Config-flow translations for Dutch (nl), Polish (pl), Swedish (sv), Japanese (ja)
- Italian language support: subject patterns, carrier patterns, month names, it.json translation
- Tracking number patterns for 9 carriers: Royal Mail, USPS, Colissimo, Chronopost, Correos, SEUR, Poste Italiane, SDA, BRT
- HA services: `scan_now` (manual IMAP email scan) and `remove_package` (remove package from store)
- 19 bundled carrier logo SVGs in `static/carrier-logos/`
- Coordinator test coverage (9 tests)
- Sensor test coverage (15 tests)
- Ruff linting in CI with custom rule config
- Pre-commit hooks (ruff check+format, trailing whitespace, YAML/JSON validation)
- pyproject.toml (replaces pytest.ini + requirements.txt)
- Basedpyright type-checking in CI
- Coverage reporting with pytest-cov + codecov upload
- MIT LICENSE file
- SECURITY.md with private vulnerability reporting instructions
- CODE_OF_CONDUCT.md (Contributor Covenant v2.0)
- CONTRIBUTING.md with dev setup and PR process
- .github/FUNDING.yml (GitHub Sponsors, Ko-fi, Buy Me a Coffee)
- Issue templates: bug_report.md, feature_request.md, config.yml
- Pull request template with checklist
- .github/dependabot.yml for pip and GitHub Actions
- "Open in HACS" button in README
- "Sponsor this Project" section with badges
- AGENTS.md knowledge base (root + 4 subdirectories)

### Changed
- Bumped minimum Home Assistant version from 2024.1.0 to 2025.6.0
- Pass `config_entry=entry` explicitly to DataUpdateCoordinator (required since HA 2026.8)
- Overhauled README: 8 badges, domain table, options table, carrier logos guide, debug guide
- Manifest keys sorted alphabetically (hassfest requirement)
- Removed root-level manifest.json (caused phantom integration in hassfest)
- hacs.json: removed deprecated `domains` and `iot_class` keys
- Brand icon added for HACS validation

### Fixed
- Sensor leak: AmazonPackageSensor entities are now removed when packages leave the active list
- Card memory leak: both Lovelace cards now unsubscribe from `state_changed` in `disconnectedCallback`
- Locale-dependent IMAP date: `build_imap_search_query` now hardcodes English month abbreviations instead of using `strftime`
- Private attribute access: coordinator uses `ImapClient.is_connected` property instead of `_client`
- Italian emails from amazon.it now parse correctly (were falling back to English defaults)

## [1.1.0] - 2026-08-08

### Added
- Amazon Canada (amazon.ca) domain support
- Canada Post carrier tracking patterns

### Fixed
- Issue #1: Multi-domain selection was already implemented; amazon.ca added as selectable domain
- Issue #3: 404 login page error (from old web scraping) and duplicate unique IDs (old format without entry_id) — both resolved by IMAP email parsing migration
- Issue #4: Amazon Canada support added as requested

## [1.0.0] - 2025-02-15

### Added
- Initial release
- IMAP IDLE push notification support for real-time package tracking
- Multi-domain support: amazon.de, amazon.com, amazon.co.uk, amazon.fr, amazon.es, amazon.it, amazon.ie
- Multi-language email parsing (German, English, French, Spanish)
- Carrier detection: DHL, DPD, Hermes, UPS, GLS, FedEx, Amazon Logistics, Deutsche Post
- Per-package sensors with status, tracking number, carrier, delivery date
- Aggregate "pending packages" sensor
- Custom Lovelace cards: amazon-tracker-card, pending-packages-card
- UI-only configuration (no YAML)
- Persistent storage via HA Store API
- Forward-only status progression (ordered → shipped → out_for_delivery → delivered)
