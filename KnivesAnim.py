# -*- coding: utf-8 -*-
"""Bicak gorunus, inceleme ve saldiri animasyonlari.

Animasyon prensipleri (12 principles of animation):
  * Anticipation   : vurustan once geri cekilme (wind-up)
  * Follow-through : vurustan sonra yumusak toparlanma / hafif overshoot
  * Ease in/out    : tum gecislerde smootherstep / cubic egri
  * Spring physics : kelebek bicagi mentesesi sabit adimli yay-sonum modeli
  * Squash/punch   : vurus aninda hafif olcek vurgusu
Tum dis API (fonksiyon adlari / imzalari) orijinaliyle uyumludur.
"""
import math

from pyray import *

import knives
import skins
from config import C, cfg, cl, lerpf

KNIFE_RIG = {
    "knife": dict(pos=(-0.30, -0.09, 0.62), scale=0.55, roll=0.52,
                  pivot=(0.0, -0.010, -0.130), hand=0.18,
                  insp=(-0.14, -0.03, 0.84), iscale=0.62,
                  arm_side=-1.0, arm_offset=(-0.22, -0.34, -0.13),
                  arm_length=1.10, thumb_side=1.0, thumb_angle=0.65),
    "karambit": dict(pos=(-0.24, -0.04, 0.58), scale=0.52, roll=-0.42,
                     pivot=(0.0, -0.030, -0.370), hand=0.30,
                     insp=(-0.08, 0.02, 0.80), iscale=0.55,
                     arm_side=-1.0, arm_offset=(-0.22, -0.34, -0.13),
                     arm_length=1.10, thumb_side=1.0, thumb_angle=0.65),
    "butterfly": dict(pos=(-0.30, -0.09, 0.62), scale=0.55, roll=0.55,
                      pivot=(0.0, -0.005, 0.030), hand=0.16,
                      insp=(-0.14, -0.08, 0.78), iscale=0.70,
                      arm_side=-1.0, arm_offset=(-0.22, -0.34, -0.13),
                      arm_length=1.10, thumb_side=1.0, thumb_angle=0.65),
    "talon": dict(pos=(-0.29, -0.08, 0.60), scale=0.54, roll=0.48,
                  pivot=(0.0, -0.020, -0.140), hand=0.18,
                  insp=(-0.12, -0.02, 0.82), iscale=0.66,
                  arm_side=-1.0, arm_offset=(-0.22, -0.34, -0.13),
                  arm_length=1.10, thumb_side=1.0, thumb_angle=0.65),
    "kunai": dict(pos=(-0.30, -0.09, 0.62), scale=0.55, roll=0.50,
                  pivot=(0.0, -0.010, -0.120), hand=0.16,
                  insp=(-0.14, -0.04, 0.84), iscale=0.66,
                  arm_side=-1.0, arm_offset=(-0.22, -0.34, -0.13),
                  arm_length=1.10, thumb_side=1.0, thumb_angle=0.65),
    "axe": dict(pos=(-0.28, -0.10, 0.60), scale=0.48, roll=0.58,
                pivot=(0.0, -0.010, -0.160), hand=0.18,
                insp=(-0.16, -0.10, 0.92), iscale=0.60,
                arm_side=-1.0, arm_offset=(-0.22, -0.34, -0.13),
                arm_length=1.10, thumb_side=1.0, thumb_angle=0.65),
    "katana": dict(pos=(-0.26, -0.10, 0.64), scale=0.44, roll=0.42,
                   pivot=(0.0, -0.010, -0.200), hand=0.22,
                   insp=(-0.08, 0.03, 0.90), iscale=0.48,
                   arm_side=-1.0, arm_offset=(-0.22, -0.34, -0.13),
                   arm_length=1.10, thumb_side=1.0, thumb_angle=0.65),
    "dragonsword": dict(pos=(-0.26, -0.11, 0.64), scale=0.46, roll=0.42,
                        pivot=(0.0, -0.010, -0.200), hand=0.22,
                        insp=(-0.08, 0.03, 0.90), iscale=0.48,
                        arm_side=-1.0, arm_offset=(-0.22, -0.34, -0.13),
                        arm_length=1.10, thumb_side=1.0, thumb_angle=0.65),
    "rgx": dict(pos=(-0.30, -0.09, 0.62), scale=0.55, roll=0.52,
                pivot=(0.0, -0.010, -0.120), hand=0.16,
                insp=(-0.14, -0.04, 0.84), iscale=0.64,
                arm_side=-1.0, arm_offset=(-0.22, -0.34, -0.13),
                arm_length=1.10, thumb_side=1.0, thumb_angle=0.65),
    "petal": dict(pos=(-0.30, -0.09, 0.62), scale=0.55, roll=0.50,
                  pivot=(0.0, -0.010, -0.130), hand=0.17,
                  insp=(-0.14, -0.04, 0.84), iscale=0.64,
                  arm_side=-1.0, arm_offset=(-0.22, -0.34, -0.13),
                  arm_length=1.10, thumb_side=1.0, thumb_angle=0.65),
    "sugar": dict(pos=(-0.28, -0.10, 0.60), scale=0.50, roll=0.72,
                  pivot=(0.0, -0.012, -0.260), hand=0.30,
                  insp=(-0.12, -0.06, 0.84), iscale=0.62,
                  arm_side=-1.0, arm_offset=(-0.22, -0.34, -0.13),
                  arm_length=1.10, thumb_side=1.0, thumb_angle=0.72),
    "chaos": dict(pos=(-0.30, -0.08, 0.60), scale=0.52, roll=0.45,
                  pivot=(0.0, -0.010, -0.020), hand=0.10,
                  insp=(-0.16, -0.05, 0.86), iscale=0.60,
                  arm_side=-1.0, arm_offset=(-0.22, -0.34, -0.13),
                  arm_length=1.10, thumb_side=1.0, thumb_angle=0.58),
    "champions": dict(pos=(-0.25, -0.05, 0.59), scale=0.50, roll=-0.35,
                      pivot=(0.0, -0.030, -0.330), hand=0.27,
                      insp=(-0.10, 0.02, 0.82), iscale=0.56,
                      arm_side=-1.0, arm_offset=(-0.22, -0.34, -0.13),
                      arm_length=1.10, thumb_side=1.0, thumb_angle=0.68),
}

SLASH_ANIM_TIME = 0.34
INSPECT_IN_TIME = 0.35
INSPECT_OUT_TIME = 0.22

# Agir vurus (sag tik): katana iki elle ondan asagi kesik, balta odun kirar gibi.
HEAVY_DUR = {"katana": 1.00, "dualkatana": 0.85, "dragonsword": 0.95, "axe": 1.15,
             "knife": 0.58, "karambit": 0.54, "butterfly": 0.56, "talon": 0.54,
             "kunai": 0.52, "rgx": 0.52, "petal": 0.50, "sugar": 0.56,
             "chaos": 0.62, "champions": 0.58}
AXE_EQUIP_DUR = 1.05
KATANA_DRAW_DUR = 0.95

# Slash fazlari (normalize 0..1)
_WINDUP_END = 0.18
_STRIKE_END = 0.52
_WINDUP_DEPTH = 0.22

# Kelebek mentese yayi
_HINGE_STIFFNESS = 220.0
_HINGE_DAMPING_RATIO = 0.42
_HINGE_OPEN = 1.30
_HINGE_MIN, _HINGE_MAX = -0.18, 1.45


# ----------------------------------------------------------------------------
# Matematik yardimcilari
# ----------------------------------------------------------------------------
def _mm(a, b):
    return tuple(tuple(a[i][0] * b[0][j] + a[i][1] * b[1][j] + a[i][2] * b[2][j]
                       for j in range(3)) for i in range(3))


def _mv(m, v):
    return (m[0][0] * v[0] + m[0][1] * v[1] + m[0][2] * v[2],
            m[1][0] * v[0] + m[1][1] * v[1] + m[1][2] * v[2],
            m[2][0] * v[0] + m[2][1] * v[1] + m[2][2] * v[2])


def _rx(a):
    c, s = math.cos(a), math.sin(a)
    return ((1.0, 0.0, 0.0), (0.0, c, -s), (0.0, s, c))


def _ry(a):
    c, s = math.cos(a), math.sin(a)
    return ((c, 0.0, s), (0.0, 1.0, 0.0), (-s, 0.0, c))


def _rz(a):
    c, s = math.cos(a), math.sin(a)
    return ((c, -s, 0.0), (s, c, 0.0), (0.0, 0.0, 1.0))


def _a(x):
    """Alpha degerini 0..255 araliginda tam sayiya sabitle."""
    return 0 if x < 0 else 255 if x > 255 else int(x)


def _col(color, alpha):
    return C(color.r, color.g, color.b, _a(alpha))


# ----------------------------------------------------------------------------
# Easing fonksiyonlari
# ----------------------------------------------------------------------------
def _smooth(k):
    k = cl(k, 0.0, 1.0)
    return k * k * (3.0 - 2.0 * k)


def _smoother(k):
    k = cl(k, 0.0, 1.0)
    return k * k * k * (k * (k * 6.0 - 15.0) + 10.0)


def _ease_out_cubic(k):
    k = 1.0 - cl(k, 0.0, 1.0)
    return 1.0 - k * k * k


def _ease_in_out_cubic(k):
    k = cl(k, 0.0, 1.0)
    return 4.0 * k * k * k if k < 0.5 else 1.0 - ((-2.0 * k + 2.0) ** 3) / 2.0


def _spring_step(x, v, target, stiffness, ratio, dt, substeps=4):
    """Yari-ortuk Euler, alt adimli yay-sonum. Dusuk FPS'te de kararli."""
    h = dt / substeps
    damping = 2.0 * ratio * math.sqrt(stiffness)
    for _ in range(substeps):
        v += ((target - x) * stiffness - v * damping) * h
        x += v * h
    return x, v


