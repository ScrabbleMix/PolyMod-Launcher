"""Settings, translations, pictures and fonts, files and folders, name matching and the animated background."""

import json
import math
import os
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
import traceback
import unicodedata
from urllib.parse import unquote, urlsplit

import pygame
try:
    from PIL import Image as PILImage, ImageSequence
except ImportError:
    PILImage = None


GB_GAME_ID = 8694

VERSION_LINES = ("Friday Night Funkin V-Slice", "PolyMod Launcher 0.14.2")

SETTINGS_FILE = os.path.join(os.path.expanduser("~"), ".fnf_launcher.json")

DEFAULT_CFG = {"game_dir": "", "bg_music": True, "sfx": True, "accent": "FDE871",
               "close_on_play": False, "lang": "en", "animations": True,
               "menu_bg": "dynamic", "buttons_pos": "left", "menu_music": "bg", "builds": [],
               "setup_done": False, "gb_links": True}

ACCENTS = [("FDE871", "acc_default"), ("31B0D1", "acc_cyan"), ("F9393F", "acc_red"),
           ("C24B99", "acc_purple"), ("12FA05", "acc_green")]

OPT_Y = {"head_launcher": 52, "folder": 118, "path": 166, "lang": 206, "close": 258, "links": 310,
         "head_sfx": 380, "bg_music": 446, "sounds": 498,
         "head_custom": 566, "color": 632, "anim": 684,
         "menu_bg": 736, "music": 788, "buttons": 840}

TOGGLES = [("tog_close", "close_on_play", OPT_Y["close"]),
           ("tog_gb_links", "gb_links", OPT_Y["links"]),
           ("tog_bg_music", "bg_music", OPT_Y["bg_music"]), ("tog_sfx", "sfx", OPT_Y["sounds"]),
           ("tog_anim", "animations", OPT_Y["anim"])]

LANGUAGES = [("en", "English"), ("pt", "Português (BR)"), ("ru", "Русский"), ("es", "Español")]

SORT_KEYS = ["default", "newest", "liked", "viewed"]

SORT_FIELD = {"newest": "date", "liked": "likes", "viewed": "views"}

LANG = "en"

FONT_FILE = {"en": "FunkinOptions.otf"}

OTHER_FONT = "difficultyFont.ttf"

OTHER_FONT_SCALE = 1.0

W, H = 1280, 780

PER_PAGE = 15

MOD_BACK = pygame.Rect(24, 12, 120, 44)
MOD_MARK = pygame.Rect(940, 12, 44, 44)
MOD_SITE = pygame.Rect(1000, 12, 256, 44)
MOD_GALLERY = pygame.Rect(24, 72, 740, 420)
MOD_PREV_IMG, MOD_NEXT_IMG = pygame.Rect(32, 256, 44, 52), pygame.Rect(704, 256, 44, 52)
MOD_THUMBS_PER_PAGE = 8
MOD_DESC = pygame.Rect(24, 586, 740, 136)
MOD_CPREV, MOD_CNEXT = pygame.Rect(790, 686, 110, 40), pygame.Rect(1000, 686, 110, 40)
DD_ROWS, DD_ROW = 9, 32

ASSETS = os.path.join(getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__))), "assets")
ENTRY_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fnf_launcher.py")
LOG_FILE = os.path.join(os.path.dirname(sys.executable) if getattr(sys, "frozen", False)
                        else os.path.dirname(os.path.abspath(__file__)), "launcher_log.txt")

BLACK, WHITE, GREY = (0, 0, 0), (255, 255, 255), (150, 150, 150)

GREEN, RED = (140, 255, 140), (255, 130, 130)

CARD_BG, CHIP_BG = (30, 24, 14), (20, 16, 10)

UA = {"User-Agent": "FNF-Launcher/1.0"}

MODS_DIR, OFF_DIR, META_FILE = "mods", "mods_disabled", "fnf_mod.json"

COVER_W, COVER_H = 96, 60

GRID_X, GRID_Y, CARD_W, CARD_H, GAP_X, GAP_Y = 445, 190, 252, 76, 12, 4

PANEL = (430, 40, 820, 560)






MOD_PER_PAGE = 8
MODS_BACK = pygame.Rect(24, 12, 120, 44)
SEARCH_RECT = pygame.Rect(156, 12, 740, 44)
CHIP_CAT, CHIP_SOURCE = pygame.Rect(908, 12, 176, 44), pygame.Rect(1096, 12, 160, 44)
CHIP_ENGINE, CHIP_SORT = pygame.Rect(24, 66, 220, 36), pygame.Rect(254, 66, 220, 36)
CHIP_HIDE, CHIP_RESET = pygame.Rect(484, 66, 260, 36), pygame.Rect(754, 66, 120, 36)
HERO_RECT, HERO_PIC = pygame.Rect(24, 112, 1232, 140), pygame.Rect(24, 112, 250, 140)
HERO_OPEN, HERO_PICK = pygame.Rect(290, 196, 140, 40), pygame.Rect(442, 196, 140, 40)
HERO_MARK = pygame.Rect(594, 196, 180, 40)
MODS_CARD_W, MODS_GAP, MODS_COLS = 296, 16, 4
MODS_TOP, MODS_TOP_HERO, MODS_BOTTOM = 112, 264, 698
MODS_PREV, MODS_PAGE_LABEL, MODS_NEXT = pygame.Rect(24, 730, 110, 42), pygame.Rect(146, 730, 120, 42), pygame.Rect(278, 730, 110, 42)
SEL_CLEAR = pygame.Rect(560, 730, 150, 42)
CAT_PICK, CAT_ALL = pygame.Rect(732, 730, 330, 42), pygame.Rect(1074, 730, 182, 42)
CAT_PREV, CAT_NEXT = MODS_PREV, MODS_NEXT


def mods_grid(hero):
    """Where the cards start and how tall one card is: the grid takes what the hero leaves free."""
    top = MODS_TOP_HERO if hero else MODS_TOP
    return top, (MODS_BOTTOM - top - MODS_GAP) // 2


