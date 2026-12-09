# -*- coding: utf-8 -*-
"""Kalici oyuncu verisi: ruh puani (souls), MVP, karakter, bicak ve crosshair."""
import json
import os

_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "playerdata.json")
# Kurulum dizini salt-okunur olabilir (okul/paylasim bilgisayari). Bu durumda
# kayit kullanicinin yazilabilir klasorune duserse oyun yine calisir.
_FALLBACK = os.path.join(
    os.environ.get("APPDATA") or os.path.expanduser("~"), "HexArena", "playerdata.json")
_active = _PATH

_DEFAULT = {
    "souls": 500,
    "matches": 0,
    "mvps": 0,
    "character": "hex",
    "knives": ["knife"],
    "knife": "knife",
    "gun_skins": ["none"],
    "gun_skin": "none",
    "knife_skins": ["none"],
    "knife_skin": "none",
    "crosshair": 2,
}

_data = None


def _safe_int(v, default=0):
    try:
        return int(v)
    except (TypeError, ValueError):
        try:
            return int(float(v))
        except (TypeError, ValueError):
            return default


def _load():
    global _data, _active
    if _data is not None:
        return
    for path in (_active, _FALLBACK):
        try:
            with open(path, "r", encoding="utf-8") as f:
                raw = json.load(f)
        except FileNotFoundError:
            continue
        except Exception:
            # Okunamayan kayit EZILMEZ; sadece bellekte varsayilanla devam edilir.
            _data = dict(_DEFAULT)
            return
        _data = dict(_DEFAULT)
        if isinstance(raw, dict):
            _data.update(raw)
        _active = path
        return
    _data = dict(_DEFAULT)
    save()


def data():
    _load()
    return _data


def save():
    _load()
    global _active
    for path in (_active, _FALLBACK):
        try:
            folder = os.path.dirname(path)
            if folder:
                os.makedirs(folder, exist_ok=True)
            tmp = path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(_data, f, indent=2, ensure_ascii=False)
            os.replace(tmp, path)
            _active = path
            return
        except Exception:
            continue


def souls():
    return _safe_int(data().get("souls", 0))


def get_settings():
    s = data().get("settings", {})
    return dict(s) if isinstance(s, dict) else {}


def save_settings(values):
    d = data()
    s = d.get("settings")
    if not isinstance(s, dict):
        s = {}
    s.update(values)
    d["settings"] = s
    if "crosshair" in values:
        d["crosshair"] = _safe_int(values["crosshair"], 2) % 3
    save()


def spend(amount):
    d = data()
    cur = _safe_int(d.get("souls", 0))
    if cur < amount:
        return False
    d["souls"] = cur - amount
    save()
    return True


def award_match(fs, player, player_won):
    d = data()
    if not fs:
        return 0, player
    mvp = max(fs, key=lambda f: (f.wins, f.kills, -f.deaths))
    earned = 20 + int(player.kills) * 3 + int(player.assists) + (30 if player_won else 0) + (60 if mvp is player else 0)
    d["souls"] = _safe_int(d.get("souls", 0)) + earned
    d["matches"] = _safe_int(d.get("matches", 0)) + 1
    if mvp is player:
        d["mvps"] = _safe_int(d.get("mvps", 0)) + 1
    save()
    return earned, mvp
