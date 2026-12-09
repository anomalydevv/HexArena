# -*- coding: utf-8 -*-
"""Toprak arena haritasi icin prosedurel ortam ureticisi.

ArenaBuilder, harita parcalarini (zemin, sinirlar, siperler, spawnlar,
waypoint'ler) tek yerden uretir. Disaridan model/doku gerektirmez; mevcut
kutu tabanli render ve fizik sistemiyle calisir.
"""
import math
import random

from config import C

BOUND = 38.0


def _box(boxes, cx, cz, sx, sy, sz, col, y0=0.0):
    boxes.append((cx - sx * 0.5, y0, cz - sz * 0.5,
                  cx + sx * 0.5, y0 + sy, cz + sz * 0.5, col))


def _decor(decor, cx, y, cz, sx, sy, sz, col):
    decor.append((cx - sx * 0.5, y, cz - sz * 0.5,
                  cx + sx * 0.5, y + sy, cz + sz * 0.5, col))


class ArenaBuilder:
    """Toprak zeminli, simetrik kapali arena uretir ve dunyaya uygular."""

    def __init__(self, seed=73):
        self.seed = seed
        self.name = "Toprak Arena"
        self.ground = C(92, 70, 48)
        self.ground_dark = C(68, 50, 34)
        self.ground_light = C(128, 102, 70)
        self.rock = C(98, 90, 78)
        self.rock_dark = C(70, 64, 56)
        self.wood = C(104, 74, 44)
        self.accent = C(255, 178, 74)
        self.accent2 = C(188, 92, 255)

    def _dirt_patches(self, decor, rnd):
        """Zeminin uzerine hafif ton farki ve cakil yamalari serp."""
        for i in range(-5, 6):
            for j in range(-5, 6):
                if rnd.random() < 0.45:
                    continue
                cx = i * 7.0 + rnd.uniform(-1.6, 1.6)
                cz = j * 7.0 + rnd.uniform(-1.6, 1.6)
                w = rnd.uniform(2.4, 5.6)
                d = rnd.uniform(2.0, 4.8)
                col = rnd.choice((self.ground_dark, self.ground_light,
                                  C(112, 86, 58), C(80, 60, 40)))
                _decor(decor, cx, 0.002, cz, w, 0.004, d, col)
        for _ in range(90):
            cx = rnd.uniform(-BOUND + 3, BOUND - 3)
            cz = rnd.uniform(-BOUND + 3, BOUND - 3)
            s = rnd.uniform(0.08, 0.30)
            _decor(decor, cx, 0.006, cz, s, rnd.uniform(0.03, 0.08), s,
                   rnd.choice((self.rock, self.rock_dark, C(140, 120, 92))))

    def _ground_patches(self, boxes, rnd):
        """Yurunebilir zemin altligi: ana toprak dokusu."""
        _box(boxes, 0, 0, BOUND * 2, 1.0, BOUND * 2, self.ground, y0=-1.0)
        for i in range(-3, 4):
            for j in range(-3, 4):
                if (i + j) % 2:
                    continue
                _box(boxes, i * 12.0, j * 12.0, 11.5, 0.012, 11.5,
                     self.ground_dark if (i + j) % 4 else self.ground_light,
                     y0=0.001)

    def _boundaries(self, boxes):
        h = 4.2
        t = 1.2
        for side in (-1, 1):
            _box(boxes, 0, side * (BOUND + t * 0.5), BOUND * 2 + t * 2, h, t,
                 self.rock_dark)
            _box(boxes, side * (BOUND + t * 0.5), 0, t, h, BOUND * 2 + t * 2,
                 self.rock_dark)
        # Koselerde kirik kaya kuleleri (dogal sinir vurgusu)
        for sx in (-1, 1):
            for sz in (-1, 1):
                for i in range(3):
                    _box(boxes, sx * (BOUND - 2.5 - i * 1.2),
                         sz * (BOUND - 2.5 - i * 1.0),
                         rndw := 2.2 - i * 0.4, 1.4 + i * 0.8, rndw,
                         self.rock if i % 2 else self.rock_dark, y0=0.0)

    def _cover(self, boxes, decor, rnd):
        # Merkez tamamen acik kalsin; siperler simetrik yerlessin.
        spots = [
            (14, 14, 2.6, 2.2, 2.6, self.rock),
            (-14, 14, 2.6, 2.2, 2.6, self.rock),
            (14, -14, 2.6, 2.2, 2.6, self.rock),
            (-14, -14, 2.6, 2.2, 2.6, self.rock),
            (22, 0, 1.6, 4.8, 1.6, self.rock_dark),
            (-22, 0, 1.6, 4.8, 1.6, self.rock_dark),
            (0, 22, 1.6, 4.8, 1.6, self.rock_dark),
            (0, -22, 1.6, 4.8, 1.6, self.rock_dark),
            (29, 13, 2.0, 1.6, 2.0, self.rock),
            (-29, -13, 2.0, 1.6, 2.0, self.rock),
            (13, -29, 2.0, 1.6, 2.0, self.rock),
            (-13, 29, 2.0, 1.6, 2.0, self.rock),
            (9, 26, 1.7, 1.5, 1.7, self.wood),
            (-9, -26, 1.7, 1.5, 1.7, self.wood),
            (26, -9, 1.7, 1.5, 1.7, self.wood),
            (-26, 9, 1.7, 1.5, 1.7, self.wood),
        ]
        for cx, cz, sx, sy, sz, col in spots:
            _box(boxes, cx, cz, sx, sy, sz, col)
            # Ustune kucuk kirik parcalar
            for _ in range(3):
                _decor(decor, cx + rnd.uniform(-sx, sx),
                       sy + 0.04, cz + rnd.uniform(-sz, sz),
                       rnd.uniform(0.2, 0.5), rnd.uniform(0.08, 0.22),
                       rnd.uniform(0.2, 0.5), self.rock_dark)
        # Orta cember cevresinde alcak taslar
        for i in range(12):
            a = i * math.tau / 12.0
            if i % 3 == 0:
                continue
            cx, cz = math.cos(a) * 9.5, math.sin(a) * 9.5
            _box(boxes, cx, cz, 1.2, 0.7, 1.2, self.rock if i % 2 else self.wood)

    def _spawns_sites(self):
        atk = [(-32, -30), (-27, -32), (-32, -24), (-24, -32)]
        dfn = [(32, 30), (27, 32), (32, 24), (24, 32)]
        sites = {"A": (26.0, -26.0), "B": (-26.0, 26.0)}
        return atk, dfn, sites

    def _waypoints(self, boxes):
        step = 3.0
        base = -BOUND + step
        lim = BOUND - step
        pts = []
        v = base
        while v <= lim + 0.01:
            w = base
            while w <= lim + 0.01:
                if not self._blocked(v, w, 0.7, boxes):
                    pts.append((v, w))
                w += step
            v += step
        cells = {}
        for i, (x, z) in enumerate(pts):
            cells[(int(round((x - base) / step)),
                   int(round((z - base) / step)))] = i
        adj = []
        offs = ((0, 1), (0, -1), (1, 0), (-1, 0), (0, 2), (0, -2),
                (2, 0), (-2, 0), (1, 1), (1, -1), (-1, 1), (-1, -1))
        for a in pts:
            ci = int(round((a[0] - base) / step))
            cj = int(round((a[1] - base) / step))
            ns = []
            for ox, oz in offs:
                j = cells.get((ci + ox, cj + oz))
                if j is None:
                    continue
                b = pts[j]
                d = math.hypot(a[0] - b[0], a[1] - b[1])
                if d > 7.0:
                    continue
                ok = True
                for k in range(1, int(d / 0.6) + 1):
                    t = k / (int(d / 0.6) + 1)
                    if self._blocked(a[0] + (b[0] - a[0]) * t,
                                     a[1] + (b[1] - a[1]) * t, 0.45, boxes):
                        ok = False
                        break
                if ok:
                    ns.append(j)
            adj.append(ns)
        return pts, adj

    @staticmethod
    def _blocked(x, z, m, boxes):
        for b in boxes:
            if b[0] - m <= x <= b[3] + m and b[2] - m <= z <= b[5] + m:
                if b[4] > 0.6:
                    return True
        return False

    def build(self):
        rnd = random.Random(self.seed)
        boxes, decor = [], []
        self._ground_patches(boxes, rnd)
        self._boundaries(boxes)
        self._cover(boxes, decor, rnd)
        self._dirt_patches(decor, rnd)
        atk, dfn, sites = self._spawns_sites()
        wps, adj = self._waypoints(boxes)
        # Spawn noktalarini yol agina bagla.
        for px, pz in atk + dfn:
            if all((px - x) ** 2 + (pz - z) ** 2 > 6.25 for x, z in wps):
                ni = len(wps)
                wps.append((px, pz))
                adj.append([])
                best = sorted(range(ni), key=lambda j: (wps[j][0] - px) ** 2 +
                              (wps[j][1] - pz) ** 2)[:3]
                for j in best:
                    if j != ni:
                        adj[ni].append(j)
                        adj[j].append(ni)
        zones = [("Arena", -BOUND, -BOUND, BOUND, BOUND),
                 ("Kuzey", -BOUND, -BOUND, BOUND, -12),
                 ("Guney", -BOUND, 12, BOUND, BOUND),
                 ("Bati", -BOUND, -12, -12, 12),
                 ("Dogu", 12, -12, BOUND, 12)]
        return dict(boxes=boxes, decor=decor, zones=zones, sites=sites,
                    atk=atk, dfn=dfn, wps=wps, adj=adj)

    def apply(self, world):
        """Uretilen araziyi mevcut dunya listelerine yerinde uygular."""
        data = self.build()
        world.BOX[:] = data["boxes"]
        world.DECOR[:] = data["decor"]
        world.ZONES[:] = data["zones"]
        world.SITES.clear()
        world.SITES.update(data["sites"])
        world.SPAWNS_ATK[:] = data["atk"]
        world.SPAWNS_DFN[:] = data["dfn"]
        world.SPAWNS[:] = data["atk"] + data["dfn"]
        world.WPS[:] = data["wps"]
        world.ADJ[:] = data["adj"]
        world.MAP_NAME = self.name
        world.MAP_INDEX = -1
        world.THEME.update({
            "accent": self.accent,
            "accent2": self.accent2,
            "ground": self.ground,
            "sky0": C(188, 118, 78),
            "sky1": C(236, 196, 148),
        })
        return data