def card_rect(k, hero):
    """The rectangle of card k on the MODS page: four across, two down."""
    top, card_h = mods_grid(hero)
    return pygame.Rect(24 + (k % MODS_COLS) * (MODS_CARD_W + MODS_GAP),
                       top + (k // MODS_COLS) * (card_h + MODS_GAP), MODS_CARD_W, card_h)


def card_cover_h(card):
    """The height of a card's picture; the name and the stats sit under it."""
    return card.h - 78


def card_check(card):
    """The checkbox that picks a card, at the bottom left of its picture."""
    return pygame.Rect(card.x + 8, card.y + card_cover_h(card) - 32, 24, 24)


def card_star(card):
    """The star that puts a card on the bookmark list, at the top right of its picture."""
    return pygame.Rect(card.right - 36, card.y + 8, 28, 28)


BOOKMARKS_FILE = os.path.join(os.path.expanduser("~"), ".fnf_bookmarks.json")
BOOKMARK_FIELDS = ("_idRow", "_sName", "cover", "cat", "engine", "likes", "views", "date", "author")
BOOKMARK_GIF = "BookmarkAnim.gif"
BOOKMARK_SHEET = "BookmarkAnimSheet.png"
BOOKMARK_FRAME_MS = 120


def load_bookmarks():
    """The bookmarked mods, newest first. A missing or broken file gives an empty list."""
    try:
        with open(BOOKMARKS_FILE, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return []
    if not isinstance(data, list):
        return []
    return [m for m in data if isinstance(m, dict) and m.get("_idRow")]


def toggle_bookmark(rec):
    """Puts a mod on the bookmark list, or takes it off. Returns True when the mod is on the list now."""
    mods = load_bookmarks()
    kept = [m for m in mods if m.get("_idRow") != rec.get("_idRow")]
    on = len(kept) == len(mods)
    out = ([{k: rec.get(k) for k in BOOKMARK_FIELDS}] + kept) if on else kept
    tmp = BOOKMARKS_FILE + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False)
        os.replace(tmp, BOOKMARKS_FILE)
    except OSError as e:
        write_log("bookmarks: " + str(e))
    return on


def read_gif_frames(path):
    """The frames of an animated GIF as pygame surfaces. Needs Pillow; without it, or for a missing or broken file,
    there are no frames."""
    if PILImage is None or not os.path.isfile(path):
        return []
    frames = []
    try:
        with PILImage.open(path) as gif:
            for frame in ImageSequence.Iterator(gif):
                rgba = frame.convert("RGBA")
                frames.append(pygame.image.frombytes(rgba.tobytes(), rgba.size, "RGBA"))
    except Exception as e:
        write_log("gif: " + str(e))
        return []
    return frames


def fmt_age(ts):
    """How long ago a mod was uploaded, in the short form GameBanana uses: 17h, 1d, 6d. Empty when unknown."""
    if not ts:
        return ""
    hours = max(0, time.time() - ts) / 3600
    return f"{int(hours)}h" if hours < 48 else f"{int(hours // 24)}d"

MAN_BACK, MAN_PREV = pygame.Rect(440, 600, 130, 60), pygame.Rect(585, 600, 110, 60)

MAN_NEXT, MAN_TOGGLE = pygame.Rect(705, 600, 110, 60), pygame.Rect(825, 600, 200, 60)

MAN_DELETE = pygame.Rect(1035, 600, 200, 60)

BACKUP_DIR = "mods_backup"
CHK_PER_PAGE, CHK_ROW_Y, CHK_ROW_H = 7, 120, 62
MAN_CHECK = pygame.Rect(1035, 100, 200, 60)
CHK_BACK, CHK_PREV, CHK_NEXT = MAN_BACK, MAN_PREV, MAN_NEXT
CHK_RUN, CHK_ALL = pygame.Rect(825, 600, 200, 60), pygame.Rect(1035, 600, 200, 60)


def chk_btn(k):
    """The Update button of row k on the mod check page."""
    return pygame.Rect(1035, CHK_ROW_Y + k * CHK_ROW_H + 8, 200, 40)


JOURNAL_FILE = os.path.join(os.path.expanduser("~"), ".fnf_journal.json")
JOURNAL_MAX = 300
JN_PER_PAGE, JN_ROW_Y, JN_ROW_H = 8, 168, 50
JN_BACK, JN_PREV, JN_NEXT, JN_CLEAR = MAN_BACK, MAN_PREV, MAN_NEXT, MAN_DELETE


def jn_row(k):
    """Row k of the journal page; a click there shows the mods that were on in that launch."""
    return pygame.Rect(455, JN_ROW_Y + k * JN_ROW_H, 760, JN_ROW_H - 6)


def load_journal():
    """The journal entries, oldest first. A missing or broken file gives an empty journal."""
    try:
        with open(JOURNAL_FILE, encoding="utf-8") as f:
            sessions = json.load(f).get("sessions")
    except (OSError, ValueError, AttributeError):
        return []
    if not isinstance(sessions, list):
        return []
    return [s for s in sessions if isinstance(s, dict) and "start" in s]


def save_journal(sessions):
    """Writes the journal in one go (a temporary file, then a rename), so a crash cannot leave half of it."""
    tmp = JOURNAL_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({"sessions": sessions[-JOURNAL_MAX:]}, f, ensure_ascii=False)
    os.replace(tmp, JOURNAL_FILE)


def journal_start(build, mods):
    """Logs a launch of the game; its end is noted when the game closes. Returns the id of the entry."""
    sessions = load_journal()
    sid = max((s.get("id", 0) for s in sessions), default=0) + 1
    sessions.append({"id": sid, "build": build, "start": int(time.time()), "end": None, "mods": list(mods)[:300]})
    try:
        save_journal(sessions)
    except OSError as e:
        write_log("journal: " + str(e))
    return sid


def journal_end(sid):
    """Notes when the launch sid ended. A launch whose end is never noted keeps it empty (shown as a dash)."""
    sessions = load_journal()
    for s in sessions:
        if s.get("id") == sid and s.get("end") is None:
            s["end"] = int(time.time())
    try:
        save_journal(sessions)
    except OSError as e:
        write_log("journal: " + str(e))


def journal_stats(sessions):
    """The totals for the journal header: the time played (launches that ended), the number of launches, the build
    played most (by time, or by launches while nothing has ended) and the start of the newest launch."""
    played, launches, total = {}, {}, 0
    for s in sessions:
        build = s.get("build") or "?"
        launches[build] = launches.get(build, 0) + 1
        if s.get("end"):
            dur = max(0, s["end"] - s["start"])
            total += dur
            played[build] = played.get(build, 0) + dur
    pool = played or launches
    fav = max(pool, key=lambda b: pool[b]) if pool else None
    return {"total": total, "count": len(sessions), "fav": fav,
            "last": max((s.get("start", 0) for s in sessions), default=None)}


def fmt_duration(sec):
    """A length of time for the journal, like '45 min' or '2 h 5 min'. None (no end was noted) gives a dash."""
    if sec is None:
        return "-"
    m = int(sec // 60)
    return tr("dur_m", m=m) if m < 60 else tr("dur_hm", h=m // 60, m=m % 60)

BROWSE_RECT = pygame.Rect(440, OPT_Y["folder"] - 6, 560, 50)

COLOR_RECT = pygame.Rect(440, OPT_Y["color"] - 4, 760, 46)

LANG_ROW = pygame.Rect(440, OPT_Y["lang"] - 4, 760, 46)

PAGE_BASE = (430, 40, 820)

BEST_W, BEST_IMG_H = 368, 207

BEST_WINDOW = 24 * 3600

BUILDS_DIR = os.path.join(os.path.expanduser("~"), "FNF_Builds")

BUILD_SOURCES = {"vslice": ("FunkinCrew/Funkin", "V-Slice (Base Game)"),
                 "psych": ("ShadowMario/FNF-PsychEngine", "Psych Engine"),
                 "codename": ("CodenameCrew/CodenameEngine", "Codename Engine")}

SOURCE_ORDER = ["vslice", "psych", "codename", "folder"]

MENU_KEYS = ("game", "mods", "opts")

MENU_BG_NAMES = {"dynamic": "bg_dynamic", "pico": "bg_pico", "christmas": "bg_christmas"}
MENU_BG_ITEMS = list(MENU_BG_NAMES.items())

MUSIC_FILES = {"bg": "BGMusic.mp3", "pico": "BGMusicPico.mp3", "bro": "BGMusicBro.ogg",
               "eggnog": "BGMusicEggnog.ogg", "eggnog_erect": "BGMusicEggnogErect.ogg"}

MUSIC_NAMES = {"bg": "music_bg", "pico": "music_pico", "bro": "music_bro", "eggnog": "music_eggnog",
               "eggnog_erect": "music_eggnog_erect"}
MUSIC_ITEMS = list(MUSIC_NAMES.items())

LAYOUT_ORDER = ["down", "left", "right", "up"]

POS_NAMES = {"down": "pos_down", "left": "pos_left", "right": "pos_right", "up": "pos_up"}

LAYOUT_THUMBS = {"down": "ButtonsDownPos.png", "left": "ButtonsLeftPos.png",
                 "right": "ButtonsRightPos.png", "up": "ButtonsUpPos.png"}

NEWGAME_SIZE, BANNER_H, MODS_SIZE, LAUNCH_SIZE = 90, 296, (230, 100), (400, 130)

THUMB_SIZE, THUMB_Y, THUMB_XS = 96, OPT_Y["buttons"] + 46, [444, 564, 684, 804]

OPT_CONTENT_BOTTOM = THUMB_Y + THUMB_SIZE + 50

LAYER_H = THUMB_Y + THUMB_SIZE + 80

BUILD_ROW_Y, BUILD_ROW_H, BUILD_PER_PAGE = 150, 44, 6

RELEASE_ROW_Y, RELEASE_ROW_H, RELEASE_PER_PAGE = 130, 48, 8

SRC_BTNS = [pygame.Rect(440 + i * 193, 446, 181, 50) for i in range(4)]

BTN_A, BTN_B = pygame.Rect(440, 600, 200, 60), pygame.Rect(650, 600, 180, 60)

BTN_C, BTN_D = pygame.Rect(840, 600, 110, 60), pygame.Rect(960, 600, 110, 60)

L_USE, L_REMOVE, L_DELETE = pygame.Rect(440, 600, 180, 60), pygame.Rect(630, 600, 180, 60), pygame.Rect(820, 600, 180, 60)

L_PREV, L_NEXT = pygame.Rect(1010, 600, 110, 60), pygame.Rect(1130, 600, 110, 60)




def _row(y, h):
    """The three menu buttons side by side and touching (the bottom and top layouts)."""
    return [(187 + i * 308, y, 308, h) for i in range(3)]


LAYOUTS = {
    "left": dict(menu=[(0, 0, 400, 130), (0, 130, 400, 130), (0, 260, 400, 130)], logo=(855, 354), logo_w=690,
                 banner=(16, 404, 368), mods=(518, 601, 230, 100), launch=(750, 586, 400, 130),
                 newgame=(1180, 24), caption=(750, 556), panel=(0, 0), page_h=690, status=(440, 735),
                 version=[(0, 24, 716), (1, 24, 744)]),
    "right": dict(menu=[(880, 0, 400, 130), (880, 130, 400, 130), (880, 260, 400, 130)], logo=(425, 354),
                  logo_w=690, banner=(896, 404, 368), mods=(532, 601, 230, 100), launch=(130, 580, 400, 130),
                  newgame=(24, 24), caption=(130, 550), panel=(-400, 0), page_h=670, status=(440, 735),
                  version=[(0, 24, 716), (1, 24, 744)]),
    "down": dict(menu=_row(683, 97), logo=(645, 314), logo_w=610, banner=(14, 130, 304),
                 mods=(341, 545, 207, 89), launch=(548, 531, 364, 117), newgame=(1158, 18),
                 caption=(14, 400), panel=(0, 0), page_h=624, status=(440, 8), version=[(1, 16, 12)]),
    "up": dict(menu=_row(0, 97), logo=(645, 466), logo_w=610, banner=(14, 390, 304),
               mods=(341, 146, 207, 89), launch=(548, 132, 364, 117), newgame=(1158, 672),
               caption=(14, 354), panel=(0, 60), page_h=648, status=(440, 752), version=[(1, 16, 746)]),
}

STRINGS = {
    "dialog_title": dict(en="Choose the game folder", pt="Escolha a pasta do jogo",
                         ru="Выберите папку с игрой", es="Elige la carpeta del juego"),
    "st_choose_window": dict(en="Choose the folder in the window...", pt="Escolha a pasta na janela...",
                             ru="Выберите папку в открывшемся окне...", es="Elige la carpeta en la ventana..."),
    "st_game_found": dict(en="Game found", pt="Jogo encontrado", ru="Игра найдена", es="Juego encontrado"),
    "st_no_game_file": dict(en="No game file found in this folder", pt="Nenhum arquivo do jogo nesta pasta",
                            ru="В этой папке не найден файл игры", es="No se encontró el juego en esta carpeta"),
    "st_no_lime": dict(en="lime.ndll is missing in the game folder: check the Windows Defender quarantine or unpack the build again",
                       pt="Falta o lime.ndll na pasta do jogo: verifique a quarentena do Windows Defender ou extraia a build de novo",
                       ru="В папке игры нет файла lime.ndll: проверьте карантин Защитника Windows или распакуйте сборку заново",
                       es="Falta lime.ndll en la carpeta del juego: revisa la cuarentena de Windows Defender o descomprime la compilación de nuevo"),
    "st_game_not_found": dict(en="Game not found: choose the game folder in OPTIONS",
                              pt="Jogo não encontrado: escolha a pasta do jogo em OPÇÕES",
                              ru="Игра не найдена: выберите папку с игрой в НАСТРОЙКАХ",
                              es="Juego no encontrado: elige la carpeta del juego en OPCIONES"),
    "st_choose_game_first": dict(en="Choose the game folder in OPTIONS first",
                                 pt="Antes, escolha a pasta do jogo em OPÇÕES",
                                 ru="Сначала выберите папку с игрой в НАСТРОЙКАХ",
                                 es="Primero elige la carpeta del juego en OPCIONES"),
    "st_searching": dict(en="Searching for: {q}", pt="Buscando: {q}", ru="Ищу: {q}", es="Buscando: {q}"),
    "st_search_refused": dict(en="GameBanana refused the search (HTTP {code}). Details are in launcher_log.txt",
                              pt="O GameBanana recusou a busca (HTTP {code}). Detalhes em launcher_log.txt",
                              ru="GameBanana отклонил поиск (HTTP {code}). Подробности в launcher_log.txt",
                              es="GameBanana rechazó la búsqueda (HTTP {code}). Detalles en launcher_log.txt"),
    "st_no_connection": dict(en="No connection to GameBanana: {e}", pt="Sem conexão com o GameBanana: {e}",
                             ru="Нет связи с GameBanana: {e}", es="Sin conexión con GameBanana: {e}"),
    "st_loading_mod": dict(en="Loading mod {id}...", pt="Carregando o mod {id}...",
                           ru="Загружаю мод {id}...", es="Cargando el mod {id}..."),
    "st_mod_found": dict(en="Mod found, press Download selected",
                         pt="Mod encontrado, clique em Baixar selecionados",
                         ru="Мод найден, нажмите «Скачать выбранные»",
                         es="Mod encontrado, pulsa «Descargar seleccionados»"),
    "st_mod_unknown": dict(en="Mod added (name unknown), press Download selected",
                           pt="Mod adicionado (nome desconhecido), clique em Baixar selecionados",
                           ru="Мод добавлен (название неизвестно), нажмите «Скачать выбранные»",
                           es="Mod añadido (nombre desconocido), pulsa «Descargar seleccionados»"),
    "st_found": dict(en="Found {n} mods ({src})", pt="Encontrados {n} mods ({src})",
                     ru="Найдено модов: {n} ({src})", es="Encontrados {n} mods ({src})"),
    "src_search": dict(en="GameBanana search", pt="busca no GameBanana", ru="поиск на GameBanana",
                       es="búsqueda en GameBanana"),
    "src_list": dict(en="list of {n}", pt="lista de {n}", ru="список из {n}", es="lista de {n}"),
    "st_building": dict(en="Building the mod list: {n} mods so far", pt="Montando a lista de mods: {n} até agora",
                        ru="Собираю список модов: пока {n}", es="Creando la lista de mods: {n} hasta ahora"),
    "st_loading_list": dict(en="Loading the mod list...", pt="Carregando a lista de mods...",
                            ru="Загружаю список модов...", es="Cargando la lista de mods..."),
    "st_matches": dict(en="{n} mods match the filters", pt="{n} mods combinam com os filtros",
                       ru="Подходящих модов: {n}", es="{n} mods cumplen los filtros"),
    "st_loading_page": dict(en="Loading page {page}...", pt="Carregando a página {page}...",
                            ru="Загружаю страницу {page}...", es="Cargando la página {page}..."),
    "st_page": dict(en="Page {page}: {n} mods", pt="Página {page}: {n} mods",
                    ru="Страница {page}: модов {n}", es="Página {page}: {n} mods"),
    "st_nothing_selected": dict(en="Nothing selected", pt="Nada selecionado", ru="Ничего не выбрано",
                                es="Nada seleccionado"),
    "st_downloading": dict(en="Downloading {n} mod(s)...", pt="Baixando {n} mod(s)...",
                           ru="Скачиваю модов: {n}...", es="Descargando {n} mod(s)..."),
    "st_done": dict(en="Done. Mods are in the game's mods folder",
                    pt="Pronto. Os mods estão na pasta de mods do jogo",
                    ru="Готово. Моды лежат в папке mods игры",
                    es="Listo. Los mods están en la carpeta de mods del juego"),
    "st_no_zip": dict(en="No zip archive: {name}", pt="Nenhum arquivo zip: {name}",
                      ru="Нет zip-архива: {name}", es="No hay archivo zip: {name}"),
    "st_already": dict(en="Already installed: {name}", pt="Já instalado: {name}",
                       ru="Уже установлен: {name}", es="Ya instalado: {name}"),
    "st_installed": dict(en="Installed: {name}", pt="Instalado: {name}",
                         ru="Установлен: {name}", es="Instalado: {name}"),
    "st_error": dict(en="Error ({name}): {e}", pt="Erro ({name}): {e}",
                     ru="Ошибка ({name}): {e}", es="Error ({name}): {e}"),
    "st_mods_installed": dict(en="{n} mods installed", pt="{n} mods instalados",
                              ru="Установлено модов: {n}", es="{n} mods instalados"),
    "st_confirm_delete": dict(en="Press Confirm delete to remove {n} mod(s)",
                              pt="Clique em Confirmar exclusão para remover {n} mod(s)",
                              ru="Нажмите «Подтвердить», чтобы удалить модов: {n}",
                              es="Pulsa «Confirmar» para eliminar {n} mod(s)"),
    "st_deleted": dict(en="Deleted {n} mod(s)", pt="Excluído(s) {n} mod(s)",
                       ru="Удалено модов: {n}", es="Eliminado(s) {n} mod(s)"),
    "st_switched": dict(en="Switched {n} mod(s)", pt="Alterado(s) {n} mod(s)",
                        ru="Переключено модов: {n}", es="Cambiado(s) {n} mod(s)"),
    "st_errors": dict(en=", errors: {n}", pt=", erros: {n}", ru=", ошибок: {n}", es=", errores: {n}"),
    "st_starting": dict(en="Starting the game...", pt="Iniciando o jogo...", ru="Запускаю игру...",
                        es="Iniciando el juego..."),
    "st_no_match": dict(en="Nothing found. Try other words or filters",
                        pt="Nada encontrado. Tente outras palavras ou filtros",
                        ru="Ничего не найдено. Попробуйте другие слова или фильтры",
                        es="No se encontró nada. Prueba otras palabras o filtros"),
    "mods_search": dict(en="Search results", pt="Resultados da busca", ru="Результаты поиска",
                        es="Resultados de búsqueda"),
    "mods_browse": dict(en="GameBanana Mods", pt="Mods do GameBanana", ru="Моды GameBanana",
                        es="Mods de GameBanana"),
    "page_word": dict(en="page", pt="página", ru="страница", es="página"),
    "mods_empty": dict(en="Nothing to show. See the status line below",
                       pt="Nada para mostrar. Veja a linha de status abaixo",
                       ru="Пусто. Смотрите строку состояния внизу",
                       es="Nada que mostrar. Mira la línea de estado de abajo"),
    "search_hint": dict(en="Click here to search mods, then press Enter",
                        pt="Clique aqui para buscar mods e pressione Enter",
                        ru="Нажмите здесь, чтобы искать моды, и Enter",
                        es="Haz clic aquí para buscar mods y pulsa Enter"),
    "btn_back": dict(en="Back", pt="Voltar", ru="Назад", es="Atrás"),
    "btn_prev": dict(en="Prev", pt="Anterior", ru="Пред.", es="Anterior"),
    "btn_next": dict(en="Next", pt="Próxima", ru="След.", es="Siguiente"),
    "btn_download_selected": dict(en="Download selected ({n})", pt="Baixar selecionados ({n})",
                                  ru="Скачать выбранные ({n})", es="Descargar seleccionados ({n})"),
    "btn_download_page": dict(en="Download page", pt="Baixar página", ru="Скачать страницу",
                              es="Descargar página"),
    "btn_on_off": dict(en="On / Off", pt="Ligar / Desligar", ru="Вкл. / Выкл.", es="Activar / Desactivar"),
    "btn_delete": dict(en="Delete", pt="Excluir", ru="Удалить", es="Eliminar"),
    "btn_confirm_delete": dict(en="Confirm delete", pt="Confirmar exclusão", ru="Подтвердить", es="Confirmar"),
    "manage_title": dict(en="Installed mods: {n}", pt="Mods instalados: {n}",
                         ru="Установленные моды: {n}", es="Mods instalados: {n}"),
    "manage_empty": dict(en="No installed mods found in the game folder",
                         pt="Nenhum mod instalado na pasta do jogo",
                         ru="В папке игры нет установленных модов",
                         es="No hay mods instalados en la carpeta del juego"),
    "off_tag": dict(en="[OFF] ", pt="[DESLIG.] ", ru="[ВЫКЛ] ", es="[DESACT.] "),
    "flt_category": dict(en="Category", pt="Categoria", ru="Категория", es="Categoría"),
    "flt_all": dict(en="All", pt="Todas", ru="Все", es="Todas"),
    "flt_sort": dict(en="Sort", pt="Ordenar", ru="Сортировка", es="Orden"),
    "sort_default": dict(en="Default", pt="Padrão", ru="По умолчанию", es="Predeterminado"),
    "sort_newest": dict(en="Newest", pt="Mais recentes", ru="Новые", es="Más recientes"),
    "sort_liked": dict(en="Most liked", pt="Mais curtidos", ru="Больше лайков", es="Más gustados"),
    "sort_viewed": dict(en="Most viewed", pt="Mais vistos", ru="Больше просмотров", es="Más vistos"),
    "flt_hide": dict(en="Hide installed", pt="Ocultar instalados", ru="Скрыть установленные",
                     es="Ocultar instalados"),
    "flt_reset": dict(en="Reset", pt="Limpar", ru="Сбросить", es="Restablecer"),
    "opt_title": dict(en="Launcher", pt="Launcher", ru="Лаунчер", es="Launcher"),
    "opt_language": dict(en="Language", pt="Idioma", ru="Язык", es="Idioma"),
    "opt_game_folder": dict(en="Game Folder", pt="Pasta do jogo", ru="Папка игры", es="Carpeta del juego"),
    "opt_browse": dict(en="Browse...", pt="Procurar...", ru="Обзор...", es="Examinar..."),
    "opt_no_folder": dict(en="No folder chosen yet", pt="Nenhuma pasta escolhida ainda",
                          ru="Папка ещё не выбрана", es="Todavía no has elegido carpeta"),
    "opt_sound": dict(en="SFX", pt="Sons", ru="Звук", es="Sonido"),
    "opt_custom": dict(en="Customization", pt="Personalização", ru="Оформление", es="Personalización"),
    "opt_color": dict(en="Buttons Color", pt="Cor dos botões", ru="Цвет кнопок", es="Color de botones"),
    "tog_bg_music": dict(en="BG Music", pt="Música de fundo", ru="Фоновая музыка", es="Música de fondo"),
    "tog_sfx": dict(en="Sounds in launcher", pt="Sons do launcher", ru="Звуки в лаунчере",
                    es="Sonidos del launcher"),
    "tog_anim": dict(en="Smooth animations", pt="Animações suaves", ru="Плавные анимации",
                     es="Animaciones suaves"),
    "tog_close": dict(en="Close launcher on game start", pt="Fechar o launcher ao abrir o jogo",
                      ru="Закрывать лаунчер при запуске игры", es="Cerrar el launcher al abrir el juego"),
    "on": dict(en="ON", pt="LIGADO", ru="ВКЛ", es="SÍ"),
    "off": dict(en="OFF", pt="DESLIGADO", ru="ВЫКЛ", es="NO"),
    "acc_default": dict(en="Default", pt="Padrão", ru="По умолчанию", es="Predeterminado"),
    "acc_cyan": dict(en="Cyan", pt="Ciano", ru="Голубой", es="Cian"),
    "acc_red": dict(en="Red", pt="Vermelho", ru="Красный", es="Rojo"),
    "acc_purple": dict(en="Purple", pt="Roxo", ru="Фиолетовый", es="Morado"),
    "acc_green": dict(en="Green", pt="Verde", ru="Зелёный", es="Verde"),
    "acc_custom": dict(en="Custom", pt="Personalizado", ru="Свой", es="Personalizado"),
    "best_title": dict(en="Best of today", pt="Melhor de hoje", ru="Лучший мод дня", es="Lo mejor de hoy"),
    "best_loading": dict(en="Loading...", pt="Carregando...", ru="Загружаю...", es="Cargando..."),
    "best_none": dict(en="No mods added today yet", pt="Nenhum mod adicionado hoje ainda",
                      ru="Сегодня новых модов пока нет", es="Hoy aún no hay mods nuevos"),
    "best_error": dict(en="Could not load today's best mod", pt="Não foi possível carregar o destaque de hoje",
                       ru="Не удалось загрузить лучший мод дня", es="No se pudo cargar el mod destacado de hoy"),
    "best_likes": dict(en="Likes: {n}", pt="Curtidas: {n}", ru="Лайков: {n}", es="Me gusta: {n}"),
    "opt_menu_bg": dict(en="Menu BG", pt="Fundo do menu", ru="Фон меню", es="Fondo del menú"),
    "opt_music": dict(en="Menu Music", pt="Música do menu", ru="Музыка меню", es="Música del menú"),
    "opt_buttons": dict(en="Buttons position", pt="Posição dos botões", ru="Расположение кнопок",
                        es="Posición de los botones"),
    "bg_dynamic": dict(en="Dynamic", pt="Dinâmico", ru="Динамичный", es="Dinámico"),
    "bg_pico": dict(en="PicoBG (Animated)", pt="PicoBG (Animado)", ru="PicoBG (анимированный)",
                    es="PicoBG (animado)"),
    "music_bg": dict(en="Fresh (Chill Mix)", pt="Fresh (Chill Mix)", ru="Fresh (Chill Mix)", es="Fresh (Chill Mix)"),
    "music_pico": dict(en="Up In Flames", pt="Up In Flames", ru="Up In Flames", es="Up In Flames"),
    "pos_down": dict(en="Down", pt="Embaixo", ru="Снизу", es="Abajo"),
    "pos_left": dict(en="Left", pt="Esquerda", ru="Слева", es="Izquierda"),
    "pos_right": dict(en="Right", pt="Direita", ru="Справа", es="Derecha"),
    "pos_up": dict(en="Up", pt="Em cima", ru="Сверху", es="Arriba"),
    "st_no_video": dict(en="The animated background needs opencv-python and assets/PicoBGLoop.mp4",
                        pt="O fundo animado precisa de opencv-python e de assets/PicoBGLoop.mp4",
                        ru="Для анимированного фона нужны opencv-python и assets/PicoBGLoop.mp4",
                        es="El fondo animado necesita opencv-python y assets/PicoBGLoop.mp4"),
    "builds_title": dict(en="Builds", pt="Versões", ru="Сборки", es="Versiones"),
    "builds_current": dict(en="Current GAME build: {name}", pt="Versão do GAME: {name}",
                           ru="Сборка для GAME: {name}", es="Versión para GAME: {name}"),
    "builds_none": dict(en="No build chosen yet", pt="Nenhuma versão escolhida ainda",
                        ru="Сборка ещё не выбрана", es="Todavía no hay versión elegida"),
    "builds_empty": dict(en="No builds yet: install one below or add a folder",
                         pt="Nenhuma versão ainda: instale uma abaixo ou adicione uma pasta",
                         ru="Сборок пока нет: установите ниже или добавьте папку",
                         es="Aún no hay versiones: instala una abajo o añade una carpeta"),
    "builds_installed": dict(en="Installed builds", pt="Versões instaladas", ru="Установленные сборки",
                             es="Versiones instaladas"),
    "builds_add": dict(en="Install a new build", pt="Instalar uma nova versão", ru="Установить новую сборку",
                       es="Instalar una versión nueva"),
    "st_no_vcredist": dict(en="Microsoft Visual C++ 2015-2022 (x64) is missing: {dll} not found. Install it and restart the game",
                           pt="Falta o Microsoft Visual C++ 2015-2022 (x64): {dll} não encontrado. Instale e reinicie o jogo",
                           ru="Нет Microsoft Visual C++ 2015–2022 (x64): не найден {dll}. Установите его и перезапустите игру",
                           es="Falta Microsoft Visual C++ 2015-2022 (x64): no se encontró {dll}. Instálalo y reinicia el juego"),
    "setup_title": dict(en="First setup", pt="Configuração inicial", ru="Стартовая настройка", es="Configuración inicial"),
    "setup_step": dict(en="Step {n} of {total}: {name}", pt="Passo {n} de {total}: {name}", ru="Шаг {n} из {total}: {name}", es="Paso {n} de {total}: {name}"),
    "setup_s_build": dict(en="First build", pt="Primeira build", ru="Первая сборка", es="Primera versión"),
    "setup_change_later": dict(en="You can change all of this later in OPTIONS", pt="Tudo isso pode ser mudado depois em OPÇÕES", ru="Всё это можно изменить позже во вкладке «Опции»", es="Todo esto se puede cambiar luego en OPCIONES"),
    "setup_pick_lang": dict(en="Choose your language", pt="Escolha o idioma", ru="Выберите язык", es="Elige tu idioma"),
    "setup_hint_close": dict(en="When a game starts, the launcher closes by itself", pt="Quando um jogo abre, o launcher fecha sozinho", ru="Когда запускается игра, лаунчер закрывается сам", es="Cuando se abre un juego, el launcher se cierra solo"),
    "setup_hint_sound": dict(en="Background music in the launcher and the sounds of its buttons", pt="Música de fundo no launcher e sons dos botões", ru="Фоновая музыка в лаунчере и звуки его кнопок", es="Música de fondo del launcher y sonidos de sus botones"),
    "setup_skip": dict(en="Skip setup", pt="Pular", ru="Пропустить", es="Omitir"),
    "setup_back": dict(en="Back", pt="Voltar", ru="Назад", es="Atrás"),
    "setup_next": dict(en="Next", pt="Avançar", ru="Далее", es="Siguiente"),
    "setup_done_title": dict(en="All set!", pt="Tudo pronto!", ru="Всё готово!", es="¡Todo listo!"),
    "setup_done_text": dict(en="Next, install the first build of the game, or add a folder where it is already unpacked.", pt="Agora instale a primeira build do jogo ou adicione uma pasta onde ela já está extraída.", ru="Дальше установите первую сборку игры или добавьте папку, где она уже распакована.", es="Ahora instala la primera versión del juego o añade la carpeta donde ya está descomprimida."),
    "setup_install": dict(en="Install a build", pt="Instalar uma build", ru="Установить сборку", es="Instalar una versión"),
    "setup_add_folder": dict(en="Add from folder", pt="Adicionar de uma pasta", ru="Добавить из папки", es="Añadir desde carpeta"),
    "setup_later": dict(en="Later", pt="Depois", ru="Позже", es="Más tarde"),
    "bg_christmas": dict(en="Christmas", pt="Natal", ru="Рождество", es="Navidad"),
    "music_bro": dict(en="Bro", pt="Bro", ru="Bro", es="Bro"),
    "music_eggnog": dict(en="Eggnog", pt="Eggnog", ru="Eggnog", es="Eggnog"),
    "music_eggnog_erect": dict(en="Eggnog Erect", pt="Eggnog Erect", ru="Eggnog Erect", es="Eggnog Erect"),
    "tog_gb_links": dict(en="1-click install links", pt="Links de instalação em 1 clique",
                         ru="Ссылки «установка в 1 клик»", es="Enlaces de instalación con 1 clic"),
    "st_link_bad": dict(en="This is not a mod link: {link}", pt="Este não é um link de mod: {link}",
                        ru="Это не ссылка на мод: {link}", es="Este no es un enlace de mod: {link}"),
    "st_link_error": dict(en="Could not register the polymod: link: {e}",
                          pt="Não foi possível registrar o link polymod: {e}",
                          ru="Не удалось зарегистрировать ссылку polymod: {e}",
                          es="No se pudo registrar el enlace polymod: {e}"),
    "st_no_music": dict(en="The music file {name} is not in assets: the default music plays",
                        pt="O arquivo de música {name} não está em assets: toca a música padrão",
                        ru="Файла музыки {name} нет в assets: играет музыка по умолчанию",
                        es="El archivo de música {name} no está en assets: suena la música predeterminada"),
    "st_no_christmas": dict(en="BGchristmas.png is not in assets: the default background is shown",
                            pt="BGchristmas.png não está em assets: mostra o fundo padrão",
                            ru="Файла BGchristmas.png нет в assets: показан фон по умолчанию",
                            es="BGchristmas.png no está en assets: se muestra el fondo predeterminado"),
    "st_dl_start": dict(en="Downloading {name}...", pt="Baixando {name}...", ru="Скачиваю {name}...", es="Descargando {name}..."),
    "st_dl_progress": dict(en="Downloading {name}: {pct}%", pt="Baixando {name}: {pct}%", ru="Скачиваю {name}: {pct}%", es="Descargando {name}: {pct}%"),
    "st_dl_failed": dict(en="Could not download {name}: {error}", pt="Não foi possível baixar {name}: {error}", ru="Не удалось скачать {name}: {error}", es="No se pudo descargar {name}: {error}"),
    "st_dl_not_zip": dict(en="{name} is not a ZIP archive: only ZIP can be installed for now", pt="{name} não é um arquivo ZIP: por enquanto só ZIP pode ser instalado", ru="{name} не ZIP-архив: пока можно устанавливать только ZIP", es="{name} no es un archivo ZIP: por ahora solo se puede instalar ZIP"),
    "st_dl_host": dict(en="The link does not point to GameBanana, nothing was downloaded", pt="O link não aponta para o GameBanana, nada foi baixado", ru="Ссылка ведёт не на GameBanana, ничего не скачано", es="El enlace no apunta a GameBanana, no se descargó nada"),
    "st_dl_no_folder": dict(en="Choose the game folder in OPTIONS before installing a 1-Click mod", pt="Escolha a pasta do jogo em OPÇÕES antes de instalar um mod com 1 clique", ru="Сначала выберите папку игры в ОПЦИЯХ", es="Elige la carpeta del juego en OPCIONES antes de instalar con 1 clic"),
    "st_dl_busy": dict(en="Another 1-Click download is in progress", pt="Outro download com 1 clique já está em andamento", ru="Уже идёт другая загрузка с 1 клика", es="Ya hay otra descarga con 1 clic en curso"),
    "st_dl_cancelled": dict(en="Installation of {name} was cancelled", pt="A instalação de {name} foi cancelada", ru="Установка {name} отменена", es="Se canceló la instalación de {name}"),
    "modal_title": dict(en="Unusual files in this mod", pt="Arquivos incomuns neste mod", ru="В моде есть необычные файлы", es="Archivos inusuales en este mod"),
    "modal_text": dict(en="This archive contains programs or scripts: {files}. Install it anyway?", pt="Este arquivo contém programas ou scripts: {files}. Instalar mesmo assim?", ru="В архиве есть программы или скрипты: {files}. Всё равно установить?", es="Este archivo contiene programas o scripts: {files}. ¿Instalar de todos modos?"),
    "modal_install": dict(en="Install anyway", pt="Instalar mesmo assim", ru="Всё равно установить", es="Instalar de todos modos"),
    "modal_cancel": dict(en="Cancel", pt="Cancelar", ru="Отмена", es="Cancelar"),
    "st_link_file_bad": dict(en="Could not read this file link. Check its format, without angle brackets: {link}",
                             pt="Não entendi este link de arquivo. Confira o formato, sem colchetes angulares: {link}",
                             ru="Не понял ссылку на файл. Проверьте формат, без угловых скобок: {link}",
                             es="No entendí este enlace de archivo. Revisa el formato, sin paréntesis angulares: {link}"),
    "card_download": dict(en="Downloading {pct}%", pt="Baixando {pct}%", ru="Скачивание {pct}%", es="Descargando {pct}%"),
    "card_download_unknown": dict(en="Downloading...", pt="Baixando...", ru="Скачивание...", es="Descargando..."),
    "card_check": dict(en="Checking the archive...", pt="Verificando o arquivo...", ru="Проверка архива...", es="Comprobando el archivo..."),
    "card_install": dict(en="Installing...", pt="Instalando...", ru="Установка...", es="Instalando..."),
    "card_confirm": dict(en="Waiting for your answer", pt="Aguardando sua resposta", ru="Ждёт подтверждения", es="Esperando tu respuesta"),
    "card_done": dict(en="Installed", pt="Instalado", ru="Установлено", es="Instalado"),
    "card_cancelled": dict(en="Cancelled", pt="Cancelado", ru="Отменено", es="Cancelado"),
    "card_cancel": dict(en="Cancel", pt="Cancelar", ru="Отмена", es="Cancelar"),
    "card_close": dict(en="Close", pt="Fechar", ru="Закрыть", es="Cerrar"),
    "builds_add_folder": dict(en="Add from folder...", pt="Adicionar de uma pasta...",
                              ru="Добавить из папки...", es="Añadir desde carpeta..."),
    "builds_use": dict(en="Use for GAME", pt="Usar no GAME", ru="Для GAME", es="Usar en GAME"),
    "builds_remove": dict(en="Remove from list", pt="Tirar da lista", ru="Убрать из списка",
                          es="Quitar de la lista"),
    "builds_install": dict(en="Install", pt="Instalar", ru="Установить", es="Instalar"),
    "builds_now": dict(en="NOW", pt="AGORA", ru="СЕЙЧАС", es="AHORA"),
    "builds_kind_custom": dict(en="Own folder", pt="Pasta própria", ru="Своя папка", es="Carpeta propia"),
    "builds_release_title": dict(en="{name}: versions", pt="{name}: versões", ru="{name}: версии",
                                 es="{name}: versiones"),
    "builds_loading": dict(en="Loading versions...", pt="Carregando versões...", ru="Загружаю версии...",
                           es="Cargando versiones..."),
    "builds_no_versions": dict(en="No versions with a zip for this system",
                               pt="Nenhuma versão com zip para este sistema",
                               ru="Нет версий с zip-архивом для этой системы",
                               es="No hay versiones con zip para este sistema"),
    "builds_fetch_failed": dict(en="Could not get the list: {e}", pt="Não foi possível obter a lista: {e}",
                                ru="Не удалось получить список: {e}", es="No se pudo obtener la lista: {e}"),
    "builds_pick_version": dict(en="Choose a version first", pt="Escolha uma versão primeiro",
                                ru="Сначала выберите версию", es="Primero elige una versión"),
    "builds_busy": dict(en="Wait until the install is finished", pt="Espere a instalação terminar",
                        ru="Дождитесь окончания установки", es="Espera a que termine la instalación"),
    "builds_installing": dict(en="Installing {name}... {p}%", pt="Instalando {name}... {p}%",
                              ru="Устанавливаю {name}... {p}%", es="Instalando {name}... {p}%"),
    "builds_done": dict(en="Installed {name}. It is now the GAME build",
                        pt="{name} instalada. Agora ela é a versão do GAME",
                        ru="Установлено: {name}. Теперь это сборка для GAME",
                        es="Instalada {name}. Ahora es la versión de GAME"),
    "builds_failed": dict(en="Install failed: {e}", pt="A instalação falhou: {e}", ru="Ошибка установки: {e}",
                          es="Error al instalar: {e}"),
    "builds_removed": dict(en="Removed from the list. The files stay on the disk",
                           pt="Removida da lista. Os arquivos continuam no disco",
                           ru="Убрано из списка. Файлы остались на диске",
                           es="Quitada de la lista. Los archivos siguen en el disco"),
    "builds_used": dict(en="GAME will start {name}", pt="O GAME vai abrir {name}",
                        ru="Кнопка GAME запустит {name}", es="GAME abrirá {name}"),
    "build_caption": dict(en="Build: {name}", pt="Versão: {name}", ru="Сборка: {name}", es="Versión: {name}"),
    "opt_reset": dict(en="Reset settings", pt="Redefinir configurações", ru="Сбросить настройки", es="Restablecer ajustes"),
    "opt_reset_confirm": dict(en="Confirm reset", pt="Confirmar", ru="Точно сбросить?", es="¿Seguro?"),
    "opt_open_log": dict(en="Open log", pt="Abrir registro", ru="Открыть журнал", es="Abrir registro"),
    "st_reset_ask": dict(en="Click Reset settings again within 6 seconds",
                         pt="Clique em Redefinir configurações de novo em 6 segundos",
                         ru="Нажмите «Сбросить настройки» ещё раз в течение 6 секунд",
                         es="Pulsa Restablecer ajustes otra vez en 6 segundos"),
    "st_settings_reset": dict(en="Settings reset: the game folder, the builds and the language are kept",
                              pt="Configurações redefinidas: pasta do jogo, versões e idioma foram mantidos",
                              ru="Настройки сброшены: папка игры, сборки и язык сохранены",
                              es="Ajustes restablecidos: se mantienen la carpeta del juego, las versiones y el idioma"),
    "st_log_failed": dict(en="Could not open the log: {e}", pt="Não foi possível abrir o registro: {e}",
                          ru="Не удалось открыть журнал: {e}", es="No se pudo abrir el registro: {e}"),
    "mod_author": dict(en="By {name}", pt="Por {name}", ru="Автор: {name}", es="Por {name}"),
    "mod_stat_likes": dict(en="likes", pt="curtidas", ru="лайков", es="me gusta"),
    "mod_stat_views": dict(en="views", pt="visualizações", ru="просмотров", es="vistas"),
    "mod_stat_downloads": dict(en="downloads", pt="downloads", ru="скачиваний", es="descargas"),
    "mod_stat_comments": dict(en="comments", pt="comentários", ru="комментариев", es="comentarios"),
    "mod_files": dict(en="Files", pt="Arquivos", ru="Файлы", es="Archivos"),
    "mod_download": dict(en="Download", pt="Baixar", ru="Скачать", es="Descargar"),
    "mod_comments": dict(en="Comments", pt="Comentários", ru="Комментарии", es="Comentarios"),
    "mod_no_files": dict(en="No files", pt="Nenhum arquivo", ru="Файлов нет", es="No hay archivos"),
    "mod_no_images": dict(en="No screenshots", pt="Sem imagens", ru="Скриншотов нет", es="Sin capturas"),
    "mod_no_comments": dict(en="No comments yet", pt="Ainda sem comentários", ru="Комментариев пока нет",
                            es="Aún no hay comentarios"),
    "mod_comments_unavailable": dict(en="Comments could not be loaded: open the page on the site",
                                     pt="Não foi possível carregar os comentários: abra a página no site",
                                     ru="Не удалось загрузить комментарии: откройте страницу на сайте",
                                     es="No se pudieron cargar los comentarios: abre la página en el sitio"),
    "mod_open_site": dict(en="Open on GameBanana", pt="Abrir no GameBanana", ru="Открыть на GameBanana",
                          es="Abrir en GameBanana"),
    "mod_error": dict(en="Could not load the mod: {e}", pt="Não foi possível carregar o mod: {e}",
                      ru="Не удалось загрузить мод: {e}", es="No se pudo cargar el mod: {e}"),
    "mod_not_zip": dict(en="This file is not a zip: it opens in the browser",
                        pt="Este arquivo não é zip: ele abre no navegador",
                        ru="Это не zip-архив: файл откроется в браузере",
                        es="Este archivo no es zip: se abre en el navegador"),
    "mod_loading": dict(en="Loading...", pt="Carregando...", ru="Загрузка...", es="Cargando..."),
    "builds_delete": dict(en="Delete from disk", pt="Apagar do disco", ru="Удалить с диска", es="Borrar del disco"),
    "builds_delete_ask": dict(en="Click again to delete {name} with all its files and mods",
                              pt="Clique de novo para apagar {name} com todos os arquivos e mods",
                              ru="Нажмите ещё раз, чтобы удалить {name} со всеми файлами и модами",
                              es="Pulsa otra vez para borrar {name} con todos sus archivos y mods"),
    "builds_deleting": dict(en="Deleting {name}...", pt="Apagando {name}...", ru="Удаляю {name}...",
                            es="Borrando {name}..."),
    "builds_deleted": dict(en="Deleted {name} from the disk", pt="{name} apagada do disco",
                           ru="{name} удалена с диска", es="{name} borrada del disco"),
    "builds_delete_failed": dict(en="Could not delete: {e}", pt="Não foi possível apagar: {e}",
                                 ru="Не удалось удалить: {e}", es="No se pudo borrar: {e}"),
    "builds_delete_custom": dict(en="This is a folder you added: remove it from the list instead (the files stay)",
                                 pt="Esta é uma pasta que você adicionou: tire-a da lista (os arquivos ficam)",
                                 ru="Это папка, которую вы добавили: уберите её из списка (файлы останутся)",
                                 es="Es una carpeta que añadiste: quítala de la lista (los archivos se quedan)"),
    "builds_delete_running": dict(en="Close the game before deleting a build",
                                  pt="Feche o jogo antes de apagar uma versão",
                                  ru="Закройте игру, прежде чем удалять сборку",
                                  es="Cierra el juego antes de borrar una versión"),
    "st_video_cv2": dict(en="PicoBG needs opencv-python: run pip install opencv-python",
                         pt="O PicoBG precisa do opencv-python: rode pip install opencv-python",
                         ru="Для PicoBG нужен opencv-python: выполните pip install opencv-python",
                         es="PicoBG necesita opencv-python: ejecuta pip install opencv-python"),
    "st_video_file": dict(en="PicoBG: assets/PicoBGLoop.mp4 not found",
                          pt="PicoBG: assets/PicoBGLoop.mp4 não encontrado",
                          ru="PicoBG: не найден файл assets/PicoBGLoop.mp4",
                          es="PicoBG: no se encuentra assets/PicoBGLoop.mp4"),
    "st_video_open": dict(en="PicoBG: OpenCV cannot open the video ({e})",
                          pt="PicoBG: o OpenCV não abriu o vídeo ({e})",
                          ru="PicoBG: OpenCV не открыл видео ({e})",
                          es="PicoBG: OpenCV no pudo abrir el vídeo ({e})"),
    "st_video_error": dict(en="PicoBG stopped: {e}", pt="O PicoBG parou: {e}", ru="PicoBG остановлен: {e}",
                           es="PicoBG se detuvo: {e}"),
    "btn_check": dict(en="Mod check", pt="Verificar mods", ru="Проверка модов", es="Revisar mods"),
    "btn_check_updates": dict(en="Check updates", pt="Buscar updates", ru="Проверить", es="Buscar"),
    "btn_update": dict(en="Update", pt="Atualizar", ru="Обновить", es="Actualizar"),
    "btn_update_all": dict(en="Update all", pt="Atualizar tudo", ru="Обновить всё", es="Actualizar todo"),
    "check_title": dict(en="Mod check", pt="Verificação de mods", ru="Проверка модов", es="Revisión de mods"),
    "check_summary": dict(en="Updates: {u} · Conflicts: {c} · No source: {x}",
                          pt="Atualizações: {u} · Conflitos: {c} · Sem origem: {x}",
                          ru="Обновления: {u} · Конфликты: {c} · Без источника: {x}",
                          es="Actualizaciones: {u} · Conflictos: {c} · Sin origen: {x}"),
    "check_hint": dict(en="Press Check updates to look for newer versions on GameBanana.",
                       pt="Clique em Buscar updates para procurar versões novas no GameBanana.",
                       ru="Нажмите «Проверить», чтобы найти новые версии на GameBanana.",
                       es="Pulsa Buscar para buscar versiones nuevas en GameBanana."),
    "check_none": dict(en="No updates and no conflicts.", pt="Nenhuma atualização e nenhum conflito.",
                       ru="Обновлений и конфликтов нет.", es="No hay actualizaciones ni conflictos."),
    "check_scanning": dict(en="Looking for conflicts…", pt="Procurando conflitos…", ru="Ищу конфликты…",
                           es="Buscando conflictos…"),
    "check_upd_row": dict(en="New file: {file}", pt="Novo arquivo: {file}", ru="Новый файл: {file}",
                          es="Archivo nuevo: {file}"),
    "check_conf_row": dict(en="{n} shared file(s), e.g. {ex}", pt="{n} arquivo(s) em comum, ex.: {ex}",
                           ru="Общих файлов: {n}, например: {ex}", es="Archivos compartidos: {n}, p. ej.: {ex}"),
    "st_check_progress": dict(en="Checking {i} of {n}…", pt="Verificando {i} de {n}…", ru="Проверяю {i} из {n}…",
                              es="Comprobando {i} de {n}…"),
    "st_check_found": dict(en="Updates: {n}. Could not check: {f}.",
                           pt="Atualizações: {n}. Não foi possível verificar: {f}.",
                           ru="Обновлений: {n}. Не удалось проверить: {f}.",
                           es="Actualizaciones: {n}. No se pudieron comprobar: {f}."),
    "st_check_clean": dict(en="All checked mods are up to date.", pt="Todos os mods verificados estão atualizados.",
                           ru="Все проверенные моды актуальны.", es="Todos los mods comprobados están al día."),
    "st_check_busy": dict(en="Wait until the current task finishes.", pt="Aguarde a tarefa atual terminar.",
                          ru="Дождитесь окончания текущей задачи.", es="Espera a que termine la tarea actual."),
    "st_check_game": dict(en="Close the game before updating mods.", pt="Feche o jogo antes de atualizar os mods.",
                          ru="Закройте игру, прежде чем обновлять моды.",
                          es="Cierra el juego antes de actualizar los mods."),
    "st_check_err": dict(en="Could not check for updates: {e}", pt="Não foi possível verificar atualizações: {e}",
                         ru="Не удалось проверить обновления: {e}", es="No se pudieron buscar actualizaciones: {e}"),
    "st_update_one": dict(en="Updating {name}…", pt="Atualizando {name}…", ru="Обновляю {name}…",
                          es="Actualizando {name}…"),
    "st_update_ok": dict(en="Updated {name}. The old version is in {dir}.",
                         pt="{name} atualizado. A versão antiga está em {dir}.",
                         ru="{name} обновлён. Старая версия в папке {dir}.",
                         es="{name} actualizado. La versión anterior está en {dir}."),
    "st_update_err": dict(en="Could not update {name}: {e}", pt="Não foi possível atualizar {name}: {e}",
                          ru="Не удалось обновить {name}: {e}", es="No se pudo actualizar {name}: {e}"),
    "st_update_all": dict(en="Updated: {n}. Errors: {e}.", pt="Atualizados: {n}. Erros: {e}.",
                          ru="Обновлено: {n}. Ошибок: {e}.", es="Actualizados: {n}. Errores: {e}."),
    "journal_title": dict(en="Game journal", pt="Diário do jogo", ru="Журнал игры", es="Diario del juego"),
    "journal_stats": dict(en="Played: {t} · Launches: {n} · Most played: {b}",
                          pt="Jogado: {t} · Aberturas: {n} · Mais jogado: {b}",
                          ru="Всего играли: {t} · Запусков: {n} · Чаще всего: {b}",
                          es="Jugado: {t} · Inicios: {n} · Más jugado: {b}"),
    "jn_col_when": dict(en="Launched", pt="Abertura", ru="Запуск", es="Inicio"),
    "jn_col_build": dict(en="Build", pt="Versão", ru="Сборка", es="Versión"),
    "jn_col_mods": dict(en="Mods", pt="Mods", ru="Моды", es="Mods"),
    "jn_col_time": dict(en="Time", pt="Tempo", ru="Время", es="Tiempo"),
    "jn_mods_n": dict(en="{n} mods", pt="{n} mods", ru="Модов: {n}", es="Mods: {n}"),
    "jn_empty": dict(en="No launches yet. Start the game and it will be logged here.",
                     pt="Nenhuma abertura ainda. Inicie o jogo e ele aparecerá aqui.",
                     ru="Запусков пока нет. Запустите игру, и она появится здесь.",
                     es="Todavía no hay inicios. Abre el juego y aparecerá aquí."),
    "jn_mods_list": dict(en="Mods in that launch: {m}", pt="Mods nessa abertura: {m}",
                         ru="Моды в этом запуске: {m}", es="Mods en ese inicio: {m}"),
    "jn_no_mods": dict(en="No mods were turned on in that launch", pt="Nenhum mod estava ativo nessa abertura",
                       ru="В этом запуске модов не было", es="En ese inicio no había mods activos"),
    "btn_clear": dict(en="Clear", pt="Limpar", ru="Очистить", es="Borrar"),
    "btn_clear_again": dict(en="Click again", pt="Clique de novo", ru="Ещё раз", es="Otra vez"),
    "st_journal_clear_ask": dict(en="Click again to erase the whole journal",
                                 pt="Clique de novo para apagar todo o diário",
                                 ru="Нажмите ещё раз, чтобы стереть весь журнал",
                                 es="Pulsa otra vez para borrar todo el diario"),
    "st_journal_cleared": dict(en="Journal cleared", pt="Diário limpo", ru="Журнал очищен", es="Diario borrado"),
    "dur_m": dict(en="{m} min", pt="{m} min", ru="{m} мин", es="{m} min"),
    "dur_hm": dict(en="{h} h {m} min", pt="{h} h {m} min", ru="{h} ч {m} мин", es="{h} h {m} min"),
    "journal_btn": dict(en="Journal", pt="Diário", ru="Журнал", es="Diario"),
    "dl_progress": dict(en="Downloading {i} of {n} · {p}%", pt="Baixando {i} de {n} · {p}%",
                        ru="Скачиваю {i} из {n} · {p}%", es="Descargando {i} de {n} · {p}%"),
    "dl_busy": dict(en="Wait until the current download finishes", pt="Aguarde o download atual terminar",
                    ru="Дождитесь окончания текущей загрузки", es="Espera a que termine la descarga actual"),
    "flt_engine": dict(en="Engine", pt="Motor", ru="Движок", es="Motor"),
    "tile_stats": dict(en="{l} likes · {v} views", pt="{l} curtidas · {v} views", ru="{l} лайков · {v} просмотров",
                       es="{l} me gusta · {v} vistas"),
    "tile_queued": dict(en="Waiting", pt="Aguardando", ru="В очереди", es="En cola"),
    "sel_count": dict(en="Selected: {n}", pt="Selecionados: {n}", ru="Выбрано: {n}", es="Seleccionados: {n}"),
    "sel_hint": dict(en="Click a mod to pick it, then press Download", pt="Clique num mod para escolhê-lo e depois em Baixar",
                     ru="Нажмите на мод, чтобы выбрать его, и затем «Скачать»", es="Haz clic en un mod para elegirlo y luego pulsa Descargar"),
    "sel_more": dict(en="and {n} more", pt="e mais {n}", ru="и ещё {n}", es="y {n} más"),
    "sel_clear": dict(en="Clear selection", pt="Limpar seleção", ru="Снять выбор", es="Quitar selección"),
    "mods_back": dict(en="Back", pt="Voltar", ru="Назад", es="Atrás"),
    "src_web": dict(en="GameBanana", pt="GameBanana", ru="GameBanana", es="GameBanana"),
    "src_bm": dict(en="Bookmarks", pt="Favoritos", ru="Закладки", es="Favoritos"),
    "bm_empty": dict(en="No bookmarks yet. Click ★ on a mod to add it.",
                     pt="Ainda não há favoritos. Clique em ★ num mod para adicioná-lo.",
                     ru="Закладок пока нет. Нажмите ★ на моде, чтобы добавить его.",
                     es="Todavía no hay favoritos. Haz clic en ★ en un mod para añadirlo."),
    "card_by": dict(en="by {a}", pt="por {a}", ru="от {a}", es="por {a}"),
    "hero_open": dict(en="Open", pt="Abrir", ru="Открыть", es="Abrir"),
    "hero_pick": dict(en="Select", pt="Escolher", ru="Выбрать", es="Elegir"),
    "bm_add": dict(en="Bookmark", pt="Favoritar", ru="В закладки", es="Guardar"),
    "bm_remove": dict(en="Unbookmark", pt="Desfavoritar", ru="Из закладок", es="Quitar"),
    "mods_count": dict(en="Found: {n}", pt="Encontrados: {n}", ru="Найдено: {n}", es="Encontrados: {n}"),
    "page_n": dict(en="Page {n}", pt="Página {n}", ru="Стр. {n}", es="Pág. {n}"),
    "bm_added": dict(en="Added to bookmarks: {name}", pt="Adicionado aos favoritos: {name}",
                     ru="Добавлено в закладки: {name}", es="Añadido a favoritos: {name}"),
    "bm_removed": dict(en="Removed from bookmarks: {name}", pt="Removido dos favoritos: {name}",
                       ru="Убрано из закладок: {name}", es="Quitado de favoritos: {name}"),
}

def tr(key, **kw):
    entry = STRINGS[key]
    text = entry.get(LANG) or entry["en"]
    return text.format(**kw) if kw else text


def set_language(code):
    global LANG
    LANG = code if code in dict(LANGUAGES) else "en"


def font_path():
    path = os.path.join(ASSETS, FONT_FILE.get(LANG, OTHER_FONT))
    if not os.path.isfile(path):
        path = os.path.join(ASSETS, FONT_FILE["en"])
    return path


def art_path(name):
    """assets/<lang>/<name> is used when you made a translated picture, otherwise the default one."""
    local = os.path.join(ASSETS, LANG, name)
    return local if os.path.isfile(local) else os.path.join(ASSETS, name)


def mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def src_label(kind, total):
    return tr("src_search") if kind == "search" else tr("src_list", n=total)


def later(key, **kw):
    """Text that is translated when it is drawn, so a status line follows a language change."""
    return lambda: tr(key, **kw)


def found_text(n, kind, total):
    return lambda: tr("st_found", n=n, src=src_label(kind, total))


def hex_rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


LINK_SCHEME = "polymod"
LINK_PORT = int(os.environ.get("POLYMOD_LINK_PORT", "47613"))   # where a second launch hands its link over


def cover_picture(img, w, h):
    """The picture scaled to cover w x h with its middle kept: nothing is stretched."""
    scale = max(w / img.get_width(), h / img.get_height())
    big = pygame.transform.smoothscale(img, (round(img.get_width() * scale), round(img.get_height() * scale)))
    x, y = (big.get_width() - w) // 2, (big.get_height() - h) // 2
    return big.subsurface(pygame.Rect(x, y, w, h)).copy()


def clean_link(text):
    """A link as the launcher reads it: full-width and other compatibility forms made plain, and the invisible
    characters that some copies bring (zero-width spaces, byte order marks) removed, and so are the angle brackets
    of a copied placeholder."""
    text = unicodedata.normalize("NFKC", text or "")
    return "".join(ch for ch in text if unicodedata.category(ch) != "Cf" and ch not in "<>").strip()


def mod_id_from_link(text):
    """The GameBanana mod ID in a polymod: link (what a 1-click button sends), a mod page link or a bare ID.
    None for anything else, such as game, tool or sound links."""
    text = clean_link(unquote((text or "").strip().strip('"')))
    head = re.match(r"(?i)polymod:/{0,2}", text)
    if head:
        text = text[head.end():].strip().rstrip("/")
        found = re.search(r"(?i)(?<![a-z])mod[^a-z0-9]{1,4}(\d+)", text) or re.search(r"(?i)(?:^|/)mods/(\d+)", text)
        if found:
            return int(found.group(1))
        if re.search(r"(?i)(?<![a-z])[a-z]{3,}[^a-z0-9]{1,4}\d+\s*$", text):
            return None
        return int(text) if text.isdigit() else None
    found = re.search(r"(?i)(?:^|/)mods/(\d+)", text) or re.fullmatch(r"(\d{5,})", text)
    return int(found.group(1)) if found else None


SAFE_MARKS = {"【": "[", "】": "]", "［": "[", "］": "]", "（": "(", "）": ")", "：": ":", "；": ";",
              "，": ",", "｜": "|", "！": "!", "？": "?", "＆": "&", "＊": "*", "＋": "+", "－": "-", "／": "/",
              "＝": "=", "“": '"', "”": '"', "„": '"', "‘": "'", "’": "'", "…": "...", "–": "-", "—": "-",
              "\u00a0": " ", "\u3000": " "}


def glyph_ok(font, ch):
    """True when the font has a picture for the character."""
    try:
        return font.metrics(ch)[0] is not None
    except Exception:
        return ch.isascii()


def printable_text(text, font):
    """The text as the font can draw it. Full-width and curly brackets and quotes become plain ones; any other
    character the font has no picture for is left out, so no empty squares show on the screen."""
    out = []
    for ch in text:
        if ch in SAFE_MARKS:
            out.append(SAFE_MARKS[ch])
        elif ch.isspace() or glyph_ok(font, ch):
            out.append(ch)
    return "".join(out)


def parse_install_link(text):
    """The archive URL and mod ID of a 1-Click link, polymod:<archive URL>,Mod,<mod ID>. None for other links."""
    text = clean_link(unquote((text or "").strip().strip('"')))
    head = re.match(r"(?i)polymod:/{0,2}", text)
    if not head:
        return None
    found = re.match(r"(https?://\S*?/\d+),\s*([A-Za-z]+)\s*,\s*(\d+)\s*/?$", text[head.end():].strip())
    if not found or found.group(2).lower() != "mod":
        return None
    return {"url": found.group(1), "id": int(found.group(3))}


def is_gamebanana_url(url):
    """True for an https link to GameBanana itself, its file servers included."""
    parts = urlsplit(url or "")
    host = (parts.hostname or "").lower()
    return parts.scheme == "https" and (host == "gamebanana.com" or host.endswith(".gamebanana.com"))


def send_link_to_open_launcher(text):
    """Passes a link to a launcher that is already open. False when none is open."""
    try:
        with socket.create_connection(("127.0.0.1", LINK_PORT), timeout=0.5) as conn:
            conn.sendall((text.strip() + "\n").encode("utf-8"))
        return True
    except OSError:
        return False


def listen_for_links(on_link):
    """Takes the links that other launches send, in a background thread. False when the port is already taken."""
    try:
        server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        if os.name != "nt":                          # a port left in TIME_WAIT by an earlier launch must not block this one
            server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind(("127.0.0.1", LINK_PORT))
        server.listen(4)
    except OSError:
        return False

    def serve():
        while True:
            try:
                conn, _ = server.accept()
            except OSError:
                return
            data = b""
            with conn:
                conn.settimeout(2)
                try:
                    while b"\n" not in data and len(data) < 4096:
                        chunk = conn.recv(1024)
                        if not chunk:
                            break
                        data += chunk
                except OSError:
                    pass
            for line in data.decode("utf-8", "replace").splitlines():
                if line.strip():
                    on_link(line.strip())

    threading.Thread(target=serve, daemon=True).start()
    return True


def link_command():
    """The command Windows runs for a polymod: link: this launcher, with the link as its argument."""
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}" "%1"'
    return f'"{sys.executable}" "{ENTRY_FILE}" "%1"'


def set_link_registration(enabled):
    """Registers the polymod: link for this Windows user (no administrator rights) or removes it. False elsewhere."""
    if os.name != "nt":
        return False
    import winreg
    root = "Software\\Classes\\" + LINK_SCHEME
    if enabled:
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, root) as key:
            winreg.SetValueEx(key, "", 0, winreg.REG_SZ, "URL:PolyMod Launcher")
            winreg.SetValueEx(key, "URL Protocol", 0, winreg.REG_SZ, "")
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, root + "\\shell\\open\\command") as key:
            winreg.SetValueEx(key, "", 0, winreg.REG_SZ, link_command())
    else:
        _delete_key_tree(winreg, root)
    return True


def _delete_key_tree(winreg, path):
    """Deletes a registry key with everything under it. Child names are collected first, then each is deleted."""
    try:
        children, index = [], 0
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path, 0, winreg.KEY_ALL_ACCESS) as key:
            while True:
                try:
                    children.append(winreg.EnumKey(key, index))
                except OSError:
                    break
                index += 1
        for child in children:
            _delete_key_tree(winreg, path + "\\" + child)
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, path)
    except FileNotFoundError:
        pass


