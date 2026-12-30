# Privacy Notice / Datenschutzerklärung

**Amazon Package Tracker for Home Assistant — Huskynarr**

> Draft for review, 30 December 2026. Amazon Data Portability is a planned, not yet approved or implemented feature.

## English

### Contact

Project maintainer: Sebastian Selinger (Huskynarr), individual developer, Germany.
Privacy contact: admin@huskynarr.de.

### Current integration: IMAP

The open-source integration runs inside the user's self-hosted Home Assistant instance. It connects to the configured mailbox and folder using the user's IMAP server, port, account identifier and password or app-specific password. It searches for relevant Amazon notification emails and extracts order numbers, product names, package status, carriers, tracking numbers and expected delivery dates where available. Email contents may be processed temporarily for parsing. Extracted information is displayed as Home Assistant sensors and dashboards.

Package records and connection configuration are stored in the user's Home Assistant environment. The project documentation describes cleanup of package records older than 60 days and configurable display windows. Home Assistant history, backups, user-configured automations and other services may retain or disclose copies independently. Use a restricted mailbox or app-specific password, TLS and a secured Home Assistant instance.

### Planned optional Amazon Data Portability API

Subject to Amazon approval and implementation, customers may authorize access to their physical order data via Login with Amazon (OAuth 2.0), scope portability::physical_orders. Data may include order ID, date, product name, ASIN, marketplace, quantity and price; shipment details would be processed only if officially available and authorized. OAuth tokens and notification metadata will support the authorized connection. Local processing without a developer-operated order-data database is the design goal. Actual endpoint, recipients, token storage, retention and deletion mechanisms must be documented before activation.

### Purposes, legal basis and recipients

The purpose is displaying and tracking the user's own orders. Where GDPR applies, consent (Article 6(1)(a)) is intended for optional API data access, and legitimate interest in responding to project and support enquiries (Article 6(1)(f)) may apply to contact data. Providing credentials or authorization is voluntary, but the corresponding data source cannot function without it. Users control local processing.

The IMAP connection communicates with the user's email provider; the planned API communicates with Amazon. GitHub/HACS distributes the software. GitHub independently processes information when users visit its website or submit issues. Never post credentials, tokens, order numbers or email contents in public issues. No advertising, sale of order data or central developer collection of order contents is planned. User-configured third-party cloud, backup and automation services are outside the project's control. Future developer-operated services or cross-border transfers will be documented before release.

### Retention, withdrawal and rights

Users can stop IMAP access by disabling or removing the integration or revoking mailbox credentials, and should remove locally retained records and backups as needed. For the planned API, users will be able to withdraw authorization and stop new imports; existing copies must be handled under the documented deletion procedure. Support contact data is retained as necessary to resolve requests, subject to statutory retention requirements.

Where applicable, users have rights of access, correction, erasure, restriction, portability, objection, withdrawal of consent prospectively and complaint to a competent data protection authority. No automated decision-making with legal or similarly significant effects is intended. Contact admin@huskynarr.de with privacy questions.

See also [Amazon's privacy notice](https://www.amazon.de/gp/help/customer/display.html?nodeId=GX7NJQ4ZB8MHFRNJ) and [GitHub's privacy statement](https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement). This independent project is not affiliated with or endorsed by Amazon.

## Deutsch

### Kontakt

Projektbetreiber: Sebastian Selinger (Huskynarr), Privatentwickler, Deutschland.
Datenschutzkontakt: admin@huskynarr.de.

### Aktuelle Integration: IMAP

Die Open-Source-Integration läuft auf der eigenen Home-Assistant-Instanz des Nutzers. Sie verbindet sich mit dem konfigurierten Postfach und Ordner über IMAP. Dazu werden Server, Port, Benutzerkennung und Passwort bzw. App-Passwort verwendet. Relevante Amazon-Benachrichtigungs-E-Mails werden durchsucht und daraus Bestellnummern, Produktnamen, Paketstatus, Versanddienstleister, Sendungsnummern und voraussichtliche Liefertermine extrahiert, sofern verfügbar. Für die Auswertung können E-Mail-Inhalte vorübergehend verarbeitet werden.

