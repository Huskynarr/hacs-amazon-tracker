"""Tests for Amazon email parser."""

from datetime import date
import email
import email.mime.multipart
import email.mime.text

from custom_components.amazon_tracker.email_parser import (
    AmazonEmailParser,
    build_imap_search_query,
)


def _make_email(
    from_addr: str,
    subject: str,
    body: str,
    content_type: str = "text/plain",
    date_str: str = "Mon, 10 Feb 2025 14:30:00 +0100",
) -> bytes:
    """Create a raw email bytes object for testing."""
    if content_type == "text/html":
        msg = email.mime.multipart.MIMEMultipart("alternative")
        html_part = email.mime.text.MIMEText(body, "html", "utf-8")
        msg.attach(html_part)
    else:
        msg = email.mime.text.MIMEText(body, "plain", "utf-8")

    msg["From"] = from_addr
    msg["Subject"] = subject
    msg["Date"] = date_str
    msg["To"] = "user@example.com"

    return msg.as_bytes()


class TestAmazonEmailParser:
    """Test AmazonEmailParser class."""

    def setup_method(self):
        """Set up test fixtures."""
        self.parser = AmazonEmailParser(["amazon.de", "amazon.com", "amazon.fr"])

    def test_valid_sender_accepted(self):
        """Test that valid Amazon senders are accepted."""
        raw = _make_email(
            from_addr="order-update@amazon.de",
            subject="Versandt: Bestellung 123-4567890-1234567",
            body="Ihr Paket wurde mit DHL Trackingnummer 123456789012 versandt.",
        )
        result = self.parser.parse_email(raw)
        assert result is not None
        assert result["order_number"] == "123-4567890-1234567"

    def test_invalid_sender_rejected(self):
        """Test that non-Amazon senders are rejected."""
        raw = _make_email(
            from_addr="spam@evil.com",
            subject="Versandt: Bestellung 123-4567890-1234567",
            body="Fake package notification.",
        )
        result = self.parser.parse_email(raw)
        assert result is None

    def test_sender_with_display_name(self):
        """Test sender with display name format."""
        raw = _make_email(
            from_addr="Amazon.de <order-update@amazon.de>",
            subject="Versandt: Bestellung 123-4567890-1234567",
            body="Paket mit DHL versandt.",
        )
        result = self.parser.parse_email(raw)
        assert result is not None

    def test_no_order_number_returns_none(self):
        """Test that email without order number is ignored."""
        raw = _make_email(
            from_addr="order-update@amazon.de",
            subject="Amazon Newsletter",
            body="Check out our new deals!",
        )
        result = self.parser.parse_email(raw)
        assert result is None

    # --- German email tests ---

    def test_german_shipped_status(self):
        """Test detection of German shipped status."""
        raw = _make_email(
            from_addr="order-update@amazon.de",
            subject="Versandt: Ihre Bestellung 123-4567890-1234567",
            body="Ihr Paket wurde versandt.",
        )
        result = self.parser.parse_email(raw)
        assert result is not None
        assert result["status"] == "shipped"

    def test_german_delivered_status(self):
        """Test detection of German delivered status."""
        raw = _make_email(
            from_addr="order-update@amazon.de",
            subject="Zugestellt: Bestellung 123-4567890-1234567",
            body="Ihr Paket wurde zugestellt.",
        )
        result = self.parser.parse_email(raw)
        assert result is not None
        assert result["status"] == "delivered"

    def test_german_out_for_delivery(self):
        """Test detection of German out-for-delivery status."""
        raw = _make_email(
            from_addr="order-update@amazon.de",
            subject="Zustellung heute: Bestellung 123-4567890-1234567",
            body="Ihr Paket wird heute zugestellt.",
        )
        result = self.parser.parse_email(raw)
        assert result is not None
        assert result["status"] == "out_for_delivery"

    def test_german_carrier_dhl(self):
        """Test DHL carrier detection in German email."""
        raw = _make_email(
            from_addr="order-update@amazon.de",
            subject="Versandt: Bestellung 123-4567890-1234567",
            body="Ihr Paket wurde mit DHL Trackingnummer 123456789012 versandt.",
        )
        result = self.parser.parse_email(raw)
        assert result is not None
        assert result["carrier"] == "DHL"

    def test_german_carrier_hermes(self):
        """Test Hermes carrier detection in German email."""
        raw = _make_email(
            from_addr="order-update@amazon.de",
            subject="Versandt: Bestellung 123-4567890-1234567",
            body="Ihr Paket wurde durch Hermes versandt.",
        )
        result = self.parser.parse_email(raw)
        assert result is not None
        assert result["carrier"] == "Hermes"

    # --- English email tests ---

    def test_english_shipped_status(self):
        """Test detection of English shipped status."""
        raw = _make_email(
            from_addr="order-update@amazon.com",
            subject="Shipped: Your Order 123-4567890-1234567",
            body="Your package has been shipped with UPS.",
        )
        result = self.parser.parse_email(raw)
        assert result is not None
        assert result["status"] == "shipped"

    def test_english_delivered_status(self):
        """Test detection of English delivered status."""
        raw = _make_email(
            from_addr="order-update@amazon.com",
            subject="Delivered: Order 123-4567890-1234567",
            body="Your package has been delivered.",
        )
        result = self.parser.parse_email(raw)
        assert result is not None
        assert result["status"] == "delivered"

    def test_english_carrier_ups(self):
        """Test UPS carrier detection in English email."""
        raw = _make_email(
            from_addr="order-update@amazon.com",
            subject="Shipped: Order 123-4567890-1234567",
            body="Your package was shipped with UPS Tracking ID 1Z999AA10123456784.",
        )
        result = self.parser.parse_email(raw)
        assert result is not None
        assert result["carrier"] == "UPS"

    # --- French email tests ---

    def test_french_shipped_status(self):
        """Test detection of French shipped status."""
        raw = _make_email(
            from_addr="order-update@amazon.fr",
            subject="Expédié: Commande 123-4567890-1234567",
            body="Votre colis a été expédié.",
        )
        result = self.parser.parse_email(raw)
        assert result is not None
        assert result["status"] == "shipped"

    def test_french_delivered_status(self):
        """Test detection of French delivered status."""
        raw = _make_email(
            from_addr="order-update@amazon.fr",
            subject="Livré: Commande 123-4567890-1234567",
            body="Votre colis a été livré.",
        )
        result = self.parser.parse_email(raw)
        assert result is not None
        assert result["status"] == "delivered"

    # --- Tracking number extraction ---

    def test_tracking_number_dhl(self):
        """Test DHL tracking number extraction."""
        raw = _make_email(
            from_addr="order-update@amazon.de",
            subject="Versandt: Bestellung 123-4567890-1234567",
            body="Versandt mit DHL Trackingnummer: 123456789012",
        )
        result = self.parser.parse_email(raw)
        assert result is not None
        assert result["tracking_number"] == "123456789012"

    def test_tracking_number_amazon_logistics(self):
        """Test Amazon Logistics tracking number extraction."""
        raw = _make_email(
            from_addr="order-update@amazon.de",
            subject="Versandt: Bestellung 123-4567890-1234567",
            body="Versandt mit Amazon Logistics Trackingnummer TBA123456789012",
        )
        result = self.parser.parse_email(raw)
        assert result is not None
        assert result["carrier"] == "Amazon Logistics"

    def test_order_number_in_body(self):
        """Test order number extraction from body when not in subject."""
        raw = _make_email(
            from_addr="order-update@amazon.de",
            subject="Versandt: Ihre Amazon-Bestellung",
            body="Bestellnummer: 123-4567890-1234567\nIhr Paket wurde versandt.",
        )
        result = self.parser.parse_email(raw)
        assert result is not None
        assert result["order_number"] == "123-4567890-1234567"

    # --- HTML email tests ---

    def test_html_email_parsing(self):
        """Test that HTML emails are parsed correctly."""
        html_body = """
        <html><body>
        <p>Ihre Bestellung 123-4567890-1234567 wurde mit DHL versandt.</p>
        <p>Trackingnummer: 123456789012</p>
        </body></html>
        """
        raw = _make_email(
            from_addr="order-update@amazon.de",
            subject="Versandt: Bestellung 123-4567890-1234567",
            body=html_body,
            content_type="text/html",
        )
        result = self.parser.parse_email(raw)
        assert result is not None
        assert result["order_number"] == "123-4567890-1234567"

    # --- Delivery date extraction ---

    def test_german_delivery_date(self):
        """Test German delivery date extraction."""
        raw = _make_email(
            from_addr="order-update@amazon.de",
            subject="Versandt: Bestellung 123-4567890-1234567",
            body="Lieferung am 15.03.2025",
        )
        result = self.parser.parse_email(raw)
        assert result is not None
        assert result["estimated_delivery"] == "2025-03-15"

    def test_unconfigured_domain_ignored(self):
        """Test that emails from unconfigured domains are ignored."""
        parser = AmazonEmailParser(["amazon.de"])
        raw = _make_email(
            from_addr="order-update@amazon.com",
            subject="Shipped: Order 123-4567890-1234567",
            body="Your package shipped.",
        )
        result = parser.parse_email(raw)
        assert result is None


