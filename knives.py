# -*- coding: utf-8 -*-
"""Bicak tanimlari, 3B modeller, yakin dovus ve 2B yedek ikonlar.

Public arayuz ayni kalir:
    Knife, KNIVES, by_id(kid), model(kid) -> (eksen, [(x, y, z, sx, sy, sz, renk[, etiket]), ...]),
    try_slash(p), draw_knife_icon(kid, x, y, scale)

Yeni (geriye uyumlu) eklemeler:
    stats(kid) -> {"dmg", "cd", "dur", "range", "back"}   (bicaga ozel dovus degerleri)
    try_slash(p) artik vurulan kisi sayisini dondurur (eskiden None).

model(): her parca merkez-tabanli bir kutudur. Bicak z ekseni boyunca uzanir,
kalinlik x'tedir. Bicaklar artik: renk gecisli (kökten uca parlayan) celik,
neon kenar seridi, ucta parlama noktasi, disli sirt ve detayli saplar icerir.
"""
import math

from pyray import *

from config import C
from fighter import look
from physics import los
from state import g
import weaponskin
import dustfx


class Knife:
    def __init__(self, kid, name, price, desc, color,
                 dmg=70, cd=0.45, dur=0.30, rng=2.6, back=1.8,
                 style="knife"):
        self.kid = kid
        self.name = name
        self.price = price
        self.desc = desc
        self.color = color
        self.dmg = dmg        # temel hasar
        self.cd = cd          # vurus arasi bekleme (sn)
        self.dur = dur        # vurus animasyon suresi (sn)
        self.rng = rng        # menzil
        self.back = back      # arkadan vurus carpani
        self.style = style    # knife / sword / katana / axe davranis stili


KNIVES = [
    Knife("knife", "Taktik Bicak", 0,
          "Dengeli, olumcul saplama.", C(190, 200, 210),
          dmg=70, cd=0.45, dur=0.30, rng=2.6, back=1.8),
    Knife("karambit", "Karambit", 800,
          "Cok hizli, kavisli kesikler.", C(120, 230, 255),
          dmg=58, cd=0.32, dur=0.24, rng=2.4, back=2.0),
    Knife("butterfly", "Kelebek Bicak", 1200,
          "Takla atan, genis menzilli bicak.", C(255, 190, 80),
          dmg=64, cd=0.38, dur=0.28, rng=2.8, back=1.9),
    Knife("talon", "Talon Bicak", 1600,
          "Valorant Talon esintili penche bicak; sert kavisler.", C(170, 110, 255),
          dmg=66, cd=0.36, dur=0.27, rng=2.7, back=1.9),
    Knife("kunai", "Kunai", 1000,
          "Reaver esintili firlatma bicagi; hizli ve sessiz.", C(150, 90, 255),
          dmg=55, cd=0.28, dur=0.22, rng=2.5, back=2.1),
    Knife("axe", "Valorant Baltasi", 2000,
          "Agir, genis darbeli balta; tam tur inceleme.", C(255, 140, 60),
          dmg=95, cd=0.70, dur=0.40, rng=3.0, back=1.7, style="axe"),
    Knife("katana", "Kuronami Katana", 2200,
          "Uzun, kavisli katana; genis yatay kesikler.", C(255, 140, 190),
          dmg=78, cd=0.55, dur=0.34, rng=3.2, back=1.8, style="katana"),
    Knife("dragonsword", "Ejder Kilici", 3000,
          "Ejder basi balcakli, kor kenarli uzun kilic; kesikler alev izi birakir.", C(255, 110, 40),
          dmg=85, cd=0.50, dur=0.32, rng=3.0, back=1.85, style="sword"),
    Knife("rgx", "RGX Blade", 1800,
          "Acili teknoloji bicagi; hizli neon kesikler.", C(80, 240, 255),
          dmg=60, cd=0.30, dur=0.23, rng=2.6, back=2.0),
    Knife("petal", "Sakura Hanci", 1400,
          "Petal bicimli kisa hancer; hizli ve zarif.", C(255, 160, 210),
          dmg=50, cd=0.26, dur=0.22, rng=2.4, back=2.2),
    Knife("sugar", "Şeker İstilası Bıçağı", 2600,
          "Kanca sapli seker kamisi; pembe-beyaz kristal bicak.",
          C(255, 120, 190), dmg=62, cd=0.34, dur=0.26, rng=2.5, back=2.0),
    Knife("chaos", "Kaos Hançeri", 3200,
          "Kemik sapli, parcali kaos bicagi; yesil-mor damarlar.",
          C(120, 255, 120), dmg=80, cd=0.48, dur=0.32, rng=2.9, back=1.9),
    Knife("champions", "Şampiyon Karambiti", 3600,
          "Mavi-altin sampiyon karambiti; altin halka sap ve kavisli bicak.",
          C(80, 160, 255), dmg=72, cd=0.40, dur=0.29, rng=2.8, back=2.0),
]


def by_id(kid):
    for k in KNIVES:
        if k.kid == kid:
            return k
    return KNIVES[0]


def stats(kid):
    k = by_id(kid)
    return {"dmg": k.dmg, "cd": k.cd, "dur": k.dur, "range": k.rng, "back": k.back}


# ---------------------------------------------------------------------------
#  Dovus stilleri: tutus / kombo / agir saldiri profilleri
#  knife  : ters-duz yakin tutus, dirsek kirik, hizli yatay kesik + stab
#  sword  : dengeli tek el, genis yayli kesik / capraz / itis
#  katana : iaido durusu, akici capraz-yatay kesik, iai cekis
#  axe    : agir durus, genis savurma / tepe indirme, itme + sersemletme
# ---------------------------------------------------------------------------
# Bicakla hareket taban silahtan biraz hizlidir (Valorant hissi).
# Abartmadan: bicak ~%12, agir balta ~%2 daha hizli.
STYLE_MOVE = {"knife": 1.12, "sword": 1.08, "katana": 1.10, "axe": 1.02}

COMBO = {
    "knife": (
        dict(kind="slash_rl", dmg=0.85, cd=0.22, rng=2.4, cone=0.55, lunge=0.0),
        dict(kind="slash_lr", dmg=0.85, cd=0.22, rng=2.4, cone=0.55, lunge=0.0),
        dict(kind="stab", dmg=1.15, cd=0.30, rng=2.6, cone=0.42, lunge=1.4,
             hitstop=0.02),
    ),
    "sword": (
        dict(kind="slash_wide", dmg=1.00, cd=0.30, rng=3.3, cone=0.30, lunge=0.6),
        dict(kind="diag", dmg=1.05, cd=0.30, rng=3.4, cone=0.32, lunge=0.8),
        dict(kind="thrust", dmg=1.20, cd=0.38, rng=3.7, cone=0.26, lunge=1.8,
             hitstop=0.03, shake=0.05),
    ),
    "katana": (
        dict(kind="diag", dmg=0.95, cd=0.26, rng=3.4, cone=0.38, lunge=0.9),
        dict(kind="slash_wide", dmg=0.95, cd=0.26, rng=3.5, cone=0.40, lunge=1.0),
        dict(kind="iai", dmg=1.25, cd=0.32, rng=3.8, cone=0.30, lunge=2.2,
             hitstop=0.02, shake=0.05),
    ),
    "axe": (
        dict(kind="sweep", dmg=1.15, cd=0.40, rng=3.1, cone=0.28, lunge=0.4,
             knock=1.5, hitstop=0.035, shake=0.10),
        dict(kind="overhead", dmg=1.35, cd=0.46, rng=3.3, cone=0.30, lunge=0.7,
             knock=2.5, stun=0.25, hitstop=0.05, shake=0.16),
    ),
}

HEAVY = {
    "knife": dict(kind="lunge_stab", dmg=1.70, rng=2.9, cone=0.35, lunge=4.0,
                  knock=1.2, hitstop=0.03, shake=0.05),
    "sword": dict(kind="overhead_cleave", dmg=2.00, rng=3.8, cone=0.22, lunge=1.2,
                  knock=2.0, stun=0.20, hitstop=0.04, shake=0.12),
    "katana": dict(kind="iai", dmg=1.90, rng=4.0, cone=0.28, lunge=2.6,
                   knock=1.5, stun=0.15, hitstop=0.04, shake=0.10),
    "axe": dict(kind="slam", dmg=2.40, rng=3.6, cone=0.30, lunge=1.2,
                knock=6.0, stun=0.70, armor_break=15.0,
                hitstop=0.08, shake=0.22),
}


def style_of(kid):
    return by_id(kid).style


def move_mult(kid):
    return STYLE_MOVE.get(style_of(kid), 1.0)


def combo_of(kid):
    return COMBO.get(style_of(kid), COMBO["knife"])


def heavy_of(kid):
    return HEAVY.get(style_of(kid), HEAVY["knife"])


