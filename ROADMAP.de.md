🇩🇪 **Deutsch** | 🇬🇧 [English](ROADMAP.md)
# Projekt-Roadmap – WhatsApp to Rocket.Chat Importer

Diese Roadmap beschreibt die geplanten Meilensteine, um das Tool von einem reinen Importer zu einer vollständigen All-in-One-Migrationslösung für Rocket.Chat auszubauen.

---

## ✅ v0.1 – Basis-Version & Kernfunktionen (Aktuell)
- [x] Plattformübergreifende Desktop-GUI mit Python & Tkinter (Linux, Windows, macOS).
- [x] Unterstützung offizieller WhatsApp-`.zip`-Exporte (iOS & Android).
- [x] Unterstützung für Ausgaben des [WhatsApp Chat Exporters](https://github.com/KnugiHK/Whatsapp-Chat-Exporter) (`.txt` + `separated/`-Medienordner).
- [x] Volle Kompatibilität mit dem aktuellen 2-Schritt-Upload von Rocket.Chat (`rooms.media` + `rooms.mediaConfirm`).
- [x] Automatische Unicode-NFC-Normalisierung gegen fehlende Dateien bei Umlauten (`ä`, `ö`, `ü`).
- [x] Lokale Konfigurationsspeicherung (`config.json`), Verbindungstest und Chat-Bereinigung (`rooms.cleanHistory`).

## 🚀 v0.1.3 - Bessere Sicherheit und erstes Hilfe-Tool für Anwender
---

## 🚀 v0.2 – Integrierter 2-Schritt-Assistent (Extractor + Importer)
- [ ] **2-Tab-Workflow in der GUI:**
  - **Schritt 1 (Datenbank entpacken):** Direkte Integration von `whatsapp-chat-exporter`. Nutzer wählen einfach ihre `msgstore.db.crypt15` (oder das iOS-Backup), fügen den 64-stelligen Schlüssel ein, wählen den `Media`-Ordner und klicken auf *„Chats extrahieren“* – ganz ohne Kommandozeile.
  - **Schritt 2 (Rocket.Chat Import):** Übergibt die in Schritt 1 entpackten Chats nahtlos an den Importer.
- [ ] **Dropdown-Auswahl für Benutzer & Channels:** Lädt nach dem Verbindungstest automatisch alle erreichbaren Nutzer (`users.list`) und Channels/Gruppen (`channels.list`, `groups.list`) in ein Auswahlmenü.
- [ ] **Sprachumschalter in der GUI:** Umschalten zwischen Deutsch und Englisch direkt in der Oberfläche.

---

## 🛡️ v0.3 – Ausfallsicherheit & Stapelverarbeitung
- [ ] **Resume-Funktion (Wiederaufsetzen):** Speichert den Fortschritt lokal, sodass abgebrochene große Imports (z. B. bei Verbindungsabbruch nach 20.000 Nachrichten) exakt an derselben Stelle fortgesetzt werden können.
- [ ] **Batch-Import (Stapelverarbeitung):** Mehrere `.txt`-Dateien gleichzeitig auswählen und verschiedenen Rocket.Chat-Nutzern oder Channels zuweisen.
- [ ] **Prüfmodus (Dry-Run):** Vorab-Check vor dem Hochladen, ob alle verknüpften Mediendateien vorhanden sind und vom Rocket.Chat-Server akzeptiert werden.

---

## 📦 v1.0 – Fertige Programmdateien (Releases)
- [ ] **Standalone-Programme ohne Python-Installation:** Automatisierter GitHub-Actions-Build mit `PyInstaller` für **Windows (`.exe`)**, **Linux** und **macOS** direkt im GitHub-Release-Bereich.