# ----------------------------------------------------------------------------
# Inspect durumu
# ----------------------------------------------------------------------------
def inspect_amount(p):
    if getattr(p, "inspect", False):
        return _smoother(min(1.0, max(0.0, p.inspect_t) / INSPECT_IN_TIME))
    out = getattr(p, "inspect_out", 0.0)
    if out > 0.0:
        return _smoother(min(1.0, out / INSPECT_OUT_TIME))
    return 0.0


def toggle_inspect(p):
    if p.inspect:
        p.inspect = False
        p.inspect_out = INSPECT_OUT_TIME
    else:
        p.inspect = True
        p.inspect_out = 0.0
        p.inspect_t = 0.0


def update_slash(p, dt):
    p.slash_t = max(0.0, p.slash_t - dt)


# ----------------------------------------------------------------------------
# Agir vurus (sag tik) ve balta alma (toss-catch) animasyonlari
# ----------------------------------------------------------------------------
def start_heavy(p):
    """Sag tik: katana agir vurusu; H modunda iki katana X kesisi."""
    kid = getattr(p, "knife", "knife")
    kind = "dualkatana" if (kid == "katana" and getattr(p, "two_hand", False)) else kid
    dur = HEAVY_DUR.get(kind)
    if dur is None or not getattr(p, "knife_active", False):
        return False
    if getattr(p, "inspect", False) or getattr(p, "inspect_out", 0.0) > 0.0:
        return False
    if (getattr(p, "heavy_t", 0.0) > 0.0 or getattr(p, "equip_t", 0.0) > 0.0
            or getattr(p, "slash_t", 0.0) > 0.0 or getattr(p, "slash_cd", 0.0) > 0.0):
        return False
    p.heavy_kind = kind
    p.heavy_dur = dur
    p.heavy_t = dur
    p.slash_t = 0.0
    p.slash_cd = dur + 0.10
    return True


def heavy_progress(p):
    dur = getattr(p, "heavy_dur", 0.0)
    if dur <= 0.0:
        return 0.0
    return cl(1.0 - getattr(p, "heavy_t", 0.0) / dur, 0.0, 1.0)


def heavy_pose(kid, u):
    """Agir vurus ara pozu: (ekstra donus, konum ofseti, olcek vurgusu)."""
    u = cl(u, 0.0, 1.0)
    if kid == "axe":
        wind = _smooth(u / 0.32)
        hit = _ease_out_cubic((u - 0.32) / 0.26)
        settle = _smoother((u - 0.58) / 0.42)
        swing = 0.42 * wind - 1.85 * hit + 1.43 * settle
        lean = -0.22 * wind + 0.55 * hit - 0.33 * settle
        twist = 0.08 * wind - 0.16 * hit + 0.08 * settle
        rot = _mm(_rz(swing), _mm(_rx(lean), _ry(twist)))
        off = (0.12 * wind + 0.20 * hit - 0.32 * settle,
               0.05 * wind - 0.08 * hit + 0.03 * settle,
               0.01 * wind - 0.06 * hit + 0.05 * settle)
        punch = 1.0 + 0.06 * math.sin(math.pi * cl((u - 0.32) / 0.26, 0.0, 1.0))
        return rot, off, punch
    if kid != "dualkatana":
        style = knives.style_of(kid)
        if style == "knife":
            # Agir: ileri atilmalı (lunge) guclu saplama.
            wind = _smooth(u / 0.22)
            hit = _ease_out_cubic((u - 0.22) / 0.18)
            settle = _smoother((u - 0.52) / 0.48)
            rot = _mm(_rz(0.08 * wind - 0.18 * hit + 0.10 * settle),
                      _mm(_rx(-0.15 * wind + 0.25 * hit - 0.10 * settle),
                          _ry(0.04 * wind)))
            off = (0.02 * wind + 0.04 * hit - 0.06 * settle,
                   0.04 * wind - 0.02 * hit,
                   0.12 * wind + 0.34 * hit - 0.22 * settle)
            punch = 1.0 + 0.06 * math.sin(
                math.pi * cl((u - 0.22) / 0.18, 0.0, 1.0))
            return rot, off, punch
        if style == "katana":
            # Agir: kından cekme / iai kesigi (hizli atilma).
            wind = _smooth(u / 0.24)
            hit = _ease_out_cubic((u - 0.20) / 0.18)
            settle = _smoother((u - 0.52) / 0.48)
            swing = 0.18 * wind - 2.45 * hit + 2.27 * settle
            rot = _mm(_rz(swing),
                      _mm(_ry(-0.25 * wind + 0.30 * hit - 0.05 * settle),
                          _rx(0.10 * wind - 0.05 * hit)))
            off = (0.04 * wind + 0.18 * hit - 0.22 * settle,
                   0.06 * wind - 0.03 * hit,
                   0.02 * wind + 0.10 * hit - 0.10 * settle)
            punch = 1.0 + 0.07 * math.sin(
                math.pi * cl((u - 0.20) / 0.18, 0.0, 1.0))
            return rot, off, punch
    wind = _smooth(u / 0.30)
    hit = _ease_out_cubic((u - 0.30) / 0.28)
    settle = _smoother((u - 0.58) / 0.42)
    swing = 0.34 * wind - 2.15 * hit + 1.81 * settle
    lean = -0.20 * wind + 0.55 * hit - 0.35 * settle
    twist = 0.10 * wind - 0.20 * hit + 0.10 * settle
    rot = _mm(_rz(swing), _mm(_rx(lean), _ry(twist)))
    off = (0.10 * wind + 0.14 * hit - 0.24 * settle,
           0.09 * wind - 0.04 * hit - 0.05 * settle,
           0.02 * wind - 0.05 * hit + 0.03 * settle)
    punch = 1.0 + 0.05 * math.sin(math.pi * cl((u - 0.30) / 0.28, 0.0, 1.0))
    return rot, off, punch


def heavy_now(p):
    """(ilerleme, donus, ofset, olcek vurgusu) - render icin."""
    u = heavy_progress(p)
    rot, off, punch = heavy_pose(getattr(p, "heavy_kind", ""), u)
    return u, rot, off, punch


def heavy_support_k(p):
    """Katanayi iki elle kavrama miktari (0..1); sag tik animasyonunda."""
    if getattr(p, "heavy_kind", "") != "katana" or getattr(p, "heavy_t", 0.0) <= 0.0:
        return 0.0
    u = heavy_progress(p)
    if u < 0.14:
        return _smooth(u / 0.14)
    if u < 0.86:
        return 1.0
    return 1.0 - _smooth(cl((u - 0.86) / 0.14, 0.0, 1.0))


def support_k(p):
    """Tek katana agir vurusunda sol elin kavramasi (cift katana ayri cizilir)."""
    if getattr(p, "knife", "") != "katana":
        return 0.0
    if getattr(p, "heavy_kind", "") == "katana" and getattr(p, "heavy_t", 0.0) > 0.0:
        return heavy_support_k(p)
    return 0.0


def katana_draw_pose(u):
    """Samuray cekisi: kilic kalcadan yukari-sola dogru cekilip oturur."""
    u = cl(u, 0.0, 1.0)
    draw = _smoother(cl(u / 0.55, 0.0, 1.0))
    lag = 1.0 - draw
    swing = 1.10 * lag + 0.10 * math.sin(math.pi * u)
    rot = _mm(_rz(swing), _ry(-0.18 * lag))
    off = (-0.04 * lag, -0.17 * lag + 0.02 * math.sin(math.pi * u),
           0.03 * lag)
    return rot, off


def katana_draw_now(p):
    if (getattr(p, "knife", "") != "katana" or getattr(p, "equip_t", 0.0) <= 0.0
            or getattr(p, "equip_dur", 0.0) <= 0.0):
        return None
    u = cl(1.0 - p.equip_t / p.equip_dur, 0.0, 1.0)
    rot, off = katana_draw_pose(u)
    return u, rot, off


def start_equip(p):
    """Balta toss-catch veya katana samuray cekisi baslatir."""
    p.equip_t = 0.0
    p.equip_dur = 0.0
    p.heavy_t = 0.0
    if not getattr(p, "knife_active", False):
        return False
    kid = getattr(p, "knife", "")
    if kid == "axe":
        dur = AXE_EQUIP_DUR
    elif kid == "katana":
        dur = KATANA_DRAW_DUR
    else:
        return False
    p.equip_t = dur
    p.equip_dur = dur
    p.slash_t = 0.0
    return True


def axe_equip_transform(p):
    """Balta toss-catch: model uzayinda donus + dunya uzayinda yukseklik."""
    if getattr(p, "equip_t", 0.0) <= 0.0 or getattr(p, "equip_dur", 0.0) <= 0.0:
        return None
    u = cl(1.0 - p.equip_t / p.equip_dur, 0.0, 1.0)
    if u < 0.10:
        k = _smooth(u / 0.10)
        return _rx(0.16 * k), (0.0, -0.035 * k, 0.0)
    if u < 0.72:
        f = cl((u - 0.10) / 0.62, 0.0, 1.0)
        height = math.sin(math.pi * f) * 0.36
        spin = math.tau * 2.0 * _smoother(f)
        return _rx(spin), (0.0, height, 0.0)
    t = cl((u - 0.72) / 0.28, 0.0, 1.0)
    return _rx(0.0), (0.0, -0.022 * math.sin(math.pi * t), 0.0)



