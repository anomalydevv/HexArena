# -*- coding: utf-8 -*-
"""Oyun dongusu ve baslatma (pencere, kaynaklar, ekran yonlendirmesi)."""
from pyray import *

import characters
import gamemodes
import hud
import icons
import menu
import netlobby
import netplay
import playerdata
import render
import skins
import ui
from config import C, SH, SW, cfg
from match import start_match, update_play
from state import g


def _start_mode(key):
    gamemodes.MANAGER.stop()
    g.game_mode = key
    start_match()
    if key != "bomb":
        gamemodes.MANAGER.start(key)


def _persist_cfg():
    playerdata.save_settings(dict(
        sens=float(cfg["sens"]), fov=float(cfg["fov"]),
        bob=bool(cfg["bob"]), sway=bool(cfg["sway"]),
        fx=bool(cfg["fx"]), fps=bool(cfg["fps"]),
        auto_update=bool(cfg.get("auto_update", True)),
        crosshair=int(cfg.get("crosshair", 2)) % 3))


def main():
    set_config_flags(FLAG_VSYNC_HINT)
    init_window(SW, SH, "HEX ARENA")
    set_target_fps(120)
    set_exit_key(0)
    render.init_gfx()
    try:
        icons.init()
    except Exception:
        pass
    try:
        skins.init_textures()
    except Exception:
        pass
    pd = playerdata.data()
    saved = playerdata.get_settings()

    def _num(key, lo, hi, default):
        try:
            return max(lo, min(hi, float(saved[key])))
        except (KeyError, TypeError, ValueError):
            return default

    cfg["sens"] = _num("sens", 0.3, 3.0, cfg["sens"])
    cfg["fov"] = _num("fov", 70.0, 110.0, cfg["fov"])
    for flag in ("bob", "sway", "fx", "fps", "auto_update"):
        if flag in saved:
            cfg[flag] = bool(saved[flag])
    try:
        cfg["crosshair"] = int(saved.get("crosshair", pd.get("crosshair", 2))) % 3
    except (TypeError, ValueError):
        cfg["crosshair"] = 2
    g.char = characters.index_of(pd.get("character", "hex"))
    g.preview_skin = pd.get("gun_skin", "none")
    g.preview_kid = pd.get("knife", "knife")
    g.preview_knife = pd.get("knife_skin", "none")
    g.quit = False

    prev_state = None
    while not window_should_close() and not g.quit:
        st = g.state
        if prev_state == "settings" and st != "settings":
            _persist_cfg()
        prev_state = st
        if is_key_pressed(KEY_F11) or (is_key_down(KEY_LEFT_ALT) and is_key_pressed(KEY_ENTER)):
            toggle_fullscreen()
        dt = min(get_frame_time(), 0.05)
        if st == "play" or (st == "settings" and netplay.in_net()):
            update_play(dt)
        elif st == "end":
            netplay.end_poll()
        netplay.tick_idle()
        want_lock = (g.state == "play" and not g.paused and not g.market
                     and not (g.cheat and getattr(g, "cheat_panel_open", False)))
        if want_lock != g.locked:
            if want_lock:
                disable_cursor()
                g.skip_mouse = 3
            else:
                enable_cursor()
            g.locked = want_lock
        render.render_scene()
        begin_drawing()
        clear_background(BLACK)
        render.draw_post()
        begin_mode_2d(render.ui_camera())
        if st == "main":
            menu.screen_main()
        elif st == "net":
            draw_rectangle(0, 0, SW, SH, C(0, 0, 0, 110))
            netlobby.screen_net()
        elif st == "modes":
            draw_rectangle(0, 0, SW, SH, C(0, 0, 0, 110))
            hud.screen_modes()
        elif st == "char":
            hud.screen_char()
        elif st == "setup":
            draw_rectangle(0, 0, SW, SH, C(0, 0, 0, 110))
            hud.screen_setup()
        elif st == "settings":
            draw_rectangle(0, 0, SW, SH, C(0, 0, 0, 110))
            hud.screen_settings()
        elif st == "shop":
            draw_rectangle(0, 0, SW, SH, C(0, 0, 0, 110))
            hud.screen_shop()
        elif st == "play":
            hud.hud()
            if is_key_down(KEY_TAB):
                hud.scoreboard()
            if g.market:
                hud.market_ui()
            elif g.paused:
                hud.pause_ui()
        elif st == "end":
            hud.screen_end()
        if getattr(g, "alert", None):
            hud.alert_ui()
        if st != "play":
            ui.cursor_glow()
        end_mode_2d()
        end_drawing()
        if st == "main":
            if is_key_pressed(KEY_F1):
                _start_mode("bomb")
            elif is_key_pressed(KEY_F2):
                _start_mode("wave")
            elif is_key_pressed(KEY_F3):
                _start_mode("combo")
            elif is_key_pressed(KEY_F4):
                _start_mode("practice")
        if g.state not in ("setup", "net") and g.edit != -1:
            g.edit = -1
    _persist_cfg()
    close_window()