# ---------------------------------------------------------------------------
#  3B MODEL PALETI
# ---------------------------------------------------------------------------
_STEEL = C(206, 214, 226)      # bicak govdesi
_EDGE = C(244, 248, 255)       # keskin kenar / bevel parlamasi
_SPINE = C(138, 148, 164)      # sirt (koyu celik)
_FULLER = C(112, 122, 138)     # kan olugu
_PIN = C(176, 184, 198)        # civata / pim
_GUARD = C(118, 126, 140)      # siper / bolster
_DARK = C(30, 34, 44)          # sap govdesi
_MID = C(58, 64, 80)           # sap bantlari
_RING = C(96, 104, 120)        # karambit halkasi
_GLINT = C(255, 255, 255)      # uc parlamasi

_ACC3D = {"knife": C(0, 225, 205), "talon": C(190, 120, 255),
          "kunai": C(160, 95, 255), "axe": C(255, 150, 60),
          "katana": C(255, 140, 190), "dragonsword": C(255, 110, 40),
          "rgx": C(80, 240, 255), "petal": C(255, 160, 210),
          "sugar": C(255, 120, 190), "chaos": C(120, 255, 120),
          "champions": C(80, 160, 255)}

_SH = {}


def _shade(c, f):
    """Rengi f oraninda karart/aydinlat (onbellekli)."""
    key = (id(c), round(f, 3))
    if key not in _SH:
        try:
            _SH[key] = C(min(255, int(c.r * f)), min(255, int(c.g * f)),
                         min(255, int(c.b * f)), c.a)
        except Exception:
            _SH[key] = c
    return _SH[key]


# ---------------------------------------------------------------------------
#  3B YARDIMCILAR
# ---------------------------------------------------------------------------
def _seg(p, cz, lo, hi, length, t, edge_top, f=1.0, acc=None):
    """Tek bicak dilimi: govde + bevel + kalin sirt + (istege bagli) neon kenar seridi."""
    h = max(hi - lo, 0.008)
    bev = min(0.026, h * 0.36)
    sp = min(0.012, h * 0.20)
    steel = _shade(_STEEL, f)
    if edge_top:
        by = hi - bev
        p.append((0.0, (lo + by) / 2, cz, t, by - lo, length, steel))
        p.append((0.0, hi - bev / 2, cz, t * 0.5, bev, length, _EDGE))
        p.append((0.0, lo + sp / 2, cz, t + 0.008, sp, length, _SPINE))
        if acc is not None and h > 0.03:
            p.append((0.0, by - 0.005, cz, t + 0.005, 0.006, length, acc))
    else:
        by = lo + bev
        p.append((0.0, (by + hi) / 2, cz, t, hi - by, length, steel))
        p.append((0.0, lo + bev / 2, cz, t * 0.5, bev, length, _EDGE))
        p.append((0.0, hi - sp / 2, cz, t + 0.008, sp, length, _SPINE))
        if acc is not None and h > 0.03:
            p.append((0.0, by + 0.005, cz, t + 0.005, 0.006, length, acc))


def _blade(p, z0, z1, spine_y, edge_y, tip_y, zt, zb, t, steps=15, acc=None, teeth=None):
    """Karinli (drop-point) bicak. Renk gecisli govde, neon kenar, disli sirt ve uc parlamasi."""
    width = spine_y - edge_y
    dz = (z1 - z0) / steps

    def top(z):
        if z <= zt:
            return spine_y
        u = min(1.0, (z - zt) / (z1 - zt))
        return spine_y - (spine_y - tip_y) * u ** 2.0

    def bot(z):
        if z <= zb:
            return edge_y
        v = min(1.0, (z - zb) / (z1 - zb))
        return edge_y + (tip_y - edge_y) * v ** 1.7

    for i in range(steps):
        zm = z0 + dz * (i + 0.5)
        f = 0.82 + 0.30 * i / max(1, steps - 1)      # koku koyu, uca dogru parlak
        _seg(p, zm, bot(zm), top(zm), dz * 1.04, t, False, f, acc)

    # kan olugu
    fz0 = z0 + 0.05
    fz1 = min(zt, zb) - 0.03
    if fz1 > fz0:
        p.append((0.0, edge_y + width * 0.64, (fz0 + fz1) / 2, t + 0.004, 0.011, fz1 - fz0, _FULLER))

    # disli sirt (agresif gorunum)
    if teeth:
        a, b = teeth
        n = int((b - a) / 0.028)
        for i in range(n):
            p.append((0.0, spine_y + 0.006, a + i * 0.028 + 0.010, t + 0.010, 0.012, 0.014, _SPINE))

    # uc parlamasi
    p.append((0.0, tip_y, z1 - 0.012, t * 0.7, 0.014, 0.034, _GLINT))


# ---------------------------------------------------------------------------
#  3B MODELLER
# ---------------------------------------------------------------------------
def _tactical(acc):
    p = []
    # sap govdesi + yivli bantlar + aksan pencereleri
    p.append((0.0, -0.010, -0.1225, 0.044, 0.075, 0.275, _DARK))
    for i in range(5):
        p.append((0.0, -0.010, -0.235 + i * 0.045, 0.050, 0.080, 0.016, _MID))
    for i in range(4):
        p.append((0.0, -0.010, -0.2125 + i * 0.045, 0.047, 0.034, 0.020, acc))
    # elmas desenli sap yuzeyi (ust ve alt sira)
    for i in range(8):
        p.append((0.0, 0.020, -0.225 + i * 0.030, 0.047, 0.006, 0.010, _SPINE))
        p.append((0.0, -0.040, -0.225 + i * 0.030, 0.047, 0.006, 0.010, _SPINE))
    # kuyruk (pommel) + cam kirici sivri uclar + ip deligi
    p.append((0.0, -0.010, -0.272, 0.050, 0.086, 0.030, _GUARD))
    p.append((0.0, -0.016, -0.274, 0.053, 0.022, 0.012, _DARK))
    p.append((0.0, 0.040, -0.285, 0.030, 0.020, 0.018, _PIN))
    p.append((0.0, -0.060, -0.285, 0.030, 0.020, 0.018, _PIN))
    # siper + parmak kancasi
    p.append((0.0, 0.010, 0.030, 0.050, 0.125, 0.030, _GUARD))
    p.append((0.0, 0.010, 0.030, 0.054, 0.020, 0.018, _PIN))
    p.append((0.0, -0.058, 0.040, 0.046, 0.030, 0.026, _GUARD))
    p.append((0.0, -0.058, 0.040, 0.050, 0.010, 0.014, acc))
    # bas parmak tirtiklari
    for i in range(5):
        p.append((0.0, 0.081, 0.075 + i * 0.013, 0.020, 0.008, 0.006, _SPINE))
    # bicak (disli sirt + neon kenar)
    _blade(p, 0.045, 0.585, 0.075, -0.025, 0.048, 0.40, 0.30, 0.018,
           steps=15, acc=acc, teeth=(0.10, 0.34))
    return p


def _karambit(acc):
    p = []
    # sap
    p.append((0.0, -0.030, -0.170, 0.046, 0.078, 0.260, _DARK))
    for z in (-0.270, -0.222, -0.126, -0.078):
        p.append((0.0, -0.030, z, 0.052, 0.082, 0.014, _MID))
    p.append((0.0, -0.030, -0.170, 0.0545, 0.030, 0.080, acc))
    for i in range(5):                                            # yan tirtiklar
        p.append((0.0, 0.012, -0.250 + i * 0.040, 0.050, 0.006, 0.010, _SPINE))
    # bolster
    p.append((0.0, -0.025, -0.030, 0.050, 0.092, 0.030, _GUARD))
    p.append((0.0, -0.025, -0.030, 0.054, 0.018, 0.016, _PIN))
    # parmak halkasi (sekizgen) - daha kalin
    cy, cz, r = -0.030, -0.370, 0.058
    d = r * 0.72
    p.append((0.0, cy + r, cz, 0.020, 0.018, 0.044, _RING))
    p.append((0.0, cy - r, cz, 0.020, 0.018, 0.044, _RING))
    p.append((0.0, cy, cz + r, 0.020, 0.044, 0.018, _RING))
    p.append((0.0, cy, cz - r, 0.020, 0.044, 0.018, _RING))
    for sy in (-1, 1):
        for sz in (-1, 1):
            p.append((0.0, cy + sy * d, cz + sz * d, 0.020, 0.024, 0.024, _RING))
    p.append((0.0, cy, -0.305, 0.040, 0.060, 0.020, _MID))
    p.append((0.0, cy, cz - r, 0.023, 0.012, 0.022, acc))         # halka aksani
    p.append((0.0, cy + r, cz, 0.022, 0.008, 0.030, acc))
    # kavisli bicak
    n = 16
    t_bl = 0.016
    z0, z1 = -0.010, 0.460
    dz = (z1 - z0) / n

    def cy_(t):
        return 0.015 + 0.285 * t ** 1.9

    def wd(t):
        return 0.012 + 0.098 * (1.0 - t) ** 0.8

    for i in range(n):
        ta, tb = i / n, (i + 1) / n
        tm = (ta + tb) / 2
        zm = z0 + (z1 - z0) * tm
        h = wd(tm) + (cy_(tb) - cy_(ta)) * 0.9
        c = cy_(tm)
        lo, hi = c - h / 2, c + h / 2
        f = 0.82 + 0.30 * tm
        _seg(p, zm, lo, hi, dz * 1.10, t_bl, True, f, acc)
        if 1 <= i <= 9:
            p.append((0.0, lo + h * 0.42, zm, t_bl + 0.004, 0.010, dz * 1.10, _FULLER))
    # uc parlamasi
    p.append((0.0, cy_(1.0), z1 - 0.010, 0.012, 0.016, 0.034, _GLINT))
    return p


