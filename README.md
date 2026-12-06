🇬🇧 **English** | 🇩🇪 [Deutsch](README.de.md)

# WhatsApp to Rocket.Chat Importer (v0.1.2)

A cross-platform desktop GUI tool (Linux, Windows, macOS) to migrate full WhatsApp chat histories — **including all images, PDFs, videos, and voice messages** — into your self-hosted Rocket.Chat server (Direct Messages, public channels, or private groups).

## Features
* **Two Import Modes in One GUI:**
  * **Official WhatsApp Export:** Directly import the `.zip` file exported from your smartphone.
  * **WhatsApp Chat Exporter (for huge chats exceeding WhatsApp's export limit):** Directly select the generated `.txt` file and its corresponding media folder (`separated/`)—no manual zipping required.
* **Modern Rocket.Chat Compatibility:** Supports both legacy single-step uploads and the modern two-step upload flow (`rooms.media` + `rooms.mediaConfirm`) used in recent Rocket.Chat versions.
* **Unicode & Special Character Safe:** Automatic NFC normalization prevents missing attachments caused by accented characters or umlauts (`ä`, `ö`, `ü`).
* **Convenience Tools:** Connection tester, local credential storage (`config.json`), live progress bar, and optional chat history cleanup (`rooms.cleanHistory`).

---

## Installation & Usage

### 1. Clone the repository & install dependencies
```bash
git clone https://github.com/AgilaBoy/whatsapp-to-rocketchat.git
cd whatsapp-to-rocketchat
pip install -r requirements.txt
```

*(Note for Ubuntu/Debian: If `tkinter` is not pre-installed, run `sudo apt install python3-tk` once.)*

### 2. Launch the GUI
```bash
python3 app.py
```

---

## Guide: Exporting Very Large Chats (Bypassing WhatsApp's Size Limit)

If WhatsApp reports that a chat is too large for the built-in export feature, you can extract it using the open-source [WhatsApp Chat Exporter](https://github.com/KnugiHK/Whatsapp-Chat-Exporter):

1. **Generate a 64-digit encryption key:** In WhatsApp, go to *Settings > Chats > Chat backup > End-to-end encrypted backup*, generate a 64-digit key, save it safely, and run a local backup.
2. **Copy files to your PC:** From your phone (`Android/media/com.whatsapp/WhatsApp/`), copy `Databases/msgstore.db.crypt15` and the `Media/` folder to your computer.
3. **Extract chats & media:**
   ```bash
   wtsexporter -a -k YOUR_64_DIGIT_KEY -b Databases/msgstore.db.crypt15 --media WhatsApp --no-html --txt txt_export --create-separated-media
   ```
4. **Import into Rocket.Chat:** Open this GUI, select the second mode (*WhatsApp Chat Exporter*), pick your desired `.txt` file and its matching subfolder inside `separated/`, enter the target (`@username` or `#channel`), and click **Import starten**.

---

## Rocket.Chat Prerequisites
* Generate a `User ID` and `Auth Token` under **My Account > Personal Access Tokens**.
* If Rocket.Chat rejects specific file extensions (such as `.opus` voice notes or `.webp` stickers), go to **Administration > Settings > File Upload > Accepted Media Types** and set it to `*`.
* To use the *"Chat-Verlauf vorher leeren"* (clean history) button, your user role needs the `clean-channel-history` permission.

