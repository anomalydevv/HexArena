# -*- coding: utf-8 -*-
"""Otomatik guncelleme: acilista GitHub'daki en son commit'i kontrol eder.

Ayarlarda "Otomatik guncelleme" acikken calisir. Degisiklik varsa kaynagi
indirir, oyunu kapatip dosyalari degistirir, kucuk bir ilerleme cubugu gosterir
ve oyunu yeniden baslatir. Sadece standart kutuphane kullanir.

Kapatmak icin: ayarlardan kapat veya HEXARENA_NO_UPDATE=1
"""
import json
import os
import shutil
import ssl
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import zipfile

GAME_DIR = os.path.dirname(os.path.abspath(__file__))
REPO = "anomalydevv/HexArena"
API_URL = "https://api.github.com/repos/%s/commits/main" % REPO
ZIP_URL = "https://github.com/%s/archive/refs/heads/main.zip" % REPO
STATE_DIR = os.path.join(
    os.environ.get("LOCALAPPDATA") or tempfile.gettempdir(), "HexArena")
STATE_FILE = os.path.join(STATE_DIR, "update_sha.txt")
_SKIP_FILES = {"playerdata.json", "netplay.log"}


def _auto_enabled():
    if os.environ.get("HEXARENA_NO_UPDATE"):
        return False
    try:
        import playerdata
        return bool(playerdata.get_settings().get("auto_update", True))
    except Exception:
        return True


def _open(url, timeout):
    req = urllib.request.Request(url, headers={"User-Agent": "HexArena-Updater"})
    try:
        return urllib.request.urlopen(req, timeout=timeout)
    except Exception as exc:
        # Okul aglarinda TLS denetimi/self-signed sertifika olabiliyor;
        # indirme bosa gitmesin diye dogrulamasiz son bir deneme yapilir.
        if "CERTIFICATE" in str(exc).upper() or isinstance(
                getattr(exc, "reason", None), ssl.SSLError):
            ctx = ssl._create_unverified_context()
            return urllib.request.urlopen(req, timeout=timeout, context=ctx)
        raise


def _remote_sha(timeout=4.0):
    with _open(API_URL, timeout) as r:
        data = json.load(r)
    return str(data.get("sha") or "").strip()


def _local_sha():
    try:
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            return f.read().strip()
    except Exception:
        return ""


def _write_sha(sha):
    try:
        os.makedirs(STATE_DIR, exist_ok=True)
        with open(STATE_FILE, "w", encoding="utf-8") as f:
            f.write(sha)
    except Exception:
        pass


def local_version():
    """Arayuzde gostermek icin yuklu surumun kisa SHA'si."""
    sha = _local_sha()
    return sha[:7] if sha else "bilinmiyor"


class _Progress:
    """Kucuk tkinter ilerleme penceresi; tkinter yoksa sessizce calisir."""

    def __init__(self, title):
        self.root = self.var = self.lbl = None
        self.total = 1
        try:
            import tkinter as tk
            from tkinter import ttk
            self.tk = tk
            self.root = tk.Tk()
            self.root.title("HEX ARENA")
            self.root.geometry("380x120")
            self.root.resizable(False, False)
            self.root.attributes("-topmost", True)
            try:
                self.root.eval("tk::PlaceWindow . center")
            except Exception:
                pass
            tk.Label(self.root, text=title, font=("Segoe UI", 11)).pack(pady=(16, 8))
            self.var = tk.DoubleVar(value=0.0)
            self.bar = ttk.Progressbar(self.root, variable=self.var,
                                       maximum=100.0, length=320)
            self.bar.pack(pady=4)
            self.lbl = tk.Label(self.root, text="", font=("Segoe UI", 9))
            self.lbl.pack(pady=(2, 8))
            self.root.update()
        except Exception:
            self.root = None

    def set_max(self, total):
        self.total = max(1, int(total))
        if self.root is not None:
            self.bar.configure(maximum=self.total)
            self.root.update()

    def update(self, done, text=None):
        if self.root is None:
            return
        try:
            self.var.set(min(done, self.total))
            if text is not None:
                self.lbl.configure(text=text)
            self.root.update()
        except Exception:
            pass

    def close(self):
        if self.root is not None:
            try:
                self.root.destroy()
            except Exception:
                pass
            self.root = None