def _butterfly(acc):
    p = []
    for yc, tag in ((0.050, "hA"), (-0.050, "hB")):
        for i in range(6):
            z = -0.022 - i * 0.052
            h = 0.074 + 0.004 * (i % 2)
            p.append((0.0, yc, z, 0.046, h, 0.058, _DARK, tag))
        p.append((0.0, yc, -0.170, 0.048, 0.032, 0.230, _MID, tag))
        p.append((0.0, yc, -0.170, 0.049, 0.008, 0.200, acc, tag))
        for z in (-0.060, -0.150, -0.240):
            p.append((0.0, yc, z, 0.050, 0.012, 0.012, _PIN, tag))
        p.append((0.0, yc, -0.345, 0.050, 0.072, 0.030, _GUARD, tag))
        p.append((0.0, yc, -0.362, 0.044, 0.056, 0.014, _MID, tag))
        p.append((0.0, yc, -0.002, 0.050, 0.080, 0.042, _GUARD, tag))
        p.append((0.0, yc, 0.020, 0.044, 0.062, 0.014, _PIN, tag))
        if tag == "hB":
            p.append((0.0, yc + 0.020, -0.300, 0.030, 0.012, 0.120, _STEEL, tag))
            p.append((0.0, yc + 0.034, -0.240, 0.034, 0.016, 0.040, _GUARD, tag))
    p.append((0.0, 0.0, -0.040, 0.028, 0.088, 0.100, _GUARD))
    p.append((0.0, 0.0, 0.030, 0.058, 0.024, 0.024, _PIN))
    _blade(p, 0.045, 0.620, 0.080, -0.035, 0.055, 0.40, 0.34, 0.015,
           steps=18, acc=acc)
    p.append((0.0, 0.070, 0.300, 0.018, 0.010, 0.220, _SPINE))
    p.append((0.0, 0.055, 0.470, 0.014, 0.008, 0.100, _EDGE))
    p.append((0.0, 0.0, 0.020, 0.062, 0.022, 0.020, _PIN))
    p.append((0.0, 0.0, 0.020, 0.066, 0.010, 0.010, acc))
    return p


def _talon(acc):
    p = []
    p.append((0.0, -0.020, -0.160, 0.046, 0.080, 0.250, _DARK))
    for z in (-0.255, -0.195, -0.135, -0.075):
        p.append((0.0, -0.020, z, 0.052, 0.084, 0.014, _MID))
    p.append((0.0, -0.020, -0.100, 0.054, 0.030, 0.060, acc))
    for i in range(4):
        p.append((0.0, 0.014, -0.235 + i * 0.045, 0.050, 0.006, 0.010, _SPINE))
    p.append((0.0, -0.020, -0.295, 0.050, 0.086, 0.026, _GUARD))
    p.append((0.0, -0.010, 0.010, 0.050, 0.110, 0.026, _GUARD))
    p.append((0.0, -0.060, 0.020, 0.046, 0.030, 0.022, _GUARD))
    p.append((0.0, -0.060, 0.020, 0.050, 0.010, 0.014, acc))
    n = 16
    z0, z1 = 0.02, 0.53
    dz = (z1 - z0) / n

    def yc(t):
        return -0.010 + 0.30 * t ** 2.2

    def wd(t):
        return 0.012 + 0.095 * (1.0 - t) ** 0.9

    for i in range(n):
        ta, tb = i / n, (i + 1) / n
        tm = (ta + tb) / 2
        zm = z0 + (z1 - z0) * tm
        h = wd(tm) + (yc(tb) - yc(ta)) * 0.85
        lo, hi = yc(tm) - h / 2, yc(tm) + h / 2
        _seg(p, zm, lo, hi, dz * 1.10, 0.016, True, 0.82 + 0.30 * tm, acc)
        if 2 <= i <= 8:
            p.append((0.0, lo + h * 0.40, zm, 0.020, 0.010, dz * 1.10, _FULLER))
    for i in range(4):
        p.append((0.0, yc(0.20 + i * 0.07) + wd(0.20 + i * 0.07) * 0.5,
                  0.20 + i * 0.07, 0.020, 0.012, 0.014, _SPINE))
    p.append((0.0, yc(1.0), z1 - 0.010, 0.012, 0.016, 0.040, _GLINT))
    return p


def _kunai(acc):
    p = []
    p.append((0.0, -0.005, -0.105, 0.038, 0.050, 0.220, _DARK))
    for z in (-0.195, -0.140, -0.085):
        p.append((0.0, -0.005, z, 0.044, 0.056, 0.014, _MID))
    p.append((0.0, -0.005, -0.055, 0.046, 0.024, 0.070, acc))
    cy, cz, r = -0.005, -0.275, 0.048
    d = r * 0.72
    p.append((0.0, cy + r, cz, 0.018, 0.016, 0.038, _RING))
    p.append((0.0, cy - r, cz, 0.018, 0.016, 0.038, _RING))
    p.append((0.0, cy, cz + r, 0.018, 0.038, 0.016, _RING))
    p.append((0.0, cy, cz - r, 0.018, 0.038, 0.016, _RING))
    for sy in (-1, 1):
        for sz in (-1, 1):
            p.append((0.0, cy + sy * d, cz + sz * d, 0.018, 0.022, 0.022, _RING))
    p.append((0.0, cy, cz - r, 0.020, 0.012, 0.020, acc))
    p.append((0.0, -0.005, 0.020, 0.046, 0.080, 0.022, _GUARD))
    p.append((0.0, -0.005, 0.020, 0.050, 0.018, 0.014, _PIN))
    n = 16
    z0, z1 = 0.030, 0.470
    dz = (z1 - z0) / n
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        tm = (t0 + t1) / 2
        prof = math.sin(math.pi * tm) ** 0.62
        height = 0.012 + 0.115 * prof
        thick = 0.008 + 0.020 * prof
        zm = z0 + (z1 - z0) * tm
        p.append((0.0, 0.0, zm, thick, height, dz * 1.08, _shade(_STEEL, 0.84 + 0.30 * tm)))
        p.append((0.0, height * 0.52, zm, thick * 0.45, 0.010, dz * 1.08, _EDGE))
        p.append((0.0, -height * 0.52, zm, thick * 0.45, 0.010, dz * 1.08, _EDGE))
    p.append((0.0, 0.0, z1 - 0.004, 0.012, 0.012, 0.040, _GLINT))
    return p


def _axe(acc):
    p = []
    p.append((0.0, -0.005, -0.040, 0.042, 0.054, 0.680, _WOOD_ACC))
    for i in range(9):
        z = -0.350 + i * 0.075
        p.append((0.0, -0.005, z, 0.046, 0.060, 0.018, _MID if i % 2 else _DARK))
    for i in range(6):
        p.append((0.0, -0.005, -0.390 + i * 0.042, 0.048, 0.064, 0.018, _DARK))
    p.append((0.0, -0.005, -0.405, 0.054, 0.072, 0.040, _GUARD))
    p.append((0.0, -0.005, -0.405, 0.058, 0.022, 0.024, acc))
    p.append((0.0, 0.0, 0.300, 0.052, 0.130, 0.070, _METAL_ACC))
    p.append((0.0, 0.0, 0.300, 0.056, 0.028, 0.024, acc))
    p.append((0.0, 0.080, 0.390, 0.028, 0.180, 0.160, _STEEL))
    p.append((0.0, 0.170, 0.400, 0.024, 0.160, 0.150, _STEEL))
    p.append((0.0, 0.250, 0.410, 0.020, 0.110, 0.120, _shade(_STEEL, 1.05)))
    p.append((0.0, 0.305, 0.415, 0.016, 0.060, 0.100, _EDGE))
    p.append((0.0, 0.335, 0.425, 0.012, 0.040, 0.060, acc))
    p.append((0.0, -0.100, 0.380, 0.026, 0.140, 0.150, _STEEL))
    p.append((0.0, -0.175, 0.375, 0.020, 0.100, 0.110, _EDGE))
    p.append((0.0, -0.225, 0.370, 0.014, 0.060, 0.070, acc))
    p.append((0.0, -0.075, 0.300, 0.034, 0.060, 0.060, _METAL_ACC))
    p.append((0.0, -0.075, 0.300, 0.038, 0.016, 0.020, _EDGE))
    p.append((0.0, 0.060, 0.395, 0.012, 0.360, 0.018, _SPINE))
    p.append((0.0, 0.060, 0.415, 0.008, 0.250, 0.010, acc))
    p.append((0.0, 0.360, 0.380, 0.014, 0.100, 0.045, _EDGE))
    p.append((0.0, 0.360, 0.380, 0.018, 0.060, 0.020, acc))
    p.append((0.0, 0.0, 0.500, 0.012, 0.050, 0.055, _SPINE))
    p.append((0.0, 0.0, 0.530, 0.010, 0.020, 0.030, _GLINT))
    return p