def tint(img, color):
    img = img.copy()
    img.fill(color, special_flags=pygame.BLEND_RGB_MULT)
    return img


def fit_cover(img, w, h):
    iw, ih = img.get_size()
    s = max(w / iw, h / ih)
    big = pygame.transform.smoothscale(img, (max(1, round(iw * s)), max(1, round(ih * s))))
    area = pygame.Rect(0, 0, w, h)
    area.center = big.get_rect().center
    out = pygame.Surface((w, h))
    out.blit(big, (0, 0), area)
    return out


def pick_folder(title):
    if getattr(sys, "frozen", False):
        cmd = [sys.executable]
    else:
        cmd = [sys.executable, ENTRY_FILE]
    out = subprocess.run(cmd + ["--pick-folder", title], capture_output=True, text=True)
    return out.stdout.strip()


def load_cfg():
    cfg = dict(DEFAULT_CFG)
    try:
        with open(SETTINGS_FILE, encoding="utf-8") as f:
            saved = json.load(f)
        cfg.update(saved)
        if "setup_done" not in saved:
            cfg["setup_done"] = True
    except (OSError, ValueError):
        pass
    cfg["builds"] = [b for b in (cfg.get("builds") or []) if isinstance(b, dict) and b.get("path")]
    if cfg["game_dir"] and not any(b["path"] == cfg["game_dir"] for b in cfg["builds"]):
        cfg["builds"].append({"name": os.path.basename(os.path.normpath(cfg["game_dir"])) or cfg["game_dir"],
                              "kind": "custom", "path": cfg["game_dir"]})
    if cfg["buttons_pos"] not in LAYOUTS:
        cfg["buttons_pos"] = "left"
    if cfg["menu_bg"] not in MENU_BG_NAMES:
        cfg["menu_bg"] = "dynamic"
    if cfg["menu_music"] not in MUSIC_FILES:
        cfg["menu_music"] = "bg"
    return cfg


