🇩🇪 **Deutsch** | 🇬🇧 [English](README.md)
# WhatsApp to Rocket.Chat Importer (v0.1.2)

Ein plattformübergreifendes Desktop-Tool mit grafischer Oberfläche (Linux, Windows, macOS), um vollständige WhatsApp-Chatverläufe **inklusive aller Bilder, PDFs, Videos und Sprachnachrichten** in einen selbst gehosteten Rocket.Chat-Server (Direktnachrichten, Channels oder private Gruppen) zu übertragen.

## Features
* **Zwei Import-Modi in einer GUI:**
  * **Offizieller WhatsApp-Export:** Direkt die vom Smartphone exportierte `.zip`-Datei einlesen.
  * **WhatsApp Chat Exporter (für riesige Chats ohne WhatsApp-Limit):** Direkt die erzeugte `.txt`-Datei und den Medienordner (`separated/`) auswählen – ohne vorheriges Zippen.
* **Moderne Rocket.Chat-Kompatibilität:** Unterstützt sowohl klassische Datei-Uploads als auch das 2-Schritt-Uploadverfahren (`rooms.media` + `rooms.mediaConfirm`) aktueller Rocket.Chat-Server.
* **Unicode- & Umlaut-sicher:** Automatische NFC-Normalisierung verhindert fehlende Anhänge bei deutschen Umlauten (`ä`, `ö`, `ü`).
* **Komfort-Funktionen:** Verbindungstest, lokales Speichern der Server-Daten (`config.json`), Live-Fortschrittsbalken und optionale Chat-Bereinigung (`rooms.cleanHistory`).

---

## Installation & Start

### 1. Repository klonen & Abhängigkeiten installieren
```bash
git clone https://github.com/AgilaBoy/whatsapp-to-rocketchat.git
cd whatsapp-to-rocketchat
pip install -r requirements.txt
```

*(Hinweis für Ubuntu/Debian: Falls `tkinter` nicht vorinstalliert ist, einmalig `sudo apt install python3-tk` ausführen.)*

### 2. GUI starten
```bash
python3 app.py
```

---

## Anleitung: Sehr große Chats ohne WhatsApp-Limit exportieren

Wenn WhatsApp auf dem Smartphone meldet, dass ein Chat zu groß für den normalen Export ist, lässt er sich über das Open-Source-Tool [WhatsApp Chat Exporter](https://github.com/KnugiHK/Whatsapp-Chat-Exporter) auslesen:

1. **64-stelligen Schlüssel generieren:** In WhatsApp unter *Einstellungen > Chats > Chat-Backup > Ende-zu-Ende-verschlüsseltes Backup* einen 64-stelligen Schlüssel erstellen, notieren und ein lokales Backup anstoßen.
2. **Dateien auf den PC kopieren:** Vom Smartphone aus `Android/media/com.whatsapp/WhatsApp/` die Datei `Databases/msgstore.db.crypt15` sowie den Ordner `Media/` kopieren.
3. **Chats & Medien entpacken:**
   ```bash
   wtsexporter -a -k DEIN_64_STELLIGER_KEY -b Databases/msgstore.db.crypt15 --media WhatsApp --no-html --txt txt_export --create-separated-media
   ```
4. **In Rocket.Chat importieren:** In der GUI den zweiten Modus (*WhatsApp Chat Exporter*) wählen, die gewünschte `.txt`-Datei sowie den zugehörigen Unterordner aus `separated/` auswählen, Ziel (`@benutzername` oder `#channel`) eintragen und **Import starten** klicken.

---

## Voraussetzungen in Rocket.Chat
* Unter **Mein Konto > Persönliche Zugriffstoken** eine `User ID` und einen `Auth Token` erstellen.
* Falls beim Upload bestimmte Dateitypen (z. B. `.opus`-Sprachnachrichten oder `.webp`-Sticker) abgelehnt werden, unter **Administration > Einstellungen > Datei-Upload > Erlaubte Medientypen** ein `*` eintragen.
* Für die Funktion *„Chat-Verlauf vorher leeren“* benötigt der Benutzer die Berechtigung `clean-channel-history`.