# Butterfly inspect koreografisi: (bitis_zamani, A_hedef, B_hedef)
# Detayli koreografi: tek kanat fiskeleri, cift kanat acilimi, hizli
# kelebek cirpinisi ve toparlanma; her gecis yay fizigi ile yumusatilir.
_BUTTERFLY_SEQ = (
    (0.34, _HINGE_OPEN, 0.0),
    (0.60, 0.0, 0.0),
    (0.90, _HINGE_OPEN, _HINGE_OPEN * 0.42),
    (1.22, _HINGE_OPEN, 0.0),
    (1.52, 0.0, _HINGE_OPEN),
    (1.82, 0.0, 0.0),
    (2.02, _HINGE_OPEN, 0.0),
    (2.20, 0.0, 0.34),
    (2.40, _HINGE_OPEN, 0.0),
    (2.58, 0.0, 0.0),
    (2.86, _HINGE_OPEN, _HINGE_OPEN),
    (3.10, 0.0, 0.0),
    (3.28, _HINGE_OPEN * 0.55, _HINGE_OPEN * 0.55),
    (3.46, 0.0, 0.0),
)
_BUTTERFLY_LOOP = 3.6


def _butterfly_targets(t):
    t %= _BUTTERFLY_LOOP
    for end, ta, tb in _BUTTERFLY_SEQ:
        if t < end:
            return ta, tb
    return 0.0, 0.0


def update(p, dt):
    dt = min(dt, 0.05)  # buyuk frame atlamalarinda patlamayi onle
    p.inspect_t += dt
    p.inspect_out = max(0.0, p.inspect_out - dt)
    p.heavy_t = max(0.0, getattr(p, "heavy_t", 0.0) - dt)
    p.equip_t = max(0.0, getattr(p, "equip_t", 0.0) - dt)
    grab_want = 1.0 if (getattr(p, "two_hand", False) and getattr(p, "knife", "") == "katana"
                        and getattr(p, "knife_active", False) and not getattr(p, "inspect", False)) else 0.0
    p.two_hand_k = getattr(p, "two_hand_k", 0.0) + (grab_want - getattr(p, "two_hand_k", 0.0)) * min(1.0, dt * 10.0)
    if p.knife_active and p.knife == "butterfly":
        ta, tb = _butterfly_targets(p.inspect_t) if p.inspect else (0.0, 0.0)
        # mikro cirpinti: acik kanatta canli kelebek hissi
        if p.inspect:
            flutter = math.sin(p.inspect_t * 26.0) * 0.045
            flutter2 = math.sin(p.inspect_t * 31.0 + 1.1) * 0.038
            ta = cl(ta + flutter, _HINGE_MIN, _HINGE_MAX)
            tb = cl(tb + flutter2, _HINGE_MIN, _HINGE_MAX)
        a, p.hinge_v = _spring_step(p.hinge_a, p.hinge_v, ta,
                                    _HINGE_STIFFNESS, _HINGE_DAMPING_RATIO, dt)
        b, p.hinge_bv = _spring_step(p.hinge_b, p.hinge_bv, tb,
                                     _HINGE_STIFFNESS, _HINGE_DAMPING_RATIO, dt)
        p.hinge_a = cl(a, _HINGE_MIN, _HINGE_MAX)
        p.hinge_b = cl(b, _HINGE_MIN, _HINGE_MAX)
    else:
        p.hinge_a = p.hinge_b = 0.0
        p.hinge_v = p.hinge_bv = 0.0


# ----------------------------------------------------------------------------
# Slash animasyonu
# ----------------------------------------------------------------------------
# Valorant tarzi tutus: bicak dikeye yakin, genis yuzu kameraya donuk,
# el sag altta; uc yukari ve hafifce ekranin soluna bakar.
# (tilt, pitch, twist): tilt = ekran duzleminde egim, pitch = ucu yukari
# kaldirma, twist = bicagi kendi ekseninde cevirip yuzunu kameraya donme.
_HOLD = {
    "knife": (-0.55, -1.30, 0.62),
    "karambit": (-0.50, -1.18, 0.55),
    "butterfly": (-0.55, -1.30, 0.60),
    "talon": (-0.55, -1.28, 0.58),
    "kunai": (-0.45, -1.35, 0.62),
    "axe": (-0.60, -1.10, 0.72),
    "katana": (-0.95, -1.25, 0.82),
    "dragonsword": (-0.95, -1.25, 0.78),
    "rgx": (-0.55, -1.30, 0.60),
    "petal": (-0.50, -1.32, 0.62),
    "sugar": (-0.68, -1.15, 0.78),
    "chaos": (-0.40, -1.42, 0.46),
    "champions": (-0.62, -1.20, 0.68),
}


def knife_base(kid):
    tilt, pitch, twist = _HOLD.get(kid, (-0.45, -1.30, 0.62))
    return _mm(_rz(tilt), _mm(_rx(pitch), _rz(twist)))


def _slash_curve(u):
    """Anticipation -> strike -> follow-through egrisi.

    Donus degeri:  <0 geri cekilme, 1 vurus tepesi, 0 bitis.
    """
    u = cl(u, 0.0, 1.0)
    if u < _WINDUP_END:
        return -_WINDUP_DEPTH * _smooth(u / _WINDUP_END)
    if u < _STRIKE_END:
        k = (u - _WINDUP_END) / (_STRIKE_END - _WINDUP_END)
        return -_WINDUP_DEPTH + (1.0 + _WINDUP_DEPTH) * _ease_out_cubic(k)
    k = (u - _STRIKE_END) / (1.0 - _STRIKE_END)
    return (1.0 - _smoother(k)) - 0.05 * math.sin(k * math.pi)


def slash_pose(kid, progress, step=0):
    swing = _slash_curve(progress)
    windup = max(0.0, -swing) / _WINDUP_DEPTH
    if kid == "knife":
        if step == 1:
            rotation = _mm(_rz(-swing * 1.15),
                           _mm(_ry(-swing * 0.35), _rx(swing * 0.18)))
        elif step == 2:
            rotation = _mm(_rz(-swing * 0.42),
                           _mm(_ry(swing * 0.10), _rx(swing * 0.55)))
        else:
            rotation = _mm(_rz(-swing * 1.15),
                           _mm(_ry(swing * 0.35), _rx(swing * 0.18)))
    elif kid == "karambit":
        # Gercekci karambit: tam tur spin yok, bilekten kisa cekis + genis kavis.
        snap_k = _ease_out_cubic((progress - _WINDUP_END * 0.6) / 0.80)
        snap = snap_k * 1.9 - windup * 0.30
        rotation = _mm(_rz(-snap - swing * 0.55),
                       _mm(_ry(swing * 0.55 + snap * 0.25), _rx(swing * 0.10)))
    elif kid == "talon":
        rotation = _mm(_rz(-swing * 1.30),
                       _mm(_ry(swing * 0.55), _rx(swing * 0.22)))
    elif kid == "kunai":
        rotation = _mm(_rz(-swing * 0.95),
                       _mm(_ry(swing * 0.28), _rx(swing * 0.12)))
    elif kid == "axe":
        if step == 1:
            rotation = _mm(_rz(-swing * 0.75),
                           _mm(_ry(swing * 0.18), _rx(swing * 1.25)))
        else:
            rotation = _mm(_rz(-swing * 1.85),
                           _mm(_ry(swing * 0.22), _rx(swing * 0.58)))
    elif kid == "katana":
        if step == 1:
            rotation = _mm(_rz(-swing * 1.80),
                           _mm(_ry(-swing * 0.30), _rx(swing * 0.10)))
        elif step == 2:
            rotation = _mm(_rz(-swing * 0.95),
                           _mm(_ry(swing * 0.75), _rx(swing * 0.30)))
        else:
            rotation = _mm(_rz(-swing * 1.55),
                           _mm(_ry(swing * 0.45), _rx(swing * 0.22)))
    elif kid == "dragonsword":
        if step == 1:
            rotation = _mm(_rz(-swing * 1.45),
                           _mm(_ry(-swing * 0.35), _rx(swing * 0.48)))
        elif step == 2:
            rotation = _mm(_rz(-swing * 0.40),
                           _mm(_ry(swing * 0.10), _rx(swing * 0.62)))
        else:
            rotation = _mm(_rz(-swing * 1.75),
                           _mm(_ry(swing * 0.30), _rx(swing * 0.08)))
    elif kid == "rgx":
        rotation = _mm(_rz(-swing * 0.95),
                       _mm(_ry(swing * 0.30), _rx(swing * 0.42)))
    elif kid == "petal":
        rotation = _mm(_rz(-swing * 1.40),
                       _mm(_ry(swing * 0.90), _rx(swing * 0.20)))
    elif kid == "sugar":
        rotation = _mm(_rz(-swing * 1.25),
                       _mm(_ry(swing * 0.85), _rx(swing * 0.30)))
    elif kid == "chaos":
        rotation = _mm(_rz(-swing * 1.65),
                       _mm(_ry(swing * 0.30), _rx(swing * 0.55)))
    elif kid == "champions":
        rotation = _mm(_rz(-swing * 1.35),
                       _mm(_ry(swing * 0.70), _rx(swing * 0.18)))
    else:
        rotation = _mm(_rz(-swing * 1.45),
                       _mm(_ry(swing * 0.45), _rx(swing * 0.16)))
    return rotation, swing


def slash_offset(kid, swing, step=0):
    if kid == "knife":
        if step == 2:
            return swing * 0.06, swing * 0.04, swing * 0.30
        return swing * 0.16, swing * 0.06, swing * 0.06
    if kid == "karambit":
        return swing * 0.20, swing * 0.08, swing * 0.04
    if kid == "talon":
        return swing * 0.22, swing * 0.08, swing * 0.06
    if kid == "kunai":
        return swing * 0.14, swing * 0.04, swing * 0.12
    if kid == "axe":
        if step == 1:
            return swing * 0.10, -swing * 0.10, swing * 0.22
        return swing * 0.26, swing * 0.14, swing * 0.12
    if kid == "katana":
        if step == 2:
            return swing * 0.10, swing * 0.04, swing * 0.30
        return swing * 0.26, swing * 0.05, swing * 0.16
    if kid == "dragonsword":
        if step == 2:
            return swing * 0.08, swing * 0.04, swing * 0.34
        return swing * 0.24, swing * 0.06, swing * 0.16
    if kid == "rgx":
        return swing * 0.16, swing * 0.06, swing * 0.10
    if kid == "petal":
        return swing * 0.18, swing * 0.10, swing * 0.06
    if kid == "sugar":
        return swing * 0.20, swing * 0.12, swing * 0.08
    if kid == "chaos":
        return swing * 0.28, swing * 0.05, swing * 0.14
    if kid == "champions":
        return swing * 0.19, swing * 0.08, swing * 0.07
    return swing * 0.18, swing * 0.07, swing * 0.08


