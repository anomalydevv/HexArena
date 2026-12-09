# -*- coding: utf-8 -*-
"""Kaplamaya gore silah govdesine eklenen geometrik parcalar (siluet degisimi)."""
import math

from viewmodel import (ACC, BRASS, DARK, GLOVE, LMETAL, LENS, SLEEVE,
                       STEEL, VM, WOOD, WOOD_D)


_SHIFT = {"tiger": 0.05, "void": 0.03, "crimson": 0.06, "glacier": 0.045,
          "obsidian": 0.06, "anomaly": 0.13, "elderflame": 0.05}

_CACHE = {}


def muzzle_shift(skin):
    return _SHIFT.get(skin, 0.0)


def _bounds(wi):
    got = _CACHE.get(("b", wi))
    if got is not None:
        return got
    parts, muz = VM[wi]
    xmin, xmax = 0.0, 0.0
    ymin, ymax = 1e9, -1e9
    zmin, zmax = 1e9, -1e9
    for p in parts:
        x, y, z, sx, sy, sz, col = p[:7]
        if col is GLOVE or col is SLEEVE:
            continue
        xmin = min(xmin, x - sx * 0.5)
        xmax = max(xmax, x + sx * 0.5)
        ymin = min(ymin, y - sy * 0.5)
        ymax = max(ymax, y + sy * 0.5)
        zmin = min(zmin, z - sz * 0.5)
        zmax = max(zmax, z + sz * 0.5)
    got = {"xmin": xmin, "xmax": xmax, "ymin": ymin, "ymax": ymax,
           "zmin": zmin, "zmax": zmax, "yc": (ymin + ymax) * 0.5,
           "half": max(abs(xmin), abs(xmax)), "mz": muz[2], "my": muz[1]}
    _CACHE[("b", wi)] = got
    return got


def _bar(p, g, side, z, y, h, length, col, thick=0.012):
    p.append((side * (g["half"] + 0.010), y, z, thick, h, length, col))


def _tiger(p, g):
    for side in (-1, 1):
        _bar(p, g, side, g["mz"] - 0.18, g["yc"] + 0.01, 0.10, 0.24, DARK, 0.014)
        _bar(p, g, side, g["mz"] - 0.08, g["yc"] + 0.06, 0.06, 0.13, STEEL, 0.010)
        for i in range(3):
            p.append((side * 0.030, g["ymax"] + 0.018 - i * 0.008,
                      g["mz"] - 0.12 + i * 0.055, 0.014, 0.055 - i * 0.010,
                      0.075, LMETAL))
    p.append((0, g["ymax"] + 0.014, g["mz"] - 0.30, 0.022, 0.018, 0.30, WOOD))


def _void(p, g):
    for side in (-1, 1):
        _bar(p, g, side, g["mz"] - 0.22, g["yc"] + 0.02, 0.14, 0.26, LMETAL, 0.012)
        _bar(p, g, side, g["mz"] - 0.16, g["yc"] + 0.08, 0.055, 0.20, ACC, 0.008)
    for z in (g["mz"] - 0.20, g["mz"] - 0.11, g["mz"] - 0.02):
        p.append((0, g["ymax"] + 0.016, z, g["half"] * 2 + 0.05, 0.012, 0.018, LMETAL))
        p.append((0, g["ymin"] - 0.016, z, g["half"] * 2 + 0.05, 0.012, 0.018, DARK))
        p.append((0, g["yc"], z + 0.008, 0.018, 0.018, 0.018, ACC))


def _neon(p, g):
    for side in (-1, 1):
        _bar(p, g, side, g["mz"] - 0.20, g["yc"] + 0.05, 0.09, 0.34, STEEL, 0.010)
        _bar(p, g, side, g["mz"] - 0.20, g["yc"] - 0.05, 0.055, 0.30, ACC, 0.007)
    p.append((0, g["ymax"] + 0.016, g["mz"] - 0.18, 0.030, 0.012, 0.32, ACC))
    p.append((0, g["ymin"] - 0.015, g["mz"] - 0.18, 0.026, 0.010, 0.28, LMETAL))


