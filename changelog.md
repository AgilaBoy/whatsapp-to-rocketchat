cat << 'EOF' > CHANGELOG.md
🇬🇧 **English** | 🇩🇪 [Deutsch](CHANGELOG.de.md)

# Changelog

All notable changes to the **WhatsApp to Rocket.Chat Importer** project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com), and this project adheres to [Semantic Versioning](https://semver.org).

---

## – 2026-12-06

### Added
* **Automatic Message Chunking (Oversized Message Splitting):**
  * Long WhatsApp messages (such as pasted legal texts, contracts, or long transcripts) that exceed Rocket.Chat's character limit (`error-message-size-exceeded`) are no longer dropped.
  * The importer now automatically splits oversized messages at natural line breaks or word boundaries into numbered sequential parts (`*(Teil 1)*`, `*(Teil 2)*`, etc.) while preserving the original timestamp and sender prefix on every chunk.
* **Configurable Character Limit in GUI (`Max. Zeichen/Nachricht`):**
  * Added an input field in Section 3 of the GUI (default: `4500` characters) to control the maximum message length before splitting occurs.
  * This setting is now automatically saved to and restored from `config.json`.
* **One-Click Server Limit Adjustment (`Server-Limit setzen (Admin)`):**
  * Added a dedicated button in the GUI that updates the global Rocket.Chat server setting `Message_MaxAllowedSize` directly via the REST API (`POST /api/v1/settings/Message_MaxAllowedSize`), provided the configured `User ID` and `Auth Token` have administrator privileges.

### Fixed
* **Media Caption Truncation:** Ensured that long descriptions/captions attached to media uploads (`rooms.media` / `rooms.mediaConfirm`) are safely capped to `max_msg_len` so media uploads do not fail when an image or PDF includes an extensive caption.

---

## – 2026-12-06

### Added
* **Cross-Platform Desktop GUI (`app.py`):** Built with Python & Tkinter for Linux, Windows, and macOS.
* **Dual Import Modes (`importer.py`):**
  * *ZIP Mode:* Direct import of official WhatsApp chat exports (`.zip` from Android & iOS).
  * *Folder Mode:* Direct import of extracted databases from [WhatsApp Chat Exporter](https://github.com) (`.txt` + `separated/` media directories) to bypass WhatsApp's built-in export size limits.
* **Modern Rocket.Chat Upload Flow:** Full support for the two-step media upload pipeline (`rooms.media` + `rooms.mediaConfirm`) introduced in recent Rocket.Chat releases, alongside legacy single-step compatibility.
* **Unicode NFC Normalization:** Automatic normalization of filenames and chat references to prevent missing attachments caused by composed vs. decomposed umlauts and special characters (`ä`, `ö`, `ü`, `ß`).
* **Convenience & Safety Features:**
  * Live connection test (`/api/v1/me`).
  * Local credential persistence (`config.json`, excluded via `.gitignore`).
  * Optional chat history cleanup (`rooms.cleanHistory`) with confirmation prompt.
  * Automated GitHub Actions workflow (`.github/workflows/release.yml`) to build standalone Windows (`.exe`) and Linux binaries on every version tag.
EOF
