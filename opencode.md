# opencode.md

HEX ARENA: pyray (raylib) ile yazilmis, moduler yapida ozel macli bomba modu FPS oyunu.
Bu dosya projenin haritasidir. Her yeni dosya/modul eklendiginde veya bir
dosyanin gorevi degistiginde burasi **guncellenmek zorundadir**.

## Giris Noktasi

| Dosya | Gorev |
| --- | --- |
| `main.py` | Sadece giris noktasi. Hicbir oyun mantigi icermez; `app.main()` cagirir. |

## Cekirdek Moduller

| Dosya | Gorev |
| --- | --- |
| `app.py` | Pencereyi acar, font/playerdata/ayarlari yukler, ayar degisikliklerini `playerdata.save_settings` ile kaydeder, ana oyun dongusunu calistirir ve ekranlari yonlendirir; ana menude F1 Bomba / F2 Dalga / F3 Kombo / F4 Egitim kisayollariyla mod baslatir, hile paneli acikken imleci serbest birakir. |
| `config.py` | Ekran boyutu, renkler, `cl`/`lerpf`/`wrap` yardimcilari ve `cfg` ayar sozlugu (crosshair dahil). |
| `state.py` | Tum calisma zamani durumunu tutan tek global `g` nesnesi (LAN oturumu `net`, takim skorlari, bomba, efektler, cicek/anomaly/prime kill efektleri `flower_fx`/`anomaly_fx`/`prime_fx`, hitstop `hitstop`, kamera sarsintisi `cam_shake`, hile modu `cheat`, yere dusen silahlar, asist gostergesi, harita havuzu secimi: `map_pick`/`map_name`, yari/taraf: `half`/`side_t`, magaza sekmesi: `shop_tab`, magaza scroll: `shop_scroll`, ozel mac ayarlari: `ally_bots`/`enemy_bots`/`target`, `rt`/`vmrt` render texture'lari, magaza vitrini: `previewrt`/`preview_weapon`/`preview_skin`/`preview_kid`/`preview_knife`, oyun modu `game_mode`/`mode_*`, toprak tozu `dust_fx`, hile paneli bayraklari `cheat_*`). |
| `weapons.py` | 17 silahin tanimi (yeni: Yilan-6/Simsek tabanca, Sahin/Meteor nisanci, Ejder Tarayici LMG), isimleri, slot eslemesi ve 5 bot zorluk parametresi (Kolay..Imkansiz). |
| `modes.py` | Mac turu on ayarlari: Dereceli (12) ve Tam Gaz (5); tur hedefi ayrica 1-30 arasi ayarlanabilir. |
| `characters.py` | `Character`/`Skill` siniflari ve 5 karakter (HEX, ZEPHYR, NYX, TITAN, VOLT). X dalgalari karaktere ozel (Kasirga itme / Golge Ok dar menzil / Sismik Yumruk yakin radial / Zincir Carpma sekme); V dash varyantli (zephyr uzun / nyx ghost'lu / titan hasarli omuz / volt izli); C'de VOLT `overload` (4sn ates hizi); G'de VOLT `ult_storm` (glitch + aura reveal). |
| `world.py` | 84x84'luk, 180 derece simetrik 5 haritalik havuz (HEX Bolgesi, Sarnic, Kule, Liman, Cinlik): simetrik CSG duvarlar (orta serit garantili), tutarli callout'lar (Orta/Kuzey/Guney Koridor, A/B Baglanti; `Oda X-Y` yok), simetrik cover, izole waypoint budama + spawn/site yakin nokta garantisi. `select_map` ayni. |
| `csg.py` | Eksen hizali CSG: AABB kutu cikarma (`subtract`, `subtract_all`) ve kapi/pencere kesicileri. Harita duvarlari bu sistemle oyulur; lintel otomatik kalir. |
| `props.py` | Harita esyalari: sandik, varil, kolon, kum torbasi, terminal, boru, isik ve tabela; collide kutular + dekor kutulari uretir. |
| `physics.py` | Ray-cast, gorunurluk, carpisma itmesi ve yer cekimi fizigi; hile noclip'te oyuncu itmesini kapatir, dusuk yer cekimi modunu uygular. |
| `human.py` | Insan modeli (govde, kask, eklemli kol/bacak, elde silah), yurume/nisan animasyonu ve ragdoll olum pozu; olumde govde devrilir, uzuvlar savrulur ve ~2.6 sn sonra donar. `render` model referanslarini `set_models` ile verir. |
| `fighter.py` | `F` savasci sinifi (takim, bot ekonomisi, bomba tasiyici, bicak alanlari dahil). |
| `combat.py` | Ates, hasar, oldurme, killfeed ve alt kill gostergesi; asist takibi (hasar veren yardimcilar); dost atesi yok; bomba dusurme; olumde silah dusurme ve envanter sifirlama; bot oldurme odulu; hile modu acikken oyuncuya hasar islemez ve oyuncunun vurdugu her hedef tek atista olur; wallbang acikken mermiler duvarlari yok sayar; modlarda dummy/kill hook'lari; Bahar/Anomaly/Sakura/Prime skinli kill'lerde ilgili kill VFX'i; anomaly, sakura ve prime skinli ateste `shot_fx`; Prime'da ates/kill aninda emisyon boost'u. |
| `AI.py` | Takim bilincli bot AI: ekonomi/satin alma, A/B push, spike alma/kurma/defuse, hedef oncelik, nisan/strafe/burst, drop alma, AFK onleme; + eskort (tasiyiciya 5.5m geriden dagilma), retake disiplini (daginksa bekle, sure<8sn rush), savunma spike dusmusse kayma, yakin mesafe bicak bitirme (<2.4m `try_slash`). |
| `bomb.py` | Spike yerde baslar; botlar yakinda otomatik alir, oyuncu `F` ile alir; kurma/defuse, 30 saniyelik timer ve patlama durumu. |
| `knives.py` | 13 bicak 3B modeli (Taktik, Karambit, Kelebek, Talon, Kunai, Balta, Kuronami Katana, Ejder Kilici, RGX Blade, Sakura Hanci, Seker Istilasi Bicagi, Kaos Hanceri, Sampiyon Karambiti), dovus stilleri (`knife`/`sword`/`katana`/`axe`), kombo/agir saldiri profilleri, menteÅŸe etiketleri (`hA`/`hB`), yakin dovus ve yedek 2B ikonlar. |
| `KnivesAnim.py` | Bicak tutus/inceleme/slash animasyonlari; stile gore 1-2-3 kombo yaylari (knife yatay kesik+stab, sword genis/capraz/it is, katana akici/iai, axe savurma/tepe indirme), sag tik agir vuruslari (knife lunge stab, sword overhead cleave, katana iai, balta slam) + hitstop/sarsinti/knockback destekli FX izi, balta toss-catch, katana samuray cekisi, cift katana incelemesi, Ejder Kilici Y firlat/geri cek; her bicak icin farkli inspect salinimi, kelebek mentese, Void Tasi kirilma ve skin inspect VFX'leri; slash izine dis kenar/cekirdek rengi ve genislik parametresi. |
| `icons.py` | Silah/bicak modellerini ayri sahnede yandan cekip PNG kaydeder ve markete/kill gostergesine verir; PNG'leri Python ile okuyup bellekten yukler (Turkce karakterli yol sorunu) ve yedek 2B ikona dusebilir. |
| `weapon_icons.py` | Ikon uretilemezse kullanilan yedek 2B silah cizimleri. |
| `shaders.py` | Aydinlatma, post-process, Kizil Catlak kasirga (tornado), Seker (23) ve Kaos (24) kaplama modlari ve Asil/Prime (25) materyali; `skinBoost`/`skinPrimary`/`skinEmission`/`skinSpeed`/`skinStrength` uniformlari ile HDR emisyon ve enerji akisi. |
| `viewmodel.py` | Birinci sahis silah modeli geometrisi (17 silah (yeni 5 model dahil)) ve ates/inceleme parca etiketleri (`slide`/`bolt`/`pump`/`hammer`/`cyl`; revolver topu `cyl`). |
| `gunfx.py` | Kizil Catlak (crimson) silah incelemesi: tabanca/Kral-47/sniper parcalarini gecikmeli gercekci sokum duzeniyle ayirir, kendi eksenlerinde dondurur ve saf shader kasirga cizer (`init`/`break_mods`/`draw_tornado`). |
| `gunmods.py` | Secili silah kaplamasina gore govdeye eklenen geometriler: tiger penche, void bobin, neon ray, crimson diken, glacier kristal, aurora yuzgec, galaxy orbit, hextech plaka, obsidian magma, bloom yaprak ve anomaly boyut kanatlari; namlu uzatma ofseti. |
| `florafx.py` | Bahar Buyusu (bloom) kaplamasi: incelemede govdeyi saran prosedurel sarmasik/leaf/lotus buyumesi ve kill'de kurbanin etrafinda cicek tarlasi, savrulan yapraklar ve yukselen lotus (`draw_inspect`/`kill_burst`/`update`/`draw_world`). |
| `anomalyfx.py` | Anomaly Vandal kaplamasi: incelemede govde etrafinda mor glitch parcaciklari/boyut yariklari, ateste glitch izi ve namlu efekti, kill'de boyut kirilmasi (savrulan shard'lar, yarik sutunu, zemin halkasi) (`draw_inspect`/`shot_fx`/`draw_muzzle_fx`/`kill_burst`/`update`/`draw_world`). |
| `sakurafx.py` | Sakura Vandal kaplamasi: incelemede govde etrafinda savrulan pembe kiraz cicegi yapraklari, ateste pembe petal izi/namlu efekti, kill'de yukselen sakura firtinasi ve zemin halkasi (`draw_inspect`/`shot_fx`/`draw_muzzle_fx`/`kill_burst`/`update`/`draw_world`). |
| `dragonfx.py` | Ejder Nefesi kaplamasi: incelemede namludan cikan tam ejder ruhu (govde/kanat/kafa), ateste portakal namlu izi, kill'de kurbanin ustunde tam ejder + ates sutunu + ember yagmuru (`draw_inspect`/`shot_fx`/`draw_muzzle_fx`/`kill_burst`/`update`/`draw_world`). |
| `skins.py` | Silah/bicak kaplama tanimlari ve fiyatlari, parca renk paletleri, shader modu (0-22: tiger, void, neon, crimson, glacier, ember, aurora, galaxy, hextech, obsidian, frostbite, bloodmoon, cyberwave, bloom, anomaly, reaver, glitchpop, elderflame, petalstorm, thunder, soulfire, sakura, dragon), muzzle/tracer/impact renkleri, Python ile uretilen prosedurel magaza dokulari (`init_textures`/`draw_swatch`). |
| `render.py` | Fontu bellekten yukleme (Turkce yol sorunu), kameralar, harita temasi (`THEME`) ile sinir/site renkleri, harita/site/bomba cizimi, parlayan yere dusen silah isaretleri, sert govdeli silah/bicak viewmodel'i, kaplamaya gore ek geometri (`gunmods`), kaplama shader'i, Void silahlarda yogun partikullu inceleme firtinasi, Kizil Catlak silah incelemesinde parca ayristirma + shader kasirga, Bahar Buyusu incelemesinde sarmasik/lotus VFX'i, Anomaly Vandal incelemesinde glitch shard/boyut yariklari ve ozel namlu atesi, dunyada kill cicek tarlasi + anomaly boyut kirilmasi, dinamik iki kemikli kollar, ayri `vmrt` kompoziti, bicaga ozel slash yayi/iz ve zengin inceleme VFX'i, Void Tasi bicakta gruplu atom yorungesi/parcalanma, skinsiz bicakta hizlanan donus + uc dumani, spectate viewmodel'i, Asil/Prime boost uniformu + inspect/muzzle/bicak-ucu VFX'i, kamera sarsintisi, magaza silah/bicak vitrini (`draw_weapon_showcase`/`draw_knife_showcase`) ve post-process. |
| `menu.py` | Ana menu: editoryal/askeri minimal duzen, sol ray, dev tipografi, tek beyaz secim cubugu, topografya cizgileri, canli kelebek animasyonlari, "ÖZEL MODLAR" giris ogesi, sag altta isaretli "HILE MODU" kutusu (sinirsiz para/hiz/ucma/olumsuz) ve F1-F4 oyun modu kisayol ipucu. |
| `killfx.py` | Kill hype arayuzu: sagdan kayarak giren "ELIMINATED" banner'i, seri gostergesi ve her kill'de kucuk ekran efekti (kenar isigi, halka, seri yazisi); Bahar Buyusu kill'lerinde pembe tema ve `BAHAR ACTI`, Anomaly Vandal kill'lerinde mor tema ve `BOYUT KIRILDI`, Sakura Vandal kill'lerinde pembe tema ve `SAKURA FIRTINASI`, Asil Prime kill'lerinde altin-mor tema ve `ASIL HUKUM` etiketi. |
| `weaponskin.py` | Asil/Prime materyal sistemi: `PrimeConfig` (renk/emisyon hizi-siddeti, boost, iz genisligi) ve `WeaponSkinApplier` (tek tikla silah/bicak kaplamasi, atis-savurma-kill emisyon boost'u, 0.3 sn sonum). |
| `primefx.py` | Asil/Prime VFX: mor-altin geometrik muzzle flash, incelemede enerji cekirdegi/kristaller, bicak ucunda kristal parlamasi, kill'de gokten inen altin-mor isik sutunu + kristal patlamasi + zemin halkasi. |
| `gamemodes.py` | Moduler oyun modu yoneticisi: Dalga/Hayatta Kalma, Kombo Rush ve Egitim/Sandbox; Start/Update/OnEnemyDefeated/OnPlayerHit/End dongusu, placeholder F dusmanlari, dalga yukseltmeleri, kombo skoru ve kukla testi. |
| `arena_builder.py` | Prosedurel toprak arena ureticisi: zemin yamalari, dogal sinirlar, kaya/sutun/sandik siperleri, spawnlar, waypoint agi; `apply(world)` ile mevcut haritayi degistirir. |
| `dustfx.py` | Toprak zemin etkileri: yurume/kosma tozu ve agir balta slam bulutu; sadece Toprak Arena'da aktif. |
| `cheatpanel.py` | Hile modu gizli paneli (M): ESP, wallbang, noclip, bot dondurma, gorunmezlik, dusuk yer cekimi ve sinirsiz ulti secenekleri; duvar arkasi ESP cizimi. |
| `ui.py` | 2B UI: duz/editoryal askeri stil; beyaz sac teli cerceveler, tek asit vurgu, fare altinda beyaz parlama (`cursor_glow`), acili kose detaylari. Buton/slider/toggle/panel tum ekranlarda bu dili kullanir. |
| `match.py` | Ozel mac akisi: ayarlanabilir ally/enemy bot sayisi ve tur hedefi, 5 haritalik havuzdan harita secimi, bot becerilerinin takimlara dengeli/rastgele dagitimi, her 11 tamamlanan roundda taraf degisimi (`swap_sides`), roundlar, bomba kosullari, spike'in yerde baslamasi, karakter skilleri, magaza ekonomisi, botlarin tur basi satin almasi, oyuncunun `F` ile spike/yere dusen silahi almasi, kelebek cift menteï¿½Ye yay fiziï¿½Yi; inceleme kapanisinda hizli donus (`inspect_off`/`inspect_out`); `florafx.update`/`anomalyfx.update` ile cicek ve anomaly kill efektlerinin sonumlenmesi; `primefx.update` + `weaponskin.APPLIER.update`; bicak kombo penceresi sonumu (`combo_t`), agir vurusta `hitstop`/`cam_shake`, bicak stiline gore hareket hizi (`move_mult`); `game_mode != bomb` iken `gamemodes.MANAGER` guncellenir ve bomba/round akisi atlanir; hile modunda `M` gizli paneli acar, ESP/wallbang/noclip/bot dondurma/gorunmezlik/dusuk yer cekimi/sinirsiz ulti bayraklarini yonetir; hile modu acikken sinirsiz para (`g.money=999999`), 4x hareket hizi, SPACE/SHIFT ucus, sonsuz mermi + sekmessiz hizli ates, sifir bicak/yetenek beklemesi ve aimbot (en merkezdeki gorunur dusmanin kafasina kilit); olumde once takim arkadasini, yoksa dusmani izletir. |
| `treefx.py` | Cicek temali kill efekti: kurbanin ayaklarinda buyuyen sakura agaci (govde, dallar, pembe tac, savrulan yapraklar, zemin halkasi); `kill_tree`/`update`/`draw_world`. |
| `hud.py` | HUD, bomba/spike uyarisi ve yerden alma ipucu, kill gostergesi, crosshair stilleri, asist gostergesi ve skor tablosu, yere dusen silah alma ipucu, taraf/yari gostergesi, 3 slotlu ikonlu market (17 silah kompakt izgara), sekmeli magaza (bicak/silah kaplamasi/bicak kaplamasi; 13 bicak izgara), silah/bicak kaplamasi vitrini (donen 3D model, hover onizleme), kalici ayarlar, mod HUD'lari (dalga/kombo/egitim), ÖZEL MODLAR secim ekrani (Dalga/Kombo/Egitim/Bomba), hile paneli (M) ve duvar arkasi ESP, spectate edilen oyuncunun crosshair/scope'u ve menuler; ozel mac kurulum ekrani (bot sayilari, tur slider'i, 5 zorluk, 5 haritalik havuz secimi). |
| `playerdata.py` | `playerdata.json` kalici verisi: souls, MVP, karakter, bicak, silah/bicak kaplama sahipligi ve secimi, crosshair ve kalici ayarlar (`settings`: sens, fov, bob, sway, fx, fps). |
| `playerdata.json` | Oyuncunun kayitli verisi (souls, matches, mvps, secimler, ayarlar). |
| `netplay.py` | LAN cok oyunculu cekirdek (stdlib TCP + satir JSON): host-otoriter simulasyon; host tum botlari/bomba/roundu isletir, clientlar kendi hareketini yerel oynatir. `SEATS=10` koltuk (2x5), host + en fazla 9 arkadas; her savasci sabit `uid` ile eslesir (host 0, arkadaslar 1..N, botlar negatif). 10Hz/30Hz snapshot (`_pack_fighters`/`_pack_bomb`, uid + bomb cu/du), per-client olay kuyrugu, atis/bicak/bomba/skill/ulti, satin alma + mermi senkronu, tekrar oyna (`launch_match`/`end_again`/`host_welcome`). Koltuk botlari (`seat_toggle_bot`, `_fill_seats`), otomatik takim doldurma (takim dolunca karsi takim), bos koltuklarin mac basinda botla tamamlanmasi. Port otomatik onarimi: dolu/bozuk portta 7777..7796 taramasi, istemcide otomatik port denemesi ve `netplay.log` ayrintili gunluk. |
| `netdiag.py` | LAN hata kodu katalogu (NET-001..NET-201) ve teshis yardimcilari: soket istisnasini koda esler (`classify`), en aciklayici kodu secer (`pick_error`), kullanici dostu baslik/sebep/cozum uretir, ayrintili log satirlari ve yerel IP/ortam bilgisi verir. |
| `netlobby.py` | "Birlikte Oyna" lobisi: SUNUCU OL / KATIL sekmeleri, PORT ve IP girisi, kaydirilabilir (tekerlek + kaydirma cubugu) mac ayarlari (zorluk, tur hedefi, harita), 2x5 = 10 dikdortgen koltuk: insan koltugunda isim, bos koltukta `+ BOT`, bot koltugunda `BOT / KALDIR`; bos koltuklar mac basinda otomatik dolar, arkadaslar takim dolunca karsi takima atanir. Ust panelde profil/skin ozeti, port notu ve netplay.log ipucu. |
| `assets/fonts/` | Projeyle gelen font (Rajdhani); her bilgisayarda calisir. |
| `assets/icons/` | `icons.py` tarafindan uretilen 3B silah/bicak fotograflari (PNG). |
| `requirements.txt` | Gerekli Python paketi (`raylib`). |
| `run.bat` / `run.sh` | Tek tiklamayla baslatici: Python'u bulur, `raylib` eksikse kurar, `main.py` calistirir (okul/paylasim bilgisayarlari icin). |
| `slenderman/main.py` | Bagimsiz PS1-tarzi Slenderman oyunu: 8 kagit, pil/kulube gunlugu/kamp-atesi/araba-bagaji etkilesimi, korkuyla cogalan dokunacli parlayan slender modeli, ateste guvenli alan. |
| `opencode-tasinabilir/` | Adminsiz portable opencode paketi: `run.bat` (indir+baslat), `kur.ps1`, `coz.bat`/`coz.ps1` (parolayla `apikey.enc` cozer, parola repoda yok), sade `opencode.json`, `AGENTS.md`, `skills/`. |

## Bagimlilik Yonu

`main.py -> app.py -> {characters, gamemodes, render, hud, match, icons, menu, netlobby, netplay}`
`netlobby.py -> {characters, gamemodes, knives, netplay, playerdata, skins, ui, world}`
`netplay.py -> {playerdata, state}` (mac fonksiyonlarini gec import eder: `match`, `combat`, `bomb`, `knives`, `weapons`, `config`)
`match.py -> {AI, bomb, combat, characters, gamemodes, primefx, weaponskin, dustfx, dragonfx, knives, netplay, playerdata, physics, treefx, world}`
`bomb.py -> world` (A/B site koordinatlari harita havuzundan gelir)
`world.py -> {csg, props}`
`combat.py -> {anomalyfx, bomb, dragonfx, florafx, gamemodes, netplay, primefx, weaponskin, sakurafx, treefx, skins, fighter, physics, state, weapons}`
`render.py -> {anomalyfx, primefx, weaponskin, dustfx, dragonfx, human, world, viewmodel, shaders, characters, bomb, knives, KnivesAnim, skins, gunfx, gunmods, florafx, sakurafx, treefx, ui}`
`human.py -> {config, state}` (model referanslari `set_models` ile enjekte edilir)
`hud.py -> {characters, bomb, cheatpanel, gamemodes, knives, icons, killfx, netplay, playerdata, modes, ui}`
`killfx.py -> {icons, primefx, ui}`
`knives.py -> {weaponskin, dustfx}`
`gamemodes.py -> {arena_builder, world, fighter, weapons, skins, knives, ui}`
`arena_builder.py -> {config, world}`
`dustfx.py -> {state, config}`
`cheatpanel.py -> {state, ui, config}`
`menu.py -> {characters, knives, playerdata, skins, ui}`
`icons.py -> {weapons, viewmodel, knives, shaders, config}`

Not: Kontroller `WASD`, `1` ana silah, `2` tabanca, `3` bicak, `Y` incele, `H` cift katana modu, `E` bomba, `F` spike veya yere dusen silahi al, `B` market (sadece tur basi 5 sn); scroll slot degistirir. Bicakta sol tik stile gore 1-2-3 kombo (knife yatay kesik+stab, sword genis/capraz/itis, katana akici capraz/iai, axe savurma+tepe indirme), sag tik agir vurus (knife lunge stab, sword overhead cleave, katana iai, balta slam; knockback/stun/hitstop + FX izi). Bicak hareket hizinda ceza yoktur; sword/katana cok hafif, balta belirgin daha agirdir. Katana secilince samuray cekisi, balta secilince havaya atip donerek yakalama animasyonu oynar. Ozel macta ally/enemy bot sayisi 0-4/0-5, tur hedefi 1-30, zorluk ve 5 haritalik havuzdan harita (veya rastgele) secilebilir; her 11 tamamlanan roundda taraflar degisir, bot sayisi 0 olan takimda eleme roundu kapatilir. Ana menude `ÖZEL MODLAR` seceneginden Dalga/Kombo/Egitim/Bomba baslatilir; `F1` Bomba, `F2` Dalga, `F3` Kombo, `F4` Egitim kisayollari da calisir. Hile modunda `M` gizli paneli acar; ESP, Wallbang, Noclip, Bot Dondur, Gorunmezlik, Dusuk Yercekimi ve Sinirsiz Ulti secenekleri canli calisir.

Dongusel import yasaktir. Yeni bir modul eklerken bu yonu koru.

## Viewmodel Sabitleri (test edilmis)

Silah/bicak viewmodel'i sert govde olarak doner; asagidaki degerler ekran
goruntusu testleriyle sabitlendi. Degistirirken tekrar test edin.

- Silah inspect `_GUN_INSPECT` = (spd, yaw, pitch, roll, dist, scale):
  - 0 Tabanca `(1.55, 1.10, 0.22, 0.26, 0.62, 1.00)`
  - 1 Revolver `(1.15, 1.05, 0.20, 0.30, 0.66, 1.00)`
  - 2 Pompali `(1.00, 0.95, 0.18, 0.22, 0.88, 0.92)`
  - 3 Tufek `(0.95, 0.90, 0.20, 0.25, 0.92, 0.92)`
  - 4 Nisanci `(0.65, 0.80, 0.16, 0.20, 1.12, 0.88)`
  - 5 Piyade `(0.90, 0.90, 0.18, 0.24, 0.92, 0.92)`
  - 6 .50 Tabanca `(1.65, 1.15, 0.24, 0.28, 0.72, 1.00)`
  - 7 LMG `(0.60, 0.75, 0.15, 0.18, 1.02, 0.90)`
- Bicak rig (hold pos/scale/pivot/hand; inspect pos/iscale):
  - knife `(-0.30,-0.09,0.62) 0.55 (0,-0.010,-0.130) 0.18` / `(-0.14,-0.03,0.84) 0.62`
  - karambit `(-0.24,-0.04,0.58) 0.52 (0,-0.030,-0.370) 0.30` / `(-0.08,0.02,0.80) 0.55`
    (index finger ring icinden gecer)
  - butterfly `(-0.30,-0.09,0.62) 0.55 (0,-0.005,0.030) 0.16` / `(-0.14,-0.08,0.78) 0.70`
  - talon `(-0.29,-0.08,0.60) 0.54 (0,-0.020,-0.140) 0.18` / `(-0.12,-0.02,0.82) 0.66`
  - kunai `(-0.30,-0.09,0.62) 0.55 (0,-0.010,-0.120) 0.16` / `(-0.14,-0.04,0.84) 0.66`
  - axe `(-0.28,-0.10,0.60) 0.48 (0,-0.010,-0.160) 0.18` / `(-0.16,-0.10,0.92) 0.60`
  - katana `(-0.26,-0.10,0.64) 0.44 (0,-0.010,-0.200) 0.22` / `(-0.08,0.03,0.90) 0.48`
  - rgx `(-0.30,-0.09,0.62) 0.55 (0,-0.010,-0.120) 0.16` / `(-0.14,-0.04,0.84) 0.64`
  - petal `(-0.30,-0.09,0.62) 0.55 (0,-0.010,-0.130) 0.17` / `(-0.14,-0.04,0.84) 0.64`
- Bicak tutusu Valorant referansiyla `knife_base` icinde verilir:
  `Rz(tilt) * Rx(pitch) * Rz(twist)`; `_HOLD` her bicak icin (tilt, pitch, twist)
  tutar. Bicak dikeye yakin, genis yuzu kameraya donuk, el sag altta; uc yukari
  ve hafifce ekranin soluna bakar (Valorant Luxe Knife idle pozuna benzer).
  Karambit kendi halka/parmak tutusunu korur; ayri ters-tutus dondurmesi yoktur.
- Revolver inceleme: `cyl` etiketli top 2.6sn dongude disari acilir, ~20 rad
  hizli doner, kapanir (`render._revolver_cyl`); derinlik testi acik kalir.
- Kelebek menteÅŸe yayi: k=220, damping=16, clamp `-0.18..1.45`; iki kanat
  ayri yaylarla (`hinge_a`/`hinge_b`) sirayla acilip kapanir. Incelemede
  `inspect_t % 3.6` icinde 14 adimli koreografi (tek kanat fiskeleri, cift
  kanat acilimi, hizli cirpinti, toparlanma) ve 26/31 Hz mikro cirpinti uygulanir.
- Bicak slash: `_knife_slash_A` bicaga ozel 3B yay (knife chop, karambit genis
  kavis, butterfly flip); `_slash_offset` govdeyi ekranda kaydirir, 3 ornekli
  hayalet iz cizilir.
- Agir vurus (sag tik): `HEAVY_DUR` (katana 1.00 sn, cift katana X 0.85 sn, balta 1.15 sn; diger bicaklar 0.50-0.62 sn). Stile gore `heavy_pose`: knife lunge stab, sword overhead cleave, katana iai, balta slam; vurusta `hitstop`/`cam_shake`, balta ve agir vuruslarda knockback/stun, `draw_heavy_trail` kalin
  renkli serit + sicak cekirdek + kivilcim, `heavy_ghosts` 3 hayalet;
  katana sirasinda sol el de tutusu kavrar (`heavy_support_k`).
- Balta almasi: `start_equip`/`axe_equip_transform` ile secilince balta havaya
  firlar, iki tam tur doner ve elin icine geri duser (1.05 sn).
- Katana cekisi: `start_equip` secilince `katana_draw_pose` ile kilic kalcadan
  yukari-sola samuray cekisiyle cikar (0.95 sn), `draw_katana_draw_trail` isik
  yayi birakir.
- Cift katana (H): ikinci katana sol ele samuray cekisiyle gelir; sol/sag tik
  X kesisi atar (iki yonlu pembe iz + hayaletler). `draw_two_hand_fx` iki
  bicak boyunca enerji/kivilcim cizer. Tek katanada sag tik agir vurusu
  destek eli kullanir.
- Agac kill FX: `treefx.kill_tree` yalnizca Sakura Firtinasi bicagi / Sakura
  Vandal kill'lerinde kurbanin ayaklarinda buyuyen sakura agaci olusturur;
  ayni kill'lerde sakura petalleri ve `SIR CICEGI ACTI` banner'i oynar.
- Viewmodel isigi (LIT `vm=1`): L `(0.32,0.58,-0.75)`, ambient x1.25,
  diff x0.68, spec x0.55, fog x0.15.

## Kaplamalar ve Inceleme VFX

- Kaplamalar `skins.py` icinde tanimlidir; silah secimi global `gun_skin`,
  bicak secimi global `knife_skin` alanlarinda tutulur. Void Seti tum silahlara
  uygulanir; hasar formulu degismez.
- Magazada `BICAKLAR`, `SILAH KAPLAMALARI`, `BICAK KAPLAMALARI` sekmeleri vardir;
  kaplama kartlari Python ile uretilen prosedurel dokuyu (`skins.draw_swatch`)
  gosterir. Doku uretimi `app.main` icinde `skins.init_textures()` ile yapilir.
  `SILAH KAPLAMALARI` sekmesinde ustte canli 3D vitrin
  (`render.draw_weapon_showcase`) bulunur; karta hover kaplamayi aninda
  silahta uygular, `<`/`>` ile 17 silah arasinda gezilir.
  `BICAK KAPLAMALARI` sekmesinde ayni duzen `draw_knife_showcase` ile
  calisir; `<`/`>` 10 bicak modelini gezer, karta hover kaplamayi bicakta
  gosterir.
- `Y` incelemesi yumusak girer; kapatinca `inspect_out` ile 0.22 sn hizli
  geri doner. Ates, reload, silah degistirme ve spike islemleri incelemeyi kapatir.
- Firtina efekti **yalnizca Void Seti + silah viewmodel'i** icin calisir.
  Silah parcalari dagilmaz veya donmez; govde kaplama rengini korur. 92 helix
  partikulu, 28 namlu parcasi ve 18 isik izi additive olarak cizilir.
- **Kizil Catlak silah incelemesi**: Tabanca (0), Kral-47 (5) ve sniper (4)
  uzerinde `Y` incelemesinde govde parcalari gecikmeli olarak ayrisir
  (`gunfx.break_mods`), kendi eksenlerinde yavasca doner ve gercekci bir sokum
  duzeniyle dagilir. Etraflarinda `shaders.py` icindeki `FS_TORNADO` ile
  cizilen uc katmanli saf shader kasirga doner (`gunfx.draw_tornado`); parcacik
  kutusu yoktur. Ayni animasyon seti uc silahta da calisir; diger kaplamalarda
  inceleme mevcut govde animasyonuyla kalir.
- **Anomaly Vandal kaplamasi**: Valorant Divergence (Anomaly) esintili siyah-beyaz
  govde ve mor glitch yariklari (`skinMode=15`, `skins.py`). `Y` incelemesinde
  `anomalyfx.draw_inspect` govde etrafinda donen kirik shard'lar, boyut yariklari
  ve mor parlamalar cizer. Ateste `anomalyfx.draw_muzzle_fx` mor/beyaz glitch
  namlu efekti verir, mermi izleri mor; kill'de `anomalyfx.kill_burst` kurbanin
  etrafinda shard patlamasi, yukselen yarik sutunu ve zemin halkasi olusturur.
  Kill banner'i mor `BOYUT KIRILDI` temasiyla cizilir.
- **Sakura Vandal kaplamasi**: pembe sakura petal dokusu (`skinMode=22`) ve
  `gunmods` petal govde eklentileri. `Y` incelemesinde `sakurafx.draw_inspect`
  silahin etrafinda savrulan kiraz cicegi yapraklari cizer; ateste pembe petal
  izi, kill'de yukselen sakura firtinasi ve zemin halkasi olusturur. Kill
  banner'i `SAKURA FIRTINASI` temasiyla cizilir.
- **Kaplama sekli**: `gunmods.extra_parts` secili silah kaplamasina gore govdeye
  ek geometri ekler (anomaly kanatlari, void bobinleri, crystal/fin/plate
  varyantlari); namlu ofseti de kaplamaya gore kayar. Boylece skin degisince
  silah silueti de degisir.
- **Yeni bicaklar**: Talon (penche), Kunai (hizli) ve Valorant Baltasi
  (agir vurus). Her biri kendi 3B modeli, ikonu, slash yayi ve inspect
  salinimina sahiptir; balta incelemede agir tam tur atar, kunai hizli doner.
- **Yeni bicak kaplamalari**: Reaver (mor ruh VFX), Glitchpop (magenta-cyan
  piksel kirilmasi), Elderflame (kor ejder alevi), Sakura Firtinasi (savrulan
  pembe petaller), Yildirim Kesisi (mavi elektrik arklari) ve Ruh Atesi (kor
  alevler). Bunlar `skinMode=16..21` ile 3B yuzey deseni ve kendi hareketli
  inspect parcaciklarini kullanir.
- **Yeni bicaklar**: Kuronami Katana (uzun kavisli), RGX Blade (acili teknoloji)
  ve Sakura Hanci (petal hanci). Her birinin kendi modeli, ikonu, slash yayi ve
  inspect salinimi vardir.
- **Ejder Nefesi kaplamasi**: `dragon` silah kaplamasi, ejder pulu shader'i
  (mode 18). `Y` incelemesinde `dragonfx.draw_inspect` alevli ejder kanatlari ve
  kor damarlari cizer; ateste turuncu namlu/iz, kill'de kurbanin ustunde ejder
  kafasi + ates sutunu olusur, kill banner'i `EJDER UYANDI` olur.
- **Bahar Buyusu (bloom) kaplamasi**: prosedurel yesil-pembe cicek dokusu
  (`skinMode=14`, fresnel pembe emissive) tum silahlara uygulanir. `Y`
  incelemesinde `florafx.draw_inspect` govde boyunca 4 sarmasik buyutur,
  yapraklar acar; dallarin ucunda tomurcuklar patlayip lotuslara donusur ve
  govdenin ustunde buyuk bir cicek acar. Altin sari cekirdek, polen isiklari ve
  suzulen yapraklar eklidir. Kill'de `florafx.kill_burst` kurbanin ayaklarina
  cicek tarlasi serper, sarmasiktan yukselen lotus ve savrulan yapraklar
  olusturur; kill banner'i pembe `BAHAR ACTI` temasiyla cizilir.
- Bicak incelemesinde parca firtinasi yoktur; bicak govdesi butun kalir. Karambit
  (ozellikle Void Tasi) 54 parcaya kadar orbit spark, kelebek 30, diger bicaklar
  22 parcaya kadar VFX kullanir; isik izleri ve merkez parlamasi eklenir.
- **Void Tasi bicak**: `group_shatter` once `_connected_groups` ile temas eden
  parcalari birlestirir (AABB komsuluk), sonra govde boyunca 4 kirilma hattinda
  4-6 buyuk gruba ayirir; tek tek toz olmaz, bagli parcalar birlikte hareket eder.
  Her grup elin ustunde atomik yorungede doner (`draw_atom_trails` elektron/proton
  izleri ve parlamalar cizer), `draw_void_shatter_fx` mor hacimsel sis, yukselen
  kor parcaciklari ve isik huzmeleri ekler; yuzey shader'inda `skinMode=2` icin
  nabiz atan fresnel emissive isik vardir.
- **Skinsiz bicaklar**: `Y` incelemesinde `spin_state` ile donus yavasca baslar
  ve ~2.4 sn'de tam hiza cikar; hiz %50'yi gecince `draw_tip_smoke` bicak ucundan
  bicagin renginde duman ve isik cekirdegi cikarir.
- Magaza gridlerinde tekerlek ile satir bazli scroll vardir (`g.shop_scroll`);
  sagda konum cubugu cizilir, sekmeler arasi geciste sifirlanir.
- **Asil/Prime kaplamasi**: `prime` silah ve bicak kaplamasi (`skinMode=25`, `weaponskin.PRIME` config). Inci beyazi govde, kraliyet altini cerceve ve mor enerji cekirdegi; ates/savurma/kill aninda `skinBoost` 2x olur ve 0.3 sn'de soner. `primefx` muzzle, inspect, bicak-ucu ve kill VFX'lerini cizer; kill'de gokten inen altin-mor isik sutunu, kristal patlamasi ve `ASIL HUKUM` banner'i vardir.
- **Yeni bicaklar**: Seker Istilasi Bicagi (kanca sapli seker kamisi), Kaos Hanceri (kemik sapli parcali bicak) ve Sampiyon Karambiti (mavi-altin halka sap). `knives.py` icinde `knife`/`sword`/`katana`/`axe` dovus stilleri ve 1-2-3 kombo/agir saldiri profilleri tanimlidir; hitbox, lunge, knockback, stun ve hitstop degerleri stile gore uygulanir.
- Silah kaplama shader'i (`skinMode`/`skinA`/`skinB`/`time`) govdeye palet deseni
  verir; her kaplamanin kendi modu (0-22) ve paleti vardir. Void Seti
  namlu/tracer/impact efektlerini cyan yapar; Bahar Buyusu bunlari pembeye
  cevirir.
- Kill heyecani (sessiz, ses yok): `killfx.py` sagdan kayan `ELIMINATED` banner'i, kalin cift katman kenar, cift halka, zoomlu `xN`/KAFA VURUSU/BICAKLA ALDIN/DEVAM ET yazilari; ulti sirasinda dusmanlarda depth-testli simetrik kirmizi glow (`render._draw_enemy_aura`: 3 halka + cift ku re; duvar arkasi sizmaz, kutu/wire yok); fullscreen `update_view` tam piksel + `play_camera` gercek aspect + letterbox siyahlama ile kayma onlenir.

## Harita, Esyalar ve Karakter

- Duvarlar `wall_x`/`wall_z` icinde once dolu kutu olarak kurulur; kapi ve bazi
  pencereler `csg.subtract` ile oyulur. Boylece kapi ustlerinde gercek lintel
  kalir, duvar parcalari arasinda seam olusmaz.
- Odalarda `props.py` ile sandik kumesi, varil, kum torbasi, kolon, terminal,
  boru, isik ve tabela uretilir; collide olanlar `BOX`, dekor olanlar `DECOR`
  listesine gider ve `render.draw_env` ikisini de cizer.
- Zemin derz izgarasi ve vurgu seritleri render tarafinda cizilir; yuzeylerde
  `pattern` prosedurel malzeme shader'i calisir.
- Insan modeli `human.py`: pelvis/gogus/kask, eklemli kol-bacak, elde silah.
  Canliyken yurume, kosma, nisan ve sallanma animasyonu; olumde ragdoll: govde
  secilen eksende devrilir, uzuvlar sonumlu savrulur, 2.6 sn sonra donar.
- Bicak elde tutusu: palm hizada, dort parmak iki eklemli, bas parmak kavrar;
  karambitte index parmak ringin icinden gecer, kalan parmaklar sapi sarar.

## Ozel Mac

- `hud.screen_setup`: ally bot `0-4`, enemy bot `0-5`, tur hedefi `1-30`
  slider'i, 5 zorluk (Kolay, Orta, Zor, Acimasiz, Imkansiz) ve 5 haritalik
  havuz secimi (Rastgele + HEX/Sarnic/Kule).
- `match.start_match` bu degerleri kullanir; `g.target` artik mode tarafindan
  ezilmez. Mode butonlari sadece hazir hedef degeri atar.
- Harita havuzu: secim yoksa mac basinda 3 haritadan biri rastgele yuklenir;
  `world.select_map` geometri, A/B siteleri, spawnlar, yol agi ve renk temasini
  yerinde gunceller (`BOX`/`SITES`/`WPS` referanslari korunur).
- Her 11 tamamlanan rounddan sonra `match.swap_sides` calisir: tum savascilarin
  takim/taraf etiketleri, saldiri/savunma skorlari ve bot/world renkleri
  yer degistirir. `g.round` kazanana bakmadan her round basinda artar; varsayilan
  Dereceli hedefi 12 oldugu icin taraf degisimi mac icinde garanti edilir.
- Spike her round saldiran spawn'inda yerde baslar. Botlar yakina gelince
  otomatik alir; oyuncu `F` ile alir. Bomba tasiyicisi olunce spike yine yere
  duser ve en yakin saldiran bot onu almaya gider.
- Harita temasi: her haritanin kendi zemin/duvar/kapak renkleri ve `THEME`
  vurgu rengi vardir; sinir cizgileri ve site isaretleri harita ile degisir.
- Bot becerileri secilen zorluga gore uretilip takimlara dengeli dagitilir;
  en iyi bot her mac rastgele bir takima dusebilir, boylece oyuncu takimi
  otomatik ustun olmaz.
- Asist: bir dusmani yaralayan ayni takim oyuncusu kill'i almazsa asist alir;
  skor tablosunda/bitis ekraninda gorunur, oyuncu asistinde +100 para gelir.
- Yere dusen silahlar fiyat sinifina gore parlar; oyuncu `F`, botlar yakinlik
  ve istek (`greed`) ile alabilir.
- Bot silah zekasi: `bot_buy` rol (sniper/entry/rifle), takim sniper sayisi ve
  zirh butcesine gore satin alir; `_weapon_score`/`_switch_weapon` mesafeye,
  mermiye ve silah tipine gore sahip olunan en iyi silaha gecirir; `_pickup`
  sadece anlamli yukseltme veya mermi doldurma icin yerdeki silahi alir.
- Hedefsiz ve hareketsiz kalan botlar kisa yan hareket/etrafi tarama yapar;
  takilma algilanirsa yol sifirlanip daha uzun kurtarma manevrasi uygulanir.
- Bot sayisi `0` olan takimda eleme roundu kapatilir; boylece dusmansiz
  custom macta round aninda bitmez.
- Oyuncu olunce `spectate_targets` once canli takim arkadasini, yoksa canli
  dusmani izletir; `g.spec` asla bos kamerada kilitli kalmaz.
- `icons.py` PNG'leri Python ile okuyup `load_image_from_memory` ile yukler;
  `render.py` de Rajdhani fontunu ayni sekilde bellekten yukler; boylece
  Turkce karakterli proje yolu raylib'in `fopen` hatasina takilmaz.

## Birlikte Oyna (LAN)

- Ana menude `BIRLIKTE OYNA`: ayni LAN'daki host + en fazla 9 arkadas (10 koltuk, 2x5 takim) birlikte oynar; bos koltuklar botla dolar.
  Host `SUNUCU OL` ile port acar (varsayilan 7777), arkadas `KATIL` ile
  host'un IP:PORT adresine baglanir. Baglanti gelince mac otomatik baslamaz;
  host lobide arkadasini bekler, takimini secer ve `MACI BASLAT` ile baslatir.
- Koltuklar: lobide 10 dikdortgen kutu (TAKIM 1/TAKIM 2, 5+5). Insan
  koltugunda oyuncu adi gorunur ve bot secenegi cikmaz; bos koltuga
  tiklayinca `BOT` konur, bot koltuguna tiklayinca kaldirilir. Arkadas
  baglaninca bos koltuga otomatik oturur; tercih edilen takim dolduysa
  karsi takima atanir. Mac baslarken kalan bos koltuklar `BOT` ile
  tamamlanir; roster `match.start_match(roster=..., local_uid=...)` ile
  kurulur ve oyuncular sabit `uid` ile eslesir.
- Lobi sag paneli kaydirilabilir (fare tekerlegi + kaydirma cubugu); mac
  ayarlari (bot sayilari, zorluk, tur hedefi, 5 harita) icerik olarak kayar,
  baslat/iptal dugmeleri sabit alt cubukta kalir. Gizli alanlar scissor ve
  UI clip ile kirpilir, boylece ust uste binme olmaz.
- Mimari host-otoriterdir: host botlari, bombayi, roundu, satti almayi ve
  hasar cozumlemesini isletir; client kendi hareketini yerel oynatir.
  Client'in atis/bicak/bomba/skill/ulti (G), zirh-silah satin alma, mermi
  durumu ve yere dusen silah alma istekleri host'a olay olarak gider; host
  30 Hz snapshot ve olaylarla oyuncularin can/zirh/skor/ulti/bomba/round
  durumunu, yere dusen silahlari ve killfeed'i geri yollar.
- Client tarafinda mermi/zirh/para ve takim etiketleri snapshot'tan gelir;
  kill olaylari `ELIMINATED` banner'i ve killfeed'i tetikler. Round basinda
  oyuncular spawn'a isinlanir, silah/mermi durumu resetlenir.
- Baglanti koparsa veya ESC ile cikilirsa lobiye/menuye donulur; tekrar oyna
  (`Tekrar Oyna`) host'ta yeni mac kurar, client host'un snapshot'iyla
  otomatik baslar.

## Oyun Modlari ve Toprak Arena

- `gamemodes.MANAGER` Start/Update/OnEnemyDefeated/OnPlayerHit/End dongusuyle Dalga, Kombo Rush ve Egitim modlarini yonetir; ana menude F1-F4 ile baslar.
- Dalga: 2+wave placeholder F dusmani, dalga temizlenince 6 sn dinlenme ve F1/F2/F3 yukseltme (hiz/hasar/can/Asil enerji); oyuncu olunce 2.5 sn sonra spawn'da dogar.
- Kombo Rush: vuruslarda kombo/carpan/skor ve en uzun zincir; 2.5 sn vurus gelmezse sifirlanir; direncli sabit kuklalar kullanilir.
- Egitim: hasarsiz kuklalar, sinirsiz can/mermi, tum silahlar; F5 silah skin, F6 bicak skin, F7 bicak modeli dongusu.
- `arena_builder.ArenaBuilder` Toprak Arena'yi uretir: koyu/acik toprak yamalari, cakil, dogal sinir kayalari, siper sutun/sandik/kaya gruplari, simetrik spawnlar ve yol agi. Mod baslarken `apply(world)` ile yuklenir; bomb macinda normal 5 harita havuzu kullanilir.
- `dustfx` yurume/kosma tozunu ve agir balta slam bulutunu yalnizca Toprak Arena'da tetikler.
- Hile paneli (M): ESP (duvar arkasi dusman kutulari), wallbang (mermi duvar gecisi), noclip, bot dondurma, gorunmezlik, dusuk yer cekimi, sinirsiz ulti.

## Kurallar

- `main.py` sadece baslatir; is mantigi burada tutulmaz.
- God dosya yasaktir; her modul tek bir sorumluluk tasir.
- Yeni ozellik, ait oldugu modulde gelistirilir; mevcut dosyalar sismez.
- Bu dosya (`opencode.md`) her yapisal degisiklikte guncellenir.
- Ayrintili kurallar icin `RULE.md` dosyasina bak.

## Son Isler

- 2026-12-10: Tur ekonomisi Valorant tarzi dengelendi. Tur kazanma odulu 1000 -> 900, kaybetme odulu 300 -> 500 taban + her ust uste kayipta +150 (ust sinir 850). Boylece kaybeden taraf cok az almiyor, kazanan taraf asiri snowball yapmiyor; kayip serisi takim bazinda tutulur (`g.loss_streak`) ve kazaninca sifirlanir. Baslangic 1000, ust sinir 9000 ve kill/asist odulleri degismedi.
- Dokunulan dosyalar (ekonomi): `match.py`, `state.py`, `opencode.md`.

- 2026-12-10: Cok oyunculuda gorunmezlik yetenekleri gercek hale getirildi. `ghost` durumu artik snapshot ile senkronlanir (`_pack_fighters` + `_apply_self`/`_apply_remote`), uzak savascilarin ghost suresi `update_play`'de azalir. `human.draw` alfa destegi kazandi; `render.draw_world_play` dusman hayaletini tamamen gizler, takim arkadasini yari saydam cizer, golge/aura gizlenir. `hud.hud` ghost olan savascilarin isim etiketini cizmez. Host tarafi C/G degerleri tek oyunculu ile esitlendi (nyx 3.6, titan +70, zephyr 12, hex 2.6) ve `remote_dash` nyx/volt/zephyr dash korumasi + nyx ghost'unu uygular. Denge: multiplayer'da ates/kilic kullanimi ghost'u aninda kapatir (OP degil); tek oyunculu degismedi.
- Dokunulan dosyalar (multiplayer gorunmezlik): `netplay.py`, `match.py`, `render.py`, `human.py`, `hud.py`, `opencode.md`.

- 2026-12-10: Ana menuye ekstra animasyonlar: `_hex_field` sag tarafta yavasca yukselen/nabiz gibi parlayan altigen izgara, `_accent_sweep` vurgu cubugu uzerinde gezen parlak kidem, watermark `07` icin hafif salinim + alfa nabzi. Hepsi dusuk kontrastli, okunabilirliği bozmadan editoryal stile uygun; `menu.screen_main` icinde cagriliyor.
- Dokunulan dosyalar (menu animasyon): `menu.py`, `opencode.md`.
- 2026-12-10: Ag oyuncularinin ayarlara girince atilmasi duzeltildi. `netplay.tick_idle` artik MAC AKTIFKEN `g.state == "settings"` durumunda baglantiyi kapatmiyor (eskiden "play/end/net" disindaki her state `close_all` tetikliyordu). `app.py` mac sirasinda (tek oyunculu disi) ayarlar ekrani acikken de `update_play` cagirir; host simulasyonu/botlar/bomba ve client snapshot/olay akisi devam eder. `match.update_play` ESC/M/B gibi girdileri yalnizca `g.state == "play"` iken isler, boylece ayarlarda yanlislikla pause/market/cheat tetiklenmez. `hud.screen_settings` ESC ile `g.back` ekranina doner.
- Dokunulan dosyalar (net ayarlar): `netplay.py`, `app.py`, `match.py`, `hud.py`, `opencode.md`.
- 2026-12-10: Oto guncelleme testi icin gorunur surum etiketi: `updater.local_version()` (kisa SHA) eklendi ve Ayarlar ekraninin altina "Surum: <sha> (GitHub otomatik guncelleme)" yazildi. Boylece otomatik guncelleme sonrasi yeniden acilan oyunda SHA degisimi gozle dogrulanabilir.
- Dokunulan dosyalar (surum etiketi): `updater.py`, `hud.py`, `opencode.md`.
- 2026-12-10: Evrensel `run.bat`. Artik sadece `where python`'a guvenmiyor: once `py -3`/`py` launcher'i, sonra PATH'teki `python`/`python3` (WindowsApps sahte kisayollari atlanir), sonra `%LOCALAPPDATA%\Programs\Python\Python*`, `%ProgramFiles%\Python*`, `%ProgramFiles(x86)%\Python*`, `C:\Python*` altindaki gercek `python.exe` denenir. Secilen yorumlayici `import sys`/`import raylib` ile dogrulanir; raylib yoksa `pip install --user raylib` ile kurulur. Tum islem `%~dp0` dizininde calisir, Python bulunamazsa anlasilir mesaj + pause verir. Bu bilgisayarda test edildi: `py -3` bulundu, raylib yuklendi ve oyun basladi.
- Dokunulan dosyalar (run.bat): `run.bat`, `opencode.md`.
- 2026-12-10: Otomatik guncelleme sistemi. Yeni `updater.py`: oyun acilirken GitHub `main` commit SHA'sini kontrol eder; ayarlarda "Otomatik guncelleme" acikken degisiklik varsa kaynagi indirir, oyunu kapatip dosyalari gunceller (`playerdata.json`/`netplay.log` korunur), kucuk bir tkinter ilerleme cubugu gosterir ve oyunu `run.bat` ile yeniden baslatir. Durum SHA'si `%LOCALAPPDATA%\HexArena\update_sha.txt` icinde tutulur; ilk calistirmada taban kaydedilir, sonraki degisiklikler otomatik uygulanir. TLS denetimli okul aglari icin sertifika hatasinda dogrulamasiz son deneme vardir; `HEXARENA_NO_UPDATE=1` ile kapatilabilir. `main.py` acilista `updater.check_and_update()` cagirir. Arayuz: `config.cfg` icine `auto_update` eklendi, `app.main` kayitli ayardan yukler/`_persist_cfg` kaydeder ve `hud.screen_settings` ekranina "Otomatik guncelleme (GitHub'dan indir)" checkbox'i eklendi.
- Dokunulan dosyalar (oto guncelleme): `updater.py` (yeni), `main.py`, `config.py`, `app.py`, `hud.py`, `opencode.md`.
- 2026-12-10: İsim etiketleri iyileştirme + lobide isim zorunlu. `hud.hud()` düşman isimlerini artık görüş hattı (`physics.los`) ile kontrol ediyor: duvar arkasındaki düşman isimleri gizli, 48 m'den uzak düşman isimleri de gösterilmiyor. Etiket fontu 17->15 (uzakta 13) ve dolgu küçültüldü; takım arkadaşı isimleri cyan, düşman kırmızı, okunabilirlik için koyu arka plan korundu. `netlobby._name_ready()` ile boş veya varsayılan "Oyuncu" adıyla `SUNUCUYU AC`/`KATIL` butonları kapanıyor ve "isim zorunlu" uyarısı çıkıyor; oyuncular önce kendi adını yazmalı.
- Dokunulan dosyalar (isim + lobby): `hud.py`, `netlobby.py`, `opencode.md`.
- 2026-12-10: Yeni tur/base isinlanma duzeltmesi. Sorun: host `start_round` ile herkesi base'e alsa da istemcilerin yeni tur snapshot'ini almadan once gonderdigi eski pozisyon paketleri host tarafinda uygulaniyor ve oyuncu base'inden kayiyordu (bazen). `host_pump` artik `g.phase == "freeze"` iken istemcinin `state`/`shoot` pozisyonunu yok sayiyor (yalniz spawn/base konumu gecerli; bakis yonu alinmaya devam ediyor). Ayrica istemci `_apply_self` isinlanmasinda vx/vy/vz, dash ve grounded sifirlanir; boylece onceki turdan kalan hiz base'den kaydirmaz.
- Dokunulan dosyalar (base isinlanma): `netplay.py`, `opencode.md`.
- 2026-12-10: Oyuncu isimleri kafanin ustunde: `hud.hud()` icinde her yasayan savasci icin dunya konumu `get_world_to_screen_ex` ile ekrana izdusurulup `f.name` cizilir; takim arkadasi cyan, dusman kirmizi, arka planda yari saydam kutu. Yerel oyuncu atlanir.
- Dokunulan dosyalar (isim etiketleri): `hud.py`, `opencode.md`.
- 2026-12-10: Lobi bekleme + takim degistirme duzeltmesi. Istemci baglaninca host `lobby` onayi gonderiyor; istemci bu onayla 5 sn el sikisma zaman asimini temizleyip lobide sinirsiz bekliyor (onceden `_wait_since` yuzunden her istemci 5 sn sonra `NET-106` ile atiliyordu, bu yuzden 3+ oyuncu lobide kalamiyordu). `_ensure_seats` host koltugunu uid 0 ile takip ediyor (host baska koltuga tasininca seat 0 sifirlanmiyor), `_free_seat` artik 0. koltuktaki arkadasi da bosaltiyor. Yeni `seat_toggle_team`: host lobide herhangi bir oyuncuya (host dahil) tiklayinca oyuncu karsi takima tasinir (bos koltuk -> oraya, yoksa BOT/oyuncu ile yer degistirir). `netlobby` koltuk kutusunda "TAKIM DEGISTIR" ipucu ve tiklama eklendi.
- Dokunulan dosyalar (lobi bekleme + takim): `netplay.py`, `netlobby.py`, `opencode.md`.
- 2026-12-09: LAN ESC artik oyunu durdurmuyor: `update_play` yalniz tek oyuncuda `g.paused` ile erken doner; nette menu acikken simulasyon/botlar/bomba/snapshot devam eder, sadece yerel oyuncu girdisi (`player_update`) durur. Koltuk sistemi: host sunucuyu acinca 1..9 koltuklar otomatik BOT ile dolar; BOT koltuga tiklayinca kapanir ve kirmizi X ("BOT KAPALI") olur, X'e tiklayinca BOT geri gelir; oyuncu gelince `_seat_human` bir BOT koltuğa oturur; oyuncu lobide cikinca koltuk otomatik BOT'a doner (`_free_seat(..., as_bot=True)`). Mac basinda artik zorla `_fill_seats` yapilmaz, boylece kapatilan botlar kapali kalir (roster bos koltuklari atlar).
- Dokunulan dosyalar (ESC beklemesi + koltuk): `match.py`, `netplay.py`, `netlobby.py`, `opencode.md`.
- 2026-12-09: Host hile korumasi: lobide host icin `HILE KORUMASI` check box (varsayilan ACIK; acikken istemciler hile modunu kullanamaz, kapatinca kullanabilir). `netplay.cheat_locked`/`set_guard`, welcome `set.guard` alani ve canli `guard` mesajiyla istemcilere aninda bildirilir; istemci `client_begin`/`client_tick`'te hileyi zorla kapatir, ana menude kutu kilitli "SUNUCU HILE KORUMASI: ACIK" gosterir, pause menusunde durum yazar. Sunucu tarafi zorlama: hile korumasi acikken istemcinin imkansiz pozisyon isinlanmalari reddedilir (`_guard_move_ok`), atis spread/damage carpani guvenli araliga clamp edilir, yetenek spam'i (`x/c/v/g`) zaman siniriyla engellenir (`_skill_allowed`). Host kendi hilesini kullanmaya devam eder.
- Dokunulan dosyalar (hile korumasi): `netlobby.py`, `netplay.py`, `menu.py`, `hud.py`, `state.py`, `opencode.md`.
- 2026-12-09: Oyun ici ESC menusu + host kapatma + Valorant tarzi his: `match.update_play` ESC artik nette direkt cikmaz, duraklatir (cheat paneli/market oncelikli; ESC tekrar devam, onay ekraninda iptal). `hud.pause_ui` yenilendi: DEVAM ET / AYARLAR / SUNUCUYU KAPAT (host) / OYUNDAN AYRIL (client) / ANA MENU; cikista onay istenir. `netplay.host_close_match` tum istemcilere `host_closed` yollar, sonra sunucuyu kapatir; istemciler `client_tick`'te mesaji okuyup `HOST OYUNU KAPATTI` uyarisi gosterir (baglanti koparsa da ayni uyari). `app.py` `g.alert` icin `hud.alert_ui` cizer. Vurus hissi: hasar alan savasci `slow_t`/`stun_t` alir (hiz x0.60/x0.82, fare hassasiyeti x0.72, kamera sarsintisi, hafif aim punch); snapshot'ta can dususunde istemci de ayni etkiyi alir. Bicak hareket hizi silahtan biraz yuksek (`STYLE_MOVE` 1.00->1.06..1.08). Yetenekler: X dalgasi 18 sn cooldown ile tur icinde tekrar kullanilabilir (`g.x_cd`, HUD sayar); HEX ulti (`ult_slow`) artik calisir (24m icindeki dusmanlari yavaslatir/sersemler); C guclendirildi (soul ghost 2.6sn, updraft 12, ghost 3.6sn, shield +70, overload 5sn); dalga hasar/menzileri artirildi; uzak oyuncunun HEX ultisi host tarafinda uygulanir.
- Dokunulan dosyalar (ESC + his): `match.py`, `hud.py`, `netplay.py`, `app.py`, `combat.py`, `fighter.py`, `knives.py`, `AI.py`, `state.py`, `opencode.md`.
- 2026-12-09: TIKLAMA HATASI (kritik): `ui.clear_clip()` govdesindeki girinti kaymasi `CLIP = None` satirini fonksiyon disina tasimisti; boylece icerik kirpma (`set_clip`) hic temizlenmiyor, net lobide giristen sonra tum butonlar (`SUNUCUYU AC`, sekmeler, ANA MENU) tiklanmiyordu. Girinti duzeltildi; `clear_clip` artik CLIP'i temizler. Simule tiklama ile SUNUCUYU AC'in sunucuyu gercekten actigi dogrulandi.
- 2026-12-09: LAN hata kodu sistemi ve her bilgisayarda sunucu/istemci: yeni `netdiag.py` (NET-001..NET-999; baslik + olasi sebep + 3 cozum + ayrintili log). Istemci baglantisi artik paralel port taramasi VE UDP otomatik arama (`DISCOVERY_PORT=47777`) yapar; sunucu tüm portlar dolsa/engellense bile isletim sistemi portuyla (port 0) acilir, UDP yayini oyun portunu duyurur. El sikismasi zaman asimi `NET-106`, yanlis servis/servis dolu `NET-108`, baglanti hatasi `NET-101/102/103/104/105`, port acilamama `NET-107` olarak siniflandirilir. Lobide hata kodu + baslik + cozum ve `netplay.log` teknik ayrintisi gosterilir. Sunucu ekraninda davet icin birincil `IP:PORT` ve varsa diger LAN adresleri ("veya ...") buyuk/okunur gosterilir (`netdiag.lan_ips`). Log'a ortam (OS/Python/IP) ve her port denemesi yazilir.
- Dokunulan dosyalar (LAN hata kodlari + tikla): `netdiag.py` (yeni), `netplay.py`, `netlobby.py`, `ui.py`, `opencode.md`.
- 2026-12-09: Kucuk yazi okunabilirligi: `ui.py`'ye taban punto (`MIN_TEXT=13`) ve kucuk puntoda hafif kalinlastirma (0.6px ikinci gecis) eklendi; `render.py` font dokusu mipmap + trilinear orneklemeye alindi (kucultulmus glifler net ve titreşimsiz). `txt`/`tw` ayni taban puntoyu kullandigi icin hizalama/sarma bozulmaz.
- 2026-12-09: Genel hata taramasi + her bilgisayarda calisma: `playerdata.py` bozuk/kilitli kayitta veriyi ezmeyecek sekilde duzeltildi, atomik yazim ve yazilamayan klasorde `%APPDATA%\\HexArena` yedegine dusme eklendi; tum `int()`/`float()` donusumleri guvenli hale getirildi. `render.py` LIT ve POST shader konum sozlugu cakismasi (time->viewPos) ayrildi. `bomb.py` kurma/defuse ilerlemesi tus birakilinca sifirlanacak sekilde duzeltildi (tap exploit). `match.py` tekrar gonderilen G ulti cagrisi ve ally/enemy bot takim atamasi (`self_team`) duzeltildi. `combat.py` hasar veren yoksa `hit_from` erisimi korundu. `hud.py` tum oyun modlarinda "Tekrar Oyna" ve skin sahiplik listesi kopyasi duzeltildi. `icons.py` PNG yazimi Unicode yollarda calisacak sekilde Python ile (zlib PNG) yenilendi. `netplay.py` JSON dict olmayan mesajlari yok sayar, firewall sorgusu arka plana alindi, `local_ip` DNS'te takilmaz, baglanti el sikismasi zaman asimina baglandi. `KnivesAnim.py` ejder kilici yakalama donusu notr poza oturur. `requirements.txt`, `run.bat`, `run.sh` eklendi; `main.py` eksik pakette anlasilir mesaj verir.
- Dokunulan dosyalar (hata taramasi): `playerdata.py`, `app.py`, `hud.py`, `match.py`, `bomb.py`, `combat.py`, `render.py`, `icons.py`, `netplay.py`, `KnivesAnim.py`, `main.py`, `ui.py`, `README.md`, `requirements.txt`, `run.bat`, `run.sh`, `opencode.md`.
- 2026-12-09: 10 koltuklu (2x5) cok oyunculu kadro: 10 dikdortgen kutu, bos koltuga BOT ekle/kaldir, takim dolunca arkadasin karsi takima otomatik atanmasi, bos koltuklarin mac basinda botla doldurulmasi, MAX_CLIENTS=9. Ayrica port otomatik onarimi: dolu portta 7777..7796 fallback, istemci otomatik port denemesi, detayli `netplay.log` (firewall, bind hatasi, koltuk, baglanti).
- Dokunulan dosyalar (10 koltuk + port fix): `netplay.py`, `netlobby.py`, `match.py`, `opencode.md`.
- 2026-12-09: Cok oyunculu 3+ kisi destegi: netplay host birden fazla client kabul ediyor, snapshot'lar savascilari `uid` ile esliyor, her client'in kendi olay kuyrugu var; lobide her arkadas icin ayri kart/takim secimi. Eski tek-client indeks varsayimi (FS[0]/FS[1]) kaldirildi, baglanti kopunca oyuncu digerlerini bozmadan cikariliyor, bitiste tekrar oyna tum clientlara yeni roster gonderiyor.
- Dokunulan dosyalar (cok oyunculu): `netplay.py`, `netlobby.py`, `match.py`, `combat.py`, `fighter.py`, `opencode.md`.
- 2026-12-09: Birlikte Oyna lobisi yeniden duzenlendi: sag panel kaydirilabilir (tekerlek + kaydirma cubugu, scissor/UI clip ile ic ice binme yok), host arkadas baglandiktan sonra `MACI BASLAT` diyor ve arkadasini `SENIN TAKIMIN` / `KARSI TAKIM` olarak atayabiliyor; takim welcome paketiyle uygulaniyor. Eksik senkronlar kapatildi: client ulti (G), C skill cooldown kapisi, zirh/silah satin alma (`buy`), mermi/yedek senkronu (`mg`/`rs`), round basi silah/mermi reseti ve isinlanma, client kill banner'i; remote atis tracer'i mukerrer cizilmiyor. `ui.py` clip destegi, `state.py` mode_name ayrimi.
- Dokunulan dosyalar (Birlikte Oyna): `netplay.py`, `netlobby.py`, `match.py`, `combat.py`, `hud.py`, `ui.py`, `state.py`, `fighter.py`, `menu.py`, `opencode.md`.
- 2026-12-03: Ana menuye gorunur "OZEL MODLAR" girisi eklendi: Dalga/Kombo/Egitim/Bomba kartlari ve `gamemodes.start_session`; F1-F4 kisayollari korundu.
- 2026-12-03: Moduler oyun modlari eklendi (`gamemodes.py`): Dalga/Hayatta Kalma (dalga yukseltmeleri, respawn), Kombo Rush (kombo/carpan/skor/zincir) ve Egitim/Sandbox (direncli kukla, sinirsiz can, F5-F7 skin/model testi). Ana menude F1-F4 ile baslatilir; `match.update_play` bomba disi modlarda manager'a devreder.
- 2026-12-03: Prosedurel Toprak Arena (`arena_builder.py`) ve zemin tozu (`dustfx.py`) eklendi: toprak yamalari/cakil, dogal sinirlar, siperler, simetrik spawn/yol agi, yurume ve balta slam tozu. Aydinlatma icin THEME `ground`/`sky0`/`sky1` alanlari eklendi.
- 2026-12-03: Hile moduna gizli panel (M) eklendi (`cheatpanel.py`): ESP, wallbang, noclip, bot dondurma, gorunmezlik, dusuk yer cekimi ve sinirsiz ulti. Panel acikken imlec serbest kalir; oyuncu atesi kapanir, mouse look durur.
- Dokunulan dosyalar (modlar/arena/hile paneli): `gamemodes.py` (yeni), `arena_builder.py` (yeni), `dustfx.py` (yeni), `cheatpanel.py` (yeni), `match.py`, `combat.py`, `physics.py`, `world.py`, `render.py`, `hud.py`, `app.py`, `menu.py`, `state.py`, `knives.py`, `opencode.md`.
- 2026-12-03: Asil/Prime silah kaplama sistemi eklendi (`weaponskin.py`, `primefx.py`): inci beyazi/altin/mor materyal (shader mode 25), `skinBoost` ile ates-savurma-kill aninda 2x emisyon, geometrik muzzle/iz, inspect enerji cekirdegi, bicak ucunda kristal parlama ve kill'de isik sutunu. Ayrica bicak/kilic/katana/balta icin `knife`/`sword`/`katana`/`axe` stilleri, 1-2-3 kombo, lunge/heavy profilleri, hitstop, kamera sarsintisi, knockback ve stun eklendi; 3 yeni bicak modeli (Seker Istilasi, Kaos Hanceri, Sampiyon Karambiti) ve stile gore farkli tutus/animasyonlar geldi.
- Dokunulan dosyalar (Prime + dovus): `weaponskin.py` (yeni), `primefx.py` (yeni), `shaders.py`, `skins.py`, `render.py`, `combat.py`, `match.py`, `knives.py`, `KnivesAnim.py`, `fighter.py`, `state.py`, `killfx.py`, `hud.py`, `playerdata.json`, `opencode.md`.
- 2026-12-03: Bicak kaplamalari sekmesine canli 3D bicak vitrini eklendi (`draw_knife_showcase`): `<`/`>` ile 10 bicak arasinda gezinilir, karta hover kaplamayi bicakta gosterir. Ayarlar kalici hale geldi: sens/fov/bob/sway/fx/fps/crosshair `playerdata.json` -> `settings` altina kaydedilir ve acilista geri yuklenir.
- Dokunulan dosyalar (bicak vitrini + ayarlar): `render.py`, `hud.py`, `state.py`, `app.py`, `playerdata.py`, `opencode.md`.
- 2026-12-03: Magazaya canli silah vitrini eklendi: "SILAH KAPLAMALARI" sekmesinde ustte donen 3D silah sahnesi var; kaplama kartlarinin uzerine gelince kaplama aninda silahta gorunuyor, `<`/`>` ile 17 silah arasinda gezinilir. Tur. karakterleri icin font codepointleri ve ASCII fallback tablosu duzeltildi (artik '?' cikmiyor).
- Dokunulan dosyalar (vitrin): `state.py`, `render.py`, `hud.py`, `app.py`, `ui.py`, `opencode.md`.
- 2026-12-03: Hata taramasi ve duzeltmeler: `skins.draw_swatch` yedek dokusundaki eksik `draw_rectangle` importu giderildi; botlarin dusuk surede retake rush kontrolu bomba `timer` alanini kullaniyor (eskiden hep 30 varsayiyordu); bomba suresi HUD/ayarlarla esitlendi (30 sn); bicak magazasina scroll eklendi (4. satir artik Geri butonunun altinda kesilmiyor); `app.main` kayitli karakteri yukluyor; `menu` alt bilgisi kayitli bicagi gosteriyor; `render.py` mukerrer `gunmods` importu temizlendi.
- Dokunulan dosyalar (2026-12-03): `skins.py`, `AI.py`, `bomb.py`, `hud.py`, `app.py`, `menu.py`, `render.py`, `opencode.md`.
- 2026-12-02: 5 yeni silah eklendi: Yilan-6 Tabanca ve Simsek Tabanca (tabanca), Sahin Nisanci ve Meteor Nisanci (durbunlu), Ejder Tarayici (LMG). Her biri kendi 3B viewmodel'i, ikonu, istatistigi ve market kartina sahip; market 17 silaha gore kompaktlastirildi.
- 2026-12-02: 2 yeni harita eklendi: Liman ve Cinlik; harita havuzu 5 harita, kurulum ekrani 3'lu iki satir secim izgarasi.
- 2026-12-02: Ejder Kilici bicagi eklendi (10. bicak): ejder basi balcakli kor kenarli kilic, alev dikenleri ve `dragonfx.blade_fx` ates aurosi. Kill'de tam ejder + `EJDER KILICI` banner'i; `Y` incelemesinde kilic elden uzaga firlatilip donerek geri cekiliyor. `playerdata.json` knives listesine eklendi.
- 2026-12-02: H modu cift katana incelemesi: iki kilic zitta yonde doner, kavsakta X yapar; enerji/kivilcim FX'i iki kilica da uygulanir (`dual_inspect_pose`).
- 2026-12-02: Hile modu gelistirildi: aimbot (gorunur en merkezdeki dusmanin kafasi), sonsuz mermi, sekmessiz ve hizli ates, sifir bicak/yetenek beklemesi; arayuz metni guncellendi.
- 2026-12-02: Ejder Nefesi (`dragon`) silah kaplamasi eklendi: ejder pulu dokusu, alevli kanat incelemesi, turuncu namlu/tracer, kill'de tam ejder + ates sutunu ve `EJDER UYANDI` banner'i; `Y` incelemesinde ejder ruhu namludan cikar (`dragonfx.py`).
- 2026-12-02: H tusuyla cift katana modu eklendi: ikinci katana sol ele samuray cekisiyle gelir, sol/sag tik X seklinde capraz saldiri yapar (iki yonlu pembe iz + hayalet + enerji). Katana secilince samuray cekisi, balta vurusu ekranin ortasindan sola, katana agir vurusu ekranin ortasindan tepeden asagi olacak sekilde ayarlandi.
- 2026-12-02: Agac kill efekti eklendi: Sakura Firtinasi bicagi / Sakura Vandal kill'lerinde kurbanin yerinde buyuyen sakura agaci (`treefx.py`) + petal + `SIR CICEGI ACTI` banner'i; diger skinlerin kill efektleri temiz kaldi.
- 2026-12-02: Hile modu hareket hizi 4x'e cikarildi (`match.player_update`).
- 2026-12-02: Sag tik agir vuruslari eklendi: katana iki elle kavranip ondan asagi savuruyor (destek eli + kalin FX izi + hayalet pozlar), balta agir odun-kirma kesigi atiyor. Balta secilince havaya atip iki tam tur donerek yakalama (toss-catch) animasyonu oynuyor; genis koni ve yuksek hasar (`try_heavy`) eklendi.
- 2026-12-02: Bicak tutusu web'den Valorant referanslariyla (Luxe Knife ve Oni Katana idle/inspect) yeniden ayarlandi: blade dikeye yakin, genis yuzu kameraya donuk, el sag altta, uc yukari-sola; katana daha yatay samuray durusunda. Tum blicaklarin poz/olcek/aci degerleri guncellendi, el sirti plakasi aydinlatildi.
- 2026-12-02: Kuronami Katana modeli duzeltildi: sap ile tsuba arasindaki bosluk kapatildi, bicak gercek katana genisligine cikarildi, habaki eklendi; Sakura Hanci'nin ucusan koruma parcalari cicek bicimli balcaga cevrildi.
- Dokunulan dosyalar (bu is): `weapons.py`, `viewmodel.py`, `world.py`, `hud.py`, `assets/icons/weapon_*.png` (yeniden uretildi), `knives.py`, `KnivesAnim.py`, `render.py`, `match.py`, `combat.py`, `fighter.py`, `skins.py`, `killfx.py`, `treefx.py`, `dragonfx.py`, `playerdata.json`, `menu.py`, `assets/icons/knife_*.png` (yeniden uretildi), `opencode.md`.
- 2026-12-02: Operator (3200$, sniper) ve Phantom (2200$, susturuculu tufek) silahlari eklendi.
- 2026-12-02: "Anomaly Vandal" kaplamasi eklendi; shader modu 15, mor glitch dokusu, ozel ates/inceleme/kill efektleri.
- 2026-12-02: Ana menuye "HILE MODU" checkbox'i eklendi; sinirsiz para, 2x hiz, SPACE/SHIFT ucus ve olumsuzluk.
- 2026-12-02: Kaplamaya gore silah silueti (`gunmods.py`); Talon, Kunai ve Balta bicaklari; Reaver, Glitchpop, Elderflame bicak kaplamalari ve bicak/balta inspect animasyonlari eklendi.
- 2026-12-02: Vandal silahi (farkli geometri), Kuronami Katana / RGX Blade / Sakura Hanci bicaklari, Sakura Firtinasi / Yildirim Kesisi / Ruh Atesi animasyonlu bicak kaplamalari ve Sakura Vandal + `sakurafx.py` eklendi.
- 2026-12-02: Hile modunda oyuncunun vurdugu her hedef tek atista oluyor (`apply_damage` 9999 hasar).
- 2026-12-02: Kelebek bicak modeli gercek balisong orani ve detaylariyla yenilendi; balta genis kesimli, sakalli tek agizli balta siluetine cevrildi. `Y` incelemesinde kelebek el twirl/toss, balta agir tam tur + havaya atma yapar.
- 2026-12-02: Kelebek ve balta 3B modelleri gercekci siluet icin yeniden yazildi; `Y` incelemesinde balta iki fazli tam tur fidget, kelebek ekstra bilek oyunu, diger kaplamali bicaklar donus flourish'i yapiyor.
- Dokunulan dosyalar: `weapons.py`, `viewmodel.py`, `weapon_icons.py`, `gunmods.py`, `skins.py`, `shaders.py`, `anomalyfx.py`, `sakurafx.py`, `combat.py`, `render.py`, `match.py`, `state.py`, `killfx.py`, `hud.py`, `menu.py`, `knives.py`, `KnivesAnim.py`, `playerdata.json`, `opencode.md`.
- Durum: Tamamlandi.