def safe(name):
    return re.sub(r'[\\/:*?"<>|]+', "_", name).strip() or "mod"


SKIP_EXE = ("unins", "crash", "setup", "redist", "vc_", "dxsetup", "uninstall")

def find_game(folder):
    if not folder or not os.path.isdir(folder):
        return None
    for root, dirs, files in os.walk(folder):
        for name in files:
            low = name.lower()
            if low.startswith("funkin") and (low.endswith(".exe") or low == "funkin"):
                return os.path.join(root, name)
        for name in dirs:
            if name.lower().startswith("funkin") and name.lower().endswith(".app"):
                return os.path.join(root, name)
    return find_engine_exe(folder)


def find_engine_exe(folder):
    """The exe of a Psych Engine, Codename Engine or other build. The biggest exe at the top of the folder wins.
    Without one, an exe up to two folders down wins when its folder holds the game's assets or native libraries:
    a zip may unpack into its own folder, as psych-0.7.3/PsychEngine/PsychEngine.exe does."""
    base = os.path.normpath(folder)
    found = []
    for root, dirs, files in os.walk(base):
        depth = os.path.normpath(root)[len(base):].count(os.sep)
        if depth >= 2:
            dirs[:] = []
        game_folder = depth == 0 or os.path.isdir(os.path.join(root, "assets")) \
            or any(f.lower().endswith(".ndll") for f in files)
        for name in files:
            low = name.lower()
            if low.endswith(".exe") and not low.startswith(SKIP_EXE) and game_folder:
                path = os.path.join(root, name)
                found.append((depth, -os.path.getsize(path), path))
    return min(found)[2] if found else None


