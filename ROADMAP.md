🇬🇧 **English** | 🇩🇪 [Deutsch](ROADMAP.de.md)
# Project Roadmap – WhatsApp to Rocket.Chat Importer

This roadmap outlines the planned features and milestones to evolve this tool from a basic importer into an all-in-one WhatsApp migration suite for Rocket.Chat.

---

## ✅ v0.1 – Foundation & Core Importer (Current Release)
- [x] Cross-platform Desktop GUI built with Python & Tkinter (Linux, Windows, macOS).
- [x] Support for official WhatsApp `.zip` exports (iOS & Android formats).
- [x] Support for [WhatsApp Chat Exporter](https://github.com/KnugiHK/Whatsapp-Chat-Exporter) outputs (`.txt` + `separated/` media folders).
- [x] Full compatibility with modern Rocket.Chat 2-step media uploads (`rooms.media` + `rooms.mediaConfirm`).
- [x] Unicode NFC normalization to prevent missing attachments with special characters/umlauts (`ä`, `ö`, `ü`).
- [x] Local configuration storage (`config.json`), connection test, and chat history cleanup (`rooms.cleanHistory`).

## 🚀 v0.1.3 - Better Security and first Help-Tool

---

## 🚀 v0.2 – Integrated 2-Step Wizard (Extractor + Importer)
- [ ] **2-Tab Workflow in GUI:**
  - **Step 1 (Database Extractor):** Built-in wrapper around `whatsapp-chat-exporter`. Users simply select their `msgstore.db.crypt15` (or iOS backup folder), paste their 64-digit encryption key, select the `Media` directory, and click *"Extract Chats"*—no terminal required.
  - **Step 2 (Rocket.Chat Importer):** Seamlessly auto-loads the extracted chats from Step 1 for import.
- [ ] **Interactive Room & User Selector:** Automatically fetch available users (`users.list`) and channels/groups (`channels.list`, `groups.list`) after connecting, replacing manual `@username` typing with a searchable dropdown.
- [ ] **Bilingual UI Toggle:** Switch between English and German directly inside the application.

---

## 🛡️ v0.3 – Reliability & Batch Processing
- [ ] **Resume / Checkpoint System:** Save progress after each message in a local state file so interrupted imports (e.g., network drop after 20,000 messages) can resume seamlessly without duplicates.
- [ ] **Batch Import Mode:** Select multiple `.txt` chat files at once and map each chat to a specific Rocket.Chat user or channel in a queue.
- [ ] **Dry-Run / Validation Mode:** Scan a chat export beforehand to verify that all referenced media files exist and check if Rocket.Chat file size/type limits allow them.

---

## 📦 v1.0 – Standalone Binaries & Distribution
- [ ] **Zero-Setup Executables:** Automated GitHub Actions workflow using `PyInstaller` to build ready-to-run binaries for **Windows (`.exe`)**, **Linux (AppImage/binary)**, and **macOS (`.app`)**—no Python installation required for end users.
- [ ] **Docker Support:** Optional headless CLI/Web mode for server administrators.