def slash_progress(slash_t):
    return max(0.0, 1.0 - slash_t / SLASH_ANIM_TIME)


def slash_ghosts(kid, slash_t, step=0):
    progress = slash_progress(slash_t)
    current_offset = slash_offset(kid, _slash_curve(progress), step)
    ghosts = []
    for back, alpha in ((0.18, 25), (0.10, 45), (0.04, 70)):
        rotation, swing = slash_pose(kid, max(0.0, progress - back), step)
        ghosts.append((back, alpha, rotation, swing))
    return progress, current_offset, ghosts


# ----------------------------------------------------------------------------
# Bicak pozu
# ----------------------------------------------------------------------------
_INSPECT_MOTION = {
    # yaw_amp, yaw_f, pitch_amp, pitch_f, pitch_ph, roll terimleri, bob
    "karambit": dict(yaw=(0.58, 0.78, 0.0), pitch=(0.22, 1.45, 0.6),
                     roll=((0.78, 0.56, 0.3), (0.16, 2.25, 0.0)),
                     bob=((0.014, 1.1), (0.022, 1.8), (0.012, 1.35, True))),
    "butterfly": dict(yaw=(0.52, 0.84, 0.0), pitch=(0.20, 1.3, 0.4),
                      roll=((0.40, 1.05, 0.0), (0.16, 2.6, 0.0), (0.09, 4.7, 1.2)),
                      bob=((0.018, 0.9), (0.020, 1.6), (0.010, 1.1))),
    "knife": dict(yaw=(0.32, 0.9, 0.0), pitch=(0.14, 1.5, 0.0),
                  roll=((0.45, 0.7, 0.0),),
                  bob=((0.008, 1.2), (0.015, 1.7), (0.0, 1.0))),
    "talon": dict(yaw=(0.70, 0.72, 0.0), pitch=(0.30, 1.55, 0.5),
                  roll=((0.85, 0.92, 0.2), (0.18, 2.45, 0.0)),
                  bob=((0.014, 1.0), (0.020, 1.7), (0.012, 1.25, True))),
    "kunai": dict(yaw=(0.92, 1.20, 0.0), pitch=(0.34, 2.05, 0.3),
                  roll=((0.68, 1.35, 0.0), (0.28, 3.1, 1.0)),
                  bob=((0.016, 1.3), (0.024, 2.1), (0.014, 1.6))),
    "axe": dict(yaw=(0.96, 0.46, 0.0), pitch=(0.38, 0.82, 0.4),
                roll=((0.62, 0.54, 0.0), (0.22, 1.62, 0.3)),
                bob=((0.020, 0.8), (0.030, 1.3), (0.018, 0.9))),
    "katana": dict(yaw=(0.84, 0.52, 0.0), pitch=(0.20, 0.95, 0.2),
                   roll=((0.56, 0.60, 0.0), (0.14, 1.35, 0.0)),
                   bob=((0.018, 0.9), (0.024, 1.4), (0.012, 1.1))),
    "rgx": dict(yaw=(0.62, 1.15, 0.0), pitch=(0.24, 1.85, 0.4),
                roll=((0.72, 1.10, 0.0), (0.20, 2.8, 0.8)),
                bob=((0.014, 1.2), (0.020, 1.9), (0.010, 1.4))),
    "petal": dict(yaw=(0.68, 0.88, 0.0), pitch=(0.28, 1.35, 0.3),
                  roll=((0.60, 0.95, 0.2), (0.22, 2.15, 0.0)),
                  bob=((0.016, 1.1), (0.022, 1.8), (0.014, 1.3, True))),
    "sugar": dict(yaw=(0.86, 0.74, 0.0), pitch=(0.34, 1.30, 0.5),
                  roll=((0.90, 0.88, 0.1), (0.24, 2.40, 0.6)),
                  bob=((0.018, 1.0), (0.026, 1.7), (0.016, 1.25, True))),
    "chaos": dict(yaw=(0.78, 1.05, 0.0), pitch=(0.42, 1.70, 0.3),
                  roll=((0.72, 1.20, 0.0), (0.30, 3.0, 1.1)),
                  bob=((0.020, 1.3), (0.030, 2.0), (0.018, 1.5))),
    "champions": dict(yaw=(0.60, 0.70, 0.0), pitch=(0.22, 1.15, 0.2),
                      roll=((0.66, 0.75, 0.0), (0.18, 1.90, 0.0)),
                      bob=((0.014, 0.95), (0.020, 1.55), (0.012, 1.2))),
}


def _axe_fidget(t):
    cyc = t % 4.4
    spin = math.tau * _smoother(cl((cyc - 0.85) / 1.15, 0.0, 1.0))
    flip = math.tau * _smoother(cl((cyc - 2.45) / 1.05, 0.0, 1.0))
    return _mm(_rz(-spin), _rx(flip))


def _inspect_motion(kid, t):
    m = _INSPECT_MOTION.get(kid, _INSPECT_MOTION["knife"])
    yaw = m["yaw"][0] * math.sin(t * m["yaw"][1] + m["yaw"][2])
    pitch = m["pitch"][0] * math.sin(t * m["pitch"][1] + m["pitch"][2])
    roll = sum(a * math.sin(t * f + ph) for a, f, ph in m["roll"])
    bx, by, bz = m["bob"]
    bob = (bx[0] * math.sin(t * bx[1]),
           by[0] * math.sin(t * by[1]),
           bz[0] * (math.cos(t * bz[1]) if len(bz) > 2 else math.sin(t * bz[1])))
    return yaw, pitch, roll, bob


def hold_neutral(p, kid):
    rig = KNIFE_RIG[kid]
    bx, by, bz = rig["pos"]
    bx -= p.sway if cfg["sway"] else 0.0
    by += p.swayy if cfg["sway"] else 0.0
    bob = p.bobamp if cfg["bob"] else 0.0
    bx += math.cos(p.bobt) * 0.008 * bob
    by -= abs(math.sin(p.bobt)) * 0.012 * bob
    by -= p.land * 0.4
    return (bx, by, bz)


def _dragon_throw_pose(p, rig, base_rotation, neutral, k):
    """Ejder kilici incelemesi: elden ileri firlat, donerek geri cek."""
    t = p.inspect_t % 2.6
    if t < 0.18:
        f = _smooth(t / 0.18)
        dist, spin, lift = -0.07 * f, -0.30 * f, 0.0
    elif t < 0.78:
        f = (t - 0.18) / 0.60
        e = _ease_out_cubic(f)
        dist = -0.07 + 1.05 * e
        spin = -0.30 + (math.tau * 1.5 + 0.30) * e
        lift = 0.22 * math.sin(math.pi * f)
    elif t < 0.95:
        dist = 0.98
        spin = math.tau * 1.5 + (t - 0.78) * 6.0
        lift = 0.06
    elif t < 1.22:
        f = _smooth((t - 0.95) / 0.27)
        dist = 0.98 * (1.0 - f)
        spin = math.tau * 1.5 + 1.02 + math.tau * 1.5 * f
        lift = 0.06 * (1.0 - f)
    else:
        f = _smooth(min(1.0, (t - 1.22) / 0.30))
        dist, spin, lift = 0.0, (math.tau * 3.0 + 1.02) * (1.0 - f), 0.0
    dist *= k
    spin *= k
    lift *= k
    bx, by, bz = neutral
    base = (bx + 0.02 * dist, by + 0.10 * dist + lift, bz + dist)
    R = _mm(_mm(_rz(spin * 0.15), _rx(spin)), base_rotation)
    return base, R, rig["scale"], k


