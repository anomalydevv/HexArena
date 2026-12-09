# -*- coding: utf-8 -*-
"""Moduler oyun modu yoneticisi.

Desteklenen modlar:
  wave     : dalga / hayatta kalma + dinlenme ve yukseltme secimi
  combo    : kombo sayaci, carpan, skor ve en uzun zincir takibi
  practice : sinirsiz can, direncli kuklalar, tum silah/skin testi

Her mod Start -> Update -> OnEnemyDefeated/OnPlayerHit -> End dongusune
sahiptir. Disaridan model gerekmez; mevcut F sinifi ve kutu geometrisi
placeholder olarak kullanilir, gercek dusman sinifina kolayca baglanabilir.
"""
import math
import random

from pyray import *

import arena_builder
import knives
import skins
import world
from config import C, CYAN, GOLD, RED, SH, SW, cl
from fighter import F
from state import g
from ui import R, RL, ctxt, panel, rtxt, txt
from weapons import WEAPONS


def _apply_arena():
    arena_builder.ArenaBuilder().apply(world)
    g.map_name = world.MAP_NAME
    g.map_pick = -1


def _clear_fighters():
    g.FS[:] = [g.p] if g.p is not None else []
    g.spec = None


def _reset_player(hp=100.0, armor=50.0):
    p = g.p
    if p is None:
        return
    sx, sz = world.SPAWNS_ATK[0] if world.SPAWNS_ATK else (0.0, 0.0)
    p.team = 0
    p.owned = set(range(len(WEAPONS)))
    p.slots = [len(WEAPONS) - 1, 0]
    p.weapon = len(WEAPONS) - 1
    p.reset(sx, sz, p.weapon)
    p.hp = hp
    p.armor = armor
    p.alive = True
    p.knife_active = False
    p.spec = None
    p.res = [9999 for _ in WEAPONS]
    p.mag = [w.mag for w in WEAPONS]


def _base_setup():
    _apply_arena()
    _clear_fighters()
    g.bomb = None
    g.phase = "live"
    g.phase_t = 0.0
    g.round_t = 9999.0
    g.mode_choice_open = False
    g.mode_invuln = False
    g.mode_speed_mult = 1.0
    g.mode_dmg_mult = 1.0
    g.tracers = []
    g.parts = []
    g.drops = []
    g.kills_show = []
    g.round = 1
    g.atk_wins = 0
    g.dfn_wins = 0
    g.money = 9999
    _reset_player()


def _spawn_enemy(name, diff, x, z, dummy=False):
    f = F(name, C(255, 120, 100), False, 1)
    f.diff = diff
    f.dummy = dummy
    f.reset(x, z, 0)
    if dummy:
        f.hp = 1000.0
        f.alive = True
    else:
        from AI import bot_buy
        bot_buy(f)
    g.FS.append(f)
    return f


def _arena_spawn(index=0, jitter=2.0):
    pts = world.SPAWNS_DFN or [(25.0, 25.0)]
    x, z = pts[index % len(pts)]
    return (x + random.uniform(-jitter, jitter),
            z + random.uniform(-jitter, jitter))


# ---------------------------------------------------------------------------
#  Temel mod sinifi
# ---------------------------------------------------------------------------
class GameMode:
    key = "base"
    title = "MOD"

    def start(self):
        pass

    def update(self, dt):
        pass

    def on_enemy_defeated(self, victim, attacker):
        pass

    def on_player_hit(self, victim, dmg, attacker, head):
        pass

    def end(self):
        pass

    def draw_hud(self):
        pass


