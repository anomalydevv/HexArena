# -*- coding: utf-8 -*-
"""Kizil Catlak (crimson) silah incelemesi: parcalanma + shader kasirga.

Y incelemesinde tabanca / AK / sniper govdesi parcalara ayrilir; parcalar
kendi eksenlerinde donerek acilir ve saf shader ile cizilen kasirga onlarin
etrafinda doner. Tek animasyon seti uc silahta da ayni kurallarla calisir.
"""
import math

from pyray import *
try:
    from pyray import ffi
except Exception:
    from raylib import ffi

from config import cl
from shaders import FS_TORNADO, VS_TORNADO
from viewmodel import GLOVE, SLEEVE

SKIN = "crimson"
WEAPONS = (0, 4, 5)

# Patlama merkezi (silah yerel koordinati) ve kasirga boyutlari.
_BREAK_CENTER = {
    0: (0.0, -0.015, 0.10),
    4: (0.0, 0.010, 0.22),
    5: (0.0, 0.010, 0.14),
}
_TORNADO = {
    0: (0.30, 0.55),
    4: (0.42, 0.85),
    5: (0.40, 0.75),
}

_MODEL = None
_SHADER = None
_LOC = {}
_F = None
_AX_X = Vector3(1, 0, 0)


def _hash01(*v):
    h = 0x811C9DC5
    for n in v:
        h ^= int(n * 977.0) & 0xFFFFFFFF
        h = (h * 16777619) & 0xFFFFFFFF
    return (h & 0xFFFF) / 65535.0


def _smooth(k):
    k = cl(k, 0.0, 1.0)
    return k * k * (3.0 - 2.0 * k)


def active(wi, skin):
    return skin == SKIN and wi in WEAPONS


def break_mods(wi, parts, pivot, scale, t, k):
    """Parcalari gercekci bir sokum duzeniyle ayirir.

    Donus: her parca icin ``((ox, oy, oz), yaw, pitch, roll)`` veya ``None``.
    Ofsetler silah yerel uzayindadir (pivot cikarilmis konuma eklenir).
    """
    if k <= 0.002 or wi not in WEAPONS:
        return None
    cx, cy, cz = _BREAK_CENTER[wi]
    mods = []
    for idx, part in enumerate(parts):
        x, y, z, sx, sy, sz, col = part[:7]
        if col is GLOVE or col is SLEEVE:
            mods.append(None)
            continue

        s1 = _hash01(wi + 1.0, idx * 1.618, x * 37.0, z * 53.0)
        s2 = _hash01(wi + 2.0, idx * 2.414, y * 41.0, sx * 29.0)
        s3 = _hash01(wi + 3.0, idx * 0.732, z * 17.0, sy * 31.0)

        # Ust kapak/nisangahlar once, namlu ve kundak sonra, kucuk pinler en son.
        delay = 0.10 + 0.42 * s1 + (0.0 if y > 0.045 else 0.14)
        dur = 0.36 + 0.30 * s2
        u = _smooth(cl((t - delay) / dur, 0.0, 1.0)) * k
        if u <= 0.0005:
            mods.append(None)
            continue

        # Merkezden disari radial yon + bolge egilimi (sokum hissi).
        dx = x - cx
        dy = (y - cy) * 1.25
        dz = (z - cz) * 0.55
        ln = math.sqrt(dx * dx + dy * dy + dz * dz) or 0.001
        dx, dy, dz = dx / ln, dy / ln, dz / ln
        if y > 0.045:
            dy += 0.45
        elif y < -0.045:
            dy -= 0.35
        if z > 0.30:
            dz += 0.45
        elif z < -0.10:
            dz -= 0.40
        dx += (s2 - 0.5) * 0.25
        dy += (s3 - 0.5) * 0.16
        dz += (s1 - 0.5) * 0.16
        ln = math.sqrt(dx * dx + dy * dy + dz * dz) or 0.001
        dx, dy, dz = dx / ln, dy / ln, dz / ln

        size = sx + sy + sz
        dist = (0.07 + 0.085 * s3 + 0.04 * min(0.6, size)) * scale
        dist *= 1.05 - min(0.45, size * 0.35)

        swirl = t * (0.8 + 0.9 * s2) + s1 * math.tau
        orbit = (0.012 + 0.008 * s3) * scale * u
        ox = dx * dist * u + math.cos(swirl) * orbit
        oy = dy * dist * u + (0.014 + 0.010 * s2) * scale * u
        oy += math.sin(t * 2.3 + idx * 1.7) * 0.007 * scale * u
        oz = dz * dist * u + math.sin(swirl) * orbit

        spin = t * (0.6 + 1.4 * s2)
        yaw = ((s1 - 0.5) * 0.8 + spin * 0.85) * k
        pitch = ((s2 - 0.5) * 0.7 + spin * 0.55) * k
        roll = ((s3 - 0.5) * 0.9 + spin * 1.0) * k
        mods.append(((ox, oy, oz), yaw, pitch, roll))
    return mods


def _sf(name, value):
    loc = _LOC.get(name, -1)
    if loc < 0 or _F is None:
        return
    _F[0] = value
    set_shader_value(_SHADER, loc, _F, SHADER_UNIFORM_FLOAT)


def init():
    global _MODEL, _SHADER, _F
    if _SHADER is not None:
        return
    _F = ffi.new("float *")
    try:
        _SHADER = load_shader_from_memory(VS_TORNADO, FS_TORNADO)
    except Exception:
        _SHADER = None
        _MODEL = None
        return
    if _SHADER.id == 0:
        _MODEL = None
        return
    _LOC["time"] = get_shader_location(_SHADER, "time")
    _LOC["intensity"] = get_shader_location(_SHADER, "intensity")
    _LOC["seed"] = get_shader_location(_SHADER, "seed")
    _MODEL = load_model_from_mesh(gen_mesh_cone(1.0, 1.0, 48))
    _MODEL.materials[0].shader = _SHADER


def draw_tornado(base, scale, t, k, wi):
    """Saf shader kasirga: uc ice gecmis koni, katmanli girdap."""
    if _MODEL is None or k <= 0.01:
        return
    rad, hgt = _TORNADO.get(wi, (0.38, 1.0))
    cx = -base[0]
    cy = base[1] + 0.035 * scale
    cz = base[2] + 0.12 * scale
    layers = (
        (1.00, 1.00, 0.00, 0.62, 0.00),
        (0.72, 1.12, 0.37, 0.46, 0.025),
        (0.46, 0.94, 0.71, 0.40, 0.050),
    )
    rl_disable_depth_test()
    rl_disable_depth_mask()
    begin_blend_mode(BLEND_ADDITIVE)
    _sf("time", t)
    for rm, hm, sd, inten, dz in layers:
        _sf("intensity", inten * k)
        _sf("seed", sd)
        py = cy + 0.5 * hgt * hm * scale
        draw_model_ex(_MODEL, Vector3(cx, py, cz + dz * scale), _AX_X, 180.0,
                      Vector3(rad * rm * scale, hgt * hm * scale, rad * rm * scale),
                      WHITE)
    end_blend_mode()
    rl_enable_depth_mask()
    rl_enable_depth_test()
