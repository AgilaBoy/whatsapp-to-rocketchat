#!/usr/bin/env python3
import json
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, scrolledtext, ttk

from importer import RocketChatWhatsAppImporter

CONFIG_FILE = Path("config.json")
LOG_FILE = Path("result.log")


class WhatsAppToRocketChatApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("WhatsApp to Rocket.Chat Importer v0.1.2")
        self.root.geometry("760x710")
        self.root.resizable(True, True)

        self.importer = None
        self.mode_var = tk.StringVar(value="zip")

        self._build_ui()
        self._load_config()
        self._log(f"Programm gestartet. Log-Datei: {LOG_FILE.resolve()}")

    def _build_ui(self):
        pad = {"padx": 10, "pady": 5}

        srv_frame = ttk.LabelFrame(self.root, text="1. Rocket.Chat Server & Zugangsdaten")
        srv_frame.pack(fill="x", **pad)

        ttk.Label(srv_frame, text="Server URL:").grid(row=0, column=0, sticky="w", padx=8, pady=4)
        self.url_entry = ttk.Entry(srv_frame, width=55)
        self.url_entry.grid(row=0, column=1, columnspan=2, sticky="ew", padx=8, pady=4)
        self.url_entry.insert(0, "https://deine-domain.de")

        ttk.Label(srv_frame, text="User ID:").grid(row=1, column=0, sticky="w", padx=8, pady=4)
        self.uid_entry = ttk.Entry(srv_frame, width=30)
        self.uid_entry.grid(row=1, column=1, sticky="ew", padx=8, pady=4)

        ttk.Label(srv_frame, text="Auth Token:").grid(row=2, column=0, sticky="w", padx=8, pady=4)
        self.token_entry = ttk.Entry(srv_frame, width=30, show="*")
        self.token_entry.grid(row=2, column=1, sticky="ew", padx=8, pady=4)

        btn_box = ttk.Frame(srv_frame)
        btn_box.grid(row=1, column=2, rowspan=2, padx=8, pady=4)
        ttk.Button(btn_box, text="Verbindung testen", command=self._test_conn).pack(fill="x", pady=2)
        ttk.Button(btn_box, text="Daten speichern", command=self._save_config).pack(fill="x", pady=2)

        srv_frame.columnconfigure(1, weight=1)

        src_frame = ttk.LabelFrame(self.root, text="2. WhatsApp-Export auswählen")
        src_frame.pack(fill="x", **pad)

        mode_row = ttk.Frame(src_frame)
        mode_row.pack(fill="x", padx=8, pady=4)
        ttk.Radiobutton(
            mode_row,
            text="ZIP-Datei (Offizieller WhatsApp-Export oder gepackter Exporter)",
            variable=self.mode_var,
            value="zip",
            command=self._toggle_mode,
        ).pack(anchor="w")
        ttk.Radiobutton(
            mode_row,
            text="WhatsApp Chat Exporter (TXT-Datei + Medien-Ordner direkt wählen)",
            variable=self.mode_var,
            value="folder",
            command=self._toggle_mode,
        ).pack(anchor="w")

        self.zip_row = ttk.Frame(src_frame)
        self.zip_row.pack(fill="x", padx=8, pady=4)
        ttk.Label(self.zip_row, text="ZIP-Datei:").pack(side="left")
        self.zip_entry = ttk.Entry(self.zip_row)
        self.zip_entry.pack(side="left", fill="x", expand=True, padx=6)
        ttk.Button(self.zip_row, text="Durchsuchen...", command=self._browse_zip).pack(side="right")

        self.folder_frame = ttk.Frame(src_frame)
        txt_r = ttk.Frame(self.folder_frame)
        txt_r.pack(fill="x", pady=2)
        ttk.Label(txt_r, text="Chat (.txt):   ").pack(side="left")
        self.txt_entry = ttk.Entry(txt_r)
        self.txt_entry.pack(side="left", fill="x", expand=True, padx=6)
        ttk.Button(txt_r, text="TXT wählen...", command=self._browse_txt).pack(side="right")

        med_r = ttk.Frame(self.folder_frame)
        med_r.pack(fill="x", pady=2)
        ttk.Label(med_r, text="Medien-Ordner:").pack(side="left")
        self.med_entry = ttk.Entry(med_r)
        self.med_entry.pack(side="left", fill="x", expand=True, padx=6)
        ttk.Button(med_r, text="Ordner wählen...", command=self._browse_med).pack(side="right")

        dst_frame = ttk.LabelFrame(self.root, text="3. Ziel-Chat & Nachrichten-Limit")
        dst_frame.pack(fill="x", **pad)

        ttk.Label(dst_frame, text="Ziel (@user / #channel):").grid(row=0, column=0, sticky="w", padx=8, pady=4)
        self.target_entry = ttk.Entry(dst_frame, width=22)
        self.target_entry.grid(row=0, column=1, sticky="w", padx=6, pady=4)
        self.target_entry.insert(0, "@benutzername")

        ttk.Label(dst_frame, text="Pause (Sek.):").grid(row=0, column=2, sticky="e", padx=4, pady=4)
        self.delay_entry = ttk.Entry(dst_frame, width=6)
        self.delay_entry.grid(row=0, column=3, sticky="w", padx=4, pady=4)
        self.delay_entry.insert(0, "0.15")

        ttk.Button(dst_frame, text="Chat-Verlauf leeren", command=self._clean_chat).grid(
            row=0, column=4, padx=8, pady=4, sticky="ew"
        )

        ttk.Label(dst_frame, text="Max. Zeichen/Nachricht:").grid(row=1, column=0, sticky="w", padx=8, pady=4)
        self.maxlen_entry = ttk.Entry(dst_frame, width=10)
        self.maxlen_entry.grid(row=1, column=1, sticky="w", padx=6, pady=4)
        self.maxlen_entry.insert(0, "4500")

        ttk.Button(dst_frame, text="Server-Limit setzen (Admin)", command=self._apply_server_limit).grid(
            row=1, column=4, padx=8, pady=4, sticky="ew"
        )

        ctrl_frame = ttk.Frame(self.root)
        ctrl_frame.pack(fill="x", **pad)

        self.start_btn = ttk.Button(ctrl_frame, text="Import starten", command=self._start_import)
        self.start_btn.pack(side="left", padx=4)

        self.stop_btn = ttk.Button(ctrl_frame, text="Abbrechen", command=self._stop_import, state="disabled")
        self.stop_btn.pack(side="left", padx=4)

        self.progress = ttk.Progressbar(ctrl_frame, mode="determinate")
        self.progress.pack(side="left", fill="x", expand=True, padx=8)

        self.status_lbl = ttk.Label(ctrl_frame, text="0 / 0")
        self.status_lbl.pack(side="right")

        log_frame = ttk.LabelFrame(self.root, text="Protokoll  (zusätzlich in result.log)")
        log_frame.pack(fill="both", expand=True, **pad)
        self.log_box = scrolledtext.ScrolledText(log_frame, height=13, state="disabled", font=("Consolas", 9))
        self.log_box.pack(fill="both", expand=True, padx=6, pady=6)

    # ------------------------------------------------------------------
    # UI-Hilfen
    # ------------------------------------------------------------------

    def _toggle_mode(self):
        if self.mode_var.get() == "zip":
            self.folder_frame.pack_forget()
            self.zip_row.pack(fill="x", padx=8, pady=4)
        else:
            self.zip_row.pack_forget()
            self.folder_frame.pack(fill="x", padx=8, pady=4)

    def _browse_zip(self):
        p = filedialog.askopenfilename(filetypes=[("ZIP-Archive", "*.zip")])
        if p:
            self.zip_entry.delete(0, tk.END)
            self.zip_entry.insert(0, p)

    def _browse_txt(self):
        p = filedialog.askopenfilename(filetypes=[("Textdateien", "*.txt")])
        if p:
            self.txt_entry.delete(0, tk.END)
            self.txt_entry.insert(0, p)

    def _browse_med(self):
        p = filedialog.askdirectory()
        if p:
            self.med_entry.delete(0, tk.END)
            self.med_entry.insert(0, p)

    def _log(self, msg: str):
        def append():
            self.log_box.configure(state="normal")
            self.log_box.insert(tk.END, msg + "\n")
            self.log_box.see(tk.END)
            self.log_box.configure(state="disabled")

        self.root.after(0, append)

    def _update_progress(self, current: int, total: int):
        def upd():
            self.progress["maximum"] = total
            self.progress["value"] = current
            self.status_lbl.config(text=f"{current} / {total}")

        self.root.after(0, upd)

    def _get_client(self) -> RocketChatWhatsAppImporter:
        url = self.url_entry.get().strip()
        uid = self.uid_entry.get().strip()
        token = self.token_entry.get().strip()

        if not url:
            raise ValueError("Server-URL fehlt.")
        if not uid:
            raise ValueError("User-ID fehlt.")
        if not token:
            raise ValueError("Auth-Token fehlt.")

        try:
            delay = float(self.delay_entry.get() or 0.15)
        except ValueError:
            raise ValueError("Pause (Sek.) muss eine Zahl sein (z. B. 0.15).")

        try:
            max_len = int(self.maxlen_entry.get() or 4500)
        except ValueError:
            raise ValueError("Max. Zeichen/Nachricht muss eine ganze Zahl sein.")

        return RocketChatWhatsAppImporter(
            url=url,
            user_id=uid,
            auth_token=token,
            delay=delay,
            max_msg_len=max_len,
            log_file=LOG_FILE,
        )

    def _save_config(self):
        data = {
            "url": self.url_entry.get(),
            "user_id": self.uid_entry.get(),
            "auth_token": self.token_entry.get(),
            "max_msg_len": self.maxlen_entry.get(),
        }
        try:
            CONFIG_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")
            self._log("Zugangsdaten & Einstellungen lokal in config.json gespeichert.")
        except OSError as e:
            messagebox.showerror("Speicherfehler", f"config.json konnte nicht geschrieben werden:\n{e}")
            self._log(f"Fehler beim Speichern der Config: {e}")

    def _load_config(self):
        if CONFIG_FILE.exists():
            try:
                data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
                self.url_entry.delete(0, tk.END)
                self.url_entry.insert(0, data.get("url", ""))
                self.uid_entry.delete(0, tk.END)
                self.uid_entry.insert(0, data.get("user_id", ""))
                self.token_entry.delete(0, tk.END)
                self.token_entry.insert(0, data.get("auth_token", ""))
                if "max_msg_len" in data:
                    self.maxlen_entry.delete(0, tk.END)
                    self.maxlen_entry.insert(0, str(data["max_msg_len"]))
            except Exception as e:
                self._log(f"Config konnte nicht geladen werden: {e}")

    # ------------------------------------------------------------------
    # Aktionen
    # ------------------------------------------------------------------

    def _test_conn(self):
        try:
            client = self._get_client()
            res = client.test_connection()
            messagebox.showinfo("Erfolg", res)
            self._log(res)
        except ValueError as e:
            messagebox.showerror("Eingabefehler", str(e))
            self._log(f"Eingabefehler: {e}")
        except Exception as e:
            messagebox.showerror("Verbindungsfehler", str(e))
            self._log(f"Verbindungsfehler: {e}")

    def _apply_server_limit(self):
        try:
            limit = int(self.maxlen_entry.get().strip())
            self._get_client().set_server_max_size(limit)
            messagebox.showinfo(
                "Erfolg",
                f"Server-Limit (Message_MaxAllowedSize) auf {limit} Zeichen gesetzt.",
            )
            self._log(f"Server-Limit erfolgreich auf {limit} Zeichen gesetzt.")
        except ValueError:
            messagebox.showerror("Eingabefehler", "Bitte eine gültige Ganzzahl für das Zeichenlimit eingeben.")
            self._log("Eingabefehler: Ungültiges Zeichenlimit.")
        except Exception as e:
            messagebox.showerror("Fehler", str(e))
            self._log(f"Fehler beim Setzen des Server-Limits: {e}")

    def _clean_chat(self):
        target = self.target_entry.get().strip()
        if not target:
            messagebox.showerror("Eingabefehler", "Bitte zuerst ein Ziel (@user / #channel) angeben.")
            return
        if not messagebox.askyesno(
            "Chat leeren?",
            f"Sollen wirklich ALLE Nachrichten und Dateien in '{target}' unwiderruflich gelöscht werden?",
        ):
            return
        try:
            self._get_client().clean_history(target)
            self._log(f"Verlauf in '{target}' erfolgreich geleert.")
        except Exception as e:
            messagebox.showerror("Fehler", str(e))
            self._log(f"Fehler beim Leeren: {e}")

    def _start_import(self):
        target = self.target_entry.get().strip()
        mode = self.mode_var.get()
        zip_p = self.zip_entry.get().strip() if mode == "zip" else ""
        txt_p = self.txt_entry.get().strip() if mode == "folder" else ""
        med_p = self.med_entry.get().strip() if mode == "folder" else ""

        # Vorab-Validierung
        if not target:
            messagebox.showerror("Eingabefehler", "Bitte ein Ziel (@user / #channel) angeben.")
            return
        if mode == "zip" and not zip_p:
            messagebox.showerror("Eingabefehler", "Bitte eine ZIP-Datei auswählen.")
            return
        if mode == "folder" and not txt_p:
            messagebox.showerror("Eingabefehler", "Bitte eine TXT-Datei auswählen.")
            return

        try:
            self.importer = self._get_client()
        except ValueError as e:
            messagebox.showerror("Eingabefehler", str(e))
            self._log(f"Eingabefehler: {e}")
            return

        self.start_btn.config(state="disabled")
        self.stop_btn.config(state="normal")
        self._log("-" * 50)
        self._log("Import wird vorbereitet...")

        def worker():
            try:
                self.importer.run_import(
                    target=target,
                    zip_path=zip_p,
                    txt_path=txt_p,
                    media_dir=med_p,
                    log_cb=self._log,
                    progress_cb=self._update_progress,
                )
            except Exception as e:
                self._log(f"ABBRUCH WEGEN FEHLER: {e}")
            finally:
                self.root.after(0, lambda: self.start_btn.config(state="normal"))
                self.root.after(0, lambda: self.stop_btn.config(state="disabled"))

        threading.Thread(target=worker, daemon=True).start()

    def _stop_import(self):
        if self.importer:
            self.importer.stop()
            self._log("Abbruch angefordert – warte auf laufende Anfrage...")


if __name__ == "__main__":
    root = tk.Tk()
    app = WhatsAppToRocketChatApp(root)
    root.mainloop()