def _download(progress=None, timeout=40.0):
    tmp = tempfile.mkdtemp(prefix="hexarena_upd_")
    try:
        zpath = os.path.join(tmp, "main.zip")
        with _open(ZIP_URL, timeout) as r:
            try:
                total = int(r.headers.get("Content-Length") or 0)
            except Exception:
                total = 0
            if progress is not None:
                progress.set_max(total or 100)
            done = 0
            with open(zpath, "wb") as f:
                while True:
                    chunk = r.read(32768)
                    if not chunk:
                        break
                    f.write(chunk)
                    done += len(chunk)
                    if progress is not None:
                        progress.update(done if total else 0,
                                        "Indiriliyor... %d KB" % (done // 1024))
                    if progress is None and done % (512 * 1024) < 32768:
                        print("Indiriliyor... %d KB" % (done // 1024))
        if progress is not None:
            progress.update(progress.total, "Dosyalar cikariliyor...")
        with zipfile.ZipFile(zpath) as z:
            z.extractall(tmp)
        for name in os.listdir(tmp):
            p = os.path.join(tmp, name)
            if os.path.isdir(p) and os.path.exists(os.path.join(p, "main.py")):
                return p
        if os.path.exists(os.path.join(tmp, "main.py")):
            return tmp
    except Exception:
        pass
    shutil.rmtree(tmp, ignore_errors=True)
    return None


def _iter_files(src):
    for root, dirs, files in os.walk(src):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        rel = os.path.relpath(root, src)
        out = GAME_DIR if rel == "." else os.path.join(GAME_DIR, rel)
        for fn in files:
            if fn in _SKIP_FILES:
                continue
            yield os.path.join(root, fn), os.path.join(out, fn)


def _copy_tree(src, progress=None):
    items = list(_iter_files(src))
    if progress is not None:
        progress.set_max(len(items) or 1)
    for i, (s, d) in enumerate(items, 1):
        try:
            os.makedirs(os.path.dirname(d), exist_ok=True)
        except Exception:
            continue
        for _ in range(20):
            try:
                shutil.copy2(s, d)
                break
            except PermissionError:
                time.sleep(0.25)
            except Exception:
                break
        if progress is not None:
            progress.update(i, "Guncelleniyor... %d/%d" % (i, len(items)))
    return len(items)


def _relaunch():
    try:
        runbat = os.path.join(GAME_DIR, "run.bat")
        if os.name == "nt" and os.path.exists(runbat):
            os.startfile(runbat)
            return
        subprocess.Popen([sys.executable, os.path.join(GAME_DIR, "main.py")],
                         cwd=GAME_DIR)
    except Exception:
        pass


def _pid_alive(pid):
    if os.name == "nt":
        try:
            import ctypes
            h = ctypes.windll.kernel32.OpenProcess(0x00100000, False, int(pid))
            if not h:
                return False
            wait = ctypes.windll.kernel32.WaitForSingleObject(h, 0)
            ctypes.windll.kernel32.CloseHandle(h)
            return wait == 0x102
        except Exception:
            return False
    try:
        os.kill(int(pid), 0)
        return True
    except OSError:
        return False


def _wait_pid(pid, timeout=15.0):
    end = time.time() + timeout
    while time.time() < end:
        if not _pid_alive(pid):
            return
        time.sleep(0.1)


def _spawn_update(sha):
    flags = 0
    if os.name == "nt":
        flags = getattr(subprocess, "DETACHED_PROCESS", 0x00000008)
    subprocess.Popen(
        [sys.executable, os.path.abspath(__file__), "--update", sha,
         str(os.getpid())],
        creationflags=flags, close_fds=True,
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL)


def _run_update(sha, pid):
    _wait_pid(pid)
    progress = _Progress("HEX ARENA guncelleniyor...")
    try:
        staging = _download(progress)
        if staging:
            progress.update(0, "Eski dosyalar guncelleniyor...")
            _copy_tree(staging, progress)
            shutil.rmtree(staging, ignore_errors=True)
            _write_sha(sha)
    except Exception:
        pass
    progress.close()
    _relaunch()


def check_and_update():
    """Guncelleme icin yardimci baslattiysa True doner (oyun kapanmali)."""
    if not _auto_enabled():
        return False
    try:
        remote = _remote_sha()
    except Exception:
        return False
    if not remote:
        return False
    local = _local_sha()
    if remote == local:
        return False
    if not local:
        # Ilk calistirma: mevcut kurulum guncel varsayilir, taban kaydedilir.
        _write_sha(remote)
        return False
    _spawn_update(remote)
    return True


if __name__ == "__main__":
    if len(sys.argv) >= 4 and sys.argv[1] == "--update":
        _run_update(sys.argv[2], sys.argv[3])
    else:
        if check_and_update():
            sys.exit(0)