def _crimson(p, g):
    for side in (-1, 1):
        _bar(p, g, side, g["mz"] - 0.13, g["yc"], 0.18, 0.08, DARK, 0.014)
        for i in range(3):
            w = 0.075 - i * 0.018
            off = 0.012 * i
            p.append((side * (0.020 + off), g["yc"] + 0.045 - i * 0.035,
                      g["mz"] + 0.010 + i * 0.045, 0.014, w, 0.085 - i * 0.02,
                      STEEL if i % 2 else ACC))
    p.append((0, g["ymax"] + 0.018, g["mz"] - 0.06, 0.016, 0.10, 0.06, DARK))
    p.append((0, g["ymax"] + 0.045, g["mz"] + 0.01, 0.012, 0.055, 0.05, ACC))


def _glacier(p, g):
    for i in range(4):
        p.append((0.0, g["ymax"] + 0.020 + i * 0.012, g["mz"] - 0.20 + i * 0.045,
                  0.050 - i * 0.008, 0.028 + i * 0.010, 0.06 + i * 0.015,
                  STEEL))
    for side in (-1, 1):
        for i in range(3):
            p.append((side * (0.034 + i * 0.008), g["ymin"] - 0.020 - i * 0.014,
                      g["mz"] - 0.20 + i * 0.06, 0.016, 0.05 + i * 0.022, 0.035,
                      LMETAL))
        _bar(p, g, side, g["mz"] - 0.20, g["yc"] + 0.01, 0.07, 0.20, ACC, 0.008)


def _aurora(p, g):
    for i in range(4):
        z = g["mz"] - 0.22 + i * 0.075
        h = 0.10 + 0.035 * (i % 2)
        p.append((0, g["ymax"] + 0.016 + h * 0.5, z, 0.020, h, 0.055, ACC))
        p.append((0, g["ymax"] + 0.016 + h, z + 0.012, 0.014, 0.045, 0.035, LMETAL))
    for side in (-1, 1):
        _bar(p, g, side, g["mz"] - 0.20, g["yc"] - 0.01, 0.10, 0.30, LMETAL, 0.010)


def _galaxy(p, g):
    for side in (-1, 1):
        _bar(p, g, side, g["mz"] - 0.21, g["yc"] + 0.05, 0.055, 0.26, LENS, 0.008)
        _bar(p, g, side, g["mz"] - 0.14, g["yc"] - 0.04, 0.035, 0.18, STEEL, 0.006)
    for i in range(5):
        a = i * 1.2566
        p.append((0.030 * (1 if i % 2 else -1), g["yc"] + 0.07 + 0.035 * ((i % 3) - 1),
                  g["mz"] - 0.08 + i * 0.02, 0.020, 0.020, 0.020,
                  ACC if i % 2 else LENS))


def _hextech(p, g):
    for side in (-1, 1):
        for i in range(3):
            p.append((side * (g["half"] + 0.012), g["yc"] + 0.02 + (i - 1) * 0.045,
                      g["mz"] - 0.17 - i * 0.03, 0.012, 0.045, 0.045, ACC if i % 2 else LMETAL))
        _bar(p, g, side, g["mz"] - 0.18, g["yc"], 0.16, 0.035, DARK, 0.014)
    p.append((0, g["ymax"] + 0.016, g["mz"] - 0.20, 0.022, 0.012, 0.28, BRASS))


def _obsidian(p, g):
    for side in (-1, 1):
        for i in range(3):
            p.append((side * (g["half"] + 0.012), g["yc"] + 0.03 - i * 0.035,
                      g["mz"] - 0.17 + i * 0.035, 0.018, 0.08 - i * 0.012,
                      0.075, DARK))
            p.append((side * (g["half"] + 0.024), g["yc"] + 0.03 - i * 0.035,
                      g["mz"] - 0.17 + i * 0.035, 0.006, 0.045 - i * 0.008,
                      0.045, ACC))
    p.append((0, g["ymax"] + 0.020, g["mz"] - 0.15, 0.045, 0.075, 0.10, DARK))
    p.append((0, g["ymax"] + 0.035, g["mz"] - 0.13, 0.020, 0.045, 0.06, ACC))


