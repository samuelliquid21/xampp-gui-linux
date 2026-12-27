#!/usr/bin/env python3
"""Simple control panel for XAMPP on Linux."""

import configparser
import os
import shutil
import socket
import subprocess
import threading
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from tkinter import messagebox, ttk
import tkinter as tk

APP_NAME = "xampp-gui"
CONFIG_DIR = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / APP_NAME
CONFIG_FILE = CONFIG_DIR / "config.ini"

DEFAULTS = {
    "xampp_dir": os.environ.get("XAMPP_DIR", "/opt/lampp"),
    "pma_url": "http://127.0.0.1/phpmyadmin/",
    "dashboard_url": "http://127.0.0.1/",
    "data_dir": "",
    "refresh": "2",
}

BG = "#f5f6f8"
CARD = "#ffffff"
BORDER = "#e3e6eb"
TEXT = "#16181d"
MUTED = "#6b7280"
ACCENT = "#f5842b"
ACCENT_HOVER = "#e0741a"
GREEN = "#1f9d55"
GREEN_BG = "#e7f6ee"
RED = "#c93b3b"
RED_BG = "#fbeaea"
CHIP_BG = "#f1f3f5"
ICON_COLOR = "#3b4048"
ICON_DISABLED = "#c2c7cf"
LOG_COLORS = {"cmd": "#2b5f9e", "ok": GREEN, "err": RED, "info": MUTED}
UI_FONT = "DejaVu Sans"
MONO_FONT = "DejaVu Sans Mono"


def load_config():
    cfg = dict(DEFAULTS)
    parser = configparser.ConfigParser()
    if CONFIG_FILE.exists():
        try:
            parser.read(CONFIG_FILE)
            if parser.has_section("settings"):
                for key in DEFAULTS:
                    if parser.has_option("settings", key):
                        cfg[key] = parser.get("settings", key)
        except (configparser.Error, OSError):
            pass
    return cfg


def save_config(cfg):
    parser = configparser.ConfigParser()
    parser["settings"] = {key: str(cfg.get(key, DEFAULTS[key])) for key in DEFAULTS}
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    with open(CONFIG_FILE, "w") as fh:
        parser.write(fh)


def pids_of(pattern):
    if not pattern:
        return []
    try:
        out = subprocess.run(
            ["pgrep", "-o", "-f", pattern], capture_output=True, text=True, timeout=2
        ).stdout
    except (OSError, subprocess.SubprocessError):
        return []
    return sorted({int(p) for p in out.split() if p.isdigit()})


def port_open(port):
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.3):
            return True
    except OSError:
        return False


def privileged(args):
    if os.geteuid() == 0:
        return list(args)
    if shutil.which("pkexec"):
        return ["pkexec", *args]
    if shutil.which("sudo"):
        return ["sudo", "-n", *args]
    raise RuntimeError("Neither pkexec nor sudo is available")


@dataclass
class Module:
    key: str
    name: str
    desc: str
    ports: str
    binary: str


def get_modules(cfg):
    base = Path(cfg["xampp_dir"])
    return [
        Module("apache", "Apache", "Web server", "80, 443", str(base / "bin" / "httpd")),
        Module("mysql", "MySQL", "Database server", "3306", str(base / "sbin" / "mysqld")),
        Module("ftp", "ProFTPD", "FTP server", "21", str(base / "sbin" / "proftpd")),
    ]


def find_icon():
    here = Path(__file__).resolve().parent
    for path in (here / "assets" / "icon.png", Path.home() / ".local/share/xampp-gui/icon.png"):
        if path.exists():
            return path
    return None


