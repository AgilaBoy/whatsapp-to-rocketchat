cat << 'EOF' > CHANGELOG.de.md
🇬🇧 [English](CHANGELOG.md) | 🇩🇪 **Deutsch**

# Änderungsprotokoll (Changelog)

Alle wichtigen Änderungen am Projekt **WhatsApp to Rocket.Chat Importer** werden in dieser Datei dokumentiert.

Das Format orientiert sich an [Keep a Changelog](https://keepachangelog.com) und folgt der [Semantischen Versionierung](https://semver.org).

---

## – 06.12.2026

### Hinzugefügt
* **Automatische Aufteilung überlanger Nachrichten (Message Chunking):**
  * Extrem lange WhatsApp-Nachrichten (z. B. einkopierte Vertragstexte, Schriftsätze oder lange Protokolle), die das Zeichenlimit von Rocket.Chat überschreiten (`error-message-size-exceeded`), gehen nicht mehr verloren.
  * Der Importer zerlegt überlange Texte nun automatisch an sinnvollen Zeilenumbrüchen oder Leerzeichen in nummerierte Einzelblöcke (`*(Teil 1)*`, `*(Teil 2)*` usw.) und behält bei jedem Teil den ursprünglichen Zeitstempel sowie den Absender bei.
* **Konfigurierbares Zeichenlimit in der GUI (`Max. Zeichen/Nachricht`):**
  * Neues Eingabefeld in Abschnitt 3 der Oberfläche (Standardwert: `4500` Zeichen), um festzulegen, ab welcher Länge Nachrichten automatisch geteilt werden.
  * Der Wert wird beim Speichern der Konfiguration ebenfalls in der `config.json` gesichert.
* **Server-Limit direkt per Knopfdruck anpassen (`Server-Limit setzen (Admin)`):**
  * Neuer Button in der GUI, mit dem sich die globale Rocket.Chat-Servereinstellung `Message_MaxAllowedSize` direkt über die REST-API (`POST /api/v1/settings/Message_MaxAllowedSize`) hochsetzen lässt (sofern der verwendete Account Admin-Rechte besitzt).

### Behoben
* **Begrenzung langer Medien-Bildunterschriften:** Beschreibungen zu hochgeladenen Bildern oder PDFs (`rooms.media` / `rooms.mediaConfirm`) werden nun ebenfalls sicher auf `max_msg_len` begrenzt, damit Medien-Uploads bei sehr langen Begleittexten nicht vom Server abgewiesen werden.

---

## – 06.12.2026

### Hinzugefügt
* **Plattformübergreifende Desktop-GUI (`app.py`):** Entwickelt mit Python & Tkinter für Linux, Windows und macOS.
* **Zwei Import-Modi (`importer.py`):**
  * *ZIP-Modus:* Direkter Import offizieller WhatsApp-Chat-Exporte (`.zip` unter Android & iOS).
  * *Ordner-Modus:* Direkter Import entpackter Datenbanken aus dem [WhatsApp Chat Exporter](https://github.com) (`.txt` + `separated/`-Medienordner), um das Export-Größenlimit von WhatsApp zu umgehen.
* **Kompatibilität mit aktuellen Rocket.Chat-Versionen:** Unterstützung des 2-Schritt-Medien-Uploads (`rooms.media` + `rooms.mediaConfirm`) sowie abwärtskompatibler Einzel-Uploads.
* **Unicode-NFC-Normalisierung:** Automatischer Abgleich von Dateinamen zur Vermeidung fehlender Anhänge bei deutschen Umlauten (`ä`, `ö`, `ü`, `ß`).
* **Komfort- & Sicherheitsfunktionen:**
  * Verbindungstest (`/api/v1/me`).
  * Lokale Speicherung der Zugangsdaten (`config.json`, durch `.gitignore` geschützt).
  * Optionale Bereinigung des Ziel-Chats (`rooms.cleanHistory`) inklusive Sicherheitsabfrage.
  * Automatisierter GitHub-Actions-Workflow (`.github/workflows/release.yml`) zum Erstellen fertiger Windows- (`.exe`) und Linux-Programmdateien bei jedem Versions-Tag.
EOF