def _bloom(p, g):
    for i in range(6):
        a = i * 1.0472
        px = 0.045 * math.cos(a)
        py = g["yc"] + 0.055 * math.sin(a)
        p.append((px, py, g["mz"] - 0.06 + 0.015 * (i % 2),
                  0.024, 0.020, 0.055, ACC if i % 2 else WOOD))
    for side in (-1, 1):
        _bar(p, g, side, g["mz"] - 0.22, g["yc"] + 0.01, 0.045, 0.28, WOOD, 0.010)
        for i in range(4):
            p.append((side * (g["half"] + 0.022), g["yc"] + 0.03 - i * 0.02,
                      g["mz"] - 0.20 + i * 0.055, 0.018, 0.022, 0.035,
                      ACC if i % 2 else WOOD_D))


def _sakura(p, g):
    for i in range(7):
        a = i * 0.8976
        px = 0.044 * math.cos(a)
        py = g["yc"] + 0.050 * math.sin(a)
        p.append((px, py, g["mz"] - 0.05 + 0.012 * (i % 2),
                  0.030, 0.012, 0.050, ACC if i % 2 else WOOD))
    for side in (-1, 1):
        _bar(p, g, side, g["mz"] - 0.18, g["yc"] + 0.02, 0.055, 0.24, WOOD, 0.008)
        for i in range(3):
            p.append((side * (g["half"] + 0.024), g["yc"] + 0.05 - i * 0.045,
                      g["mz"] - 0.16 + i * 0.045, 0.016, 0.030, 0.055,
                      ACC if i % 2 else WOOD_D))
    p.append((0, g["ymax"] + 0.018, g["mz"] - 0.16, 0.022, 0.010, 0.24, WOOD))
    p.append((0, g["ymin"] - 0.018, g["mz"] - 0.16, 0.018, 0.008, 0.20, WOOD_D))


def _anomaly(p, g):
    for side in (-1, 1):
        p.append((side * (g["half"] + 0.016), g["yc"] + 0.015,
                  g["mz"] - 0.12, 0.014, 0.11, 0.22, DARK))
        p.append((side * (g["half"] + 0.034), g["yc"] + 0.075,
                  g["mz"] - 0.18, 0.010, 0.17, 0.15, STEEL))
        p.append((side * (g["half"] + 0.052), g["yc"] + 0.145,
                  g["mz"] - 0.24, 0.008, 0.20, 0.07, ACC))
        for i in range(2):
            p.append((side * (g["half"] + 0.085 + i * 0.012),
                      g["yc"] + 0.12 + i * 0.05, g["mz"] - 0.32 + i * 0.03,
                      0.014, 0.014, 0.10, STEEL if i == 0 else ACC))
    p.append((0, g["ymax"] + 0.020, g["mz"] - 0.12, 0.020, 0.012, 0.26, STEEL))
    p.append((0, g["ymin"] - 0.020, g["mz"] - 0.12, 0.020, 0.012, 0.26, DARK))
    p.append((0, g["yc"], g["mz"] + 0.055, 0.036, 0.036, 0.11, DARK))
    p.append((0, g["yc"], g["mz"] + 0.105, 0.022, 0.022, 0.06, STEEL))
    p.append((0, g["yc"], g["mz"] + 0.145, 0.010, 0.010, 0.035, ACC))


def extra_parts(wi, skin):
    if skin in (None, "", "none"):
        return []
    key = (wi, skin)
    got = _CACHE.get(key)
    if got is not None:
        return got
    g = _bounds(wi)
    p = []
    builder = {
        "tiger": _tiger, "void": _void, "neon": _neon, "crimson": _crimson,
        "glacier": _glacier, "aurora": _aurora, "galaxy": _galaxy,
        "hextech": _hextech, "obsidian": _obsidian, "bloom": _bloom,
        "anomaly": _anomaly, "sakura": _sakura,
    }.get(skin)
    if builder is not None:
        builder(p, g)
    _CACHE[key] = p
    return p