def _katana(acc):
    p = []
    # Tsuka (sap): tsuba'ya kesintisiz baglanir (eski surumde arada bosluk vardi)
    p.append((0.0, -0.010, -0.195, 0.040, 0.055, 0.450, _DARK))
    for i in range(6):
        p.append((0.0, -0.010, -0.370 + i * 0.056, 0.044, 0.060, 0.018, _MID))
    p.append((0.0, -0.010, -0.420, 0.048, 0.070, 0.030, _GUARD))
    # Tsuba (balcak) + kashira aksani
    p.append((0.0, 0.000, 0.020, 0.092, 0.112, 0.016, _GUARD))
    p.append((0.0, 0.000, 0.020, 0.112, 0.042, 0.012, acc))
    # Habaki (agiz bilezigi)
    p.append((0.0, 0.004, 0.048, 0.052, 0.084, 0.028, _METAL_ACC))
    p.append((0.0, 0.004, 0.048, 0.056, 0.032, 0.032, acc))
    n = 24
    z0, z1 = 0.064, 1.020
    dz = (z1 - z0) / n

    def yc(t):
        return 0.006 + 0.128 * t ** 1.85

    def wd(t):
        return 0.064 * (1.0 - t ** 3.2) + 0.014

    for i in range(n):
        ta, tb = i / n, (i + 1) / n
        tm = (ta + tb) / 2
        zm = z0 + (z1 - z0) * tm
        h = wd(tm) + (yc(tb) - yc(ta)) * 0.9
        lo, hi = yc(tm) - h * 0.42, yc(tm) + h * 0.58
        _seg(p, zm, lo, hi, dz * 1.06, 0.014, True, 0.84 + 0.26 * tm, acc)
        if 2 <= i <= 16:
            p.append((0.0, yc(tm) + h * 0.12, zm, 0.017, 0.009, dz * 1.06, _FULLER))
    p.append((0.0, yc(1.0), z1 - 0.014, 0.012, 0.018, 0.050, _GLINT))
    return p


def _rgx(acc):
    p = []
    p.append((0.0, -0.010, -0.150, 0.040, 0.058, 0.240, _DARK))
    for z in (-0.240, -0.190, -0.140, -0.090):
        p.append((0.0, -0.010, z, 0.044, 0.064, 0.014, _MID))
    p.append((0.0, -0.010, -0.070, 0.048, 0.070, 0.030, _GUARD))
    p.append((0.0, 0.000, 0.020, 0.058, 0.024, 0.040, acc))
    n = 12
    z0, z1 = 0.040, 0.600
    dz = (z1 - z0) / n
    for i in range(n):
        t = (i + 0.5) / n
        zm = z0 + (z1 - z0) * t
        h = 0.095 * (1.0 - t * 0.65)
        w = 0.024 if i % 2 else 0.020
        p.append((0.0, 0.0, zm, w, h, dz * 1.10, _shade(_STEEL, 0.84 + 0.28 * t)))
        p.append((0.0, 0.0, zm, 0.008, 0.016, dz * 1.12, acc))
    p.append((0.0, 0.0, z1 - 0.010, 0.016, 0.020, 0.050, _GLINT))
    return p


def _petal(acc):
    p = []
    p.append((0.0, -0.010, -0.140, 0.038, 0.050, 0.220, _DARK))
    for z in (-0.220, -0.170, -0.120):
        p.append((0.0, -0.010, z, 0.042, 0.056, 0.012, _MID))
    p.append((0.0, -0.010, -0.060, 0.044, 0.062, 0.026, _GUARD))
    for i in range(5):
        a = i * math.tau / 5.0
        p.append((0.044 * math.cos(a), 0.044 * math.sin(a), -0.020,
                  0.038, 0.038, 0.026, acc if i % 2 else _EDGE))
    p.append((0.0, 0.0, -0.005, 0.052, 0.052, 0.034, _PIN))
    n = 14
    z0, z1 = 0.030, 0.430
    dz = (z1 - z0) / n
    for i in range(n):
        t = (i + 0.5) / n
        zm = z0 + (z1 - z0) * t
        prof = math.sin(math.pi * t) ** 0.72
        h = 0.014 + 0.100 * prof
        p.append((0.0, 0.0, zm, 0.010 + 0.012 * prof, h, dz * 1.08,
                  _shade(_STEEL, 0.86 + 0.26 * t)))
        p.append((0.0, h * 0.48, zm, 0.008, 0.010, dz * 1.08, acc))
        p.append((0.0, -h * 0.48, zm, 0.008, 0.010, dz * 1.08, acc))
    p.append((0.0, 0.0, z1 - 0.004, 0.010, 0.012, 0.040, _GLINT))
    return p