def knife_pose(p, kid):
    rig = KNIFE_RIG[kid]
    base_rotation = knife_base(kid)
    neutral = hold_neutral(p, kid)
    inspect = inspect_amount(p)
    bx, by, bz = neutral

    if inspect <= 0.001:
        if kid == "katana":
            draw = katana_draw_now(p)
            if draw is not None:
                _du, drot, doff = draw
                return ((bx + doff[0], by + doff[1], bz + doff[2]),
                        _mm(drot, base_rotation), rig["scale"], 0.0)
        if getattr(p, "heavy_t", 0.0) > 0.0 and kid in HEAVY_DUR:
            _u, hrot, hoff, hpunch = heavy_now(p)
            return ((bx + hoff[0], by + hoff[1], bz + hoff[2]),
                    _mm(hrot, base_rotation), rig["scale"] * hpunch, 0.0)
        if p.slash_t > 0:
            progress = slash_progress(p.slash_t)
            step = getattr(p, "slash_step", 0)
            rotation, swing = slash_pose(kid, progress, step)
            offset = slash_offset(kid, swing, step)
            punch = 1.0 + 0.06 * max(0.0, swing)  # vurus aninda olcek vurgusu
            return ((bx + offset[0], by + offset[1], bz + offset[2]),
                    _mm(rotation, base_rotation), rig["scale"] * punch, 0.0)
        return neutral, base_rotation, rig["scale"], 0.0

    if kid == "dragonsword":
        return _dragon_throw_pose(p, rig, base_rotation, neutral, inspect)
    if kid == "katana" and getattr(p, "two_hand", False):
        return dual_inspect_pose(p, 1)

    yaw, pitch, roll, bob_v = _inspect_motion(kid, p.inspect_t)
    rotation = _mm(_rz(roll * inspect),
                   _mm(_rx(pitch * inspect), _ry(yaw * inspect)))
    if kid == "axe":
        rotation = _mm(_axe_fidget(p.inspect_t), rotation)
    elif kid == "butterfly":
        t = p.inspect_t
        rotation = _mm(_rz(0.24 * math.sin(t * 1.6)),
                       _mm(_ry(0.62 * math.sin(t * 0.9)),
                           _mm(_rx(0.18 * math.sin(t * 2.15)), rotation)))
    skin = getattr(p, "knife_skin", "none")
    if skin not in (None, "", "none") and kid not in ("butterfly", "axe"):
        cyc = p.inspect_t % 3.8
        ang = math.tau * _smoother(cl((cyc - 0.95) / 1.15, 0.0, 1.0))
        rotation = _mm(_ry(ang), rotation)
    if skin in (None, "", "none"):
        # Skinsiz bicaklar: yavas baslayip hizlanan, tam hizda uc dumani
        # cikaran donus. Ilk saniyeler elde tutulur, sonra firlatilir.
        sang, _ = spin_state(kid, p.inspect_t)
        sang *= inspect
        if kid == "karambit":
            rotation = _mm(_mm(_rz(sang * 0.16), _ry(sang)), rotation)
        elif kid == "axe":
            rotation = _mm(_mm(_rz(sang * 0.30), _rx(sang * 0.58)), rotation)
        elif kid == "kunai":
            rotation = _mm(_ry(sang * 1.05), rotation)
        elif kid == "katana":
            rotation = _mm(_ry(sang * 0.55), rotation)
        elif kid == "rgx":
            rotation = _mm(_ry(sang * 0.95), rotation)
        elif kid == "petal":
            rotation = _mm(_rz(sang * 0.45), rotation)
        else:
            rotation = _mm(_ry(sang * 0.72), rotation)
    ix, iy, iz = rig["insp"]
    toss = 0.0
    if kid == "axe":
        cyc = p.inspect_t % 4.4
        toss = 0.055 * math.sin(math.pi * cl(cyc / 1.25, 0.0, 1.0))
    elif kid == "butterfly":
        toss = 0.030 * math.sin(p.inspect_t * 1.7) + 0.012 * math.sin(p.inspect_t * 3.3)
    inspected = (ix + bob_v[0], iy + bob_v[1] + toss * inspect, iz + bob_v[2])
    base = tuple(lerpf(neutral[i], inspected[i], inspect) for i in range(3))
    scale = lerpf(rig["scale"], rig["iscale"], inspect)
    return base, _mm(rotation, base_rotation), scale, inspect


# ----------------------------------------------------------------------------
# Bicak ucu + slash izi
# ----------------------------------------------------------------------------
_TIP_CACHE = {}


def _knife_tip(kid):
    if kid not in _TIP_CACHE:
        _axis, parts = knives.model(kid)
        best = max(parts, key=lambda part: part[2] + part[5] * 0.5)
        _TIP_CACHE[kid] = (best[0], best[1], best[2] + best[5] * 0.5)
    return _TIP_CACHE[kid]


_TRAIL_SAMPLES = 14
_TRAIL_STEP = 0.016


def _trail_point(kid, base, base_rotation, progress, pivot, scale, tip, step=0):
    rotation, swing = slash_pose(kid, progress, step)
    offset = slash_offset(kid, swing, step)
    delta = _mv(_mm(rotation, base_rotation),
                ((tip[0] - pivot[0]) * scale,
                 (tip[1] - pivot[1]) * scale,
                 (tip[2] - pivot[2]) * scale))
    return (base[0] + offset[0] + delta[0],
            base[1] + offset[1] + delta[1],
            base[2] + offset[2] + delta[2])


def draw_slash_trail(kid, base, base_rotation, progress, pivot, scale, color,
                     step=0, edge=None, core=None, width=0.006):
    tip = _knife_tip(kid)
    pts = [_trail_point(kid, base, base_rotation,
                        max(0.0, progress - i * _TRAIL_STEP),
                        pivot, scale, tip, step)
           for i in range(_TRAIL_SAMPLES)]
    edge = edge or color
    core = core or C(235, 255, 255)
    rl_disable_depth_mask()
    begin_blend_mode(BLEND_ADDITIVE)
    # Serit (ribbon): ardisik noktalar arasi cift cizgi, kuyruga dogru solar
    for i in range(_TRAIL_SAMPLES - 1):
        fade = 1.0 - i / float(_TRAIL_SAMPLES - 1)
        a = pts[i]
        b = pts[i + 1]
        va = Vector3(*a)
        vb = Vector3(*b)
        draw_line_3d(va, vb, _col(edge, 190 * fade * fade))
        thick = width * fade
        draw_line_3d(Vector3(a[0], a[1] + thick, a[2]),
                     Vector3(b[0], b[1] + thick, b[2]),
                     _col(core, 150 * fade * fade))
        draw_line_3d(Vector3(a[0], a[1] - thick, a[2]),
                     Vector3(b[0], b[1] - thick, b[2]),
                     _col(edge, 110 * fade * fade))
    # Parlak parcaciklar (sadece one yakin ornekler)
    for i in range(0, _TRAIL_SAMPLES, 2):
        fade = 1.0 - i / float(_TRAIL_SAMPLES)
        size = 0.032 * (0.30 + 0.70 * fade)
        pos = Vector3(*pts[i])
        draw_cube(pos, size, size, size, _col(edge, 150 * fade * fade))
        draw_cube(pos, size * 0.5, size * 0.5, size * 0.5,
                  _col(core, 210 * fade * fade))
    end_blend_mode()
    rl_enable_depth_mask()


def _heavy_trail_point(kid, base, base_rotation, u, pivot, scale, tip):
    rot, off, _punch = heavy_pose(kid, u)
    delta = _mv(_mm(rot, base_rotation),
                ((tip[0] - pivot[0]) * scale,
                 (tip[1] - pivot[1]) * scale,
                 (tip[2] - pivot[2]) * scale))
    return (base[0] + off[0] + delta[0],
            base[1] + off[1] + delta[1],
            base[2] + off[2] + delta[2])


def heavy_ghosts(kid, u):
    """Agir vurusun geride kalan pozlari (hayalet iz)."""
    out = []
    for back, alpha in ((0.085, 18), (0.050, 34), (0.022, 55)):
        uu = max(0.0, u - back)
        rot, off, _punch = heavy_pose(kid, uu)
        out.append((off, alpha, rot))
    return out


def draw_heavy_trail(kid, base, base_rotation, progress, pivot, scale, color,
                     strike_start=0.28, k=1.0, mirror_x=False):
    """Agir vurus izi: kalin renkli serit, sicak cekirdek ve kivilcimlar."""
    if k <= 0.01 or progress <= strike_start:
        return
    tip = _knife_tip(kid)
    samples, step = 26, 0.011
    pts = []
    for i in range(samples):
        uu = progress - i * step
        if uu < strike_start:
            break
        pts.append(_heavy_trail_point(kid, base, base_rotation,
                                      uu, pivot, scale, tip))
    if mirror_x:
        pts = [(-p[0], p[1], p[2]) for p in pts]
    if len(pts) < 2:
        return
    hot = C(240, 255, 255)
    rl_disable_depth_mask()
    begin_blend_mode(BLEND_ADDITIVE)
    for i in range(len(pts) - 1):
        fade = 1.0 - i / float(len(pts) - 1)
        a, b = pts[i], pts[i + 1]
        va, vb = Vector3(*a), Vector3(*b)
        draw_line_3d(va, vb, _col(color, 230 * fade * fade * k))
        th = 0.012 * fade
        draw_line_3d(Vector3(a[0], a[1] + th, a[2]),
                     Vector3(b[0], b[1] + th, b[2]),
                     _col(hot, 190 * fade * fade * k))
        draw_line_3d(Vector3(a[0], a[1] - th, a[2]),
                     Vector3(b[0], b[1] - th, b[2]),
                     _col(color, 150 * fade * fade * k))
        thick = 0.004 * fade
        draw_line_3d(Vector3(a[0], a[1], a[2] + thick),
                     Vector3(b[0], b[1], b[2] + thick),
                     _col(hot, 120 * fade * fade * k))
    for i in range(0, len(pts), 2):
        fade = 1.0 - i / float(len(pts))
        size = 0.045 * (0.25 + 0.75 * fade)
        pos = Vector3(*pts[i])
        draw_cube(pos, size, size, size, _col(color, 170 * fade * fade * k))
        draw_cube(pos, size * 0.45, size * 0.45, size * 0.45,
                  _col(hot, 230 * fade * fade * k))
    for i in range(10):
        seed = (i * 0.61803398875) % 1.0
        fade = (0.35 + 0.65 * seed) * k
        kk = min(len(pts) - 1, int(seed * (len(pts) - 1)))
        a = pts[kk]
        spread = 0.03 + 0.05 * (i % 3)
        draw_cube(Vector3(a[0] + math.cos(i * 2.1) * spread,
                          a[1] + math.sin(i * 1.7) * spread,
                          a[2] + math.sin(i * 2.7) * spread),
                  0.012, 0.012, 0.012, _col(hot, 150 * fade))
    end_blend_mode()
    rl_enable_depth_mask()

def _cube(x, y, z, size, color, alpha):
    draw_cube(Vector3(x, y, z), size, size, size, _col(color, alpha))


def _fx_core_orbit(base, scale, t, inspect, kid, skin, accent, violet, hot, count):
    for i in range(count):
        angle = t * (3.0 if kid == "karambit" else 2.3) + i * math.tau / count
        radius = (0.18 + 0.10 * math.sin(t * 1.9 + i * 0.7)) * scale
        x = base[0] + math.cos(angle) * radius
        y = base[1] + math.sin(angle * 1.6 + i * 0.4) * 0.13 * scale
        z = base[2] + math.sin(angle) * radius
        color = violet if skin == "voidstone" and kid == "karambit" and i % 3 == 0 else accent
        alpha = (90 + 145 * (0.5 + 0.5 * math.sin(t * 5.0 + i))) * inspect
        size = (0.011 + 0.017 * ((i % 5) / 4.0)) * scale
        _cube(x, y, z, size, color, alpha)
        if i % 6 == 0:
            _cube(x, y, z, size * 0.5, hot, alpha * 1.4)