def game_root(folder, exe):
    """The folder the game runs from: the folder of its exe, where the mods and assets are."""
    if not exe:
        return folder
    root = os.path.dirname(exe)
    return folder if os.path.normcase(root) == os.path.normcase(os.path.normpath(folder)) else root


def is_within(path, folder):
    """True when path is the folder itself or lies inside it."""
    if not path or not folder:
        return False
    a = os.path.normcase(os.path.normpath(path))
    b = os.path.normcase(os.path.normpath(folder))
    return a == b or a.startswith(b.rstrip(os.sep) + os.sep)


def has_lime(folder):
    """True when the folder has the Lime native library (lime.ndll) that a Windows build loads."""
    try:
        return any(f.lower().startswith("lime") and f.lower().endswith(".ndll") for f in os.listdir(folder))
    except OSError:
        return False


VC_RUNTIME = ("vcruntime140.dll", "vcruntime140_1.dll", "msvcp140.dll")


def missing_vc_runtime(folder):
    """The first Visual C++ runtime file that is neither in the game folder nor in Windows System32, or None."""
    system = os.path.join(os.environ.get("SystemRoot", "C:\\Windows"), "System32")
    for dll in VC_RUNTIME:
        if not any(os.path.exists(os.path.join(d, dll)) for d in (folder, system)):
            return dll
    return None


