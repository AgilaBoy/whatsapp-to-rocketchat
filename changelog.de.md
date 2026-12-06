🇬🇧 [English](changelog.md) | 🇩🇪 **Deutsch**

# Änderungsprotokoll (Changelog)

Alle wichtigen Änderungen am Projekt **WhatsApp to Rocket.Chat Importer** werden in dieser Datei dokumentiert.

Das Format orientiert sich an [Keep a Changelog](https://keepachangelog.com) und folgt der [Semantischen Versionierung](https://semver.org).

---

## [0.1.2] – 06.12.2026

### Hinzugefügt
* **Persistentes Sitzungsprotokoll (`result.log`):**
  * Jeder Lauf schreibt eine zeitgestempelte Log-Datei ins Arbeitsverzeichnis mit den Stufen INFO / WARN / ERROR / DEBUG.
  * Das GUI-Protokoll wird vollständig gespiegelt, sodass die komplette Sitzung nach Programmende erhalten bleibt.
* **Verbesserte Fehlermeldungen:**
  * Netzwerkfehler (Timeout, SSL, Verbindungsabbruch) werden in klare, handlungsorientierte deutsche Meldungen mit konkreten Hinweisen (Firewall, VPN, Zertifikat, …) übersetzt.
  * HTTP-Statuscodes (401, 403, 413, 429, 500, …) erhalten verständliche Erklärungen statt roher API-Antworten.
* **Eingabevalidierung:**
  * Fehlende Server-URL, User-ID oder Auth-Token, ungültige Zahlen für Pause/Zeichenlimit und fehlende Quelldateien werden vor dem Import-Start geprüft.

### Behoben
* Klarere Unterscheidung zwischen Eingabefehlern und echten Verbindungs-/API-Fehlern in den Dialogfenstern.
* Fehler beim Lesen von Mediendateien und Upload-Probleme werden gezählt und am Ende des Imports zusammengefasst (`Nachrichten: X | Fehler: Y | Warnungen: Z`).

### Geändert
* `result.log` in `.gitignore` aufgenommen.

---

## [0.1.1] – 06.12.2026

### Hinzugefügt
* **Automatische Aufteilung überlanger Nachrichten (Message Chunking):**
  * Extrem lange WhatsApp-Nachrichten (z. B. einkopierte Vertragstexte, Schriftsätze oder lange Protokolle), die das Zeichenlimit von Rocket.Chat überschreiten (`error-message-size-exceeded`), werden nicht mehr verworfen.
  * Der Importer teilt überlange Nachrichten automatisch an natürlichen Zeilen- oder Wortgrenzen in nummerierte fortlaufende Teile (`*(Teil 1)*`, `*(Teil 2)*` usw.) auf und behält dabei den originalen Zeitstempel sowie den Absender-Präfix in jedem Teil bei.
* **Konfigurierbares Zeichenlimit in der GUI (`Max. Zeichen/Nachricht`):**
  * Neues Eingabefeld in Abschnitt 3 der GUI (Standard: `4500` Zeichen), mit dem die maximale Nachrichtenlänge vor der Aufteilung gesteuert werden kann.
  * Diese Einstellung wird automatisch in `config.json` gespeichert und beim nächsten Start wiederhergestellt.
* **Ein-Klick Server-Limit setzen (`Server-Limit setzen (Admin)`):**
  * Eigener Button in der GUI, der die globale Rocket.Chat-Server-Einstellung `Message_MaxAllowedSize` direkt per REST-API (`POST /api/v1/settings/Message_MaxAllowedSize`) ändert – sofern die hinterlegte `User ID` und der `Auth Token` Administratorrechte besitzen.

### Behoben
* **Media-Caption-Kürzung:** Lange Beschreibungen/Captions bei Medien-Uploads (`rooms.media` / `rooms.mediaConfirm`) werden sicher auf `max_msg_len` begrenzt, damit Uploads nicht mehr scheitern, wenn ein Bild oder PDF eine sehr umfangreiche Bildunterschrift enthält.

---

## [0.1.0] – 06.12.2026

### Hinzugefügt
* **Plattformübergreifende Desktop-GUI (`app.py`):** Mit Python & Tkinter für Linux, Windows und macOS.
* **Zwei Import-Modi (`importer.py`):**
  * *ZIP-Modus:* Direkter Import offizieller WhatsApp-Chat-Exporte (`.zip` von Android & iOS).
  * *Ordner-Modus:* Direkter Import aus [WhatsApp Chat Exporter](https://github.com/KnugiHK/Whatsapp-Chat-Exporter) (`.txt` + `separated/` Medienordner), um WhatsApps eingebaute Export-Größenbeschränkung zu umgehen.
* **Moderner Rocket.Chat-Upload-Flow:** Volle Unterstützung des 2-Schritt-Medien-Uploads (`rooms.media` + `rooms.mediaConfirm`) aktueller Rocket.Chat-Versionen, inklusive Kompatibilität zum älteren Ein-Schritt-Verfahren.
* **Unicode-NFC-Normalisierung:** Automatische Normalisierung von Dateinamen und Chat-Referenzen, damit Anhänge mit Umlauten und Sonderzeichen (`ä`, `ö`, `ü`, `ß`) nicht verloren gehen.
* **Komfort- und Sicherheitsfunktionen:**
  * Live-Verbindungstest (`/api/v1/me`).
  * Lokale Speicherung der Zugangsdaten (`config.json`, über `.gitignore` ausgeschlossen).
  * Optionale Chat-Verlauf-Bereinigung (`rooms.cleanHistory`) mit Bestätigungsdialog.
  * Automatisierter GitHub-Actions-Workflow (`.github/workflows/release.yml`) zum Bauen von Windows- (`.exe`) und Linux-Binaries bei jedem Versions-Tag.