class IconButton(tk.Canvas):
    """Small canvas button with a drawn icon."""

    def __init__(self, parent, icon, command, tooltip="", on_hover=None, size=30, bg=CARD):
        super().__init__(
            parent, width=size, height=size, bg=bg, highlightthickness=0, bd=0, cursor="hand2"
        )
        self.icon = icon
        self.command = command
        self.tooltip = tooltip
        self.on_hover = on_hover
        self.size = size
        self.enabled = True
        self.hover = False
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<Button-1>", self._on_click)
        self._draw()

    def _on_enter(self, _event):
        self.hover = True
        if self.on_hover:
            self.on_hover(self.tooltip)
        self._draw()

    def _on_leave(self, _event):
        self.hover = False
        if self.on_hover:
            self.on_hover("")
        self._draw()

    def _on_click(self, _event):
        if self.enabled and self.command:
            self.command()

    def set_enabled(self, enabled):
        if self.enabled != enabled:
            self.enabled = enabled
            self.configure(cursor="hand2" if enabled else "arrow")
            self._draw()

    def _draw(self):
        self.delete("all")
        s = self.size
        color = ICON_COLOR if self.enabled else ICON_DISABLED
        if self.hover and self.enabled:
            self.create_rectangle(0, 0, s - 1, s - 1, fill="#eef0f3", outline="")

        if self.icon == "play":
            self.create_polygon(s * 0.34, s * 0.26, s * 0.34, s * 0.74, s * 0.72, s * 0.5, fill=color, outline="")
        elif self.icon == "stop":
            self.create_rectangle(s * 0.3, s * 0.3, s * 0.7, s * 0.7, fill=color, outline="")
        elif self.icon == "restart":
            self.create_arc(
                s * 0.24, s * 0.24, s * 0.76, s * 0.76,
                start=40, extent=280, style="arc", outline=color, width=2,
            )
            self.create_polygon(s * 0.62, s * 0.16, s * 0.84, s * 0.3, s * 0.62, s * 0.4, fill=color, outline="")
        elif self.icon == "admin":
            self.create_rectangle(s * 0.2, s * 0.22, s * 0.65, s * 0.67, outline=color, width=1.5)
            self.create_line(s * 0.45, s * 0.55, s * 0.82, s * 0.18, fill=color, width=1.8)
            self.create_polygon(s * 0.82, s * 0.18, s * 0.66, s * 0.2, s * 0.8, s * 0.34, fill=color, outline="")
        elif self.icon == "config":
            for i, knob in enumerate((0.35, 0.65, 0.45)):
                y = s * (0.28 + i * 0.22)
                self.create_line(s * 0.22, y, s * 0.78, y, fill=color, width=1.6)
                kx = s * (0.22 + 0.56 * knob)
                self.create_oval(kx - s * 0.07, y - s * 0.07, kx + s * 0.07, y + s * 0.07, fill=ICON_COLOR if self.enabled else ICON_DISABLED, outline="")
        elif self.icon == "settings":
            self.create_oval(s * 0.35, s * 0.35, s * 0.65, s * 0.65, outline=color, width=2)
            for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
                self.create_line(
                    s * 0.5 + dx * s * 0.17, s * 0.5 + dy * s * 0.17,
                    s * 0.5 + dx * s * 0.27, s * 0.5 + dy * s * 0.27, fill=color, width=2.2,
                )
        elif self.icon == "folder":
            self.create_polygon(
                s * 0.18, s * 0.3, s * 0.42, s * 0.3, s * 0.5, s * 0.38,
                s * 0.82, s * 0.38, s * 0.82, s * 0.72, s * 0.18, s * 0.72,
                outline=color, fill="", width=1.6,
            )


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.cfg = load_config()
        self.modules = get_modules(self.cfg)
        self.cards = {}
        self.busy = False

        self.title("XAMPP Control Panel")
        self.geometry("780x660")
        self.minsize(700, 560)
        self.configure(bg=BG)
        self._setup_style()
        self._setup_icon()
        self._build_header()
        self._build_cards()
        self._build_toolbar()
        self._build_log()
        self._build_statusbar()

        self.refresh_status()
        self.after(self._refresh_ms(), self.auto_refresh)

    def _setup_style(self):
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("TButton", font=(UI_FONT, 9), padding=(10, 4))
        for name, bg, fg in (
            ("Accent.TButton", ACCENT, "#ffffff"),
            ("Light.TButton", CARD, TEXT),
        ):
            style.configure(
                name, background=bg, foreground=fg, bordercolor=BORDER,
                lightcolor=bg, darkcolor=bg, focuscolor=bg, relief="flat",
            )
        style.map(
            "Accent.TButton",
            background=[("active", ACCENT_HOVER), ("disabled", "#e3e6eb")],
            foreground=[("disabled", "#9aa0a8")],
        )
        style.map(
            "Light.TButton",
            background=[("active", CHIP_BG), ("disabled", "#f7f8f9")],
            foreground=[("disabled", "#a5aab2")],
        )

    def _setup_icon(self):
        self._icon_image = None
        path = find_icon()
        if path:
            try:
                img = tk.PhotoImage(file=str(path))
                self._icon_image = img
                self.iconphoto(True, img)
                factor = max(1, img.width() // 44)
                self.header_icon = img.subsample(factor)
            except tk.TclError:
                self.header_icon = None
        else:
            self.header_icon = None

    def _build_header(self):
        header = tk.Frame(self, bg=BG)
        header.pack(fill="x", padx=16, pady=(14, 8))

        left = tk.Frame(header, bg=BG)
        left.pack(side="left")
        if getattr(self, "header_icon", None):
            tk.Label(left, image=self.header_icon, bg=BG).pack(side="left", padx=(0, 10))
        titles = tk.Frame(left, bg=BG)
        titles.pack(side="left")
        tk.Label(titles, text="XAMPP Control Panel", bg=BG, fg=TEXT, font=(UI_FONT, 15, "bold")).pack(anchor="w")
        tk.Label(
            titles, text="Apache · MySQL · ProFTPD   (unofficial)",
            bg=BG, fg=MUTED, font=(UI_FONT, 9),
        ).pack(anchor="w")

        right = tk.Frame(header, bg=BG)
        right.pack(side="right")
        self.badge = tk.Label(
            right, text="Stopped", bg=RED_BG, fg=RED,
            font=(UI_FONT, 9, "bold"), padx=10, pady=4,
        )
        self.badge.pack(side="left", padx=(0, 8))
        ttk.Button(right, text="Settings", style="Light.TButton", command=self.open_settings).pack(side="left")

    def _build_cards(self):
        wrap = tk.Frame(self, bg=BG)
        wrap.pack(fill="x", padx=16, pady=(0, 4))
        for mod in self.modules:
            card = tk.Frame(wrap, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
            card.pack(fill="x", pady=4)
            inner = tk.Frame(card, bg=CARD)
            inner.pack(fill="x", padx=14, pady=10)

            left = tk.Frame(inner, bg=CARD)
            left.pack(side="left", fill="x", expand=True)
            top = tk.Frame(left, bg=CARD)
            top.pack(anchor="w")
            dot = tk.Label(top, text="●", bg=CARD, fg=RED, font=(UI_FONT, 12))
            dot.pack(side="left", padx=(0, 6))
            tk.Label(top, text=mod.name, bg=CARD, fg=TEXT, font=(UI_FONT, 11, "bold")).pack(side="left")
            pill = tk.Label(
                top, text="Stopped", bg=RED_BG, fg=RED,
                font=(UI_FONT, 8, "bold"), padx=6, pady=1,
            )
            pill.pack(side="left", padx=(8, 0))
            tk.Label(left, text=mod.desc, bg=CARD, fg=MUTED, font=(UI_FONT, 9)).pack(anchor="w", pady=(3, 5))
            chips = tk.Frame(left, bg=CARD)
            chips.pack(anchor="w")
            pid_chip = tk.Label(
                chips, text="PID —", bg=CHIP_BG, fg=MUTED,
                font=(MONO_FONT, 8), padx=6, pady=2,
            )
            pid_chip.pack(side="left", padx=(0, 6))
            tk.Label(
                chips, text=f"Port {mod.ports}", bg=CHIP_BG, fg=MUTED,
                font=(MONO_FONT, 8), padx=6, pady=2,
            ).pack(side="left")

            right = tk.Frame(inner, bg=CARD)
            right.pack(side="right")
            start_btn = ttk.Button(
                right, text="Start", width=7, style="Accent.TButton",
                command=lambda m=mod: self.start_module(m),
            )
            start_btn.pack(side="left", padx=(0, 6))
            stop_btn = ttk.Button(
                right, text="Stop", width=7, style="Light.TButton",
                command=lambda m=mod: self.stop_module(m),
            )
            stop_btn.pack(side="left", padx=(0, 6))
            restart_btn = IconButton(
                right, "restart", lambda m=mod: self.restart_module(m),
                tooltip=f"Restart {mod.name}", on_hover=self.set_status,
            )
            restart_btn.pack(side="left", padx=2)
            admin_btn = IconButton(
                right, "admin", lambda m=mod: self.admin_module(m),
                tooltip=f"Open {mod.name} admin page", on_hover=self.set_status,
            )
            admin_btn.pack(side="left", padx=2)
            config_btn = IconButton(
                right, "config", lambda m=mod: self.config_module(m),
                tooltip=f"Open {mod.name} config", on_hover=self.set_status,
            )
            config_btn.pack(side="left", padx=2)

            self.cards[mod.key] = {
                "dot": dot, "pill": pill, "pid": pid_chip,
                "start": start_btn, "stop": stop_btn, "restart": restart_btn,
            }

    def _build_toolbar(self):
        bar = tk.Frame(self, bg=BG)
        bar.pack(fill="x", padx=16, pady=(6, 6))

        ttk.Button(bar, text="Start All", style="Accent.TButton", command=self.start_all).pack(side="left")
        ttk.Button(bar, text="Stop All", style="Light.TButton", command=self.stop_all).pack(side="left", padx=6)

        self.btn_restart_all = ttk.Button(bar, text="Restart All", style="Light.TButton", command=self.restart_all)
        self.btn_restart_all.pack(side="left")

        self.btn_folder = ttk.Button(bar, text="Data Folder", style="Light.TButton", command=self.open_data_dir)
        self.btn_folder.pack(side="right", padx=(6, 0))
        self.btn_pma = ttk.Button(bar, text="phpMyAdmin", style="Light.TButton", command=self.open_pma)
        self.btn_pma.pack(side="right", padx=(6, 0))
        self.btn_logs = ttk.Button(bar, text="Hide Log", style="Light.TButton", command=self.toggle_log)
        self.btn_logs.pack(side="right")
        self._update_folder_button()

    def _build_log(self):
        self.log_frame = tk.Frame(self, bg=BG)
        self.log_frame.pack(fill="both", expand=True, padx=16, pady=(0, 8))
        head = tk.Frame(self.log_frame, bg=BG)
        head.pack(fill="x", pady=(0, 4))
        tk.Label(head, text="Log", bg=BG, fg=TEXT, font=(UI_FONT, 9, "bold")).pack(side="left")
        ttk.Button(head, text="Clear", style="Light.TButton", command=self.clear_log).pack(side="right")

        box = tk.Frame(self.log_frame, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        box.pack(fill="both", expand=True)
        self.log_text = tk.Text(
            box, bg=CARD, fg=TEXT, font=(MONO_FONT, 9), relief="flat",
            wrap="word", height=10, padx=8, pady=6, state="disabled",
        )
        scroll = ttk.Scrollbar(box, orient="vertical", command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.log_text.pack(side="left", fill="both", expand=True)
        for tag, color in LOG_COLORS.items():
            self.log_text.tag_configure(tag, foreground=color)
        self.log("Ready. Log output will appear here.", "info")

    def _build_statusbar(self):
        self.status = tk.Label(
            self, text="Ready", bg="#eceef1", fg=MUTED,
            font=(UI_FONT, 8), anchor="w", padx=12, pady=4,
        )
        self.status.pack(fill="x", side="bottom")

    def _refresh_ms(self):
        try:
            return max(1, int(float(self.cfg.get("refresh", "2")))) * 1000
        except ValueError:
            return 2000

    # ---------- ui helpers ----------
    def set_status(self, text):
        self.status.configure(text=text or "Ready")

    def log(self, message, tag="info"):
        stamp = datetime.now().strftime("%H:%M:%S")
        self.log_text.configure(state="normal")
        for line in str(message).splitlines() or [""]:
            self.log_text.insert("end", f"[{stamp}] ", ("info",))
            self.log_text.insert("end", line + "\n", (tag,))
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def clear_log(self):
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.configure(state="disabled")

    def toggle_log(self):
        if self.log_frame.winfo_ismapped():
            self.log_frame.pack_forget()
            self.btn_logs.configure(text="Show Log")
        else:
            self.log_frame.pack(fill="both", expand=True, padx=16, pady=(0, 8))
            self.btn_logs.configure(text="Hide Log")

    def ui(self, fn):
        try:
            self.after(0, fn)
        except tk.TclError:
            pass

    def _update_folder_button(self):
        if self.cfg.get("data_dir"):
            self.btn_folder.configure(state="normal")
        else:
            self.btn_folder.configure(state="disabled")

    # ---------- commands ----------
    def lampp(self, action):
        return [str(Path(self.cfg["xampp_dir"]) / "lampp"), action]

    def run_task(self, label, steps):
        if self.busy:
            self.set_status("Still running a previous command...")
            return
        self.busy = True

        def worker():
            try:
                for args, quiet in steps:
                    try:
                        cmd = privileged(args)
                    except Exception as exc:
                        self.ui(lambda e=exc: self.log(str(e), "err"))
                        break
                    if not quiet:
                        self.ui(lambda a=args: self.log("$ " + " ".join(a), "cmd"))
                    try:
                        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
                    except subprocess.TimeoutExpired:
                        self.ui(lambda a=args: self.log(f"timeout: {' '.join(a)}", "err"))
                        break
                    except Exception as exc:
                        self.ui(lambda e=exc: self.log(str(e), "err"))
                        break
                    output = ((proc.stdout or "") + (proc.stderr or "")).strip()
                    if output and not quiet:
                        self.ui(lambda o=output, rc=proc.returncode: self.log(o, "ok" if rc == 0 else "err"))
                    if proc.returncode != 0 and not quiet:
                        self.ui(lambda rc=proc.returncode: self.log(f"exit code {rc}", "err"))
            finally:
                self.busy = False
                self.ui(self.refresh_status)
                self.ui(lambda: self.set_status("Ready"))

        threading.Thread(target=worker, daemon=True).start()

    def start_module(self, mod):
        steps = []
        if mod.key == "mysql" and port_open(3306) and not pids_of(mod.binary):
            self.log("Port 3306 is busy, trying to stop system MariaDB first.", "info")
            steps.append((["systemctl", "stop", "mariadb"], True))
        steps.append((self.lampp(f"start{mod.key}"), False))
        self.run_task(f"start {mod.name}", steps)

    def stop_module(self, mod):
        self.run_task(f"stop {mod.name}", [(self.lampp(f"stop{mod.key}"), False)])

    def restart_module(self, mod):
        steps = [(self.lampp(f"stop{mod.key}"), False), (self.lampp(f"start{mod.key}"), False)]
        self.run_task(f"restart {mod.name}", steps)

    def start_all(self):
        steps = []
        if port_open(3306) and not pids_of(str(Path(self.cfg["xampp_dir"]) / "sbin" / "mysqld")):
            steps.append((["systemctl", "stop", "mariadb"], True))
        steps.append((self.lampp("start"), False))
        self.run_task("start all", steps)

    def stop_all(self):
        self.run_task("stop all", [(self.lampp("stop"), False)])

    def restart_all(self):
        steps = [
            (self.lampp("stop"), False),
            (self.lampp("start"), False),
        ]
        self.run_task("restart all", steps)

    def admin_module(self, mod):
        url = self.cfg["pma_url"] if mod.key == "mysql" else self.cfg["dashboard_url"]
        self._open(url)

    def config_module(self, mod):
        names = {"apache": "httpd.conf", "mysql": "my.cnf", "ftp": "proftpd.conf"}
        path = Path(self.cfg["xampp_dir"]) / "etc" / names[mod.key]
        if not path.exists():
            self.log(f"Config not found: {path}", "err")
            return
        self._open(str(path))

    def open_pma(self):
        self._open(self.cfg["pma_url"])

    def open_data_dir(self):
        if self.cfg.get("data_dir"):
            self._open(self.cfg["data_dir"])

    def _open(self, target):
        if shutil.which("xdg-open"):
            subprocess.Popen(["xdg-open", target], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            self.log(f"xdg-open not found, open manually: {target}", "info")

    def open_settings(self):
        SettingsDialog(self)

    # ---------- status ----------
    def refresh_status(self):
        running_count = 0
        for mod in self.modules:
            row = self.cards.get(mod.key)
            if not row:
                continue
            pids = pids_of(mod.binary)
            running = bool(pids)
            running_count += 1 if running else 0
            row["dot"].configure(fg=GREEN if running else RED)
            row["pill"].configure(
                text="Running" if running else "Stopped",
                bg=GREEN_BG if running else RED_BG,
                fg=GREEN if running else RED,
            )
            row["pid"].configure(text="PID " + (", ".join(map(str, pids)) if pids else "—"))
            row["start"].configure(state="disabled" if running else "normal")
            row["stop"].configure(state="normal" if running else "disabled")
            row["restart"].set_enabled(running)

        total = len(self.modules)
        if running_count == total:
            text, bg, fg = "All running", GREEN_BG, GREEN
        elif running_count == 0:
            text, bg, fg = "Stopped", RED_BG, RED
        else:
            text, bg, fg = f"{running_count}/{total} running", "#fff4e8", ACCENT_HOVER
        self.badge.configure(text=text, bg=bg, fg=fg)

    def auto_refresh(self):
        self.refresh_status()
        self.after(self._refresh_ms(), self.auto_refresh)


class SettingsDialog(tk.Toplevel):
    def __init__(self, app):
        super().__init__(app)
        self.app = app
        self.title("Settings")
        self.configure(bg=BG)
        self.resizable(False, False)
        self.transient(app)
        self.grab_set()

        fields = [
            ("XAMPP directory", "xampp_dir"),
            ("phpMyAdmin URL", "pma_url"),
            ("Dashboard URL", "dashboard_url"),
            ("Data folder (optional)", "data_dir"),
            ("Refresh interval (seconds)", "refresh"),
        ]
        self.vars = {}
        body = tk.Frame(self, bg=BG)
        body.pack(fill="both", expand=True, padx=18, pady=14)
        for row, (label, key) in enumerate(fields):
            tk.Label(body, text=label, bg=BG, fg=TEXT, font=(UI_FONT, 9)).grid(
                row=row, column=0, sticky="w", pady=5, padx=(0, 12)
            )
            var = tk.StringVar(value=app.cfg.get(key, ""))
            entry = ttk.Entry(body, textvariable=var, width=42, font=(UI_FONT, 9))
            entry.grid(row=row, column=1, sticky="we", pady=5)
            self.vars[key] = var

        buttons = tk.Frame(body, bg=BG)
        buttons.grid(row=len(fields), column=0, columnspan=2, sticky="e", pady=(12, 0))
        ttk.Button(buttons, text="Cancel", style="Light.TButton", command=self.destroy).pack(side="left", padx=(0, 6))
        ttk.Button(buttons, text="Save", style="Accent.TButton", command=self.save).pack(side="left")
        self.bind("<Escape>", lambda _e: self.destroy())

    def save(self):
        new_cfg = {key: var.get().strip() for key, var in self.vars.items()}
        lampp = Path(new_cfg["xampp_dir"]) / "lampp"
        if not lampp.exists():
            ok = messagebox.askyesno(
                "XAMPP not found",
                f"{lampp} does not exist. Save anyway?",
                parent=self,
            )
            if not ok:
                return
        try:
            refresh = int(float(new_cfg["refresh"]))
            if refresh < 1:
                raise ValueError
        except ValueError:
            messagebox.showwarning("Invalid value", "Refresh interval must be a number >= 1.", parent=self)
            return
        self.app.cfg = new_cfg
        save_config(new_cfg)
        self.app.modules = get_modules(new_cfg)
        self.app._update_folder_button()
        self.app.refresh_status()
        self.app.log(f"Settings saved to {CONFIG_FILE}", "ok")
        self.destroy()


if __name__ == "__main__":
    App().mainloop()
