# -*- coding: utf-8 -*-
"""Oyunun tum calisma zamani durumu (tek global `g` nesnesi)."""


class NS:
    pass


g = NS()

# ekran / menu
g.state = "main"
g.paused = False
g.pause_confirm = ""
g.pause_confirm_prev = ""
g.alert = None
g.market = False
g.edit = -1
g.locked = False
g.skip_mouse = 0
g.back = "main"
g.shop_tab = 0
g.shop_scroll = 0.0
g.quit = False
g.cheat = False
g.cheat_guard = True   # sunucu: istemcilerin hile modunu kapatir
g.game_mode = "bomb"
g.net = {}   # LAN oturumu (netplay doldurur)
g.mode_name = ""
g.mode_choice_open = False
g.mode_invuln = False
g.mode_speed_mult = 1.0
g.mode_dmg_mult = 1.0
g.mode_max_hp = 100.0

# gizli hile paneli (yalnizca hile modu acikken calisir)
g.cheat_panel_open = False
g.cheat_esp = False
g.cheat_wallbang = False
g.cheat_noclip = False
g.cheat_freeze = False
g.cheat_invis = False
g.cheat_lowgrav = False
g.cheat_ult = False

# mac ayarlari
g.ally_bots = 4
g.enemy_bots = 5
g.diff = 2
g.mode = 0
g.target = 12
g.map_pick = -1
g.map_name = ""
g.names = ["Kuzgun", "Pars", "Tilki", "Bozkurt", "Ejder", "Firtina", "Golge", "Oyuncu",
           "Akrep", "Kartal", "Yilan", "Panter", "Bogaz"]

# dunya / oyuncular
g.FS = []
g.p = None
g.spec = None
g.cam = None
g.rt = None
g.vmrt = None
g.char = 0

# efektler
g.tracers = []
g.parts = []
g.drops = []
g.flower_fx = []
g.anomaly_fx = []
g.sakura_fx = []
g.prime_fx = []
g.dust_fx = []
g.feed = []
g.kills_show = []
g.hurt = g.hitm = g.hit_t = g.dig = 0.0
g.hit_from = (0, 0)
g.hitm_k = False
g.assist_t = 0.0
g.assist_name = ""
g.side_t = 0.0
g.hitstop = 0.0
g.cam_shake = 0.0

# magaza silah vitrini
g.previewrt = None
g.preview_weapon = 11
g.preview_skin = "none"
g.preview_kid = "knife"
g.preview_knife = "none"

# menu / kill hype efektleri
g.menu_t = 0.0
g.killfx = 0.0
g.killfx_k = 0.0
g.killfx_hs = False
g.killfx_kid = "knife"
g.killfx_wi = 0
g.killfx_knife = False
g.killfx_name = ""
g.streak = 0
g.streak_t = 0.0

# mac durumu
g.money = 0
g.ult = 0.0
g.ult_t = 0.0
g.ult_kind = ""
g.x_ready = True
g.x_cd = 0.0
g.v_cd = 0.0
g.c_cd = 0.0
g.soul_t = 0.0
g.soul_pos = (0, 0, 0)
g.wave_on = False
g.wave_t = 0.0
g.wave_hit = set()
g.phase = "freeze"
g.phase_t = 0
g.round_t = 60
g.round = 0
g.half = 0
g.site_plan = "A"
g.atk_wins = 0
g.dfn_wins = 0
g.loss_streak = [0, 0]
g.last_winner = None
g.round_reason = ""
g.cursor_dead = False

# bomba / mac sonu
g.bomb = None
g.explode_t = 0.0
g.explode_pos = (0, 0, 0)
g.match_rewarded = False
g.mvp = ""
g.souls_earned = 0
g.winner_team = None