def _fx_outer_ring(base, scale, t, inspect, skin, accent, violet):
    for i in range(26):
        angle = -t * 2.2 + i * math.tau / 26.0
        radius = (0.29 + 0.045 * math.sin(t * 2.7 + i * 1.3)) * scale
        x = base[0] + math.cos(angle) * radius
        y = base[1] + 0.11 * math.sin(t * 1.4 + i) * scale
        z = base[2] + math.sin(angle) * radius
        color = violet if skin == "voidstone" and i % 4 == 0 else accent
        alpha = (35 + 55 * (0.5 + 0.5 * math.sin(t * 3.8 + i))) * inspect
        _cube(x, y, z, 0.008 * scale, color, alpha)


def _fx_streaks(base, scale, t, inspect, accent):
    for i in range(14):
        seed = (i * 0.61803398875) % 1.0
        angle = t * 2.6 + seed * math.tau
        outer = 0.26 * scale
        inner = (0.10 + 0.05 * seed) * scale
        start = Vector3(base[0] + math.cos(angle) * outer,
                        base[1] + math.sin(angle * 1.3) * 0.10 * scale,
                        base[2] + math.sin(angle) * outer)
        end = Vector3(base[0] + math.cos(angle + 0.20) * inner,
                      base[1] + math.sin(angle + 0.20) * 0.05 * scale,
                      base[2] + math.sin(angle + 0.20) * inner)
        alpha = (45 + 55 * math.sin(t * 4.4 + i)) * inspect
        draw_line_3d(start, end, _col(accent, alpha))


def _fx_rising_motes(base, scale, t, inspect, accent):
    for i in range(12):
        life = (t * 1.3 + i * 0.083) % 1.0
        x = base[0] + 0.035 * math.sin(t * 4.0 + i * 2.1) * scale
        y = base[1] + (0.16 - life * 0.24) * scale
        z = base[2] + (life - 0.5) * 0.34 * scale
        # fade-in + fade-out (daha yumusak dogus/olus)
        env = math.sin(life * math.pi)
        _cube(x, y, z, 0.010 * scale, accent, 150 * env * inspect)


# ----------------------------------------------------------------------------
# Void Tasi: bicagi gruplar halinde atom yorungesine al
# ----------------------------------------------------------------------------
_ORBIT_T = 0.16
_GROUP_CACHE = {}


