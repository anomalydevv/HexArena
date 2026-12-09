# -*- coding: utf-8 -*-
"""Asil/Prime silah kaplamasi icin moduler materyal ve efekt kontrolcusu.

Bu modul, mevcut prosedurel skin sistemine "tek tikla uygula" mantigini
ekler. Renk paleti, emisyon hizi/siddeti, iz genisligi ve parilti degerleri
tek bir config nesnesinden yonetilir.
"""
from config import C


class PrimeConfig:
    """Asil/Prime gorsel kimligi icin disaridan degistirilebilir parametreler."""

    def __init__(self):
        self.skin_id = "prime"
        # Materyal katmanlari
        self.primary = C(244, 245, 248)      # mat inci beyazi
        self.secondary = C(255, 215, 0)      # kraliyet altini
        self.emission = C(157, 0, 255)       # kristal mor / eflatun
        self.emission_speed = 2.2            # nabiz hizi
        self.emission_strength = 3.5         # HDR benzeri emisyon siddeti
        # Vurus/ates anlik parlama
        self.boost_mult = 2.0
        self.boost_time = 0.30
        # Iz ve tracer parametreleri
        self.trail_width = 0.006
        self.tracer = C(157, 0, 255, 230)
        self.tracer_gold = C(255, 215, 0, 220)
        self.trail_core = C(255, 250, 255, 240)
        self.muzzle_radius = 0.075
        # Bitirici efekt
        self.pillar_height = 14.0
        self.crystal_count = 40


class WeaponSkinApplier:
    """Kaplamayi savascilara uygular ve dinamik emisyon durumunu yonetir."""

    def __init__(self, config):
        self.cfg = config
        self.boost = 1.0
        self.boost_t = 0.0

    def apply_weapon(self, fighter, kind):
        """Tek cagrida silahin (gun/knife) kaplamasini Prime yapar."""
        if kind == "gun":
            fighter.gun_skin = self.cfg.skin_id
        else:
            fighter.knife_skin = self.cfg.skin_id
        self.boost = 1.0
        self.boost_t = 0.0

    def on_loadout(self, fighter):
        """Maca girerken veya skin degisirken emisyonu sifirla."""
        if (getattr(fighter, "gun_skin", "") == self.cfg.skin_id
                or getattr(fighter, "knife_skin", "") == self.cfg.skin_id):
            self.boost = 1.0
            self.boost_t = 0.0

    def reset(self):
        self.boost = 1.0
        self.boost_t = 0.0

    def _active(self, fighter):
        return (getattr(fighter, "gun_skin", "") == self.cfg.skin_id
                or getattr(fighter, "knife_skin", "") == self.cfg.skin_id)

    def on_action(self, fighter, action):
        """Ates / savurma / kill aninda emisyonu 2 katina cikarir."""
        if fighter is None or not self._active(fighter):
            return
        self.boost = self.cfg.boost_mult
        self.boost_t = self.cfg.boost_time

    def update(self, dt):
        if self.boost_t > 0.0:
            self.boost_t = max(0.0, self.boost_t - dt)
            k = self.boost_t / max(self.cfg.boost_time, 1e-5)
            self.boost = 1.0 + (self.cfg.boost_mult - 1.0) * k
        else:
            self.boost = 1.0

    def emission_boost(self, sid=None):
        if sid is not None and sid != self.cfg.skin_id:
            return 1.0
        return self.boost


PRIME = PrimeConfig()
APPLIER = WeaponSkinApplier(PRIME)