Die Konfiguration und extrahierten Paketdaten werden in der jeweiligen Home-Assistant-Umgebung gespeichert. Laut Projektdokumentation werden ältere Paketdatensätze nach 60 Tagen bereinigt; Anzeigezeiträume sind konfigurierbar. Home-Assistant-Verläufe, Backups, Automationen und vom Nutzer eingerichtete Dienste können Daten unabhängig davon speichern oder weitergeben. Nutzer sollten einen eingeschränkten Postfachzugang, TLS und sichere Zugangsdaten verwenden.

### Geplante optionale Amazon Data Portability API

Vorbehaltlich der Freigabe und Implementierung soll der Nutzer den Zugriff auf eigene physische Bestellungen über Login with Amazon (OAuth 2.0) ausdrücklich autorisieren können (Scope: portability::physical_orders). Dazu gehören Bestellnummern, Datum, Produktname, ASIN, Marktplatz, Menge und Preis. Versanddaten werden nur dann verarbeitet, wenn Amazon sie offiziell bereitstellt und der Nutzer den Zugriff autorisiert. Zugangstokens und Benachrichtigungsmetadaten dienen der technischen Verbindung. Geplant ist lokale Verarbeitung ohne zentrale Huskynarr-Bestelldatenbank. Endpunkte, Empfänger, Tokenspeicherung, Aufbewahrung und Löschung werden vor Aktivierung verbindlich dokumentiert.

### Zwecke, Rechtsgrundlage und Empfänger

Zweck ist die Anzeige und Verfolgung der eigenen Bestellungen. Soweit die DSGVO anwendbar ist, ist Einwilligung nach Art. 6 Abs. 1 lit. a DSGVO für den optionalen API-Zugriff vorgesehen; für die Bearbeitung von Projekt- und Supportanfragen kann das berechtigte Interesse nach Art. 6 Abs. 1 lit. f DSGVO einschlägig sein. Autorisierung und Bereitstellung von Postfachdaten sind freiwillig; ohne diese funktioniert die entsprechende Datenquelle nicht.

IMAP kommuniziert mit dem E-Mail-Anbieter des Nutzers, der geplante API-Zugriff mit Amazon. GitHub/HACS dient der Softwareverteilung. Bei Nutzung von GitHub verarbeitet der Plattformanbieter Daten eigenständig. Bitte keine Passwörter, Tokens, Bestellnummern oder E-Mail-Inhalte in öffentliche Issues einstellen. Werbung, Verkauf von Bestelldaten und zentrale Sammlung durch Huskynarr sind nicht vorgesehen. Vom Nutzer eingerichtete Cloud-, Backup- und Automationsdienste liegen außerhalb der Kontrolle des Projekts. Künftige betreiberseitige Dienste und Drittlandübermittlungen werden vor Inbetriebnahme dokumentiert.

### Speicherdauer, Widerruf und Rechte

IMAP-Zugriff lässt sich durch Deaktivieren/Entfernen der Integration oder Sperren der Zugangsdaten beenden. Verbliebene lokale Datensätze, Verläufe und Backups müssen gegebenenfalls separat gelöscht werden. Beim geplanten API-Zugriff soll die Einwilligung widerrufen und der Import gestoppt werden können. Für gespeicherte Daten gilt dann das dokumentierte Löschverfahren. Support-Kontaktdaten werden nur so lange aufbewahrt, wie dies zur Bearbeitung erforderlich ist, vorbehaltlich gesetzlicher Aufbewahrungspflichten.

Soweit anwendbar, bestehen Rechte auf Auskunft, Berichtigung, Löschung, Einschränkung, Datenübertragbarkeit, Widerspruch und Widerruf einer Einwilligung mit Wirkung für die Zukunft sowie auf Beschwerde bei einer zuständigen Datenschutzaufsichtsbehörde. Es ist keine automatisierte Entscheidungsfindung mit rechtlicher oder vergleichbar erheblicher Wirkung vorgesehen. Datenschutzanfragen: admin@huskynarr.de.

Siehe auch die Datenschutzhinweise von [Amazon](https://www.amazon.de/gp/help/customer/display.html?nodeId=GX7NJQ4ZB8MHFRNJ) und [GitHub](https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement). Dieses unabhängige Projekt ist nicht mit Amazon verbunden.