def _sugar(acc):
    """Seker Istilasi: pembe-beyaz kanca sap ve seker kristali bicak."""
    p = []
    pink = C(255, 120, 190)
    rose = C(255, 70, 150)
    cream = C(255, 246, 240)
    mint = C(120, 255, 225)
    # duz seker cubugu sap
    p.append((0.0, -0.008, -0.165, 0.044, 0.058, 0.300, rose))
    for i in range(7):
        z = -0.300 + i * 0.048
        p.append((0.0, -0.008, z, 0.048, 0.062, 0.026,
                  cream if i % 2 else pink))
    p.append((0.0, -0.008, -0.338, 0.052, 0.066, 0.028, mint))
    # kanca halkasi (farkli tutma: kanca ucu)
    cy, cz, r = -0.008, -0.392, 0.058
    for i in range(10):
        a = math.tau * i / 10.0
        p.append((0.0, cy + math.cos(a) * r, cz + math.sin(a) * r,
                  0.026, 0.020, 0.020, cream if i % 2 else pink))
    # lolipop balcak: capraz barlar + seker taneleri
    p.append((0.0, 0.0, 0.012, 0.205, 0.026, 0.022, mint))
    p.append((0.0, 0.0, 0.012, 0.026, 0.205, 0.022, pink))
    for i in range(8):
        a = math.tau * i / 8.0
        p.append((0.082 * math.cos(a), 0.082 * math.sin(a), 0.012,
                  0.046, 0.046, 0.026, cream if i % 2 else acc))
    p.append((0.0, 0.0, 0.034, 0.062, 0.062, 0.030, mint))
    # dalgali seker kristali bicak
    n = 16
    z0, z1 = 0.050, 0.585
    dz = (z1 - z0) / n
    for i in range(n):
        ta, tb = i / n, (i + 1) / n
        tm = (ta + tb) * 0.5
        zm = z0 + (z1 - z0) * tm
        yc = 0.008 + 0.040 * math.sin(tm * math.pi * 1.2)
        h = 0.032 + 0.108 * math.sin(math.pi * tm) ** 0.72
        lo, hi = yc - h * 0.5, yc + h * 0.5
        base = cream if (i // 3) % 2 else pink
        p.append((0.0, yc, zm, 0.020, h, dz * 1.10, base))
        p.append((0.0, hi - h * 0.12, zm, 0.014, 0.012, dz * 1.10, mint))
        if 1 <= i <= 10:
            p.append((0.0, lo + h * 0.35, zm, 0.024, 0.011, dz * 1.10, cream))
    for i in range(6):
        t = 0.28 + i * 0.11
        yc = 0.008 + 0.040 * math.sin(t * math.pi * 1.2)
        h = 0.032 + 0.108 * math.sin(math.pi * t) ** 0.72
        p.append((0.0, yc + h * 0.48, z0 + (z1 - z0) * t,
                  0.018, 0.018, 0.018, cream))
    p.append((0.0, 0.008, z1 - 0.006, 0.016, 0.028, 0.046, cream))
    return p


def _chaos(acc):
    """Kaos Hanceri: kemik sap, parcali koyu govde ve yesil/mor kaos damarlari."""
    p = []
    bone = C(214, 208, 176)
    dark = C(26, 24, 28)
    wrap = C(44, 32, 46)
    green = C(110, 255, 120)
    toxic = C(180, 255, 90)
    purple = C(145, 80, 255)
    blood = C(180, 30, 50)
    p.append((0.0, -0.005, -0.170, 0.040, 0.058, 0.320, bone))
    for i in range(5):
        z = -0.300 + i * 0.055
        p.append((0.0, -0.005, z, 0.045, 0.063, 0.022,
                  wrap if i % 2 else purple))
    for i in range(4):
        z = -0.285 + i * 0.072
        p.append((0.0, 0.040, z, 0.022, 0.032, 0.030, bone))
    p.append((0.0, 0.0, 0.014, 0.112, 0.112, 0.040, _shade(bone, 0.72)))
    p.append((0.038, 0.020, 0.040, 0.024, 0.020, 0.016, green))
    p.append((-0.038, 0.020, 0.040, 0.024, 0.020, 0.016, green))
    p.append((0.0, -0.020, 0.040, 0.020, 0.016, 0.014, blood))
    n = 15
    z0, z1 = 0.050, 0.620
    dz = (z1 - z0) / n
    for i in range(n):
        t = (i + 0.5) / n
        zm = z0 + (z1 - z0) * t
        yc = -0.004 + 0.112 * t ** 1.55
        h = 0.020 + 0.082 * (1.0 - t) ** 0.72 + 0.016 * abs(math.sin(t * 9.0))
        lo, hi = yc - h * 0.5, yc + h * 0.5
        body = _shade(C(36, 44, 40), 0.76 + 0.34 * t)
        p.append((0.0, yc, zm, 0.018, h, dz * 1.10, body))
        p.append((0.0, lo + h * 0.18, zm, 0.010, 0.012, dz * 1.10, green))
        if i % 3 == 0:
            p.append((0.0, hi - h * 0.15, zm, 0.010, 0.008, dz * 1.10, purple))
    for i in range(5):
        t = 0.20 + i * 0.14
        zm = z0 + (z1 - z0) * t
        yc = -0.004 + 0.112 * t ** 1.55
        h = 0.020 + 0.082 * (1.0 - t) ** 0.72 + 0.016 * abs(math.sin(t * 9.0))
        p.append((0.0, yc + h * 0.58, zm, 0.020, 0.028, 0.020, green))
    p.append((0.0, 0.118, z1 - 0.006, 0.014, 0.022, 0.050, toxic))
    return p


def _champions(acc):
    """Sampiyon Karambiti: mavi-altin kavisli bicak, altin halka sap."""
    p = []
    royal = C(45, 110, 255)
    blue = C(28, 62, 170)
    gold = C(255, 205, 90)
    dark = C(12, 20, 42)
    white = C(225, 242, 255)
    p.append((0.0, -0.008, -0.170, 0.042, 0.058, 0.300, dark))
    for i in range(6):
        z = -0.300 + i * 0.050
        p.append((0.0, -0.008, z, 0.046, 0.062, 0.021,
                  gold if i % 2 else royal))
    cy, cz, r = -0.008, -0.360, 0.060
    for i in range(10):
        a = math.tau * i / 10.0
        p.append((0.0, cy + math.cos(a) * r, cz + math.sin(a) * r,
                  0.026, 0.019, 0.019, gold if i % 2 else royal))
    p.append((0.0, 0.0, 0.010, 0.168, 0.050, 0.030, gold))
    p.append((0.0, 0.052, 0.010, 0.042, 0.120, 0.022, gold))
    p.append((0.0, -0.052, 0.010, 0.042, 0.090, 0.020, royal))
    n = 16
    z0, z1 = 0.040, 0.560
    dz = (z1 - z0) / n
    for i in range(n):
        t = (i + 0.5) / n
        zm = z0 + (z1 - z0) * t
        yc = 0.014 + 0.235 * t ** 1.75
        h = 0.014 + 0.086 * (1.0 - t) ** 0.68
        lo, hi = yc - h * 0.5, yc + h * 0.5
        col = royal if i % 4 else blue
        p.append((0.0, yc, zm, 0.018, h, dz * 1.10, col))
        p.append((0.0, lo + h * 0.20, zm, 0.010, 0.011, dz * 1.10, gold))
        if i % 5 == 0:
            p.append((0.0, hi - h * 0.20, zm, 0.010, 0.008, dz * 1.10, white))
    p.append((0.0, 0.014 + 0.235, z1 - 0.006, 0.014, 0.020, 0.046, white))
    return p


_WOOD_ACC = C(104, 72, 44)
_METAL_ACC = C(74, 82, 96)

_CACHE = {}


def model(kid):
    k = by_id(kid)
    if k.kid not in _CACHE:
        acc = _ACC3D.get(k.kid, k.color)
        if k.kid == "karambit":
            _CACHE[k.kid] = ("Z", _karambit(acc))
        elif k.kid == "butterfly":
            _CACHE[k.kid] = ("X", _butterfly(acc))
        elif k.kid == "talon":
            _CACHE[k.kid] = ("Z", _talon(acc))
        elif k.kid == "kunai":
            _CACHE[k.kid] = ("Z", _kunai(acc))
        elif k.kid == "axe":
            _CACHE[k.kid] = ("X", _axe(acc))
        elif k.kid == "katana":
            _CACHE[k.kid] = ("Z", _katana(acc))
        elif k.kid == "dragonsword":
            _CACHE[k.kid] = ("Z", _dragonsword(acc))
        elif k.kid == "rgx":
            _CACHE[k.kid] = ("Z", _rgx(acc))
        elif k.kid == "petal":
            _CACHE[k.kid] = ("Z", _petal(acc))
        elif k.kid == "sugar":
            _CACHE[k.kid] = ("Z", _sugar(acc))
        elif k.kid == "chaos":
            _CACHE[k.kid] = ("Z", _chaos(acc))
        elif k.kid == "champions":
            _CACHE[k.kid] = ("Z", _champions(acc))
        else:
            _CACHE[k.kid] = ("X", _tactical(acc))
    axis, parts = _CACHE[k.kid]
    return axis, list(parts)


# ---------------------------------------------------------------------------
#  YAKIN DOVUS
# ---------------------------------------------------------------------------
def _lunge(p, amount):
    if amount <= 0.0:
        return
    fx, fy, fz = look(p)
    fh = math.hypot(fx, fz) or 1.0
    p.vx += fx / fh * amount
    p.vz += fz / fh * amount


def _melee_strike(p, dmg, rng, label, cone=0.55, knock=0.0, stun=0.0,
                  armor_break=0.0, hitstop=0.0, shake=0.0):
    fx, fy, fz = look(p)
    fh = math.hypot(fx, fz) or 1.0
    fx, fz = fx / fh, fz / fh                      # yatay yon (yukari bakinca da calisir)
    hits = 0
    for o in g.FS:
        if o is p or not o.alive or o.team == p.team:
            continue
        dx, dz = o.x - p.x, o.z - p.z
        d = math.hypot(dx, dz)
        if d > rng or abs(o.y - p.y) > 2.2:
            continue
        if (dx * fx + dz * fz) / (d + 1e-9) < cone:
            continue
        if not los(p.x, p.y + 1.4, p.z, o.x, o.y + 1.2, o.z):
            continue
        if d > 1e-6:
            if knock > 0.0:
                o.vx += dx / d * knock
                o.vz += dz / d * knock
            if armor_break > 0.0:
                o.armor = max(0.0, o.armor - armor_break)
        if stun > 0.0:
            o.glitch = max(getattr(o, "glitch", 0.0), stun)
        dmg_now = dmg
        tag = label
        try:
            ox, oy, oz = look(o)
            oh = math.hypot(ox, oz) or 1.0
            if (ox * fx + oz * fz) / oh > 0.6:      # ayni yone bakiyorlar = sirtindan
                dmg_now = int(round(dmg_now * by_id(p.knife).back))
                tag = label + " (Arkadan)"
        except Exception:
            pass
        from combat import apply_damage
        apply_damage(o, dmg_now, p, False, tag)
        hits += 1
    if hits:
        if hitstop > 0.0:
            g.hitstop = max(getattr(g, "hitstop", 0.0), hitstop)
        if shake > 0.0:
            g.cam_shake = max(getattr(g, "cam_shake", 0.0), shake)
    return hits


def try_slash(p):
    """Hafif saldiri: stile gore 1-2-3 kombo; dar/yakin hitbox."""
    if p.slash_cd > 0 or not p.alive:
        return 0
    k = by_id(p.knife)
    steps = combo_of(p.knife)
    weaponskin.APPLIER.on_action(p, "swing")
    if getattr(p, "combo_t", 0.0) <= 0.0:
        p.combo = 0
    idx = min(getattr(p, "combo", 0), len(steps) - 1)
    step = steps[idx]
    p.slash_cd = step["cd"]
    p.slash_t = k.dur
    p.slash_step = idx
    p.combo = (idx + 1) % len(steps)
    p.combo_t = 1.05 if style_of(p.knife) == "axe" else 0.85
    p.slash_n += 1
    _lunge(p, step.get("lunge", 0.0))
    return _melee_strike(p, k.dmg * step["dmg"]
                         * getattr(g, "mode_dmg_mult", 1.0),
                         step["rng"], k.name,
                         cone=step["cone"], knock=step.get("knock", 0.0),
                         stun=step.get("stun", 0.0),
                         hitstop=step.get("hitstop", 0.0),
                         shake=step.get("shake", 0.0))


def try_heavy(p):
    """Agir saldiri: stile gore lunge stab / cleave / iai / slam."""
    if not p.alive:
        return 0
    k = by_id(p.knife)
    prof = heavy_of(p.knife)
    weaponskin.APPLIER.on_action(p, "swing")
    label = k.name + " (Agir)"
    dmgm = prof["dmg"]
    rng = prof["rng"]
    cone = prof["cone"]
    if k.kid == "katana" and getattr(p, "two_hand", False):
        dmgm, rng, cone = 1.75, 4.0, 0.25
        label = k.name + " (X Kesis)"
    p.slash_n += 1
    p.combo = 0
    p.combo_t = 0.0
    p.slash_step = 0
    _lunge(p, prof.get("lunge", 0.0))
    hits = _melee_strike(p, k.dmg * dmgm
                         * getattr(g, "mode_dmg_mult", 1.0),
                         rng, label, cone=cone,
                         knock=prof.get("knock", 0.0),
                         stun=prof.get("stun", 0.0),
                         armor_break=prof.get("armor_break", 0.0),
                         hitstop=prof.get("hitstop", 0.0),
                         shake=prof.get("shake", 0.0))
    if hits and style_of(p.knife) == "axe":
        dustfx.slam(p.x, p.z)
    return hits


# ---------------------------------------------------------------------------
#  2B YEDEK IKONLAR
# ---------------------------------------------------------------------------
_I_METAL = C(204, 212, 224)
_I_EDGE = C(238, 243, 250)
_I_SPINE = C(124, 134, 150)
_I_FULLER = C(150, 160, 176)
_I_DARK = C(46, 50, 62)
_I_MID = C(88, 96, 112)
_I_GRIP = C(70, 77, 94)
_I_SHADOW = C(0, 0, 0, 120)
_I_GLINT = C(255, 255, 255, 230)
_I_GLINT2 = C(255, 255, 255, 110)

_I_ACC = {
    "knife": C(0, 230, 200),
    "karambit": C(0, 230, 200),
    "butterfly": C(255, 205, 70),
    "talon": C(190, 120, 255),
    "kunai": C(160, 95, 255),
    "axe": C(255, 150, 60),
    "katana": C(255, 140, 190),
    "dragonsword": C(255, 110, 40),
    "rgx": C(80, 240, 255),
    "petal": C(255, 160, 210),
    "sugar": C(255, 120, 190),
    "chaos": C(120, 255, 120),
    "champions": C(80, 160, 255),
}


def _pt(x, y, s, a):
    return x + a[0] * s, y + a[1] * s


def _tri(x, y, s, a, b, c, col):
    ax, ay = _pt(x, y, s, a)
    bx, by = _pt(x, y, s, b)
    cx, cy = _pt(x, y, s, c)
    # raylib: ucgen saat yonunun tersi sirasi ister; yonu otomatik duzelt
    if (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) > 0:
        bx, by, cx, cy = cx, cy, bx, by
    draw_triangle(Vector2(ax, ay), Vector2(bx, by), Vector2(cx, cy), col)


def _poly(x, y, s, pts, col):
    """Konveks cokgen (fan)."""
    for i in range(1, len(pts) - 1):
        _tri(x, y, s, pts[0], pts[i], pts[i + 1], col)


def _strip(x, y, s, top, bot, col):
    """Iki egri arasini doldurur."""
    for i in range(len(top) - 1):
        _tri(x, y, s, top[i], top[i + 1], bot[i], col)
        _tri(x, y, s, top[i + 1], bot[i + 1], bot[i], col)


def _line(x, y, s, a, b, th, col):
    ax, ay = _pt(x, y, s, a)
    bx, by = _pt(x, y, s, b)
    draw_line_ex(Vector2(ax, ay), Vector2(bx, by), max(1.0, th * s), col)


def _polyline(x, y, s, pts, th, col):
    for i in range(len(pts) - 1):
        _line(x, y, s, pts[i], pts[i + 1], th, col)


def _dot(x, y, s, c, r, col):
    cx, cy = _pt(x, y, s, c)
    draw_circle(int(cx), int(cy), max(1, int(r * s)), col)


def _lerp(a, b, f):
    return (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)


def _mix(top, bot, f):
    """bot'tan top'a f oraninda ara nokta listesi."""
    return [_lerp(b, t, f) for t, b in zip(top, bot)]


def _glint(x, y, s, c, r):
    """Dort uclu parlama yildizi (uc parlamasi)."""
    _line(x, y, s, (c[0] - r, c[1]), (c[0] + r, c[1]), 1.1, _I_GLINT)
    _line(x, y, s, (c[0], c[1] - r), (c[0], c[1] + r), 1.1, _I_GLINT)
    _line(x, y, s, (c[0] - r * 0.55, c[1] - r * 0.55), (c[0] + r * 0.55, c[1] + r * 0.55), 0.8, _I_GLINT2)
    _line(x, y, s, (c[0] - r * 0.55, c[1] + r * 0.55), (c[0] + r * 0.55, c[1] - r * 0.55), 0.8, _I_GLINT2)
    _dot(x, y, s, c, 1.1, _I_GLINT)


def _karambit_curve(n=14):
    top, bot = [], []
    for i in range(n + 1):
        t = i / n
        sx = 40 + 40 * t + 4 * t * t
        sy = 8 + 6 * t + 21 * t ** 2.3
        w = 17 * (1 - t) ** 0.85
        top.append((sx, sy))
        bot.append((sx - 14 * t * (1 - t), sy + w))
    return top, bot


_K_TOP, _K_BOT = _karambit_curve()

_T_TOP = [(32, 8), (48, 7.4), (62, 7), (74, 8.2), (84, 13)]
_T_BOT = [(32, 23.5), (48, 23.5), (60, 22.6), (73, 19.5), (84, 13)]

_B_TOP = [(32, 9), (50, 8), (66, 8.6), (80, 11.5), (84, 15)]
_B_BOT = [(32, 26), (50, 26), (64, 24), (78, 19.5), (84, 15)]


def _draw(kid, x, y, s, sh):
    def col(c):
        return _I_SHADOW if sh else c

    acc = _I_ACC.get(kid, _I_ACC["knife"])

    if kid == "karambit":
        # parmak halkasi
        draw_ring(Vector2(*_pt(x, y, s, (9, 19.5))), 4.0 * s, 7.4 * s, 0.0, 360.0, 28, col(_I_MID))
        # sap
        _poly(x, y, s, [(16, 12), (39, 9), (39, 26), (17, 27)], col(_I_DARK))
        # bolster
        _poly(x, y, s, [(37, 7), (43, 6), (43, 28), (37, 28)], col(_I_SPINE))
        # kavisli bicak
        _strip(x, y, s, _K_TOP, _K_BOT, col(_I_METAL))
        if not sh:
            _strip(x, y, s, _mix(_K_TOP, _K_BOT, 0.30), _K_BOT, _I_EDGE)
            _polyline(x, y, s, _K_TOP, 1.8, _I_SPINE)
            _polyline(x, y, s, _mix(_K_TOP, _K_BOT, 0.58)[1:10], 1.2, _I_FULLER)
            _polyline(x, y, s, _K_BOT[1:], 1.2, acc)                           # neon kenar
            for gx in (22, 28, 34):
                _line(x, y, s, (gx, 10.5), (gx + 0.6, 26.5), 1.4, _I_GRIP)
            _line(x, y, s, (18, 19), (37, 17.5), 2.2, acc)
            _dot(x, y, s, (40, 17), 1.6, _I_EDGE)
            _dot(x, y, s, (9, 19.5), 1.2, acc)
            _glint(x, y, s, _K_BOT[-1], 4.5)

    elif kid == "butterfly":
        _poly(x, y, s, [(0, 13), (30, 16), (30, 20), (0, 21)], col(_I_SPINE))
        _poly(x, y, s, [(0, 6), (30, 9), (30, 16), (0, 13)], col(_I_DARK))
        _poly(x, y, s, [(0, 21), (30, 20), (30, 27), (0, 29)], col(_I_DARK))
        _strip(x, y, s, _B_TOP, _B_BOT, col(_I_METAL))
        if not sh:
            _strip(x, y, s, _mix(_B_TOP, _B_BOT, 0.30), _B_BOT, _I_EDGE)
            _polyline(x, y, s, _B_TOP, 1.8, _I_SPINE)
            _polyline(x, y, s, _B_BOT[:-1], 1.2, acc)                          # neon kenar
            _line(x, y, s, (36, 14), (70, 14.2), 1.3, _I_FULLER)
            _line(x, y, s, (4, 10), (26, 12.3), 2.2, acc)
            _line(x, y, s, (4, 25), (26, 23.7), 2.2, acc)
            for px, py in ((10, 11.2), (19, 12.0), (10, 24.6), (19, 24.0)):
                _dot(x, y, s, (px, py), 1.4, _I_EDGE)
            _dot(x, y, s, (30, 18), 2.8, _I_EDGE)
            _dot(x, y, s, (30, 18), 1.2, _I_DARK)
            _glint(x, y, s, _B_TOP[-1], 4.5)

    elif kid == "talon":
        _poly(x, y, s, [(0, 13), (28, 10), (29, 26), (1, 27)], col(_I_DARK))
        _poly(x, y, s, [(27, 9), (34, 7), (35, 28), (28, 28)], col(_I_SPINE))
        tal_top = [(34, 10), (46, 7), (58, 8), (68, 12), (76, 19)]
        tal_bot = [(34, 26), (46, 24), (58, 22), (68, 21), (76, 19)]
        _strip(x, y, s, tal_top, tal_bot, col(_I_METAL))
        if not sh:
            _strip(x, y, s, _mix(tal_top, tal_bot, 0.35), tal_bot, _I_EDGE)
            _polyline(x, y, s, tal_top, 1.8, _I_SPINE)
            _polyline(x, y, s, tal_bot, 1.3, acc)
            for tx, ty in ((42, 7.8), (50, 7.2), (58, 7.8), (66, 10.0)):
                _tri(x, y, s, (tx, ty), (tx + 1.2, ty - 3.0), (tx + 3.0, ty), _I_SPINE)
            _line(x, y, s, (39, 17), (63, 15.5), 1.1, _I_FULLER)
            _line(x, y, s, (8, 19), (27, 17), 2.2, acc)
            _glint(x, y, s, tal_top[-1], 4.2)

    elif kid == "kunai":
        draw_ring(Vector2(*_pt(x, y, s, (8, 19))), 3.4 * s, 6.4 * s, 0.0, 360.0, 20, col(_I_MID))
        _poly(x, y, s, [(16, 14), (32, 12), (32, 26), (16, 24)], col(_I_DARK))
        _poly(x, y, s, [(31, 10), (36, 9), (36, 29), (31, 28)], col(_I_SPINE))
        kun_top = [(36, 16), (48, 10), (64, 11), (82, 20)]
        kun_bot = [(36, 22), (48, 27), (64, 27), (82, 20)]
        _strip(x, y, s, kun_top, kun_bot, col(_I_METAL))
        if not sh:
            _strip(x, y, s, _mix(kun_top, kun_bot, 0.36), kun_bot, _I_EDGE)
            _polyline(x, y, s, kun_top, 1.6, _I_SPINE)
            _polyline(x, y, s, kun_bot, 1.3, acc)
            _line(x, y, s, (44, 18.5), (75, 19.4), 1.1, _I_FULLER)
            _line(x, y, s, (18, 19), (31, 18), 2.0, acc)
            _dot(x, y, s, (8, 19), 1.2, acc)
            _glint(x, y, s, (82, 20), 4.2)

    elif kid == "axe":
        _poly(x, y, s, [(0, 16), (58, 14), (58, 24), (0, 22)], col(_I_MID))
        _poly(x, y, s, [(0, 15), (58, 13), (58, 16), (0, 18)], col(_I_DARK))
        for gx in (8, 18, 28, 38, 48):
            _line(x, y, s, (gx, 15), (gx + 2, 22), 1.2, _I_GRIP)
        axe_head = [(56, 3), (76, 0), (90, 5), (94, 19), (90, 33), (76, 38), (56, 35)]
        _poly(x, y, s, axe_head, col(_I_METAL))
        if not sh:
            _line(x, y, s, (58, 4), (58, 34), 1.6, _I_SPINE)
            _polyline(x, y, s, [(63, 3), (78, 1), (90, 6)], 1.4, _I_EDGE)
            _polyline(x, y, s, [(63, 35), (79, 37), (90, 31)], 1.4, _I_EDGE)
            _polyline(x, y, s, [(90, 6), (94, 19), (90, 31)], 1.8, acc)
            _line(x, y, s, (78, 8), (86, 19), 1.1, _I_FULLER)
            _line(x, y, s, (78, 30), (86, 19), 1.1, _I_FULLER)
            _dot(x, y, s, (60, 19), 2.2, _I_EDGE)
            _glint(x, y, s, (94, 19), 4.6)

    elif kid == "katana":
        _poly(x, y, s, [(0, 16), (26, 14), (26, 23), (0, 24)], col(_I_DARK))
        for gx in (4, 10, 16, 22):
            _line(x, y, s, (gx, 14.5), (gx + 1.5, 23.5), 1.2, _I_GRIP)
        _poly(x, y, s, [(25, 12), (30, 10), (30, 27), (25, 26)], col(_I_SPINE))
        _line(x, y, s, (27, 7), (27, 30), 1.4, acc)
        kat_top = [(30, 12), (50, 9), (70, 8.4), (88, 10)]
        kat_bot = [(30, 23), (50, 22.7), (70, 22), (88, 10)]
        _strip(x, y, s, kat_top, kat_bot, col(_I_METAL))
        if not sh:
            _strip(x, y, s, _mix(kat_top, kat_bot, 0.40), kat_bot, _I_EDGE)
            _polyline(x, y, s, kat_top, 1.6, _I_SPINE)
            _polyline(x, y, s, kat_bot, 1.2, acc)
            _line(x, y, s, (36, 16), (74, 13.5), 1.0, _I_FULLER)
            _glint(x, y, s, kat_top[-1], 4.4)

    elif kid == "dragonsword":
        _poly(x, y, s, [(0, 15), (24, 13), (24, 25), (0, 26)], col(_I_DARK))
        for gx in (4, 10, 16, 20):
            _line(x, y, s, (gx, 13.5), (gx + 1.5, 25.5), 1.2, _I_GRIP)
        # ejder basi balcak
        _poly(x, y, s, [(23, 9), (30, 5), (34, 10), (32, 14), (34, 22),
                        (30, 29), (23, 25)], col(_I_SPINE))
        _poly(x, y, s, [(27, 12), (33, 9), (31, 15)], col(C(255, 200, 90)))
        _dot(x, y, s, (28, 15), 1.7, C(255, 245, 170))
        _dot(x, y, s, (28, 23), 1.7, C(255, 245, 170))
        _tri(x, y, s, (25, 6), (28, 0), (31, 7), col(acc))
        _tri(x, y, s, (25, 28), (28, 34), (31, 27), col(acc))
        drag_top = [(32, 12), (50, 9), (70, 8.4), (88, 10)]
        drag_bot = [(32, 23), (50, 22.7), (70, 22), (88, 10)]
        _strip(x, y, s, drag_top, drag_bot, col(_I_METAL))
        if not sh:
            _strip(x, y, s, _mix(drag_top, drag_bot, 0.40), drag_bot, _I_EDGE)
            _polyline(x, y, s, drag_top, 1.6, _I_SPINE)
            _polyline(x, y, s, drag_bot, 1.5, acc)
            _line(x, y, s, (38, 16), (76, 13.5), 1.0, _I_FULLER)
            for i in range(7):
                tx = 38 + i * 7.0
                _tri(x, y, s, (tx, 8.5), (tx + 2.6, 8.2),
                     (tx + 1.2, 4.6), C(255, 120, 40) if i % 2 else C(255, 200, 90))
            _glint(x, y, s, drag_top[-1], 4.6)

    elif kid == "rgx":
        _poly(x, y, s, [(0, 15), (25, 13), (25, 24), (0, 23)], col(_I_DARK))
        _poly(x, y, s, [(24, 11), (30, 9), (30, 28), (24, 26)], col(_I_SPINE))
        rgx = [(30, 15), (46, 10), (62, 12), (82, 20), (62, 27), (46, 28)]
        _poly(x, y, s, rgx, col(_I_METAL))
        if not sh:
            _line(x, y, s, (32, 19.5), (78, 20), 1.8, acc)
            _line(x, y, s, (32, 15), (46, 11), 1.4, _I_EDGE)
            _line(x, y, s, (32, 25), (46, 27), 1.4, _I_EDGE)
            for px, py in ((40, 12.8), (50, 12.2), (60, 14.0)):
                _dot(x, y, s, (px, py), 1.2, acc)
            _glint(x, y, s, (82, 20), 4.4)

    elif kid == "petal":
        draw_ring(Vector2(*_pt(x, y, s, (26, 19))), 5.0 * s, 8.0 * s, 0.0, 360.0, 18, col(_I_MID))
        _poly(x, y, s, [(0, 15), (24, 13), (24, 25), (0, 24)], col(_I_DARK))
        petal_top = [(28, 15), (42, 8), (60, 10), (78, 20)]
        petal_bot = [(28, 23), (42, 30), (60, 28), (78, 20)]
        _strip(x, y, s, petal_top, petal_bot, col(_I_METAL))
        if not sh:
            _strip(x, y, s, _mix(petal_top, petal_bot, 0.38), petal_bot, _I_EDGE)
            _polyline(x, y, s, petal_top, 1.4, _I_SPINE)
            _polyline(x, y, s, petal_bot, 1.2, acc)
            _line(x, y, s, (34, 19), (70, 20), 1.0, _I_FULLER)
            for i in range(5):
                aa = i * 1.2566
                _dot(x, y, s, (26 + 9 * math.cos(aa),
                               19 + 9 * math.sin(aa)), 1.8, acc)
            _glint(x, y, s, (78, 20), 4.2)

    elif kid == "sugar":
        draw_ring(Vector2(*_pt(x, y, s, (8, 19))), 4.2 * s, 7.0 * s, 0.0, 360.0, 20, col(_I_MID))
        _poly(x, y, s, [(15, 14), (30, 12), (30, 26), (15, 25)], col(C(255, 120, 190)))
        for gx in (18, 22, 26):
            _line(x, y, s, (gx, 13), (gx + 1, 26), 2.0, C(255, 246, 240))
        for i in range(4):
            ang = i * 1.5708
            _dot(x, y, s, (33 + 5 * math.cos(ang), 19 + 5 * math.sin(ang)),
                 2.2, C(120, 255, 225) if i % 2 else C(255, 246, 240))
        sug_top = [(38, 14), (50, 8), (62, 9), (78, 20)]
        sug_bot = [(38, 24), (50, 29), (62, 28), (78, 20)]
        _strip(x, y, s, sug_top, sug_bot, col(C(255, 150, 200)))
        if not sh:
            _polyline(x, y, s, sug_top, 1.5, C(255, 246, 240))
            _polyline(x, y, s, sug_bot, 1.5, C(120, 255, 225))
            _dot(x, y, s, (52, 12), 1.8, C(255, 246, 240))
            _dot(x, y, s, (64, 16), 1.5, C(120, 255, 225))
            _glint(x, y, s, (78, 20), 4.4)

    elif kid == "chaos":
        _poly(x, y, s, [(0, 14), (26, 12), (26, 25), (0, 26)], col(C(214, 208, 176)))
        for gx in (5, 12, 19):
            _line(x, y, s, (gx, 13), (gx + 1.5, 25), 1.4, C(44, 32, 46))
        _poly(x, y, s, [(24, 8), (32, 6), (32, 29), (24, 27)], col(C(36, 44, 40)))
        ch_top = [(32, 13), (46, 8), (58, 7), (76, 20)]
        ch_bot = [(32, 25), (46, 28), (58, 27), (76, 20)]
        _strip(x, y, s, ch_top, ch_bot, col(C(48, 60, 54)))
        if not sh:
            _polyline(x, y, s, ch_top, 1.8, C(110, 255, 120))
            _polyline(x, y, s, ch_bot, 1.3, C(145, 80, 255))
            for i in range(4):
                tx = 40 + i * 8
                _tri(x, y, s, (tx, 8.4), (tx + 2.0, 9.0), (tx + 0.8, 4.4), C(110, 255, 120))
            _glint(x, y, s, (76, 20), 4.4)

    elif kid == "champions":
        draw_ring(Vector2(*_pt(x, y, s, (8, 19))), 4.0 * s, 6.8 * s, 0.0, 360.0, 20, col(C(255, 205, 90)))
        _poly(x, y, s, [(15, 13), (30, 12), (30, 26), (15, 25)], col(C(12, 20, 42)))
        for gx in (18, 22, 26):
            _line(x, y, s, (gx, 12.5), (gx + 1, 25.5), 1.8, C(255, 205, 90))
        _poly(x, y, s, [(29, 7), (36, 9), (35, 29), (29, 28)], col(C(45, 110, 255)))
        cp_top = [(35, 13), (48, 8), (62, 9), (78, 20)]
        cp_bot = [(35, 23), (48, 27), (62, 26), (78, 20)]
        _strip(x, y, s, cp_top, cp_bot, col(C(45, 110, 255)))
        if not sh:
            _polyline(x, y, s, cp_top, 1.6, C(255, 205, 90))
            _polyline(x, y, s, cp_bot, 1.4, C(225, 242, 255))
            _line(x, y, s, (40, 18), (68, 17), 1.0, C(255, 205, 90))
            _glint(x, y, s, (78, 20), 4.4)

    else:
        _poly(x, y, s, [(0, 11), (25, 8), (26, 23), (1, 26)], col(_I_DARK))
        _poly(x, y, s, [(25, 5), (31, 4), (32, 27), (26, 28)], col(_I_SPINE))
        _strip(x, y, s, _T_TOP, _T_BOT, col(_I_METAL))
        if not sh:
            _strip(x, y, s, _mix(_T_TOP, _T_BOT, 0.30), _T_BOT, _I_EDGE)
            _polyline(x, y, s, _T_TOP, 1.8, _I_SPINE)
            _polyline(x, y, s, _T_BOT[:-1], 1.2, acc)                          # neon kenar
            for i in range(6):                                                 # disli sirt
                tx = 38 + i * 6.2
                _tri(x, y, s, (tx, 7.3), (tx + 3.2, 7.0), (tx + 1.4, 4.8), _I_SPINE)
            _line(x, y, s, (36, 12.5), (70, 11.6), 1.3, _I_FULLER)
            for u in (0.18, 0.38, 0.58, 0.78):
                a = _lerp((0, 11), (25, 8), u)
                b = _lerp((1, 26), (26, 23), u)
                _line(x, y, s, a, b, 1.4, _I_GRIP)
            _line(x, y, s, (3, 18.5), (23, 15.5), 2.2, acc)
            _dot(x, y, s, (4, 18.5), 1.5, _I_EDGE)
            _glint(x, y, s, _T_TOP[-1], 4.5)


def draw_knife_icon(kid, x, y, scale=1.0):
    _draw(kid, x + 6 * scale, y + 7 * scale, scale, True)
    _draw(kid, x, y, scale, False)

_GOLD = C(255, 200, 90)
_FIRE = C(255, 120, 40)
_EYE = C(255, 245, 170)


def _dragonsword(acc):
    p = []
    # sap: koyu deri + altin bantlar
    p.append((0.0, -0.010, -0.195, 0.040, 0.055, 0.450, _DARK))
    for i in range(6):
        p.append((0.0, -0.010, -0.370 + i * 0.056, 0.044, 0.060, 0.018,
                  _MID if i % 2 else _GOLD))
    p.append((0.0, -0.010, -0.420, 0.052, 0.076, 0.034, _GOLD))
    p.append((0.0, -0.010, -0.438, 0.034, 0.050, 0.018, _FIRE))
    # ejder basi balcak
    p.append((0.0, 0.000, 0.012, 0.096, 0.125, 0.055, _GOLD))
    p.append((0.0, 0.018, 0.062, 0.062, 0.082, 0.060, _GOLD))
    p.append((0.0, -0.042, 0.034, 0.072, 0.048, 0.052, _FIRE))
    p.append((0.0, -0.062, 0.062, 0.042, 0.026, 0.034, _DARK))
    for s in (-1, 1):
        p.append((s * 0.034, 0.046, 0.056, 0.018, 0.020, 0.020, _EYE))
        p.append((s * 0.058, 0.080, 0.006, 0.020, 0.062, 0.020, _FIRE))
        p.append((s * 0.046, -0.010, -0.020, 0.018, 0.036, 0.030, _GOLD))
    for i in range(5):
        a = -0.36 + i * 0.18
        p.append((math.sin(a) * 0.085, 0.075, 0.012,
                  0.018, 0.030, 0.016, _FIRE if i % 2 else _GOLD))
    # kavisli kilic govdesi
    n = 24
    z0, z1 = 0.075, 1.020
    dz = (z1 - z0) / n

    def yc(t):
        return 0.006 + 0.128 * t ** 1.85

    def wd(t):
        return 0.062 * (1.0 - t ** 3.4) + 0.015

    for i in range(n):
        ta, tb = i / n, (i + 1) / n
        tm = (ta + tb) / 2
        zm = z0 + (z1 - z0) * tm
        h = wd(tm) + (yc(tb) - yc(ta)) * 0.9
        lo, hi = yc(tm) - h * 0.42, yc(tm) + h * 0.58
        _seg(p, zm, lo, hi, dz * 1.06, 0.014, True, 0.84 + 0.26 * tm, acc)
        if 2 <= i <= 17:
            p.append((0.0, yc(tm) + h * 0.12, zm, 0.017, 0.009,
                      dz * 1.06, _FULLER))
    # alev dikenleri (sirt)
    for i in range(9):
        zz = 0.16 + i * 0.085
        p.append((0.0, yc((zz - z0) / (z1 - z0)) + 0.045, zz,
                  0.018, 0.045, 0.020, _FIRE if i % 2 else _GOLD))
    # uc
    p.append((0.0, yc(1.0), z1 - 0.014, 0.012, 0.020, 0.052, _GLINT))
    p.append((0.0, yc(1.0), z1 - 0.048, 0.016, 0.030, 0.020, _FIRE))
    return p