class TestBuildImapSearchQuery:
    """Test IMAP search query building."""

    def test_single_domain(self):
        """Test query with single domain."""
        query = build_imap_search_query(["amazon.de"], date(2025, 1, 1))
        assert 'FROM "@amazon.de"' in query
        assert "SINCE" in query

    def test_multiple_domains(self):
        """Test query with multiple domains."""
        query = build_imap_search_query(["amazon.de", "amazon.com"], date(2025, 1, 1))
        assert 'FROM "@amazon.de"' in query
        assert 'FROM "@amazon.com"' in query
        assert "OR" in query

    def test_since_date_format(self):
        """Test that the SINCE date is formatted correctly."""
        query = build_imap_search_query(["amazon.de"], date(2025, 2, 15))
        assert "15-Feb-2025" in query

    def test_unknown_domain_ignored(self):
        """Test that unknown domains are silently ignored."""
        query = build_imap_search_query(["amazon.invalid"], date(2025, 1, 1))
        assert "SINCE" in query


class TestSenderWhitelist:
    """Every non-marketing sender on a configured domain is accepted (local parts are localised)."""

    def test_localised_notification_senders_accepted(self):
        parser = AmazonEmailParser(["amazon.nl"])
        assert parser._is_valid_sender("Amazon.nl <verzending-volgen@amazon.nl>")
        assert parser._is_valid_sender("shipment-tracking@amazon.nl")
        assert parser._is_valid_sender("order-update@amazon.nl")

    def test_marketing_and_foreign_senders_rejected(self):
        parser = AmazonEmailParser(["amazon.nl"])
        assert not parser._is_valid_sender("store-news@amazon.nl")
        assert not parser._is_valid_sender("marketing@amazon.nl")
        assert not parser._is_valid_sender("order-update@amazon.de")
        assert not parser._is_valid_sender("order-update@amazon.nl.evil.example")
        assert not parser._is_valid_sender("nobody@example.com")

    def test_language_follows_domain_not_local_part(self):
        parser = AmazonEmailParser(["amazon.de", "amazon.nl"])
        assert parser._get_language_for_sender("shipment-tracking@amazon.de") == "de"
        assert parser._get_language_for_sender("Amazon <auto-confirm@amazon.nl>") == "nl"
        assert parser._get_language_for_sender("nobody@example.com") == "en"


