# HEX ARENA

Python + [raylib](https://www.raylib.com/) (pyray) ile yazılmış, modüler yapıda bir FPS oyunu. Bomba kur/defuse modu, özel maç, botlar, LAN'da birlikte oynama, karakter yetenekleri, bıçak dövüşü ve kaplama (skin) sistemi içerir.

> **Yapay zekâ notu:** Bu projedeki kodun ve dokümantasyonun büyük bölümü **DeepSeek** (deepseek-v4.1-flash) yapay zekâ modeli tarafından üretilmiş ve düzenlenmiştir. İnsan tarafından yönlendirilmiş, test edilmiş ve gözden geçirilmiştir. Katkı sağlarken bunu göz önünde bulundurun.

---

## Çalıştırma

Gereksinim: **Python 3.10+** ve `raylib` paketi.

En kolay yol:

- **Windows:** `run.bat` dosyasına çift tıklayın.
- **macOS / Linux:** `./run.sh`

Bu betikler Python'u bulur, `raylib` eksikse kurar ve oyunu başlatır.

Elle:

```bash
pip install -r requirements.txt
python main.py
```

### Sorun giderme

- **`ModuleNotFoundError: pyray`** → `pip install raylib`
- **Kayıt/yazma hatası** → oyun `playerdata.json` yazılamazsa otomatik olarak `%APPDATA%\HexArena` (Windows) / `~/.local/share` (diğer) altına yazar.
- **LAN'da bağlanamıyorum** → ayrıntılı hata kodu ve çözüm lobide gösterilir; teknik detay `netplay.log` dosyasındadır.
- **Güvenlik duvarı** → Sunucu olan bilgisayarda Python'a gelen bağlantı izni verilmeli.

---

## Kontroller

| Tuş | İşlev |
| --- | --- |
| WASD | Hareket |
| Space | Zıpla |
| Ctrl | Çömel |
| Sol tık | Ateş / bıçak saldırı |
| Sağ tık | Nişan al / ağır bıçak vuruşu |
| R | Şarjör değiştir |
| 1 / 2 / 3 | Ana silah / tabanca / bıçak |
| Scroll | Silah slot değiştir |
| Y | Silah/bıçak inceleme |
| H | Çift katana modu |
| E | Bomba kur / defuse |
| F | Spike veya yerdeki silahı al |
| B | Market (tur başı) |
| X / C / V | Karakter yetenekleri |
| G | Ulti |
| TAB | Skor tablosu |
| ESC | Oyun içi menü (duraklat / ayrıl) |
| M | Hile paneli (hile modu açıkken) |
| F11 / Alt+Enter | Tam ekran |

---

## Özellikler

- **Bomba modu:** spike alma, kurma, defuse, tur hedefi, taraf değişimi.
- **Özel maç:** 0–4 takım arkadaşı botu, 0–5 düşman botu, zorluk, 5 haritalık havuz.
- **Oyun modları:** Dalga / Hayatta Kalma, Kombo Rush, Eğitim (Sandbox).
- **5 karakter:** HEX, ZEPHYR, NYX, TITAN, VOLT — her biri farklı X/C/V/G yetenekleri.
- **Bıçak dövüşü:** 13 bıçak modeli, combo/ağır vuruş, hitstop ve kamera sarsıntısı.
- **Kaplamalar:** prosedürel dokular, özel inceleme/atış/kill efektleri (Void, Sakura, Ejder, Asil/Prime vb.).
- **5 harita:** HEX Bölgesi, Sarnıç, Kule, Liman, Çinlik + prosedürel Toprak Arena.
- **LAN:** host-otoriter 10 koltuklu (2x5) çok oyunculu; boş koltuklar BOT ile dolar, oyuncu gelince botun yerine oturur.
- **Hata kodları:** `NET-001` … `NET-999`, kullanıcı dostu açıklama ve çözüm önerileri.
- **Host hile koruması:** istemcilerin hile modunu kapatır; sunucu tarafında hız/ışınlanma/yetenek spamı ve hasar abartısı sınırlandırılır.

---

## Proje Yapısı

Giriş noktası `main.py`'dir; `app.py` oyun döngüsünü yönetir. Her dosya tek bir sorumluluk taşır (god dosya yok).

### Çekirdek
- `main.py` — başlatıcı
- `app.py` — pencere, döngü, ekran yönlendirme
- `config.py` — sabitler, renkler, ayarlar
- `state.py` — tek global çalışma zamanı durumu (`g`)
- `playerdata.py` — kalıcı kayıt (ruh, seçimler, ayarlar)

### Oynanış
- `match.py` — maç/round akışı ve oyuncu kontrolü
- `combat.py` — ateş, hasar, kill, asist
- `fighter.py` — savaşçı veri modeli
- `physics.py` — çarpışma, raycast, yerçekimi
- `AI.py` — bot yapay zekâsı
- `bomb.py` — bomba/spike mantığı
- `characters.py` — karakter ve yetenek tanımları
- `weapons.py` / `knives.py` — silah ve bıçak tanımları
- `gamemodes.py`, `modes.py`, `arena_builder.py` — oyun modları ve arena

### Dünya
- `world.py` — haritalar
- `csg.py` — CSG duvar oyulması
- `props.py` — harita eşyaları

### Görsel
- `render.py` — kamera, çizim, viewmodel, post-process
- `viewmodel.py` — birinci şahıs silah geometrisi
- `shaders.py` — aydınlatma ve kaplama shader'ları
- `skins.py`, `weaponskin.py` — kaplama sistemi
- `gunfx.py`, `gunmods.py` — silah efektleri/ek geometri
- `KnivesAnim.py`, `knives.py` — bıçak animasyonları
- `florafx.py`, `anomalyfx.py`, `sakurafx.py`, `dragonfx.py`, `primefx.py`, `treefx.py`, `dustfx.py`, `killfx.py` — efektler
- `icons.py`, `weapon_icons.py` — ikon üretimi/yedek ikonlar

### Arayüz
- `ui.py` — 2D arayüz bileşenleri
- `menu.py` — ana menü
- `hud.py` — HUD, market, skor, menüler
- `netlobby.py` — LAN lobisi
- `cheatpanel.py` — gizli hile paneli

### Ağ
- `netplay.py` — host-otoriter TCP senkron, LAN yayını, hata yönetimi
- `netdiag.py` — hata kodu kataloğu ve teşhis

---

## Paketleme / Yayınlama

Depoyu güncellemek için:

```bash
git add .
git commit -m "Aciklama"
git push
```

`.gitignore`; `__pycache__`, derlenmiş dosyalar, `netplay.log` ve kişisel `playerdata.json` dosyasını hariç tutar.

---

## Katkı

- Hata bulursanız `netplay.log` veya konsol çıktısıyla birlikte bildirin.
- Yeni özelliği ait olduğu modüle ekleyin; `main.py` sadece başlatıcı kalmalı.
- `opencode.md` projenin haritasıdır; yapısal değişiklikte güncelleyin.

## Teşekkür

- **raylib** — oyun motoru ve grafik API'si
- **DeepSeek** — yapay zekâ destekli kod üretimi ve düzenleme
- Katkı veren tüm oyuncular ve geliştiriciler
