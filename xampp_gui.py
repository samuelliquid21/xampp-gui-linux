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
            ["pgrep", "-f", pattern], capture_output=True, text=True, timeout=2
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


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.cfg = load_config()
        self.modules = get_modules(self.cfg)
        self.title("XAMPP Control Panel")
        self.geometry("760x620")
        self.minsize(680, 560)
        self.configure(bg="#f5f6f8")
        self.after(2000, self.auto_refresh)

    def auto_refresh(self):
        self.after(2000, self.auto_refresh)


if __name__ == "__main__":
    App().mainloop()