class TestAmazonNlNotificationMail:
    """Real amazon.nl 'out for delivery' mail (English account language), 2026-09."""

    BODY = (
        "Your Orders\n\n    Your package is out for delivery!\nOrdered\n\nDispatched\n\nOut for delivery\n\n"
        "Delivered\n\nArriving today\n\nTomasz \u2013 AMSTERDAM, Noord-Holland\n\nOrder #\n408-9156604-2496332\n\n"
        "Track package\nhttps://www.amazon.nl/progress-tracker/package?_encoding=UTF8&orderId=408-9156604-2496332"
        "&packageIndex=0&shipmentId=TwFjwgvrw&vt=NOTIFICATIONS&ref_=p_btn_fed_track_package\n\n"
        "* Just for Men Mustache and Beard Hair Color Dark Brown M45\n  Quantity: 5\n"
    )

    def _mail(self):
        from email.message import EmailMessage

        msg = EmailMessage()
        msg["From"] = '"Amazon.nl" <verzending-volgen@amazon.nl>'
        msg["To"] = "someone@example.com"
        msg["Subject"] = "Out for delivery: 5 \u2018Just for Men Mustache and...\u2019"
        msg["Date"] = "Mon, 14 Sep 2026 11:57:38 +0000"
        msg.set_content(self.BODY)
        msg.add_alternative("<html><body>" + self.BODY.replace("\n", "<br>") + "</body></html>", subtype="html")
        return msg.as_bytes()

    def test_parses_status_date_and_product(self):

        result = AmazonEmailParser(["amazon.nl"]).parse_email(self._mail())
        assert result is not None
        assert result["order_number"] == "408-9156604-2496332"
        assert result["status"] == "out_for_delivery"
        assert result["estimated_delivery"] == "2026-09-14"  # "Arriving today" in a mail of 14 Sep
        assert result["product_name"] == "Just for Men Mustache and Beard Hair Color Dark Brown M45"

    def test_relative_tomorrow_and_weekday(self):
        from datetime import date, timedelta

        parser = AmazonEmailParser(["amazon.nl"])
        assert parser._extract_delivery_date("Arriving tomorrow\n") == (date.today() + timedelta(days=1)).isoformat()
        weekday = parser._extract_delivery_date("Delivery by Friday\n")
        assert weekday is not None and date.fromisoformat(weekday) > date.today()