COMMON_WORDS = {"fnf", "friday", "night", "funkin"}

def words(text):
    return re.sub(r"[\W_]+", " ", (text or "").lower()).split()


def compact(text):
    return re.sub(r"[\W_]+", "", (text or "").lower())


def name_matches(query, name):
    q_words = [w for w in words(query) if w not in COMMON_WORDS] or words(query)
    n_words = words(name)
    if all(any(w.startswith(q) for w in n_words) for q in q_words):
        return True
    return compact("".join(q_words)) in compact(name)


def fit_inside(img, w, h):
    iw, ih = img.get_size()
    s = min(w / iw, h / ih)
    return pygame.transform.smoothscale(img, (max(1, round(iw * s)), max(1, round(ih * s))))


def load_icon(path):
    if not os.path.isfile(path):
        return False
    try:
        return fit_inside(pygame.image.load(path).convert_alpha(), COVER_W, COVER_H)
    except Exception:
        return False


def make_app_icon(path, size=256):
    img = pygame.image.load(path)
    box = img.get_bounding_rect()
    content = img.subsurface(box).copy()
    s = min(size / box.w, size / box.h)
    scaled = pygame.transform.smoothscale(content, (max(1, round(box.w * s)), max(1, round(box.h * s))))
    icon = pygame.Surface((size, size), pygame.SRCALPHA)
    icon.blit(scaled, scaled.get_rect(center=(size // 2, size // 2)))
    return icon


def make_shade(layout):
    """The dark parts of the background for one layout. Left keeps its dark parts (under the page and the banner).
    Right, Down and Up get an even dim, so no hard edge runs under the page, the logo or the text;
    Down and Up also get a dark band behind the menu row, as in the concept."""
    s = pygame.Surface((W, H), pygame.SRCALPHA)
    if layout == "left":
        s.fill((0, 0, 0, 77), pygame.Rect(400, 0, W - 400, H))
        s.fill((0, 0, 0, 217), pygame.Rect(0, 390, 400, H - 390))
        return s
    s.fill((0, 0, 0, 90))
    if layout in ("down", "up"):
        _, y, _, h = LAYOUTS[layout]["menu"][0]
        s.fill((0, 0, 0, 200), pygame.Rect(0, y, W, h))
    return s


def ascii_path(path):
    """OpenCV can fail on a path with non-ASCII letters on Windows. The short (8.3) name of the same file is ASCII."""
    if sys.platform != "win32" or path.isascii():
        return path
    import ctypes
    buf = ctypes.create_unicode_buffer(1024)
    if ctypes.windll.kernel32.GetShortPathNameW(path, buf, 1024):
        return buf.value
    return path


class VideoBG:
    """Loops PicoBGLoop.mp4 behind the menu, cover-fitted to the window. OpenCV decodes the frames."""

    def __init__(self, cv2, path, w, h):
        self.cv2 = cv2
        self.cap = cv2.VideoCapture(path)
        if not self.cap.isOpened():
            self.cap = cv2.VideoCapture(ascii_path(path))
        if not self.cap.isOpened():
            raise OSError("cannot open " + path)
        self.fps = self.cap.get(cv2.CAP_PROP_FPS) or 30.0
        if not 1 <= self.fps <= 120:
            self.fps = 30.0
        vw = self.cap.get(cv2.CAP_PROP_FRAME_WIDTH) or w
        vh = self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or h
        scale = max(w / vw, h / vh)
        self.size = (math.ceil(vw * scale), math.ceil(vh * scale))
        self.w, self.h = w, h
        self.crop = ((self.size[0] - w) // 2, (self.size[1] - h) // 2)
        self.acc = 0.0
        self.surf = pygame.Surface((w, h))
        if not self.next_frame():
            raise OSError("cannot read the frames of " + path)

    def next_frame(self):
        ok, img = self.cap.read()
        if not ok:
            self.cap.set(self.cv2.CAP_PROP_POS_FRAMES, 0)
            ok, img = self.cap.read()
        if not ok:
            return False
        img = self.cv2.resize(img, self.size, interpolation=self.cv2.INTER_LINEAR)
        img = self.cv2.cvtColor(img, self.cv2.COLOR_BGR2RGB)
        x, y = self.crop
        img = img[y:y + self.h, x:x + self.w]
        self.surf = pygame.image.frombytes(img.tobytes(), (self.w, self.h), "RGB")
        return True

    def advance(self, dt):
        self.acc += dt
        step = 1.0 / self.fps
        if self.acc >= step:
            self.acc = min(self.acc - step, step)
            self.next_frame()

    def close(self):
        self.cap.release()


def fit_size(img, size):
    """The picture at this size; the picture itself when it already has it."""
    if img.get_size() == tuple(size):
        return img
    return pygame.transform.smoothscale(img, (max(1, size[0]), max(1, size[1])))


def folder_size(path):
    """All the bytes in a folder. Files that cannot be read are skipped."""
    total = 0
    for root, dirs, files in os.walk(path):
        for name in files:
            try:
                total += os.path.getsize(os.path.join(root, name))
            except OSError:
                pass
    return total


def format_size(n):
    """Bytes as a short text: 0 -> '0 B', 3000 -> '3 KB', 340 MB -> '340 MB', 3 GB -> '3.0 GB'."""
    size = float(n)
    for unit in ("B", "KB", "MB"):
        if size < 1024:
            return "%d B" % size if unit == "B" else "%.0f %s" % (size, unit)
        size /= 1024
    return "%.1f GB" % size


def fmt_num(v):
    """1234567 -> '1 234 567'; a missing number -> a dash."""
    return "—" if v is None else f"{int(v):,}".replace(",", " ")


def clip_text(font, s, max_w):
    """The text cut to max_w pixels, with '...' when it is longer."""
    if font.size(s)[0] <= max_w:
        return s
    while s and font.size(s + "...")[0] > max_w:
        s = s[:-1]
    return s + "..."


def card_badge(i):
    """The small button on a mod card's cover that opens the mod's page."""
    x = GRID_X + (i % 3) * (CARD_W + GAP_X)
    y = GRID_Y + (i // 3) * (CARD_H + GAP_Y)
    return pygame.Rect(x + 6 + COVER_W - 24, y + 8 + COVER_H - 24, 22, 22)


def mod_thumb(k):
    """The k-th thumbnail in the gallery row of a mod page."""
    return pygame.Rect(24 + k * 92, 520, 84, 52)


def mod_file_button(k):
    """The Download button of the k-th file on a mod page."""
    return pygame.Rect(1146, 246 + k * 56, 100, 30)


def write_log(text):
    """Adds a line to launcher_log.txt next to the launcher: the errors the player can send to the author."""
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M:%S") + "  " + text.rstrip() + "\n")
    except OSError:
        pass


def install_error_log():
    """Errors in the background threads go to the log too, not only to the console."""
    def hook(args):
        write_log("".join(traceback.format_exception(args.exc_type, args.exc_value, args.exc_traceback)))
        threading.__excepthook__(args)
    threading.excepthook = hook


def open_path(path):
    """Opens a file with the program the system uses for it."""
    if sys.platform == "win32":
        os.startfile(path)
    elif sys.platform == "darwin":
        subprocess.Popen(["open", path])
    else:
        subprocess.Popen(["xdg-open", path])


def inside_builds_dir(path):
    """True when a build folder lies inside the launcher's builds folder. Only those are deleted from the disk."""
    try:
        root = os.path.normcase(os.path.realpath(BUILDS_DIR))
        target = os.path.normcase(os.path.realpath(path))
        return target != root and os.path.commonpath([root, target]) == root
    except ValueError:
        return False


def remove_tree(path):
    """Deletes a folder. On Windows, read-only files stop the removal, so they are made writable first."""
    if sys.platform == "win32":
        for root, dirs, files in os.walk(path):
            for name in dirs + files:
                try:
                    os.chmod(os.path.join(root, name), 0o666)
                except OSError:
                    pass
    shutil.rmtree(path)