def _connected_groups(parts, kid, bands=4):
    """Temas eden bicak parcalarini ayni grupta tut; kirilma cizgileriyle bol.

    Parcalar eksen hizali kutular olarak komsuluk/overlap ile birlesir. Ayni
    govdeye bagli parcalar tek parca kalir; govde boyunca 4 zayif kirilma
    hattinda buyuk gruplar ayrilir. Boylece gercek bir bicak gibi 4-6 toplu
    parca olusur, tek tek toz olmaz.
    """
    key = (kid, len(parts), tuple(round(p[2], 4) for p in parts[::7]))
    if key in _GROUP_CACHE:
        return _GROUP_CACHE[key]
    n = len(parts)
    par = list(range(n))

    def find(a):
        while par[a] != a:
            par[a] = par[par[a]]
            a = par[a]
        return a

    def uni(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            par[rb] = ra

    eps = 0.010
    for i in range(n):
        xi, yi, zi, sxi, syi, szi = parts[i][:6]
        a = (xi - sxi / 2 - eps, yi - syi / 2 - eps, zi - szi / 2 - eps,
             xi + sxi / 2 + eps, yi + syi / 2 + eps, zi + szi / 2 + eps)
        for j in range(i + 1, n):
            xj, yj, zj, sxj, syj, szj = parts[j][:6]
            if (min(a[3], xj + sxj / 2) - max(a[0], xj - sxj / 2) > 0 and
                    min(a[4], yj + syj / 2) - max(a[1], yj - syj / 2) > 0 and
                    min(a[5], zj + szj / 2) - max(a[2], zj - szj / 2) > 0):
                uni(i, j)

    zs = [p[2] for p in parts]
    zlo, zhi = min(zs), max(zs)
    span = max(1e-4, zhi - zlo)
    keys = {}
    groups = []
    for i in range(n):
        band = min(bands - 1, max(0, int((parts[i][2] - zlo) / span * bands)))
        k = (find(i), band)
        if k not in keys:
            keys[k] = len(keys)
        groups.append(keys[k])
    _GROUP_CACHE[key] = groups
    return groups


def group_shatter(parts, pivot, kid, t, k, scale):
    """Parcalari bagli gruplar halinde elin ustunde atomik yorungede dondurur."""
    k = cl(k, 0.0, 1.0)
    groups = _connected_groups(parts, kid)
    n = max(groups) + 1
    sums = [[0.0, 0.0, 0.0, 0] for _ in range(n)]
    for i, p in enumerate(parts):
        g = groups[i]
        sums[g][0] += (p[0] - pivot[0]) * scale
        sums[g][1] += (p[1] - pivot[1]) * scale
        sums[g][2] += (p[2] - pivot[2]) * scale
        sums[g][3] += 1
    centers = []
    for s in sums:
        c = max(1, s[3])
        centers.append((s[0] / c, s[1] / c, s[2] / c))

    def orbit(gi, tt):
        ph = gi * 1.91
        rad = (0.15 + 0.026 * (gi % 6)) * scale * (0.30 + 0.70 * k)
        ang = tt * (1.35 + 0.22 * (gi % 5)) + ph
        return (math.cos(ang) * rad,
                0.13 * scale + math.sin(ang * 1.27 + ph) * rad * 0.55,
                math.sin(ang) * rad - 0.03 * scale)

    targets = [orbit(gi, t) for gi in range(n)]
    offsets = []
    for i in range(len(parts)):
        gi = groups[i]
        c = centers[gi]
        tg = targets[gi]
        offsets.append((tg[0] - c[0], tg[1] - c[1], tg[2] - c[2]))
    return offsets, groups, targets


def draw_atom_trails(base, R, scale, t, k, n=6):
    """Grup yorungelerinin izlerini ve elektron/proton parlamalarini cizer."""
    if k <= 0.01:
        return
    violet = C(150, 70, 255)
    cyan = C(80, 225, 255)
    hot = C(240, 230, 255)

    def orbit(gi, tt):
        ph = gi * 1.91
        rad = (0.15 + 0.026 * (gi % 6)) * scale * (0.30 + 0.70 * k)
        ang = tt * (1.35 + 0.22 * (gi % 5)) + ph
        return (math.cos(ang) * rad,
                0.13 * scale + math.sin(ang * 1.27 + ph) * rad * 0.55,
                math.sin(ang) * rad - 0.03 * scale)

    rl_disable_depth_test()
    rl_disable_depth_mask()
    begin_blend_mode(BLEND_ADDITIVE)
    for gi in range(n):
        segs = 16
        prev = None
        for j in range(segs + 1):
            tt = t - j * 0.035
            p = orbit(gi, tt)
            wp = (base[0] + _mv(R, p)[0], base[1] + _mv(R, p)[1], base[2] + _mv(R, p)[2])
            if prev is not None:
                fade = 1.0 - j / float(segs)
                draw_line_3d(Vector3(*prev), Vector3(*wp),
                             _col(cyan if gi % 2 else violet, 120 * fade * k))
            prev = wp
        p = orbit(gi, t)
        wp = (base[0] + _mv(R, p)[0], base[1] + _mv(R, p)[1], base[2] + _mv(R, p)[2])
        pu = 0.5 + 0.5 * math.sin(t * 6.0 + gi * 1.7)
        draw_cube(Vector3(*wp), 0.012 * scale * (0.8 + 0.4 * pu),
                  0.012 * scale, 0.012 * scale, _col(hot, 200 * k))
        draw_sphere(Vector3(*wp), (0.022 + 0.012 * pu) * scale,
                    _col(violet if gi % 2 else cyan, 90 * k))
    end_blend_mode()
    rl_enable_depth_test()
    rl_enable_depth_mask()


# ----------------------------------------------------------------------------
# Skinsiz bicak: Y incelemesinde hizlanan donus + uc dumani
# ----------------------------------------------------------------------------
_SPIN_T = 2.4
_SPIN_MAX = 15.0


def spin_state(kid, t):
    """Donus acisi ve 0..1 hiz seviyesi (yavas baslar, tam hiza cikar)."""
    base = 1.2 if kid == "karambit" else 0.85
    if t < _SPIN_T:
        u = t / _SPIN_T
        rate = base + (_SPIN_MAX - base) * u * u
        ang = base * t + (_SPIN_MAX - base) * t * u * u / 3.0
    else:
        rate = _SPIN_MAX
        ang = base * _SPIN_T + (_SPIN_MAX - base) * _SPIN_T / 3.0 + _SPIN_MAX * (t - _SPIN_T)
    level = cl((rate - base) / max(0.001, _SPIN_MAX - base), 0.0, 1.0)
    return ang, level


def draw_tip_smoke(tip, level, color, t, kid, k):
    """Tam hizda bicak ucundan skine gore renkli duman + iz cikar."""
    if level <= 0.55 or k <= 0.01:
        return
    inten = cl((level - 0.55) / 0.45, 0.0, 1.0) * k
    hot = C(min(255, color.r + 70), min(255, color.g + 70), min(255, color.b + 70))
    rl_disable_depth_test()
    rl_disable_depth_mask()
    begin_blend_mode(BLEND_ADDITIVE)
    for i in range(26):
        seed = (i * 0.7548776662) % 1.0
        life = (t * (1.1 + seed * 0.7) + seed) % 1.0
        ang = seed * math.tau + t * 1.6
        spread = (0.012 + 0.085 * life) * (0.6 + 0.7 * seed)
        px = tip[0] + math.cos(ang) * spread
        py = tip[1] + life * 0.16 + math.sin(ang * 1.3) * spread * 0.5
        pz = tip[2] + math.sin(ang) * spread
        env = math.sin(life * math.pi)
        r = (0.018 + 0.045 * life) * (0.7 + 0.5 * seed)
        a = int(90 * env * inten)
        draw_sphere(Vector3(px, py, pz), r, C(color.r, color.g, color.b, a))
        if i % 4 == 0:
            draw_sphere(Vector3(px, py, pz), r * 0.5, C(hot.r, hot.g, hot.b, int(a * 1.4)))
    # uc isik cekirdegi
    pu = 0.5 + 0.5 * math.sin(t * 12.0)
    draw_sphere(Vector3(*tip), (0.02 + 0.012 * pu),
                C(hot.r, hot.g, hot.b, int(110 * inten)))
    draw_sphere(Vector3(*tip), (0.05 + 0.02 * pu),
                C(color.r, color.g, color.b, int(40 * inten)))
    end_blend_mode()
    rl_enable_depth_test()
    rl_enable_depth_mask()


def tip_point(kid, base, R, pivot, scale):
    tip = _knife_tip(kid)
    d = _mv(R, ((tip[0] - pivot[0]) * scale,
                (tip[1] - pivot[1]) * scale,
                (tip[2] - pivot[2]) * scale))
    return (base[0] + d[0], base[1] + d[1], base[2] + d[2])


def draw_void_shatter_fx(base, scale, t, k):
    """Parcalarin arasindan yayilan mor sis, isik cizgileri ve kivilcimlar."""
    if k <= 0.01:
        return
    violet = C(150, 70, 255)
    lilac = C(200, 140, 255)
    cyan = C(80, 225, 255)
    hot = C(240, 225, 255)
    rl_disable_depth_test()
    rl_disable_depth_mask()
    begin_blend_mode(BLEND_ADDITIVE)
    # hacimsel mor sis
    for i in range(40):
        seed = (i * 0.7548776662) % 1.0
        ang = seed * math.tau + t * 0.35
        rad = (0.055 + 0.16 * seed) * scale
        px = base[0] + math.cos(ang) * rad
        pz = base[2] + math.sin(ang) * rad
        py = base[1] + math.sin(t * 0.8 + seed * 9.0) * 0.10 * scale
        pu = 0.5 + 0.5 * math.sin(t * 1.8 + seed * 11.0)
        r = (0.05 + 0.055 * pu) * scale
        col = violet if i % 3 else lilac
        draw_sphere(Vector3(px, py, pz), r, _col(col, 22 * k))
    # yukselen kor parcalari
    for i in range(26):
        seed = (i * 0.5698402910) % 1.0
        life = (t * 0.75 + seed) % 1.0
        ang = seed * math.tau + t * (0.5 + seed)
        rad = (0.045 + 0.12 * seed) * scale
        px = base[0] + math.cos(ang) * rad
        pz = base[2] + math.sin(ang) * rad
        py = base[1] + (0.16 - life * 0.42) * scale
        env = math.sin(life * math.pi)
        s = (0.007 + 0.011 * env) * scale
        draw_cube(Vector3(px, py, pz), s, s, s, _col(lilac if i % 4 else cyan, 180 * env * k))
    # ic isin huzmeleri
    for i in range(16):
        seed = (i * 0.61803398875) % 1.0
        ang = seed * math.tau - t * 1.1
        r0 = (0.04 + 0.05 * seed) * scale
        r1 = (0.11 + 0.16 * seed) * scale
        p1 = Vector3(base[0] + math.cos(ang) * r0, base[1] + (seed - 0.5) * 0.10 * scale,
                     base[2] + math.sin(ang) * r0)
        p2 = Vector3(base[0] + math.cos(ang + 0.22) * r1, p1.y + 0.04 * scale,
                     base[2] + math.sin(ang + 0.22) * r1)
        draw_line_3d(p1, p2, _col(cyan if i % 3 else violet, 90 * k))
    # merkez isik cekirdegi
    pu = 0.5 + 0.5 * math.sin(t * 4.2)
    draw_sphere(Vector3(*base), (0.045 + 0.03 * pu) * scale, _col(violet, 70 * k))
    draw_sphere(Vector3(*base), (0.015 + 0.01 * pu) * scale, _col(hot, 110 * k))
    end_blend_mode()
    rl_enable_depth_test()
    rl_enable_depth_mask()


def draw_inspect_fx(p, kid, base, scale, inspect):
    if inspect <= 0.01:
        return
    skin = getattr(p, "knife_skin", "none")
    accent = skins.accent(skin)
    if skin == "none":
        accent = C(0, 230, 255) if kid == "karambit" else C(255, 190, 80)
    violet = C(165, 95, 255)
    hot = C(235, 255, 255)
    t = p.inspect_t
    if kid == "karambit" and skin == "voidstone":
        count = 54
    elif kid == "karambit":
        count = 38
    elif kid == "butterfly":
        count = 30
    else:
        count = 22

    rl_disable_depth_test()
    rl_disable_depth_mask()
    begin_blend_mode(BLEND_ADDITIVE)

    _fx_core_orbit(base, scale, t, inspect, kid, skin, accent, violet, hot, count)
    _fx_outer_ring(base, scale, t, inspect, skin, accent, violet)
    _fx_streaks(base, scale, t, inspect, accent)
    _fx_rising_motes(base, scale, t, inspect, accent)

    pulse = 0.5 + 0.5 * math.sin(t * 6.0)
    draw_sphere(Vector3(*base), (0.05 + 0.025 * pulse) * scale,
                _col(accent, 75 * inspect))
    # Cekirdek parlamasi: ic icerisine kucuk sicak sfer
    draw_sphere(Vector3(*base), (0.018 + 0.010 * pulse) * scale,
                _col(hot, 90 * inspect))

    if skin == "voidstone" and kid == "karambit":
        for i in range(10):
            angle = -t * 1.7 + i * math.tau / 10.0
            radius = (0.14 + 0.025 * math.sin(t * 2.4 + i)) * scale
            draw_cube(Vector3(base[0] + math.cos(angle) * radius,
                              base[1] + 0.09 * math.sin(t * 2.1 + i) * scale,
                              base[2] + math.sin(angle) * radius),
                      0.014, 0.014, 0.014, _col(violet, 150 * inspect))
        draw_sphere(Vector3(*base), (0.10 + 0.05 * pulse) * scale,
                    _col(violet, 55 * inspect))
    elif kid == "butterfly":
        for i in range(14):
            angle = t * 2.0 + i * math.tau / 14.0
            radius = (0.16 + 0.03 * math.sin(t * 3.0 + i)) * scale
            draw_cube(Vector3(base[0] + math.cos(angle) * radius,
                              base[1] + 0.12 * math.sin(t * 3.0 + i) * scale,
                              base[2] + math.sin(angle) * radius),
                      0.013, 0.013, 0.013, C(255, 190, 80, _a(135 * inspect)))
    elif kid == "axe":
        for i in range(12):
            angle = -t * 1.6 + i * math.tau / 12.0
            radius = (0.20 + 0.06 * math.sin(t * 2.2 + i)) * scale
            draw_cube(Vector3(base[0] + math.cos(angle) * radius,
                              base[1] + 0.16 * math.sin(t * 1.8 + i) * scale,
                              base[2] + math.sin(angle) * radius),
                      0.015, 0.015, 0.015,
                      C(255, 145, 55, _a((100 + 80 * math.sin(t * 4.0 + i)) * inspect)))
        for i in range(3):
            a = t * 1.2 + i * math.tau / 3.0
            draw_circle_3d(Vector3(base[0], base[1] + 0.02, base[2]),
                           (0.24 + 0.05 * i) * scale, Vector3(0, 1, 0),
                           a * 57.2958, C(255, 150, 60, _a(55 * inspect)))

    if skin == "reaver":
        for i in range(10):
            life = (t * 0.9 + i * 0.1) % 1.0
            angle = i * 2.4 + t * 1.4
            r = (0.08 + 0.12 * life) * scale
            y = (0.18 - life * 0.36) * scale
            draw_cube(Vector3(base[0] + math.cos(angle) * r,
                              base[1] + y, base[2] + math.sin(angle) * r),
                      0.013, 0.020, 0.013,
                      C(170, 85, 255, _a(130 * math.sin(life * math.pi) * inspect)))
    elif skin == "glitchpop":
        for i in range(12):
            ang = i * math.tau / 12.0 + t * (2.0 if i % 2 else -1.5)
            r = (0.14 + 0.05 * (i % 3)) * scale
            y = 0.10 * math.sin(t * 3.0 + i) * scale
            col = C(255, 70, 195, _a(150 * inspect)) if i % 2 else C(90, 240, 255, _a(130 * inspect))
            draw_cube(Vector3(base[0] + math.cos(ang) * r,
                              base[1] + y, base[2] + math.sin(ang) * r),
                      0.012, 0.012, 0.012, col)
    elif skin == "elderflame":
        for i in range(14):
            life = (t * 1.1 + i * 0.071) % 1.0
            ang = i * 2.0 + t * 0.7
            r = (0.06 + 0.10 * life) * scale
            y = (0.16 - life * 0.38) * scale
            env = math.sin(life * math.pi)
            draw_cube(Vector3(base[0] + math.cos(ang) * r,
                              base[1] + y, base[2] + math.sin(ang) * r),
                      0.014, 0.020, 0.014,
                      C(255, 130, 30, _a(160 * env * inspect)))
    elif skin == "petalstorm":
        for i in range(20):
            life = (t * 0.75 + i * 0.05) % 1.0
            ang = i * 2.2 + t * (1.0 + 0.1 * (i % 3))
            r = (0.08 + 0.22 * life) * scale
            y = (0.20 - life * 0.42) * scale
            env = math.sin(life * math.pi)
            draw_cube(Vector3(base[0] + math.cos(ang) * r,
                              base[1] + y, base[2] + math.sin(ang) * r),
                      0.018, 0.006, 0.024,
                      C(255, 165, 212, _a(170 * env * inspect)))
            if i % 4 == 0:
                draw_cube(Vector3(base[0] + math.cos(ang) * (r + 0.02),
                                  base[1] + y + 0.02, base[2] + math.sin(ang) * (r + 0.02)),
                          0.010, 0.005, 0.014,
                          C(255, 240, 248, _a(130 * env * inspect)))
    elif skin == "thunder":
        for i in range(6):
            a0 = i * math.tau / 6.0 + t * 1.5
            pts = []
            for j in range(5):
                u = j / 4.0
                ang = a0 + 0.35 * math.sin(u * 9.0 + t * 8.0)
                r = (0.10 + 0.18 * u) * scale
                pts.append(Vector3(base[0] + math.cos(ang) * r,
                                   base[1] + (0.14 - 0.28 * u) * scale,
                                   base[2] + math.sin(ang) * r))
            for j in range(len(pts) - 1):
                alpha = 150 * inspect * (0.5 + 0.5 * math.sin(t * 12.0 + j + i))
                draw_line_3d(pts[j], pts[j + 1], C(120, 210, 255, _a(alpha)))
        for i in range(8):
            a = t * 3.0 + i * math.tau / 8.0
            draw_cube(Vector3(base[0] + math.cos(a) * 0.16 * scale,
                              base[1] + 0.14 * math.sin(t * 2.0 + i) * scale,
                              base[2] + math.sin(a) * 0.16 * scale),
                      0.010, 0.016, 0.010,
                      C(210, 245, 255, _a(120 * inspect)))
    elif skin == "soulfire":
        for i in range(16):
            life = (t * 1.0 + i * 0.0625) % 1.0
            ang = i * 2.4 + t * 0.9
            r = (0.06 + 0.14 * life) * scale
            y = (0.18 - life * 0.40) * scale
            env = math.sin(life * math.pi)
            draw_cube(Vector3(base[0] + math.cos(ang) * r,
                              base[1] + y, base[2] + math.sin(ang) * r),
                      0.014, 0.022, 0.014,
                      C(255, 120, 30, _a(165 * env * inspect)))
            if i % 5 == 0:
                draw_cube(Vector3(base[0] + math.cos(ang) * r,
                                  base[1] + y, base[2] + math.sin(ang) * r),
                          0.008, 0.010, 0.008,
                          C(255, 230, 140, _a(120 * env * inspect)))

    end_blend_mode()
    rl_enable_depth_test()
    rl_enable_depth_mask()









def draw_katana_draw_trail(base, base_rotation, progress, pivot, scale, color):
    """Samuray cekisinde kilic ucunun biraktigi isik yayi."""
    if progress <= 0.01:
        return
    tip = _knife_tip("katana")
    hot = C(255, 245, 255)
    samples, step = 22, 0.018
    pts = []
    for i in range(samples):
        uu = progress - i * step
        if uu < 0.0:
            break
        rot, off = katana_draw_pose(uu)
        delta = _mv(_mm(rot, base_rotation),
                    ((tip[0] - pivot[0]) * scale,
                     (tip[1] - pivot[1]) * scale,
                     (tip[2] - pivot[2]) * scale))
        pts.append((base[0] + off[0] + delta[0],
                    base[1] + off[1] + delta[1],
                    base[2] + off[2] + delta[2]))
    if len(pts) < 2:
        return
    fade = 1.0 - _smooth(cl((progress - 0.55) / 0.40, 0.0, 1.0))
    rl_disable_depth_mask()
    begin_blend_mode(BLEND_ADDITIVE)
    for i in range(len(pts) - 1):
        f = (1.0 - i / float(len(pts) - 1)) * fade
        a, b = pts[i], pts[i + 1]
        draw_line_3d(Vector3(*a), Vector3(*b), _col(color, 220 * f))
        draw_line_3d(Vector3(a[0], a[1] + 0.008, a[2]),
                     Vector3(b[0], b[1] + 0.008, b[2]),
                     _col(hot, 170 * f))
    for i in range(0, len(pts), 2):
        f = (1.0 - i / float(len(pts))) * fade
        draw_cube(Vector3(*pts[i]), 0.024, 0.024, 0.024,
                  _col(color, 150 * f))
        draw_cube(Vector3(*pts[i]), 0.011, 0.011, 0.011,
                  _col(hot, 210 * f))
    # cekis aninda kabza parlamasi
    guard = (base[0] + _mv(_mm(katana_draw_pose(progress)[0], base_rotation),
                           ((0.0 - pivot[0]) * scale,
                            (0.0 - pivot[1]) * scale,
                            (0.0 - pivot[2]) * scale))[0],
             base[1] + _mv(_mm(katana_draw_pose(progress)[0], base_rotation),
                           ((0.0 - pivot[0]) * scale,
                            (0.0 - pivot[1]) * scale,
                            (0.0 - pivot[2]) * scale))[1],
             base[2] + _mv(_mm(katana_draw_pose(progress)[0], base_rotation),
                           ((0.0 - pivot[0]) * scale,
                            (0.0 - pivot[1]) * scale,
                            (0.0 - pivot[2]) * scale))[2])
    draw_sphere(Vector3(*guard), (0.05 + 0.04 * math.sin(progress * math.pi)) * scale,
                _col(hot, int(120 * fade)))
    end_blend_mode()
    rl_enable_depth_mask()


def draw_two_hand_fx(base, R, pivot, scale, t, k, color, attack):
    """Iki elle tutus modunda bicak boyunca pembe enerji ve kivilcimlar."""
    if k <= 0.02:
        return
    tip = _knife_tip("katana")
    hot = C(255, 235, 250)
    streak = 1.0 if attack > 0.5 else 0.35
    rl_disable_depth_mask()
    begin_blend_mode(BLEND_ADDITIVE)
    z0, z1 = 0.10, tip[2]
    for i in range(11):
        f = i / 10.0
        zz = z0 + (z1 - z0) * f
        d = _mv(R, ((0.0 - pivot[0]) * scale, (0.0 - pivot[1]) * scale,
                    (zz - pivot[2]) * scale))
        pulse = 0.5 + 0.5 * math.sin(t * 8.0 + i * 0.85)
        a = (35 + 130 * streak) * k * (0.35 + 0.65 * pulse)
        sz = (0.010 + 0.006 * streak) * scale * (0.8 + 0.4 * pulse)
        draw_cube(Vector3(base[0] + d[0], base[1] + d[1], base[2] + d[2]),
                  sz, sz, sz, _col(hot, int(a)))
    for i in range(16):
        seed = (i * 0.61803398875) % 1.0
        life = (t * (0.55 + 0.4 * seed) + seed) % 1.0
        ang = seed * math.tau + t * 2.1
        zz = z0 + (z1 - z0) * ((life + seed) % 1.0)
        lx = math.cos(ang) * (0.030 + 0.030 * seed)
        ly = 0.020 + math.sin(ang) * (0.030 + 0.020 * seed)
        d = _mv(R, ((lx - pivot[0]) * scale, (ly - pivot[1]) * scale,
                    (zz - pivot[2]) * scale))
        px = base[0] + d[0]
        py = base[1] + d[1]
        pz = base[2] + d[2]
        env = math.sin(life * math.pi)
        a = (130 if attack > 0.5 else 55) * env * k
        draw_cube(Vector3(px, py, pz), 0.012 * scale, 0.012 * scale,
                  0.018 * scale, _col(color, int(a)))
    draw_sphere(Vector3(*base), (0.018 + 0.012 * streak) * scale,
                _col(color, int(90 * k)))
    end_blend_mode()
    rl_enable_depth_mask()




def _mirror_rot(m):
    return ((m[0][0], -m[0][1], -m[0][2]),
            (-m[1][0], m[1][1], m[1][2]),
            (-m[2][0], m[2][1], m[2][2]))


def dual_inspect_pose(p, side):
    """H modu cift katana incelemesi: iki kilic zitta yonde doner, X yapar."""
    rig = KNIFE_RIG["katana"]
    k = cl(inspect_amount(p), 0.0, 1.0)
    t = p.inspect_t
    nx, ny, nz = hold_neutral(p, "katana")
    if side < 0:
        nx = -nx
    sx, sy, sz = (-0.10 if side > 0 else 0.10), 0.02, 0.82
    bob = 0.018 * math.sin(t * 1.6 + (0.0 if side > 0 else math.pi))
    base = (lerpf(nx, sx, k),
            lerpf(ny, sy, k) + bob * k,
            lerpf(nz, sz, k))
    B = knife_base("katana")
    if side < 0:
        B = _mirror_rot(B)
    cyc = t % 3.6
    spin = math.tau * _smoother(cl((cyc - 0.60) / 1.10, 0.0, 1.0))
    cross = 0.50 * math.sin(math.pi * cl((cyc - 1.95) / 1.15, 0.0, 1.0))
    yaw = 0.40 * math.sin(t * 1.1 + (0.0 if side > 0 else 0.9))
    pitch = 0.22 * math.sin(t * 1.5 + 0.5)
    roll = 0.16 * math.sin(t * 1.9 + (0.2 if side > 0 else 1.1))
    extra = _mm(_rz(k * (side * cross + roll)),
                _mm(_rx(k * pitch), _ry(k * (side * spin + yaw))))
    R = _mm(extra, B)
    scale = lerpf(rig["scale"], 0.50, k)
    return base, R, scale, k
