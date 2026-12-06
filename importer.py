import mimetypes
import os
import re
import time
import unicodedata
import zipfile
from pathlib import Path
import requests


class RocketChatWhatsAppImporter:
    def __init__(self, url: str, user_id: str, auth_token: str, delay: float = 0.15, max_msg_len: int = 4500):
        self.url = url.rstrip("/")
        self.headers = {
            "X-User-Id": user_id.strip(),
            "X-Auth-Token": auth_token.strip(),
        }
        self.delay = delay
        self.max_msg_len = max(500, int(max_msg_len))
        self._stop_requested = False

    def stop(self):
        self._stop_requested = True

    def test_connection(self) -> str:
        r = requests.get(f"{self.url}/api/v1/me", headers=self.headers, timeout=10)
        if r.status_code == 200 and r.json().get("success"):
            user = r.json().get("username", "Unbekannt")
            return f"Verbunden als @{user}"
        raise RuntimeError(f"Verbindung fehlgeschlagen ({r.status_code}): {r.text}")

    def set_server_max_size(self, new_limit: int):
        """Setzt das globale Rocket.Chat-Zeichenlimit per Admin-API hoch."""
        r = requests.post(
            f"{self.url}/api/v1/settings/Message_MaxAllowedSize",
            headers={**self.headers, "Content-Type": "application/json"},
            json={"value": int(new_limit)},
            timeout=10,
        )
        if r.status_code != 200 or not r.json().get("success"):
            raise RuntimeError(f"Konnte Server-Limit nicht ändern (Admin-Rechte erforderlich): {r.text}")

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
        if target.startswith("@"):
            username = target[1:]
            for endpoint in ("im.create", "dm.create"):
                r = requests.post(
                    f"{self.url}/api/v1/{endpoint}",
                    headers={**self.headers, "Content-Type": "application/json"},
                    json={"username": username},
                    timeout=10,
                )
                if r.status_code == 200 and r.json().get("success"):
                    return r.json()["room"]["_id"]
            raise RuntimeError(f"Direktnachricht mit '@{username}' nicht möglich: {r.text}")

        clean_name = target.lstrip("#")
        for endpoint in ("channels.info", "groups.info"):
            r = requests.get(
                f"{self.url}/api/v1/{endpoint}",
                headers=self.headers,
                params={"roomName": clean_name},
                timeout=10,
            )
            if r.status_code == 200 and r.json().get("success"):
                key = "channel" if "channel" in r.json() else "group"
                return r.json()[key]["_id"]
        raise RuntimeError(f"Channel/Gruppe '#{clean_name}' nicht gefunden.")

    def clean_history(self, target: str):
        room_id = self.get_room_id(target)
        r = requests.post(
            f"{self.url}/api/v1/rooms.cleanHistory",
            headers={**self.headers, "Content-Type": "application/json"},
            json={
                "roomId": room_id,
                "latest": "2099-01-01T00:00:00.000Z",
                "oldest": "2000-01-01T00:00:00.000Z",
                "inclusive": True,
                "filesOnly": False,
            },
            timeout=15,
        )
        if r.status_code != 200 or not r.json().get("success"):
            raise RuntimeError(f"Bereinigen fehlgeschlagen: {r.text}")
        def _upload_media(self, room_id: str, filename: str, file_bytes: bytes, description: str):
        mime_type = mimetypes.guess_type(filename)[0] or "application/octet-stream"
        short_desc = description[:self.max_msg_len]
        r = requests.post(
            f"{self.url}/api/v1/rooms.media/{room_id}",
            headers=self.headers,
            files={"file": (filename, file_bytes, mime_type)},
            data={"description": short_desc},
            timeout=60,
        )
        if r.status_code in (200, 201) and r.json().get("success"):
            file_obj = r.json().get("file", {})
            if "_id" in file_obj:
                file_id = file_obj["_id"]
                r2 = requests.post(
                    f"{self.url}/api/v1/rooms.mediaConfirm/{room_id}/{file_id}",
                    headers={**self.headers, "Content-Type": "application/json"},
                    json={"description": short_desc},
                    timeout=30,
                )
                if r2.status_code in (200, 201):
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
        room_id = self.get_room_id(target)

        zf = None
        media_index = {}

        if zip_path:
            zf = zipfile.ZipFile(zip_path, "r")
            for name in zf.namelist():
                if not name.endswith("/"):
                    norm_name = unicodedata.normalize("NFC", Path(name).name).lower()
                    media_index[norm_name] = ("zip", name)
            txt_candidates = [n for n in zf.namelist() if n.lower().endswith(".txt")]
            if not txt_candidates:
                zf.close()
                raise RuntimeError("Keine .txt-Datei in der ZIP gefunden.")
            raw_lines = zf.read(txt_candidates[0]).decode("utf-8-sig").splitlines()
        elif txt_path:
            raw_lines = Path(txt_path).read_text(encoding="utf-8-sig").splitlines()
            if media_dir and os.path.isdir(media_dir):
                for root, _, files in os.walk(media_dir):
                    for f in files:
                        norm_name = unicodedata.normalize("NFC", f).lower()
                        media_index[norm_name] = ("fs", os.path.join(root, f))
        else:
            raise RuntimeError("Bitte entweder eine ZIP-Datei oder eine TXT-Datei auswählen.")

        msg_pattern = re.compile(
            r"^\[?(\d{1,4}[-.]\d{1,2}[-.]\d{2,4},?\s+\d{1,2}:\d{2}(?::\d{2})?)\]?(?:\s+-\s+|\s+)([^:]+?):\s+(.*)$"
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
        log_cb(f"Starte Import von {total} Nachrichten nach {target} ({len(media_index)} Medien indexiert)...")

        try:
            for idx, (ts_str, sender, text) in enumerate(entries, 1):
                if self._stop_requested:
                    log_cb("Import durch Benutzer abgebrochen.")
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
                        log_cb(f"Hinweis Zeile {idx}: Datei '{raw_name}' nicht gefunden.")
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

                if attached_file:
                    src_type, src_loc = media_index[attached_file.lower()]
                    file_bytes = zf.read(src_loc) if src_type == "zip" else Path(src_loc).read_bytes()
                    desc = f"{prefix} {caption}".strip()
                    r = self._upload_media(room_id, attached_file, file_bytes, desc)
                    if r.status_code not in (200, 201):
                        log_cb(f"Warnung Zeile {idx}: HTTP {r.status_code} - {r.text}")
                else:
                    chunks = self._split_text(prefix, text)
                    if len(chunks) > 1:
                        log_cb(f"Info Zeile {idx}: Überlange Nachricht in {len(chunks)} Teile aufgeteilt.")
                    for chunk in chunks:
                        r = requests.post(
                            f"{self.url}/api/v1/chat.postMessage",
                            headers={**self.headers, "Content-Type": "application/json"},
                            json={"roomId": room_id, "text": chunk},
                            timeout=15,
                        )
                        if r.status_code not in (200, 201):
                            log_cb(f"Warnung Zeile {idx}: HTTP {r.status_code} - {r.text}")
                        if len(chunks) > 1:
                            time.sleep(self.delay)

                if progress_cb:
                    progress_cb(idx, total)

                time.sleep(self.delay)

            if not self._stop_requested:
                log_cb("Import erfolgreich abgeschlossen!")
        finally:
            if zf:
                zf.close()