# ---------------------------------------------------------------------------
#  1) Dalga / Hayatta Kalma
# ---------------------------------------------------------------------------
class WaveMode(GameMode):
    key = "wave"
    title = "DALGA"

    def __init__(self):
        self.wave = 0
        self.enemies = []
        self.rest = 0.0
        self.respawn = 0.0
        self.kills = 0
        self.choices = []
        self.speed = 1.0
        self.dmg = 1.0
        self.max_hp = 100.0

    def start(self):
        _base_setup()
        self.wave = 0
        self.enemies = []
        self.rest = 0.0
        self.respawn = 0.0
        self.kills = 0
        self.speed = 1.0
        self.dmg = 1.0
        self.max_hp = 100.0
        g.mode_speed_mult = 1.0
        g.mode_dmg_mult = 1.0
        g.mode_max_hp = 100.0
        self.start_wave()

    def start_wave(self):
        self.wave += 1
        for f in list(g.FS):
            if f is not g.p:
                g.FS.remove(f)
        self.enemies = []
        count = min(10, 2 + self.wave)
        diff = min(4, 1 + self.wave // 2)
        for i in range(count):
            x, z = _arena_spawn(i + self.wave)
            self.enemies.append(_spawn_enemy("Dalga %d-%d" % (self.wave, i + 1),
                                             diff, x, z))
        g.phase = "live"
        g.phase_t = 0.0
        g.mode_choice_open = False
        self.rest = 0.0

    def _begin_rest(self):
        for f in list(g.FS):
            if f is not g.p:
                g.FS.remove(f)
        self.enemies = []
        self.rest = 6.0
        g.phase = "freeze"
        g.phase_t = 6.0
        g.mode_choice_open = True
        if g.p is not None:
            g.p.hp = min(self.max_hp, g.p.hp + 12.0)
        self._roll_choices()

    def _roll_choices(self):
        pool = [
            dict(name="HIZ +15%", desc="Hareket hizini kalici artirir.",
                 kind="speed"),
            dict(name="HASAR +20%", desc="Silah ve bicak hasarini artirir.",
                 kind="damage"),
            dict(name="CAN +25", desc="Maksimum cani ve zirhi yeniler.",
                 kind="health"),
            dict(name="ASIL ENERJI", desc="Ulti enerjisini +40 doldurur.",
                 kind="energy"),
        ]
        self.choices = random.sample(pool, 3)

    def _apply_choice(self, idx):
        if idx >= len(self.choices):
            return
        c = self.choices[idx]
        if c["kind"] == "speed":
            self.speed *= 1.15
        elif c["kind"] == "damage":
            self.dmg *= 1.20
        elif c["kind"] == "health":
            self.max_hp += 25.0
            g.mode_max_hp = self.max_hp
            if g.p is not None:
                g.p.hp = min(self.max_hp, g.p.hp + 60.0)
                g.p.armor = min(100.0, g.p.armor + 35.0)
        else:
            g.ult = min(100.0, g.ult + 40.0)
        g.mode_speed_mult = self.speed
        g.mode_dmg_mult = self.dmg
        g.mode_choice_open = False
        self.rest = 0.0
        g.phase = "live"

    def update(self, dt):
        p = g.p
        if p is None:
            return
        if not p.alive:
            if self.respawn <= 0.0:
                self.respawn = 2.5
            self.respawn -= dt
            if self.respawn <= 0.0:
                sx, sz = world.SPAWNS_ATK[0]
                p.reset(sx, sz, p.weapon)
                p.hp = self.max_hp
                p.armor = 50.0
                p.alive = True
                g.spec = None
            return
        if self.rest > 0.0:
            self.rest -= dt
            g.phase = "freeze"
            g.phase_t = max(0.0, self.rest)
            if is_key_pressed(KEY_F1):
                self._apply_choice(0)
                self.start_wave()
                return
            elif is_key_pressed(KEY_F2):
                self._apply_choice(1)
                self.start_wave()
                return
            elif is_key_pressed(KEY_F3):
                self._apply_choice(2)
                self.start_wave()
                return
            if self.rest <= 0.0:
                g.mode_choice_open = False
                g.phase = "live"
                self.start_wave()
            return
        g.phase = "live"
        alive = [e for e in self.enemies if e.alive]
        for e in alive:
            if g.p is not None:
                e.last = (g.p.x, g.p.z)
                e.lost_t = max(e.lost_t, 3.0)
        if not alive:
            self._begin_rest()

    def on_enemy_defeated(self, victim, attacker):
        if victim in self.enemies:
            self.kills += 1

    def draw_hud(self):
        x, y, w, h = SW / 2 - 210, 10, 420, 58
        panel(x, y, w, h)
        ctxt("DALGA %d" % self.wave, SW / 2, y + 4, 25, GOLD)
        ctxt("DUSMAN %d   |   HIZ x%.2f   HASAR x%.2f"
             % (sum(1 for e in self.enemies if e.alive), self.speed, self.dmg),
             SW / 2, y + 31, 15, CYAN)
        if self.rest > 0.0:
            ctxt("DALGA TEMIZ - YUKSELTME SEC (F1 / F2 / F3)",
                 SW / 2, 104, 24, GOLD)
            for i, c in enumerate(self.choices):
                bx = SW / 2 - 330 + i * 220
                by = 140
                R(bx, by, 200, 92, C(10, 14, 20, 230))
                RL(bx, by, 200, 92, GOLD if i == 0 else CYAN, 2)
                ctxt("F%d" % (i + 1), bx + 100, by + 8, 20, GOLD)
                ctxt(c["name"], bx + 100, by + 32, 19, C(255, 255, 255))
                txt(c["desc"][:32], bx + 12, by + 60, 11, C(190, 200, 210),
                    )
        if not g.p.alive:
            ctxt("YENIDEN DOGMA: %.1f" % max(0.0, self.respawn), SW / 2, SH / 2 + 90,
                 24, RED)


# ---------------------------------------------------------------------------
#  2) Kombo / Skor
# ---------------------------------------------------------------------------
class ComboRushMode(GameMode):
    key = "combo"
    title = "KOMBO RUSH"

    def __init__(self):
        self.combo = 0
        self.timer = 0.0
        self.chain = 0
        self.best_chain = 0
        self.score = 0
        self.best_score = 0
        self.dummies = []

    def start(self):
        _base_setup()
        self.combo = 0
        self.timer = 0.0
        self.chain = 0
        self.best_chain = 0
        self.score = 0
        self.best_score = 0
        self.dummies = []
        g.mode_invuln = True
        spots = ((8.0, 0.0), (-8.0, 0.0), (0.0, 8.0), (0.0, -8.0))
        for i, (x, z) in enumerate(spots):
            self.dummies.append(_spawn_enemy("Kukla %d" % (i + 1), 0, x, z, True))
        if g.p is not None:
            g.p.x, g.p.y, g.p.z = 0.0, 0.0, -13.0
            g.p.vx = g.p.vz = 0.0
            g.p.yaw = 0.0
        g.phase = "live"

    def update(self, dt):
        for d in self.dummies:
            d.alive = True
            d.hp = 1000.0
            d.armor = 0.0
        if self.timer > 0.0:
            self.timer = max(0.0, self.timer - dt)
            if self.timer <= 0.0:
                self.best_chain = max(self.best_chain, self.chain)
                self.chain = 0
                self.combo = 0
        self.best_score = max(self.best_score, self.score)
        if not g.p.alive:
            sx, sz = world.SPAWNS_ATK[0]
            g.p.reset(sx, sz, g.p.weapon)
            g.p.alive = True
            g.spec = None

    def on_player_hit(self, victim, dmg, attacker, head):
        if attacker is not g.p or not victim.alive:
            return
        self.combo += 1
        self.chain += 1
        self.timer = 2.5
        self.score += int(12 + self.combo * 2 + (12 if head else 0))
        self.best_chain = max(self.best_chain, self.chain)
        self.best_score = max(self.best_score, self.score)

    def draw_hud(self):
        x, y, w, h = SW / 2 - 220, 10, 440, 70
        panel(x, y, w, h)
        ctxt("KOMBO x%d" % max(1, self.combo), SW / 2, y + 2,
             32, GOLD if self.combo else CYAN)
        ctxt("SKOR %d   |   EN IYI %d   |   ZINCIR %d"
             % (self.score, self.best_score, self.best_chain),
             SW / 2, y + 36, 16, C(230, 235, 240))
        if self.timer > 0:
            R(SW / 2 - 180, y + h + 6, 360, 5, C(40, 40, 46))
            R(SW / 2 - 180, y + h + 6, 360 * (self.timer / 2.5), 5, GOLD)
        else:
            ctxt("KOMBO BITTI - VURMAYA DEVAM ET", SW / 2, y + h + 6, 14, CYAN)


# ---------------------------------------------------------------------------
#  3) Egitim / Sandbox
# ---------------------------------------------------------------------------
class PracticeMode(GameMode):
    key = "practice"
    title = "EGITIM"

    def __init__(self):
        self.dummies = []
        self.skin_i = 0
        self.kskin_i = 0
        self.knife_i = 0

    def start(self):
        _base_setup()
        self.dummies = []
        g.mode_invuln = True
        for i, (x, z) in enumerate(((9.0, 0.0), (-9.0, 0.0),
                                    (0.0, 9.0), (0.0, -9.0))):
            self.dummies.append(_spawn_enemy("Kukla %d" % (i + 1), 0, x, z, True))
        if g.p is not None:
            g.p.x, g.p.y, g.p.z = 0.0, 0.0, -13.0
            g.p.vx = g.p.vz = 0.0
            g.p.yaw = 0.0
        g.phase = "live"
        g.p.hp = 100.0
        g.p.armor = 100.0

    def update(self, dt):
        for d in self.dummies:
            d.alive = True
            d.hp = 1000.0
            d.armor = 0.0
        if g.p is not None:
            g.p.hp = 100.0
            g.p.armor = 100.0
            g.p.res = [9999 for _ in WEAPONS]
        # F5/F6/F7: silah kaplamasi, bicak kaplamasi ve bicak modeli testi.
        if is_key_pressed(KEY_F5) and g.p is not None:
            self.skin_i = (self.skin_i + 1) % len(skins.GUN_SKINS)
            g.p.gun_skin = skins.GUN_SKINS[self.skin_i].sid
        if is_key_pressed(KEY_F6) and g.p is not None:
            self.kskin_i = (self.kskin_i + 1) % len(skins.KNIFE_SKINS)
            g.p.knife_skin = skins.KNIFE_SKINS[self.kskin_i].sid
        if is_key_pressed(KEY_F7) and g.p is not None:
            self.knife_i = (self.knife_i + 1) % len(knives.KNIVES)
            g.p.knife = knives.KNIVES[self.knife_i].kid
        if not g.p.alive:
            sx, sz = world.SPAWNS_ATK[0]
            g.p.reset(sx, sz, g.p.weapon)
            g.p.alive = True
            g.spec = None

    def draw_hud(self):
        x, y, w, h = SW / 2 - 280, 10, 560, 58
        panel(x, y, w, h)
        ctxt("EGITIM MODU - SINIRSIZ CAN / KUKLALAR", SW / 2, y + 4, 21, GOLD)
        ctxt("F5: Silah skin   |   F6: Bicak skin   |   F7: Bicak model   |   1-2-3: Silah",
             SW / 2, y + 30, 14, CYAN)
        if g.p is not None:
            txt("SKIN: %s / %s" % (skins.gun_skin(g.p.gun_skin).name,
                                   skins.knife_skin(g.p.knife_skin).name),
                24, SH - 132, 14, C(230, 235, 240))


# ---------------------------------------------------------------------------
#  Yonetici
# ---------------------------------------------------------------------------
class GameModeManager:
    def __init__(self):
        self.modes = {
            "wave": WaveMode(),
            "combo": ComboRushMode(),
            "practice": PracticeMode(),
        }
        self.current = None

    def start(self, key):
        self.stop()
        if key not in self.modes:
            g.game_mode = "bomb"
            return False
        g.game_mode = key
        self.current = self.modes[key]
        g.mode_name = self.current.title
        self.current.start()
        return True

    def stop(self):
        if self.current is not None:
            self.current.end()
        self.current = None
        g.game_mode = "bomb"
        g.mode_name = ""
        g.mode_invuln = False
        g.mode_choice_open = False
        g.mode_speed_mult = 1.0
        g.mode_dmg_mult = 1.0
        g.mode_max_hp = 100.0
        g.mode_name = ""

    def update(self, dt):
        if self.current is not None and getattr(g, "game_mode", "bomb") != "bomb":
            self.current.update(dt)

    def on_enemy_defeated(self, victim, attacker):
        if self.current is not None:
            self.current.on_enemy_defeated(victim, attacker)

    def on_player_hit(self, victim, dmg, attacker, head):
        if self.current is not None:
            self.current.on_player_hit(victim, dmg, attacker, head)

    def draw_hud(self):
        if self.current is not None and getattr(g, "game_mode", "bomb") != "bomb":
            self.current.draw_hud()

    @property
    def title(self):
        return self.current.title if self.current is not None else ""


MANAGER = GameModeManager()


def start_session(key):
    """Menuden veya kisayoldan bir oyun modu baslatir."""
    import match
    MANAGER.stop()
    g.game_mode = key
    match.start_match()
    if key != "bomb":
        MANAGER.start(key)

