import mimetypes
import os
import re
import time
import traceback
import unicodedata
import zipfile
from datetime import datetime
from pathlib import Path

import requests


class RocketChatWhatsAppImporter:
    def __init__(
        self,
        url: str,
        user_id: str,
        auth_token: str,
        delay: float = 0.15,
        max_msg_len: int = 4500,
        log_file: str | Path = "result.log",
    ):
        self.url = url.rstrip("/")
        self.headers = {
            "X-User-Id": user_id.strip(),
            "X-Auth-Token": auth_token.strip(),
        }
        self.delay = delay
        self.max_msg_len = max(500, int(max_msg_len))
        self._stop_requested = False
        self.log_path = Path(log_file)
        self._init_log_file()

    # ------------------------------------------------------------------
    # Logging
    # ------------------------------------------------------------------

    def _init_log_file(self):
        """Erstellt bzw. leert die result.log und schreibt einen Session-Header."""
        try:
            with open(self.log_path, "w", encoding="utf-8") as f:
                f.write("=" * 70 + "\n")
                f.write(f"WhatsApp → Rocket.Chat Importer – Session gestartet\n")
                f.write(f"Zeitpunkt : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"Server    : {self.url}\n")
                f.write("=" * 70 + "\n\n")
        except OSError as e:
            # Logging darf das Programm nicht crashen
            print(f"[WARNUNG] result.log konnte nicht angelegt werden: {e}")

    def _write_log(self, level: str, msg: str):
        """Schreibt eine formatierte Zeile in result.log."""
        timestamp = datetime.now().strftime("%H:%M:%S")
        line = f"[{timestamp}] [{level}] {msg}\n"
        try:
            with open(self.log_path, "a", encoding="utf-8") as f:
                f.write(line)
        except OSError:
            pass  # still fail silently for the file logger

    def _log(self, msg: str, level: str = "INFO", gui_cb=None):
        """Schreibt in result.log und optional in die GUI."""
        self._write_log(level, msg)
        if gui_cb:
            gui_cb(msg)

    # ------------------------------------------------------------------
    # Hilfsfunktionen für bessere Fehlermeldungen
    # ------------------------------------------------------------------

    def _friendly_http_error(self, response: requests.Response, context: str = "") -> str:
        """Wandelt rohe HTTP-Antworten in verständliche Meldungen um."""
        status = response.status_code
        try:
            body = response.json()
            error = body.get("error") or body.get("message") or body.get("errorType") or response.text
        except Exception:
            error = response.text[:300] if response.text else "(keine Antwort)"

        hints = {
            401: "Authentifizierung fehlgeschlagen – User-ID oder Auth-Token prüfen.",
            403: "Keine Berechtigung. Prüfe Rollen/Permissions des Benutzers.",
            404: "Endpunkt oder Raum nicht gefunden.",
            413: "Datei zu groß für den Server (File-Upload-Limit).",
            429: "Rate-Limit erreicht – Pause erhöhen und erneut versuchen.",
            500: "Interner Serverfehler auf dem Rocket.Chat-Server.",
            502: "Gateway-Fehler – Server eventuell nicht erreichbar.",
            503: "Service vorübergehend nicht verfügbar.",
        }
        hint = hints.get(status, "")
        prefix = f"{context}: " if context else ""
        return f"{prefix}HTTP {status} – {error}" + (f" → {hint}" if hint else "")

    def _safe_request(self, method: str, endpoint: str, *, context: str = "", **kwargs) -> requests.Response:
        """Führt einen Request aus und wirft bei Netzwerkfehlern verständliche Exceptions."""
        url = f"{self.url}/api/v1/{endpoint.lstrip('/')}"
        try:
            r = requests.request(method, url, headers=self.headers, timeout=kwargs.pop("timeout", 30), **kwargs)
            return r
        except requests.exceptions.ConnectTimeout:
            raise RuntimeError(
                f"{context}: Zeitüberschreitung beim Verbinden mit {self.url}.\n"
                "→ Server erreichbar? Firewall / VPN prüfen."
            )
        except requests.exceptions.ReadTimeout:
            raise RuntimeError(
                f"{context}: Zeitüberschreitung beim Lesen der Antwort.\n"
                "→ Server überlastet oder Verbindung instabil."
            )
        except requests.exceptions.SSLError as e:
            raise RuntimeError(
                f"{context}: SSL-/Zertifikatsfehler.\n"
                f"Details: {e}\n"
                "→ Selbstsigniertes Zertifikat? URL mit https:// prüfen."
            )
        except requests.exceptions.ConnectionError as e:
            raise RuntimeError(
                f"{context}: Keine Verbindung zu {self.url} möglich.\n"
                f"Details: {e}\n"
                "→ URL korrekt? Server online? Netzwerk prüfen."
            )
        except requests.exceptions.RequestException as e:
            raise RuntimeError(f"{context}: Unerwarteter Netzwerkfehler – {e}")

    # ------------------------------------------------------------------
    # Öffentliche API
    # ------------------------------------------------------------------

    def stop(self):
        self._stop_requested = True

    def test_connection(self) -> str:
        r = self._safe_request("GET", "me", context="Verbindungstest", timeout=10)
        if r.status_code == 200:
            data = r.json()
            if data.get("success"):
                user = data.get("username", "Unbekannt")
                msg = f"Verbunden als @{user}"
                self._write_log("INFO", msg)
                return msg
        raise RuntimeError(self._friendly_http_error(r, "Verbindungstest"))

    def set_server_max_size(self, new_limit: int):
        """Setzt das globale Rocket.Chat-Zeichenlimit per Admin-API."""
        r = self._safe_request(
            "POST",
            "settings/Message_MaxAllowedSize",
            context="Server-Limit setzen",
            json={"value": int(new_limit)},
            headers={**self.headers, "Content-Type": "application/json"},
            timeout=10,
        )
        if r.status_code != 200 or not r.json().get("success"):
            raise RuntimeError(
                self._friendly_http_error(r, "Server-Limit setzen")
                + "\n→ Admin-Rechte erforderlich (Permission: edit-privileged-setting)."
            )
        self._write_log("INFO", f"Server-Limit Message_MaxAllowedSize auf {new_limit} gesetzt.")

    def _split_text(self, prefix: str, text: str) -> list[str]:
        """Teilt überlange Nachrichten sauber in mehrere Blöcke unterhalb von max_msg_len auf."""
        full = f"{prefix} {text}".strip()
        if len(full) <= self.max_msg_len:
            return [full]

        chunks = []
        remaining = text
        part = 1
        while remaining:
            header = f"{prefix} *(Teil {part})*\n"
            avail = max(200, self.max_msg_len - len(header))
            if len(remaining) <= avail:
                chunks.append(header + remaining)
                break
            cut = remaining.rfind("\n", 0, avail)
            if cut < avail // 2:
                cut = remaining.rfind(" ", 0, avail)
            if cut <= 0:
                cut = avail
            chunks.append(header + remaining[:cut].rstrip())
            remaining = remaining[cut:].lstrip()
            part += 1
        return chunks

    def get_room_id(self, target: str) -> str:
        target = target.strip()
        if not target:
            raise RuntimeError("Kein Ziel angegeben. Bitte @username oder #channel eintragen.")

        if target.startswith("@"):
            username = target[1:].strip()
            if not username:
                raise RuntimeError("Ungültiges Ziel: Nach dem @ fehlt der Benutzername.")
            last_error = ""
            for endpoint in ("im.create", "dm.create"):
                r = self._safe_request(
                    "POST",
                    endpoint,
                    context=f"Direktnachricht @{username}",
                    json={"username": username},
                    headers={**self.headers, "Content-Type": "application/json"},
                    timeout=10,
                )
                if r.status_code == 200 and r.json().get("success"):
                    room_id = r.json()["room"]["_id"]
                    self._write_log("INFO", f"Direktnachricht mit @{username} bereit (roomId={room_id})")
                    return room_id
                last_error = self._friendly_http_error(r, f"Direktnachricht @{username}")
            raise RuntimeError(
                f"{last_error}\n"
                "→ Existiert der Benutzer? Schreibrechte vorhanden?"
            )

        clean_name = target.lstrip("#").strip()
        if not clean_name:
            raise RuntimeError("Ungültiges Ziel: Nach dem # fehlt der Channel-/Gruppenname.")

        last_error = ""
        for endpoint in ("channels.info", "groups.info"):
            r = self._safe_request(
                "GET",
                endpoint,
                context=f"Channel/Gruppe #{clean_name}",
                params={"roomName": clean_name},
                timeout=10,
            )
            if r.status_code == 200 and r.json().get("success"):
                key = "channel" if "channel" in r.json() else "group"
                room_id = r.json()[key]["_id"]
                self._write_log("INFO", f"#{clean_name} gefunden (roomId={room_id})")
                return room_id
            last_error = self._friendly_http_error(r, f"Channel/Gruppe #{clean_name}")

        raise RuntimeError(
            f"{last_error}\n"
            "→ Channel/Gruppe existiert und der Benutzer ist Mitglied?"
        )

    def clean_history(self, target: str):
        room_id = self.get_room_id(target)
        r = self._safe_request(
            "POST",
            "rooms.cleanHistory",
            context=f"Chat leeren ({target})",
            json={
                "roomId": room_id,
                "latest": "2099-01-01T00:00:00.000Z",
                "oldest": "2000-01-01T00:00:00.000Z",
                "inclusive": True,
                "filesOnly": False,
            },
            headers={**self.headers, "Content-Type": "application/json"},
            timeout=30,
        )
        if r.status_code != 200 or not r.json().get("success"):
            raise RuntimeError(
                self._friendly_http_error(r, f"Chat leeren ({target})")
                + "\n→ Permission 'clean-channel-history' erforderlich."
            )
        self._write_log("INFO", f"Verlauf in '{target}' geleert.")

    def _upload_media(self, room_id: str, filename: str, file_bytes: bytes, description: str):
        mime_type = mimetypes.guess_type(filename)[0] or "application/octet-stream"
        short_desc = description[: self.max_msg_len]

        r = self._safe_request(
            "POST",
            f"rooms.media/{room_id}",
            context=f"Media-Upload ({filename})",
            files={"file": (filename, file_bytes, mime_type)},
            data={"description": short_desc},
            timeout=90,
        )

        if r.status_code in (200, 201) and r.json().get("success"):
            file_obj = r.json().get("file", {})
            if "_id" in file_obj:
                file_id = file_obj["_id"]
                r2 = self._safe_request(
                    "POST",
                    f"rooms.mediaConfirm/{room_id}/{file_id}",
                    context=f"Media-Confirm ({filename})",
                    json={"description": short_desc},
                    headers={**self.headers, "Content-Type": "application/json"},
                    timeout=30,
                )
                if r2.status_code in (200, 201):
                    return r2
                # Confirm fehlgeschlagen → trotzdem den ersten Response zurückgeben
                return r2
        return r

    def run_import(
        self,
        target: str,
        zip_path: str = "",
        txt_path: str = "",
        media_dir: str = "",
        log_cb=print,
        progress_cb=None,
    ):
        self._stop_requested = False
        self._log(f"Import gestartet → Ziel: {target}", "INFO", log_cb)

        try:
            room_id = self.get_room_id(target)
        except Exception as e:
            self._log(str(e), "ERROR", log_cb)
            raise

        zf = None
        media_index = {}

        try:
            if zip_path:
                if not Path(zip_path).is_file():
                    raise RuntimeError(f"ZIP-Datei nicht gefunden: {zip_path}")
                try:
                    zf = zipfile.ZipFile(zip_path, "r")
                except zipfile.BadZipFile:
                    raise RuntimeError(
                        f"Die Datei ist kein gültiges ZIP-Archiv: {zip_path}\n"
                        "→ Datei beschädigt oder falsch exportiert?"
                    )
                for name in zf.namelist():
                    if not name.endswith("/"):
                        norm_name = unicodedata.normalize("NFC", Path(name).name).lower()
                        media_index[norm_name] = ("zip", name)
                txt_candidates = [n for n in zf.namelist() if n.lower().endswith(".txt")]
                if not txt_candidates:
                    raise RuntimeError(
                        "Keine .txt-Datei in der ZIP gefunden.\n"
                        "→ Enthält der WhatsApp-Export eine Chat-Textdatei?"
                    )
                raw_lines = zf.read(txt_candidates[0]).decode("utf-8-sig").splitlines()
                self._log(f"ZIP geladen: {zip_path} ({len(media_index)} Medien)", "INFO", log_cb)

            elif txt_path:
                if not Path(txt_path).is_file():
                    raise RuntimeError(f"TXT-Datei nicht gefunden: {txt_path}")
                raw_lines = Path(txt_path).read_text(encoding="utf-8-sig").splitlines()
                if media_dir and os.path.isdir(media_dir):
                    for root, _, files in os.walk(media_dir):
                        for f in files:
                            norm_name = unicodedata.normalize("NFC", f).lower()
                            media_index[norm_name] = ("fs", os.path.join(root, f))
                    self._log(
                        f"TXT + Medienordner geladen: {txt_path} ({len(media_index)} Medien)",
                        "INFO",
                        log_cb,
                    )
                else:
                    self._log(
                        f"TXT geladen (ohne Medienordner): {txt_path}",
                        "WARN",
                        log_cb,
                    )
            else:
                raise RuntimeError(
                    "Keine Quelle angegeben.\n"
                    "→ Bitte entweder eine ZIP-Datei oder eine TXT-Datei + Medienordner wählen."
                )

            msg_pattern = re.compile(
                r"^\[?(\d{1,4}[-.]\d{1,2}[-.]\d{2,4},?\s+\d{1,2}:\d{2}(?::\d{2})?)\]?"
                r"(?:\s+-\s+|\s+)([^:]+?):\s+(.*)$"
            )
            media_patterns = [
                re.compile(r"^(.+?)\s*\(Datei angehängt\)$"),
                re.compile(r"^<Anhang:\s*(.+?)>$"),
                re.compile(r"^(.+?)\s*\(file attached\)$"),
                re.compile(r"^<attached:\s*(.+?)>$"),
            ]

            entries = []
            for raw_line in raw_lines:
                line = re.sub(r"[\u200e\u200f\u202a-\u202e]", "", raw_line.replace("\u202f", " ")).strip()
                m = msg_pattern.match(line)
                if m:
                    ts_str, sender, text = m.groups()
                    entries.append([ts_str, sender.strip(), text])
                elif entries:
                    entries[-1][2] += "\n" + line

            total = len(entries)
            if total == 0:
                raise RuntimeError(
                    "Keine Nachrichten im Export gefunden.\n"
                    "→ Falsches Format oder leere Chat-Datei?"
                )

            self._log(
                f"Starte Import von {total} Nachrichten nach {target} "
                f"({len(media_index)} Medien indexiert)...",
                "INFO",
                log_cb,
            )

            errors = 0
            warnings = 0

            for idx, (ts_str, sender, text) in enumerate(entries, 1):
                if self._stop_requested:
                    self._log("Import durch Benutzer abgebrochen.", "WARN", log_cb)
                    break

                clean_sender = sender.replace("@s.whatsapp.net", "")
                prefix = f"*[{ts_str}] {clean_sender}:*"
                attached_file = None
                caption = ""

                m_exp = re.search(r"<media file in .+/([^/>]+)>", text)
                if m_exp:
                    raw_name = unicodedata.normalize("NFC", m_exp.group(1).strip())
                    if raw_name.lower() in media_index:
                        attached_file = raw_name
                        caption = re.sub(r"<media file in .+/[^>]+>\s*", "", text).strip()
                    else:
                        warnings += 1
                        self._log(
                            f"Zeile {idx}: Datei '{raw_name}' nicht im Medienindex gefunden.",
                            "WARN",
                            log_cb,
                        )
                else:
                    first_line, *rest_lines = text.splitlines()
                    first_clean = unicodedata.normalize("NFC", first_line.strip())
                    for mp in media_patterns:
                        mm = mp.match(first_clean)
                        if mm:
                            raw_name = unicodedata.normalize("NFC", mm.group(1).strip())
                            if raw_name.lower() in media_index:
                                attached_file = raw_name
                                caption = "\n".join(rest_lines).strip()
                                break

                try:
                    if attached_file:
                        src_type, src_loc = media_index[attached_file.lower()]
                        try:
                            file_bytes = (
                                zf.read(src_loc) if src_type == "zip" else Path(src_loc).read_bytes()
                            )
                        except Exception as e:
                            errors += 1
                            self._log(
                                f"Zeile {idx}: Datei '{attached_file}' konnte nicht gelesen werden – {e}",
                                "ERROR",
                                log_cb,
                            )
                            continue

                        desc = f"{prefix} {caption}".strip()
                        r = self._upload_media(room_id, attached_file, file_bytes, desc)
                        if r.status_code not in (200, 201):
                            errors += 1
                            self._log(
                                f"Zeile {idx}: Upload fehlgeschlagen – "
                                f"{self._friendly_http_error(r, attached_file)}",
                                "ERROR",
                                log_cb,
                            )
                    else:
                        chunks = self._split_text(prefix, text)
                        if len(chunks) > 1:
                            self._log(
                                f"Zeile {idx}: Überlange Nachricht in {len(chunks)} Teile aufgeteilt.",
                                "INFO",
                                log_cb,
                            )
                        for chunk in chunks:
                            r = self._safe_request(
                                "POST",
                                "chat.postMessage",
                                context=f"Nachricht Zeile {idx}",
                                json={"roomId": room_id, "text": chunk},
                                headers={**self.headers, "Content-Type": "application/json"},
                                timeout=15,
                            )
                            if r.status_code not in (200, 201):
                                errors += 1
                                self._log(
                                    f"Zeile {idx}: Senden fehlgeschlagen – "
                                    f"{self._friendly_http_error(r)}",
                                    "ERROR",
                                    log_cb,
                                )
                            if len(chunks) > 1:
                                time.sleep(self.delay)

                except RuntimeError as e:
                    errors += 1
                    self._log(f"Zeile {idx}: {e}", "ERROR", log_cb)
                except Exception as e:
                    errors += 1
                    self._log(
                        f"Zeile {idx}: Unerwarteter Fehler – {e}",
                        "ERROR",
                        log_cb,
                    )
                    self._write_log("DEBUG", traceback.format_exc())

                if progress_cb:
                    progress_cb(idx, total)

                time.sleep(self.delay)

            if not self._stop_requested:
                summary = (
                    f"Import abgeschlossen! "
                    f"Nachrichten: {total} | Fehler: {errors} | Warnungen: {warnings}"
                )
                level = "ERROR" if errors else ("WARN" if warnings else "INFO")
                self._log(summary, level, log_cb)
                self._write_log(
                    "INFO",
                    f"Session beendet – {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
                )

        finally:
            if zf:
                zf.close()
