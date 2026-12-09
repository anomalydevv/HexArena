# -*- coding: utf-8 -*-
"""Hile moduna ait gizli panel ve ESP (duvar arkasi gorus) katmani.

Panel yalnizca hile modu acikken M ile acilir. Secenekler canli olarak
oyun akisini etkiler; hile modu kapaninca hepsi devre disi kalir.
"""
import math

from pyray import *

from config import C, CYAN, GOLD, RED, SW, SH
from state import g
from ui import R, RL, button, ctxt, mouse_in, panel, rtxt, toggle, txt

# (kisa ad, aciklama, g alani)
OPTIONS = (
    ("ESP", "Dusmanlari duvar arkasinda isaretler.", "cheat_esp"),
    ("WALLBANG", "Mermiler duvarlari yok sayar.", "cheat_wallbang"),
    ("NOCLIP", "Duvarlardan ve engellerden gecis.", "cheat_noclip"),
    ("BOT DONDUR", "Botlar hareket etmez ve ates etmez.", "cheat_freeze"),
    ("GORUNMEZLIK", "Botlar seni hedef almaz.", "cheat_invis"),
    ("DUSUK YERCEKIMI", "Yavas dusus, uzun ziplayis.", "cheat_lowgrav"),
    ("SINIRSIZ ULTI", "Ulti enerjisi surekli dolu kalir.", "cheat_ult"),
)


def _active():
    return bool(getattr(g, "cheat", False))


def draw_esp():
    """Dusman takimini duvar arkasindan screen-space kutularla isaretle."""
    if not _active() or not getattr(g, "cheat_esp", False):
        return
    p = g.p
    if p is None:
        return
    for f in g.FS:
        if f is p or not f.alive or f.team == p.team:
            continue
        sp = get_world_to_screen_ex(Vector3(f.x, f.y + 1.55, f.z),
                                    g.cam, SW, SH)
        if sp.x < 0 or sp.y < 0 or sp.x > SW or sp.y > SH:
            continue
        col = C(255, 60, 80, 230)
        draw_line_ex(Vector2(SW / 2, SH / 2), Vector2(sp.x, sp.y),
                     1, C(255, 60, 80, 45))
        R(sp.x - 18, sp.y - 38, 36, 54, C(0, 0, 0, 45))
        RL(sp.x - 18, sp.y - 38, 36, 54, col, 1.5)
        txt(f.name[:14], sp.x - 18, sp.y - 56, 11, col)
        hp = min(1.0, max(0.0, f.hp) / max(1.0, getattr(f, "max_hp", 100.0)))
        R(sp.x - 18, sp.y + 18, 36, 4, C(20, 20, 24, 180))
        R(sp.x - 18, sp.y + 18, 36 * hp, 4, col)
        dist = math.hypot(f.x - p.x, f.z - p.z)
        ctxt("%.0fm" % dist, sp.x, sp.y + 26, 10, C(255, 200, 200))


def draw_panel():
    if not (_active() and getattr(g, "cheat_panel_open", False)):
        return
    w, h = 620, 620
    x, y = SW / 2 - w / 2, SH / 2 - h / 2
    R(0, 0, SW, SH, C(0, 0, 0, 135))
    R(x, y, w, h, C(5, 8, 11, 248))
    panel(x, y, w, h)
    ctxt("GIZLI HILE PANELI", SW / 2, y + 14, 30, GOLD)
    ctxt("M: KAPAT   |   Seceneklere tikla   |   Hile modu acik", SW / 2,
         y + 50, 14, CYAN)
    for i, (name, desc, attr) in enumerate(OPTIONS):
        ry = y + 82 + i * 64
        R(x + 22, ry - 4, w - 44, 56, C(11, 15, 21, 220))
        RL(x + 22, ry - 4, w - 44, 56, C(255, 255, 255, 28), 1)
        old = bool(getattr(g, attr, False))
        val = toggle(x + 40, ry + 2, name, old)
        if val != old:
            setattr(g, attr, val)
        txt(desc, x + 40, ry + 34, 11, C(175, 185, 198))
    if button(x + 22, y + h - 58, 190, 40, "TUMUNU KAPAT", 16):
        for _n, _d, attr in OPTIONS:
            setattr(g, attr, False)
    if button(x + w - 212, y + h - 58, 190, 40, "KAPAT (M)", 16):
        g.cheat_panel_open = False


def draw():
    if not _active():
        return
    draw_esp()
    if getattr(g, "cheat_panel_open", False):
        draw_panel()
    else:
        rtxt("M: GIZLI HILE PANELI", SW - 18, SH - 18, 12,
             C(255, 205, 90, 120))