class TestAmazonNlDispatchedLongProduct:
    """Real amazon.nl 'Dispatched' mail (English account language), 2026-10-04.

    Two misses on the live system: the UK-English subject word "Dispatched" was not a
    shipped pattern (status stayed "ordered"), and the 166-character product line beat the
    bullet pattern's 150-character cap, so the quoted phrase in the legal footer won.
    """

    PRODUCT = (
        "LocknLock PP Classic Storage Box with Lid and Handles, 16 L, 361 x 274 x 212 mm, "
        "100% Airtight, Semi-Transparent Storage Box, Storage Box with Lid for Household Items"
    )
    BODY = (
        "Your Orders\n\n    Your package was dispatched!\nOrdered\n\nDispatched\n\nOut for delivery\n\n"
        "Delivered\n\nArriving tomorrow\n\nTomasz – AMSTERDAM, Noord-Holland\n\nOrder #\n408-1138649-1135513\n\n"
        "Track package\nhttps://www.amazon.nl/progress-tracker/package?orderId=408-1138649-1135513\n\n"
        "* " + PRODUCT + "\n  Quantity: 1\n  32.32 EUR\n\nTotal\n32.32 EUR\n\n"
        'Please direct your request to: * Amazon EU Sarl for products marked with "Verkauf und Versand '
        'durch Amazon" ("Dispatched from and sold by Amazon"); or to * Amazon EU Sarl\n'
    )

    def _mail(self):
        from email.message import EmailMessage

        msg = EmailMessage()
        msg["From"] = '"Amazon.nl" <verzending-volgen@amazon.nl>'
        msg["To"] = "someone@example.com"
        msg["Subject"] = "Dispatched: ‘LocknLock PP Classic...’"
        msg["Date"] = "Sun, 04 Oct 2026 20:14:21 +0000"
        msg.set_content(self.BODY)
        return msg.as_bytes()

    def test_dispatched_is_shipped(self):
        result = AmazonEmailParser(["amazon.nl"]).parse_email(self._mail())
        assert result is not None
        assert result["status"] == "shipped"

    def test_long_bulleted_product_wins_over_legal_quote(self):
        result = AmazonEmailParser(["amazon.nl"]).parse_email(self._mail())
        assert result["product_name"] == self.PRODUCT[:100]

    def test_relative_date_counts_from_the_mail_not_from_today(self):
        # "Arriving tomorrow" in a mail of Sun 4 Oct 2026 22:14 local means Mon 5 Oct. Resolved
        # against today's date instead, every rescan pushed the ETA to "tomorrow" again and a
        # parcel delivered on 5 Oct stayed on the card for two weeks (live, 2026-10-17).
        result = AmazonEmailParser(["amazon.nl"]).parse_email(self._mail())
        assert result["estimated_delivery"] == "2026-10-05"
