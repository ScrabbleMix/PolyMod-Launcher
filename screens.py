"""The base of the window (fonts, drawing, status line, settings) and the main, OPTIONS and MANAGE screens."""

import io
import json
import math
import os
import shutil
import subprocess
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

import pygame

import core
from core import DEFAULT_CFG, LOG_FILE, open_path, write_log, ACCENTS, ASSETS, BANNER_H, BEST_IMG_H, BEST_W, BLACK, BROWSE_RECT, CHIP_BG, COLOR_RECT, GREEN, GREY, H, LANGUAGES, LANG_ROW, LAYOUTS, LAYOUT_ORDER, LAYOUT_THUMBS, MAN_BACK, MAN_DELETE, MAN_NEXT, MAN_PREV, MAN_TOGGLE, MENU_BG_NAMES, MENU_KEYS, MUSIC_FILES, MUSIC_NAMES, NEWGAME_SIZE, OPT_CONTENT_BOTTOM, OPT_Y, OTHER_FONT_SCALE, PAGE_BASE, PANEL, PER_PAGE, POS_NAMES, RED, SEARCH_RECT, SETTINGS_FILE, THUMB_SIZE, THUMB_XS, THUMB_Y, TOGGLES, VERSION_LINES, VideoBG, W, WHITE, art_path, find_game, fit_cover, fit_size, font_path, hex_rgb, later, make_shade, mix, pick_folder, set_language, tint, tr
from core import MAN_CHECK
from core import journal_end, journal_start
from core import game_root, has_lime, missing_vc_runtime
from core import LAYOUT_ORDER, POS_NAMES, set_language
from core import MENU_BG_ITEMS, MUSIC_ITEMS, cover_picture, printable_text
from core import FONT_FILE, OTHER_FONT, W, mix
from services import fetch_best_today, get_bytes, scan_mods, set_enabled


OPT_RESET_RECT = pygame.Rect(1020, 46, 210, 40)
OPT_RESET_MS = 6000


class BaseMixin:
    """Fonts, drawing helpers, the status line, sounds and the settings file."""

    def get_font(self, size):
        key = (font_path(), size)
        if key not in self.font_cache:
            self.font_cache[key] = pygame.font.Font(key[0], size)
        return self.font_cache[key]

    def sized(self, base):
        scale = 1.0 if core.LANG == "en" else OTHER_FONT_SCALE
        return self.get_font(round(base * scale))

    def fit_font(self, text, base, max_w):
        """The biggest font, starting from base, at which the text fits max_w pixels."""
        size = base
        while size > 12:
            font = self.sized(size)
            if font.size(text)[0] <= max_w:
                return font
            size -= 2
        return self.sized(12)

    def load_fonts(self):
        self.printable_cache = {}
        self.f_title, self.f_head = self.sized(70), self.sized(56)
        self.f_body, self.f_small, self.f_tiny = self.sized(38), self.sized(22), self.sized(16)

    def load_art(self):
        def png(path):
            return pygame.image.load(path).convert_alpha()

        self.raw_menu = {
            "game": (png(art_path("GameButton.png")), png(art_path("GameButtonSelected.png"))),
            "mods": (png(art_path("ModsButton.png")), png(art_path("ModsButtonSelected.png"))),
            "opts": (png(art_path("OptionsButton.png")), png(art_path("OptionsButtonSelected.png"))),
        }
        self.raw_launch = png(art_path("ButtonLaunch.png"))
        self.mods_img = png(art_path("ButtonMods.png"))
        logo = png(os.path.join(ASSETS, "FNF_logo.png"))
        self.logo = pygame.transform.smoothscale(logo, (690, round(690 * logo.get_height() / logo.get_width())))
        newgame = os.path.join(ASSETS, "NewGameButton.png")
        self.raw_newgame = png(newgame) if os.path.isfile(newgame) else pygame.Surface(
            (NEWGAME_SIZE, NEWGAME_SIZE), pygame.SRCALPHA)
        journal = os.path.join(ASSETS, "GameJournal.png")
        self.raw_journal = png(journal) if os.path.isfile(journal) else None

    def load_assets(self):
        self.load_fonts()
        self.load_art()
        raw = pygame.image.load(os.path.join(ASSETS, "menuDesat.png")).convert()
        bw = round(raw.get_width() * H / raw.get_height())
        base = pygame.transform.smoothscale(raw, (bw, H))
        base = base.subsurface(pygame.Rect((bw - W) // 2, 0, W, H)).copy()
        avg = sum(pygame.transform.average_color(base, pygame.Rect(0, 0, 60, 60))[:3]) // 3
        base.fill((255 - avg,) * 3, special_flags=pygame.BLEND_RGB_ADD)
        self.bg_base = base
        self.bg_xmas = None
        xmas = os.path.join(ASSETS, "BGchristmas.png")
        if os.path.isfile(xmas):
            try:
                self.bg_xmas = cover_picture(pygame.image.load(xmas).convert(), W, H)
            except pygame.error:
                self.bg_xmas = None
        self.shades = {name: make_shade(name) for name in LAYOUTS}
        self.thumbs = {}
        for key, name in LAYOUT_THUMBS.items():
            path = os.path.join(ASSETS, name)
            if os.path.isfile(path):
                try:
                    pic = pygame.image.load(path).convert()
                    self.thumbs[key] = pygame.transform.smoothscale(pic, (THUMB_SIZE, THUMB_SIZE))
                except pygame.error:
                    pass
        self.sfx = {}
        if pygame.mixer.get_init():
            for key, name in (("select", "CS_select.ogg"), ("confirm", "CS_confirm.ogg")):
                try:
                    self.sfx[key] = pygame.mixer.Sound(os.path.join(ASSETS, name))
                except pygame.error:
                    pass
        self.build_tints()

    def build_tints(self):
        self.accent = hex_rgb(self.cfg["accent"])
        self.menu = {k: (n, tint(s, self.accent)) for k, (n, s) in self.raw_menu.items()}
        self.launch_img = tint(self.raw_launch, self.accent)
        self.newgame_img = tint(pygame.transform.smoothscale(self.raw_newgame, (NEWGAME_SIZE, NEWGAME_SIZE)),
                                self.accent)
        self.journal_img = None if self.raw_journal is None else tint(
            pygame.transform.smoothscale(self.raw_journal, (NEWGAME_SIZE, NEWGAME_SIZE)), self.accent)
        self.bg = tint(self.bg_base, self.accent)

    def apply_music(self):
        if not pygame.mixer.get_init():
            return
        if self.cfg["bg_music"] and self.games_running == 0:
            try:
                pygame.mixer.music.load(self.music_path())
                pygame.mixer.music.set_volume(0.5)
                pygame.mixer.music.play(-1)
            except pygame.error:
                pass
        else:
            pygame.mixer.music.stop()

    def play(self, key):
        if self.cfg["sfx"] and key in self.sfx:
            self.sfx[key].play()

    def ease(self, key, target, speed=14.0):
        """Moves a stored value toward target. With animations switched off it jumps there at once."""
        cur = self.anim.get(key, target)
        if self.cfg["animations"]:
            cur += (target - cur) * (1.0 - math.exp(-speed * self.dt))
            if abs(target - cur) < 0.003:
                cur = target
        else:
            cur = target
        self.anim[key] = cur
        return cur

    def restart_reveal(self):
        self.reveal_t0 = pygame.time.get_ticks()

    def reveal(self, index):
        """0..1 entrance progress of a card. Cards come in one after another."""
        if not self.cfg["animations"]:
            return 1.0
        age = (pygame.time.get_ticks() - self.reveal_t0) / 1000 - index * 0.03
        t = min(1.0, max(0.0, age / 0.25))
        return 1 - (1 - t) ** 3

    def toggle_fullscreen(self):
        self.fullscreen = not self.fullscreen
        try:
            ok = pygame.display.toggle_fullscreen()
        except pygame.error:
            ok = False
        if not ok:
            flags = pygame.SCALED | (pygame.FULLSCREEN if self.fullscreen else pygame.RESIZABLE)
            pygame.display.set_mode((W, H), flags)
        self.screen = pygame.display.get_surface()
        pygame.key.start_text_input()

    def browse(self):
        title = tr("dialog_title")

        def job():
            path = pick_folder(title)
            self.jobs.put(lambda: self.set_game_dir(path))

        self.set_status(later("st_choose_window"))
        threading.Thread(target=job, daemon=True).start()

    def set_game_dir(self, path):
        if path:
            self.exe = find_game(path)
            self.cfg["game_dir"] = game_root(path, self.exe)
            self.save()
            self.set_status(later("st_game_found") if self.exe else later("st_no_game_file"))

    def save(self):
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(self.cfg, f, ensure_ascii=False, indent=2)

    def set_status(self, text):
        """A string, or a function returning the text, so the line is translated when it is drawn."""
        self.status = text
        self.status_t0 = pygame.time.get_ticks()

    def status_text(self):
        return self.status() if callable(self.status) else (self.status or "")

    def draw_wrapped(self, text, font, color, x, y, width, max_lines, line_h=20):
        lines, line = [], ""
        for word in text.split():
            trial = f"{line} {word}".strip()
            if font.size(trial)[0] <= width or not line:
                line = trial
            else:
                lines.append(line)
                line = word
        if line:
            lines.append(line)
        for i, ln in enumerate(lines[:max_lines]):
            self.text(ln, font, color, x, y + i * line_h)

    def printable(self, s, font):
        """The text as the font draws it (see printable_text), worked out once for each font and text."""
        cache = self.__dict__.setdefault("printable_cache", {})
        key = (id(font), s)
        if key not in cache:
            cache[key] = printable_text(s, font)
        return cache[key]

    def text(self, s, font, color, x, y, alpha=255):
        if s:
            img = font.render(self.printable(s, font), True, color)
            if alpha < 255:
                img.set_alpha(alpha)
            self.screen.blit(img, (x, y))

    def panel(self, x, y, w, h):
        p = pygame.Surface((w, h), pygame.SRCALPHA)
        p.fill((0, 0, 0, 150))
        self.screen.blit(p, (x, y))

    def button(self, rect, label, bg, fg, icon=None):
        """A button with its label in the middle; with icon, a small picture from the assets comes before the label."""
        pygame.draw.rect(self.screen, bg, rect)
        side = max(12, min(18, rect.h - 10)) if icon else 0
        pic = self.icon(icon, (side, side), fg) if icon else None
        img = self.fit_font(label, 22, rect.w - 12 - (side + 6 if pic is not None else 0)).render(label, True, fg)
        if pic is None:
            self.screen.blit(img, img.get_rect(center=rect.center))
            return
        total = side + 6 + img.get_width()
        x = rect.centerx - total // 2
        self.screen.blit(pic, (x, rect.centery - side // 2))
        self.screen.blit(img, (x + side + 6, rect.centery - img.get_height() // 2))


    def raw_icon(self, name):
        """A picture from the assets as it is, or False when the file is missing. Each file is read once."""
        if name not in self.raw_icons:
            path = os.path.join(ASSETS, name)
            try:
                self.raw_icons[name] = pygame.image.load(path).convert_alpha() if os.path.isfile(path) else False
            except pygame.error:
                self.raw_icons[name] = False
        return self.raw_icons[name]

    def icon(self, name, size, color=None):
        """A picture from the assets, scaled to size and tinted to color when one is given. None when it is missing."""
        key = (name, tuple(size), color)
        if key not in self.icon_cache:
            raw = self.raw_icon(name)
            if raw:
                img = pygame.transform.smoothscale(raw, tuple(size))
                self.icon_cache[key] = tint(img, color) if color is not None else img
            else:
                self.icon_cache[key] = False
        return self.icon_cache[key] or None

    def text_fit(self, s, base, color, x, y, max_w):
        """Text at the biggest size (from base down) that fits max_w pixels."""
        self.text(s, self.fit_font(s, base, max_w), color, x, y)

    def music_path(self):
        key = self.cfg["menu_music"] if self.cfg["menu_music"] in MUSIC_FILES else "bg"
        path = os.path.join(ASSETS, MUSIC_FILES[key])
        if os.path.isfile(path):
            return path
        if key != "bg":
            self.set_status(later("st_no_music", name=MUSIC_FILES[key]))
        return os.path.join(ASSETS, MUSIC_FILES["bg"])

class ScreenMixin:
    """The main screen: the GAME tab, the layouts, the page frame and the tab clicks."""

    def on_event(self, e):
        if e.type == pygame.QUIT:
            self.running = False
        elif e.type == pygame.KEYDOWN and e.key == pygame.K_F11:
            self.toggle_fullscreen()
        elif e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE and self.dropdown:
            self.dropdown = None
        elif e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE and self.fullscreen and not self.editing:
            self.toggle_fullscreen()
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and self.tab == "opts" and self.scroll_hit(e.pos):
            self.opt_drag = True
            self.scroll_to(e.pos[1])
        elif e.type == pygame.MOUSEMOTION and self.opt_drag:
            self.scroll_to(e.pos[1])
        elif e.type == pygame.MOUSEBUTTONUP and e.button == 1:
            self.opt_drag = False
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            self.on_click(e.pos)
        elif e.type == pygame.MOUSEWHEEL and self.dropdown:
            self.scroll_dropdown(-e.y)
        elif e.type == pygame.MOUSEWHEEL and self.tab == "opts":
            self.opt_target = max(0, min(self.opt_max_scroll(), self.opt_target - e.y * 40))
        elif e.type == pygame.TEXTINPUT and self.editing:
            self.query += e.text
        elif e.type == pygame.KEYDOWN and self.editing:
            if e.key == pygame.K_BACKSPACE:
                self.query = self.query[:-1]
            elif e.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.editing = False
                self.start_search()
            elif e.key == pygame.K_ESCAPE:
                self.editing = False

    def on_click(self, pos):
        if getattr(self, "modal", None):
            return self.modal_click(pos)
        if getattr(self, "link_card", None) is not None and self.link_card_click(pos):
            return
        if self.tab == "setup":
            return self.setup_click(pos)
        p = self.local(pos)
        if self.dropdown:
            if self.dropdown_click(p):
                return
            self.dropdown = None
        if self.tab not in ("mods", "mod") and self.best_state == "ready" and self.geo_rect("banner").collidepoint(pos):
            return self.best_click()
        if self.tab == "mods" and SEARCH_RECT.collidepoint(p):
            self.editing = True
            return
        self.editing = False
        for i, name in enumerate(MENU_KEYS if self.tab not in ("mods", "mod") else ()):
            if self.geo_rect(("menu", i)).collidepoint(pos):
                self.play("select")
                self.go_tab(name)
                return
        if self.tab == "game":
            if self.journal_rect().collidepoint(pos):
                self.play("select")
                self.open_journal()
            elif self.geo_rect("newgame").collidepoint(pos):
                self.play("select")
                self.go_tab("builds")
            elif self.geo_rect("mods_btn").collidepoint(pos):
                self.play("select")
                self.open_manage()
            elif self.geo_rect("launch").collidepoint(pos):
                self.play("confirm")
                self.launch()
        elif self.tab == "mods":
            self.mods_click(p)
        elif self.tab == "manage":
            self.manage_click(p)
        elif self.tab == "builds":
            self.builds_click(p)
        elif self.tab == "check":
            self.check_click(p)
        elif self.tab == "journal":
            self.journal_click(p)
        elif self.tab == "mod":
            self.mod_click(p)
        else:
            self.opts_click(p)

    def go_tab(self, name):
        self.dropdown = None
        if name != self.tab:
            self.anim["tab"] = 0.0
        if name == "builds":
            self.build_sizes = {}
            if not self.binstalling:
                self.bmode = "list"
        self.tab = name

    def launch(self):
        if not self.exe:
            return self.set_status(later("st_game_not_found"))
        cmd = ["open", "-W", self.exe] if self.exe.endswith(".app") else [self.exe]
        proc = subprocess.Popen(cmd, cwd=os.path.dirname(self.exe))
        mods = [it["name"] for it in scan_mods(self.cfg["game_dir"]) if not it["off"]]
        sid = journal_start(self.build_name(), mods)
        key, dll = "st_starting", ""
        if os.name == "nt":
            folder = os.path.dirname(self.exe)
            dll = missing_vc_runtime(folder) or ""
            if not has_lime(folder):
                key = "st_no_lime"
            elif dll:
                key = "st_no_vcredist"
        self.set_status(later(key, dll=dll))
        if self.cfg["close_on_play"]:
            self.running = False
        else:
            self.games_running += 1
            self.apply_music()
            threading.Thread(target=self.wait_game, args=(proc, sid), daemon=True).start()

    def wait_game(self, proc, sid=None):
        proc.wait()
        self.jobs.put(lambda: self.game_closed(sid))

    def game_closed(self, sid=None):
        if sid is not None:
            journal_end(sid)
        self.games_running = max(0, self.games_running - 1)
        self.apply_music()

    def menu_bg_surface(self):
        """The picture behind the menu: the Christmas one when it is chosen and in assets, else the Dynamic one."""
        if self.cfg["menu_bg"] == "christmas" and self.bg_xmas is not None:
            return self.bg_xmas
        return self.bg

    def draw(self):
        s = self.screen
        self.update_geo()
        video = self.menu_video() if self.cfg["menu_bg"] == "pico" else None
        if video is None:
            self.drop_video()
        else:
            try:
                video.advance(self.dt)
            except Exception as err:
                video = self.video_error("st_video_error", err)
        if video is not None:
            s.blit(video.surf, (0, 0))
        else:
            s.blit(self.menu_bg_surface(), (0, 0))
        if self.tab == "setup":
            return self.draw_setup()
        s.blit(self.shades[self.cfg["buttons_pos"]], (0, 0))
        mouse = pygame.mouse.get_pos()
        active = {"manage": "mods", "builds": "game", "mod": "mods", "check": "mods", "journal": "game"}.get(self.tab, self.tab)
        for i, name in enumerate(MENU_KEYS if self.tab not in ("mods", "mod") else ()):
            rect = self.geo_rect(("menu", i))
            normal, selected = self.menu[name]
            on = active == name or rect.collidepoint(mouse)
            h = self.ease(("menu", name), 1.0 if on else 0.0, 18.0)
            if h < 1:
                s.blit(fit_size(normal, rect.size), rect)
            if h > 0:
                picture = fit_size(selected, rect.size)
                picture.set_alpha(round(255 * h))
                s.blit(picture, rect)
                picture.set_alpha(255)
        if self.tab == "game":
            self.draw_game()
        else:
            self.draw_page()
        if self.tab not in ("mods", "mod"):
            self.draw_best()
        t = self.ease("tab", 1.0, 9.0)
        if t < 1:
            box = self.page_box()
            shade = pygame.Surface(box.size)
            shade.fill(BLACK)
            shade.set_alpha(round(180 * (1 - t)))
            s.blit(shade, box.topleft)
        for idx, vx, vy in (self.layout()["version"] if self.tab not in ("mods", "mod") else []):
            self.text(VERSION_LINES[idx], self.f_small, GREY, vx, vy)
        fade = 255
        if self.cfg["animations"]:
            fade = min(255, round((pygame.time.get_ticks() - self.status_t0) * 255 / 300))
        if self.tab not in ("mods", "mod"):
            sx, sy = self.layout()["status"]
            self.text(self.status_text(), self.f_small, self.accent, sx, sy, fade)

    def journal_rect(self):
        """The journal button: beside the NewGame button, on the side of the screen that has room."""
        ng = self.geo_rect("newgame")
        x = ng.x - NEWGAME_SIZE - 12 if ng.centerx > W / 2 else ng.right + 12
        return pygame.Rect(x, ng.y, NEWGAME_SIZE, NEWGAME_SIZE)

    def draw_game(self):
        k = 1 + 0.012 * math.sin(pygame.time.get_ticks() / 250) if self.cfg["animations"] else 1.0
        cx, cy, lw = self.geo["logo"][:3]
        w = round(lw * k)
        h = round(self.logo.get_height() * w / self.logo.get_width())
        self.screen.blit(pygame.transform.smoothscale(self.logo, (w, h)), (round(cx - w / 2), round(cy - h / 2)))
        mods = self.geo_rect("mods_btn")
        self.screen.blit(fit_size(self.mods_img, mods.size), mods)
        launch = self.geo_rect("launch")
        self.screen.blit(fit_size(self.launch_img, launch.size), launch)
        newgame = self.geo_rect("newgame")
        self.screen.blit(self.newgame_img, newgame)
        hot = newgame.collidepoint(pygame.mouse.get_pos())
        pygame.draw.rect(self.screen, self.accent if hot else GREY, newgame, 3 if hot else 1)
        jr = self.journal_rect()
        if self.journal_img is not None:
            self.screen.blit(self.journal_img, jr)
        else:
            pygame.draw.rect(self.screen, CHIP_BG, jr)
            self.text(tr("journal_btn"), self.f_tiny, WHITE, jr.x + 8, jr.centery - 8)
        jhot = jr.collidepoint(pygame.mouse.get_pos())
        pygame.draw.rect(self.screen, self.accent if jhot else GREY, jr, 3 if jhot else 1)
        cx, cy = self.geo["caption"][:2]
        if self.cfg["game_dir"]:
            label, color = tr("build_caption", name=self.build_name()), (self.accent if self.exe else RED)
        else:
            label, color = tr("builds_none"), GREY
        font = self.fit_font(label, 22, 300)
        self.screen.blit(font.render(label, True, color), (round(cx), round(cy)))

    def best_click(self):
        """On MODS a click toggles the mod; on any other menu it opens MODS with the mod selected."""
        rec = self.best
        self.editing = False
        if self.tab == "mods":
            if rec["_idRow"] in self.selected:
                del self.selected[rec["_idRow"]]
            else:
                self.selected[rec["_idRow"]] = rec
        else:
            self.selected[rec["_idRow"]] = rec
            self.go_tab("mods")
        self.play("select")

    def maybe_load_best(self):
        """Loads the best mod of today; it is refreshed after 15 minutes."""
        fresh = time.time() - self.best_t0 < 15 * 60
        if self.best_state == "loading" or (fresh and self.best_state != "idle"):
            return
        self.best_state, self.best_t0 = "loading", time.time()

        def job():
            try:
                rec = fetch_best_today()
            except Exception:
                self.jobs.put(lambda: self.best_ready(None, failed=True))
                return
            self.jobs.put(lambda: self.best_ready(rec))

        threading.Thread(target=job, daemon=True).start()

    def best_ready(self, rec, failed=False):
        self.best = rec
        self.best_state = "error" if failed else ("ready" if rec else "empty")

    def fetch_banner(self, url):
        key = ("banner", url)
        if url in self.banners or key in self.loading:
            return
        self.loading.add(key)

        def job():
            try:
                data = get_bytes(url)
            except Exception:
                data = None
            self.jobs.put(lambda: self.banner_ready(url, data))

        threading.Thread(target=job, daemon=True).start()

    def banner_ready(self, url, data):
        self.loading.discard(("banner", url))
        try:
            ext = os.path.splitext(urllib.parse.urlparse(url).path)[1][1:].lower() or "jpg"
            img = pygame.image.load(io.BytesIO(data), "banner." + ext).convert()
            self.banners[url] = fit_cover(img, BEST_W, BEST_IMG_H)
        except Exception:
            self.banners[url] = False

    def draw_best(self):
        box = self.geo_rect("banner")
        bw, ih = box.w, round(BEST_IMG_H * box.w / BEST_W)
        pygame.draw.rect(self.screen, CHIP_BG, box)
        ready = self.best_state == "ready"
        sel = ready and self.best["_idRow"] in self.selected
        if ready:
            url = self.best.get("banner")
            img = self.banners.get(url) if url else None
            if img:
                self.screen.blit(fit_size(img, (bw, ih)), box.topleft)
            else:
                pygame.draw.rect(self.screen, (40, 32, 18), (box.x, box.y, bw, ih))
                if url:
                    self.fetch_banner(url)
            tag = self.fit_font(tr("best_title"), 22, bw - 40).render(tr("best_title"), True, BLACK)
            tag_box = pygame.Rect(box.x + 8, box.y + 8, tag.get_width() + 16, tag.get_height() + 6)
            pygame.draw.rect(self.screen, self.accent, tag_box)
            self.screen.blit(tag, tag.get_rect(center=tag_box.center))
            self.draw_wrapped(self.best["_sName"], self.f_small, WHITE, box.x + 10,
                              box.y + ih + 8, bw - 20, 2, line_h=26)
            self.text(tr("best_likes", n=self.best.get("likes", 0)), self.f_tiny, GREY,
                      box.x + 10, box.bottom - 24)
        else:
            key = {"idle": "best_loading", "loading": "best_loading", "error": "best_error"}.get(
                self.best_state, "best_none")
            self.text(tr(key), self.f_small, GREY, box.x + 10, box.y + 10)
        pygame.draw.rect(self.screen, self.accent if sel else GREY, box, 3 if sel else 1)

    def layout(self):
        return LAYOUTS.get(self.cfg["buttons_pos"], LAYOUTS["left"])

    def glide(self, key, target):
        """Eases every number of a rectangle toward its target, so a layout change slides things into place."""
        cur = tuple(self.ease(("geo", key, i), v, 9.0) for i, v in enumerate(target))
        self.geo[key] = cur
        return cur

    def update_geo(self):
        lay = self.layout()
        for i, rect in enumerate(lay["menu"]):
            self.glide(("menu", i), rect)
        self.glide("logo", (lay["logo"][0], lay["logo"][1], lay["logo_w"], 0))
        bx, by, bw = lay["banner"]
        self.glide("banner", (bx, by, bw, round(BEST_IMG_H * bw / BEST_W) + BANNER_H - BEST_IMG_H))
        self.glide("mods_btn", lay["mods"])
        self.glide("launch", lay["launch"])
        self.glide("newgame", (lay["newgame"][0], lay["newgame"][1], NEWGAME_SIZE, NEWGAME_SIZE))
        self.glide("caption", (lay["caption"][0], lay["caption"][1], 0, 0))
        self.glide("panel", (lay["panel"][0], lay["panel"][1], 0, 0))

    def geo_rect(self, key):
        x, y, w, h = self.geo[key]
        return pygame.Rect(round(x), round(y), round(w), round(h))

    def page_box(self):
        """The page area where it is now: the panel and the buttons under it. Its height comes from the layout."""
        if self.tab in ("mods", "mod"):
            return pygame.Rect(0, 0, W, H)
        px, py = self.geo["panel"][:2]
        return pygame.Rect(PAGE_BASE[0], PAGE_BASE[1], PAGE_BASE[2], self.layout()["page_h"]).move(round(px), round(py))

    def opt_max_scroll(self):
        """How far the options page can scroll: until its last line reaches the bottom of the page area."""
        return max(0, OPT_CONTENT_BOTTOM - (PAGE_BASE[1] + self.layout()["page_h"]))

    def content_shift(self):
        """How far the page is moved on screen: the layout's panel offset and the options scroll."""
        if self.tab in ("game", "mods", "mod", "setup"):
            return (0, 0)
        px, py = self.geo["panel"][:2]
        scroll = self.opt_scroll if self.tab == "opts" else 0
        return (round(px), round(py) - scroll)

    def local(self, pos):
        """A mouse position in the page's own coordinates."""
        dx, dy = self.content_shift()
        return (pos[0] - dx, pos[1] - dy)

    def draw_page(self):
        """Draws the page into a layer and moves it into place. On the options page the panel stays still
        while the rows scroll under it. Only the page area is cleared, drawn and copied."""
        draw = {"mods": self.draw_mods, "manage": self.draw_manage, "builds": self.draw_builds, "mod": self.draw_mod, "check": self.draw_check, "journal": self.draw_journal}.get(
            self.tab, self.draw_opts)
        if self.tab == "opts":
            self.opt_target = min(self.opt_target, self.opt_max_scroll())
            self.opt_scroll = self.ease("opt_scroll", self.opt_target, 12.0)
        dx, dy = self.content_shift()
        box = self.page_box()
        screen = self.screen
        if self.tab == "opts":
            self.panel(box.x, box.y, box.w, box.h)
        area = pygame.Rect(box.x - dx, box.y - dy, box.w, box.h)
        self.layer.fill((0, 0, 0, 0), area)
        self.screen = self.layer
        try:
            draw()
        finally:
            self.screen = screen
        screen.set_clip(box)
        screen.blit(self.layer, box.topleft, area)
        screen.set_clip(None)
        if self.tab == "opts":
            self.draw_scrollbar()

    def scroll_track(self):
        """The bar the OPTIONS page is scrolled with: its rectangle, the size of its thumb, and how far the page can go."""
        box = self.page_box()
        top = self.opt_max_scroll()
        track = pygame.Rect(box.right - 12, box.y + 14, 5, box.h - 28)
        thumb = max(40, round(track.h * box.h / (box.h + top))) if top > 0 else track.h
        return track, thumb, top

    def scroll_hit(self, pos):
        """True when a click lands on the scroll bar; its hit area is wider than the bar, so it is easy to catch."""
        track, _, top = self.scroll_track()
        return top > 0 and pygame.Rect(track.x - 12, track.y - 6, track.w + 20, track.h + 12).collidepoint(pos)

    def scroll_to(self, y):
        """Moves the scroll target so the thumb sits under the mouse; the page glides there."""
        track, thumb, top = self.scroll_track()
        if top <= 0:
            return
        frac = (y - track.y - thumb / 2) / max(1, track.h - thumb)
        self.opt_target = round(max(0.0, min(1.0, frac)) * top)

    def draw_scrollbar(self):
        track, thumb, top = self.scroll_track()
        if top <= 0:
            return
        y = track.y + round((track.h - thumb) * self.opt_scroll / top)
        pygame.draw.rect(self.screen, (60, 52, 40), track)
        pygame.draw.rect(self.screen, self.accent, (track.x, y, track.w, thumb))


    def menu_video(self):
        """The PicoBG video, opened when it is needed. If it cannot be opened, the reason is shown on the status
        line and the dynamic background stays; choosing PicoBG again tries once more."""
        if self.video is None and not self.video_failed:
            path = os.path.join(ASSETS, "PicoBGLoop.mp4")
            try:
                import cv2
            except ImportError:
                return self.video_error("st_video_cv2")
            if not os.path.isfile(path):
                return self.video_error("st_video_file")
            try:
                self.video = VideoBG(cv2, path, W, H)
            except Exception as err:
                return self.video_error("st_video_open", err)
        return self.video

    def video_error(self, key, err=None):
        """Stops the animated background and shows the reason on the status line. The reason goes to the log too."""
        import traceback
        self.video_failed = True
        self.drop_video()
        if err is not None:
            traceback.print_exception(type(err), err, err.__traceback__)
            write_log("".join(traceback.format_exception(type(err), err, err.__traceback__)))
        write_log("PicoBG: " + tr(key, e=str(err) if err is not None else ""))
        self.set_status(later(key, e=str(err) if err is not None else ""))
        return None

    def drop_video(self):
        if self.video is not None:
            self.video.close()
            self.video = None

class OptionsMixin:
    """The OPTIONS tab: launcher, sound and customization settings."""

    def change_language(self):
        codes = [c for c, _ in LANGUAGES]
        cur = self.cfg["lang"] if self.cfg["lang"] in codes else "en"
        self.set_language_code(codes[(codes.index(cur) + 1) % len(codes)])

    def set_language_code(self, code):
        self.cfg["lang"] = code
        self.save()
        set_language(code)
        self.load_fonts()
        self.load_art()
        self.build_tints()
        self.play("select")

    def opts_click(self, pos):
        if self.opts_header_click(pos):
            return
        if LANG_ROW.collidepoint(pos):
            return self.change_language()
        if BROWSE_RECT.collidepoint(pos):
            self.play("select")
            self.browse()
        elif COLOR_RECT.collidepoint(pos):
            self.play("select")
            self.cycle_accent()
        elif self.option_row(OPT_Y["menu_bg"]).collidepoint(pos):
            self.open_option_list("menu_bg")
        elif self.option_row(OPT_Y["music"]).collidepoint(pos):
            self.open_option_list("music")
        else:
            for i, key in enumerate(LAYOUT_ORDER):
                if self.thumb_rect(i).collidepoint(pos):
                    self.play("select")
                    self.set_layout(key)
                    return
            for _, key, y in TOGGLES:
                if pygame.Rect(440, y - 4, 760, 46).collidepoint(pos):
                    self.play("select")
                    self.toggle(key)
                    return

    def toggle(self, key):
        self.cfg[key] = not self.cfg[key]
        self.save()
        if key == "bg_music":
            self.apply_music()
        elif key == "gb_links":
            self.sync_link_registration()

    def cycle_accent(self):
        codes = [c for c, _ in ACCENTS]
        i = codes.index(self.cfg["accent"]) if self.cfg["accent"] in codes else 0
        self.cfg["accent"] = codes[(i + 1) % len(codes)]
        self.save()
        self.build_tints()

    def draw_opts_header(self):
        armed = self.reset_armed()
        self.button(OPT_RESET_RECT, tr("opt_reset_confirm") if armed else tr("opt_reset"),
                    (200, 40, 40) if armed else self.accent, WHITE if armed else BLACK)

    def reset_armed(self):
        """True for a few seconds after the first click on Reset settings."""
        started = getattr(self, "reset_at", None)
        return started is not None and pygame.time.get_ticks() - started < OPT_RESET_MS

    def opts_header_click(self, pos):
        """Handles the reset button on the top line of the OPTIONS page. Returns True when it took the click."""
        if OPT_RESET_RECT.collidepoint(pos):
            self.play("select")
            if self.reset_armed():
                self.reset_settings()
            else:
                self.reset_at = pygame.time.get_ticks()
                self.set_status(later("st_reset_ask"))
            return True
        return False


    def reset_settings(self):
        """Puts the settings back to their defaults. The game folder, the builds and the language stay."""
        keep = {k: self.cfg[k] for k in ("game_dir", "builds", "lang", "setup_done")}
        self.cfg.update({k: v for k, v in DEFAULT_CFG.items() if k not in keep})
        self.cfg.update(keep)
        self.reset_at = None
        self.build_tints()
        self.drop_video()
        self.apply_music()
        self.save()
        self.sync_link_registration()
        self.set_status(later("st_settings_reset"))

    def draw_opts(self):
        self.draw_opts_header()
        self.text(tr("opt_title"), self.f_head, WHITE, 455, OPT_Y["head_launcher"])
        self.text(tr("opt_game_folder"), self.f_body, WHITE, 444, OPT_Y["folder"])
        browse_x = 444 + self.f_body.size(tr("opt_game_folder") + " ")[0] + 20
        self.text(tr("opt_browse"), self.f_body, self.accent, browse_x, OPT_Y["folder"])
        path = self.cfg["game_dir"]
        if not path:
            self.text(tr("opt_no_folder"), self.f_small, GREY, 444, OPT_Y["path"])
        else:
            shown = path if len(path) <= 70 else "..." + path[-67:]
            self.text(shown, self.f_small, GREEN if self.exe else RED, 444, OPT_Y["path"])
        self.opt_row(OPT_Y["lang"], tr("opt_language"), dict(LANGUAGES)[core.LANG], self.accent)
        self.text(tr("opt_sound"), self.f_head, WHITE, 455, OPT_Y["head_sfx"])
        for label_key, key, y in TOGGLES:
            on = self.cfg[key]
            t = self.ease(("tog", key), 1.0 if on else 0.0, 14.0)
            self.opt_row(y, tr(label_key), tr("on") if on else tr("off"), mix(GREY, self.accent, t))
        self.text(tr("opt_custom"), self.f_head, WHITE, 455, OPT_Y["head_custom"])
        name = tr(dict(ACCENTS).get(self.cfg["accent"], "acc_custom"))
        self.opt_row(OPT_Y["color"], tr("opt_color"), f"#{self.cfg['accent']} ({name})", self.accent)
        self.opt_row(OPT_Y["menu_bg"], tr("opt_menu_bg"), tr(MENU_BG_NAMES[self.cfg["menu_bg"]]), self.accent)
        self.opt_row(OPT_Y["music"], tr("opt_music"), tr(MUSIC_NAMES[self.cfg["menu_music"]]), self.accent)
        self.opt_row(OPT_Y["buttons"], tr("opt_buttons"), tr(POS_NAMES[self.cfg["buttons_pos"]]), self.accent)
        for i, key in enumerate(LAYOUT_ORDER):
            rect = self.thumb_rect(i)
            chosen = self.cfg["buttons_pos"] == key
            if key in self.thumbs:
                self.screen.blit(self.thumbs[key], rect)
            else:
                pygame.draw.rect(self.screen, CHIP_BG, rect)
            pygame.draw.rect(self.screen, self.accent if chosen else GREY, rect, 3 if chosen else 1)
            label = tr(POS_NAMES[key])
            img = self.fit_font(label, 22, THUMB_SIZE).render(label, True, self.accent if chosen else WHITE)
            self.screen.blit(img, img.get_rect(midtop=(rect.centerx, rect.bottom + 6)))
        self.draw_dropdown()

    def opt_row(self, y, label, value, value_color):
        label += ": "
        font = self.fit_font(label + value, 38, 740)
        self.text(label, font, WHITE, 452, y)
        self.text(value, font, value_color, 452 + font.size(label)[0], y)

    def option_row(self, y):
        return pygame.Rect(440, y - 4, 760, 46)

    def thumb_rect(self, i):
        return pygame.Rect(THUMB_XS[i], THUMB_Y, THUMB_SIZE, THUMB_SIZE)

    def open_option_list(self, key):
        """A list to choose from, under the row of the option: the background of the menu or its music."""
        self.play("select")
        if key == "menu_bg":
            items = [(value, tr(name)) for value, name in MENU_BG_ITEMS]
            current, apply, row = self.cfg["menu_bg"], self.set_menu_bg, OPT_Y["menu_bg"]
        else:
            items = [(value, tr(name)) for value, name in MUSIC_ITEMS]
            current, apply, row = self.cfg["menu_music"], self.set_music, OPT_Y["music"]
        self.dropdown = {"key": key, "items": items, "rect": self.option_row(row), "scroll": 0,
                         "current": current, "apply": apply, "up": True}

    def set_menu_bg(self, value):
        self.cfg["menu_bg"] = value
        if value == "dynamic":
            self.drop_video()
        else:
            self.video_failed = False
        if value == "christmas" and self.bg_xmas is None:
            self.set_status(later("st_no_christmas"))
        self.save()

    def set_music(self, value):
        self.cfg["menu_music"] = value
        self.save()
        self.apply_music()



    def set_layout(self, key):
        self.cfg["buttons_pos"] = key
        self.save()

SETUP_STEPS = 4
SETUP_STEP_NAMES = ("opt_language", "opt_title", "opt_sound", "opt_custom")
SETUP_BOX = pygame.Rect(170, 40, 940, 700)
SETUP_SKIP = pygame.Rect(850, 52, 230, 40)
SETUP_BACK = pygame.Rect(210, 652, 210, 50)
SETUP_NEXT = pygame.Rect(860, 652, 210, 50)
SETUP_LANG = [pygame.Rect(210 + (i % 2) * 430, 262 + (i // 2) * 92, 420, 76) for i in range(4)]
SETUP_TOGGLE = [pygame.Rect(210, 250, 860, 80), pygame.Rect(210, 350, 860, 80)]
SETUP_SWATCH = [pygame.Rect(210 + i * 170, 226, 160, 50) for i in range(5)]
SETUP_ANIM = pygame.Rect(210, 292, 860, 50)
SETUP_BG_ROW = pygame.Rect(210, 372, 860, 50)
SETUP_MUSIC_ROW = pygame.Rect(210, 438, 860, 50)
SETUP_LAYOUT = [pygame.Rect(210 + i * 220, 540, 210, 50) for i in range(4)]
SETUP_INSTALL = pygame.Rect(260, 412, 760, 66)
SETUP_FOLDER = pygame.Rect(260, 492, 760, 66)
SETUP_LATER = pygame.Rect(260, 572, 760, 66)


def setup_ink(color):
    """Black or white text, whichever reads better on the colour."""
    return BLACK if 0.299 * color[0] + 0.587 * color[1] + 0.114 * color[2] > 140 else WHITE


class SetupMixin:
    """The first-run setup. Its steps change the same settings, with the same functions, as OPTIONS does."""

    def start_setup(self):
        self.setup_step = 0
        self.tab = "setup"

    def go_setup_step(self, step):
        self.setup_step = step
        self.dropdown = None
        self.anim["setup_in"] = 0.0

    def setup_font(self, size):
        """difficultyFont for the setup in every language; FunkinOptions when that file is missing."""
        path = os.path.join(ASSETS, OTHER_FONT)
        if not os.path.isfile(path):
            path = os.path.join(ASSETS, FONT_FILE["en"])
        key = (path, size)
        if key not in self.font_cache:
            self.font_cache[key] = pygame.font.Font(path, size)
        return self.font_cache[key]

    def setup_fit(self, text, base, max_w):
        """The biggest setup font, from base down, at which the text fits max_w pixels."""
        size = base
        while size > 12:
            font = self.setup_font(size)
            if font.size(text)[0] <= max_w:
                return font
            size -= 2
        return self.setup_font(12)

    def setup_text(self, s, base, color, x, y, max_w):
        self.text(s, self.setup_fit(s, base, max_w), color, x, y)

    def setup_button(self, rect, label, bg, fg, base=28):
        pygame.draw.rect(self.screen, bg, rect)
        img = self.setup_fit(label, base, rect.w - 24).render(label, True, fg)
        self.screen.blit(img, img.get_rect(center=rect.center))

    def setup_choice(self, rect, label, key, on, base=28):
        """A button that is on or off: its colours glide from one state to the other."""
        t = self.ease(("setup", key), 1.0 if on else 0.0, 14.0)
        self.setup_button(rect, label, mix(CHIP_BG, self.accent, t), mix(WHITE, BLACK, t), base)

    def setup_toggle(self, rect, label_key, key):
        on = self.cfg[key]
        label = tr(label_key) + ": " + (tr("on") if on else tr("off"))
        self.setup_choice(rect, label, key, on, 32)

    def setup_list_row(self, rect, label_key, items, current):
        """A row that shows the current choice; a click opens its list, as in OPTIONS."""
        name = dict(items).get(current, items[0][1])
        self.setup_button(rect, tr(label_key) + ": " + tr(name), CHIP_BG, WHITE, 30)
        pygame.draw.rect(self.screen, self.accent, rect, 2)

    def open_setup_list(self, key, items, current, apply, row):
        """The list of a row, opened under it, as in OPTIONS."""
        self.play("select")
        self.dropdown = {"key": key, "items": [(value, tr(name)) for value, name in items], "rect": row,
                         "scroll": 0, "current": current, "apply": apply, "up": False}

    def setup_flip(self, key):
        self.play("select")
        self.toggle(key)

    def set_accent(self, code):
        self.cfg["accent"] = code
        self.save()
        self.build_tints()
        self.play("select")

    def finish_setup(self, after):
        """The setup is done: the page changes to the game, to the builds, or to the folder picker for the first build."""
        self.cfg["setup_done"] = True
        self.save()
        self.play("confirm")
        if after == "game":
            self.go_tab("game")
        else:
            self.go_tab("builds")
            if after == "folder":
                self.browse_build()

    def draw_setup(self):
        if getattr(self, "setup_layer", None) is None:
            self.setup_veil = pygame.Surface((W, H), pygame.SRCALPHA)
            self.setup_veil.fill((0, 0, 0, 120))
            self.setup_layer = pygame.Surface((W, H), pygame.SRCALPHA)
        self.screen.blit(self.setup_veil, (0, 0))
        self.panel(SETUP_BOX.x, SETUP_BOX.y, SETUP_BOX.w, SETUP_BOX.h)
        t = self.ease("setup_in", 1.0, 9.0)
        layer, screen = self.setup_layer, self.screen
        layer.fill((0, 0, 0, 0))
        self.screen = layer
        try:
            self.draw_setup_page()
        finally:
            self.screen = screen
        layer.set_alpha(round(255 * t))
        screen.blit(layer, (0, 0))
        self.draw_dropdown()

    def draw_setup_page(self):
        s = self.setup_step
        body = self.setup_font(38)
        self.setup_button(SETUP_SKIP, tr("setup_skip"), CHIP_BG, GREY, 24)
        self.setup_text(tr("setup_title"), 56, WHITE, 210, 44, 620)
        if s < SETUP_STEPS:
            self.setup_text(tr("setup_step", n=s + 1, total=SETUP_STEPS, name=tr(SETUP_STEP_NAMES[s])), 38, self.accent, 210, 110, 860)
        else:
            self.setup_text(tr("setup_s_build"), 38, self.accent, 210, 110, 860)
        self.setup_text(tr("setup_change_later"), 22, GREY, 210, 158, 860)
        for i in range(SETUP_STEPS):
            t = self.ease(("setup_bar", i), 1.0 if i <= s else 0.0, 10.0)
            pygame.draw.rect(self.screen, mix(CHIP_BG, self.accent, t), pygame.Rect(210 + i * 218, 188, 206, 6))
        if s == 0:
            self.draw_setup_lang()
        elif s == 1:
            self.setup_toggle(SETUP_TOGGLE[0], "tog_close", "close_on_play")
            self.draw_wrapped(tr("setup_hint_close"), body, GREY, 210, 350, 860, 2, 42)
        elif s == 2:
            self.setup_toggle(SETUP_TOGGLE[0], "tog_bg_music", "bg_music")
            self.setup_toggle(SETUP_TOGGLE[1], "tog_sfx", "sfx")
            self.draw_wrapped(tr("setup_hint_sound"), body, GREY, 210, 460, 860, 2, 42)
        elif s == 3:
            self.draw_setup_look()
        else:
            self.draw_setup_done()
        if s > 0:
            self.setup_button(SETUP_BACK, tr("setup_back"), CHIP_BG, WHITE, 30)
        if s < SETUP_STEPS:
            self.setup_button(SETUP_NEXT, tr("setup_next"), self.accent, BLACK, 30)

    def draw_setup_lang(self):
        self.setup_text(tr("setup_pick_lang"), 38, WHITE, 210, 208, 860)
        for (code, name), rect in zip(LANGUAGES, SETUP_LANG):
            self.setup_choice(rect, name, ("lang", code), code == self.cfg["lang"], 34)

    def draw_setup_look(self):
        self.setup_text(tr("opt_color"), 22, GREY, 210, 200, 860)
        for (code, name_key), rect in zip(ACCENTS, SETUP_SWATCH):
            fill = tuple(int(code[i:i + 2], 16) for i in (0, 2, 4))
            self.setup_button(rect, tr(name_key), fill, setup_ink(fill), 22)
            if code == self.cfg["accent"]:
                pygame.draw.rect(self.screen, WHITE, rect, 4)
        self.setup_toggle(SETUP_ANIM, "tog_anim", "animations")
        self.setup_list_row(SETUP_BG_ROW, "opt_menu_bg", MENU_BG_ITEMS, self.cfg["menu_bg"])
        self.setup_list_row(SETUP_MUSIC_ROW, "opt_music", MUSIC_ITEMS, self.cfg["menu_music"])
        self.setup_text(tr("opt_buttons"), 22, GREY, 210, 506, 860)
        for key, rect in zip(LAYOUT_ORDER, SETUP_LAYOUT):
            self.setup_choice(rect, tr(POS_NAMES[key]), ("layout", key), key == self.cfg["buttons_pos"], 28)

    def draw_setup_done(self):
        self.setup_text(tr("setup_done_title"), 56, self.accent, 210, 196, 860)
        self.draw_wrapped(tr("setup_done_text"), self.setup_font(38), WHITE, 210, 262, 860, 3, 42)
        self.setup_button(SETUP_INSTALL, tr("setup_install"), self.accent, BLACK, 34)
        self.setup_button(SETUP_FOLDER, tr("setup_add_folder"), CHIP_BG, WHITE, 34)
        self.setup_button(SETUP_LATER, tr("setup_later"), CHIP_BG, GREY, 34)

    def setup_click(self, pos):
        if self.dropdown:
            if self.dropdown_click(pos):
                return
            self.dropdown = None
        s = self.setup_step
        if SETUP_SKIP.collidepoint(pos):
            return self.finish_setup("game")
        if s > 0 and SETUP_BACK.collidepoint(pos):
            self.play("select")
            return self.go_setup_step(s - 1)
        if s < SETUP_STEPS and SETUP_NEXT.collidepoint(pos):
            self.play("select")
            return self.go_setup_step(s + 1)
        if s == 0:
            for (code, _), rect in zip(LANGUAGES, SETUP_LANG):
                if rect.collidepoint(pos):
                    return self.set_language_code(code)
        elif s == 1 and SETUP_TOGGLE[0].collidepoint(pos):
            self.setup_flip("close_on_play")
        elif s == 2:
            if SETUP_TOGGLE[0].collidepoint(pos):
                self.setup_flip("bg_music")
            elif SETUP_TOGGLE[1].collidepoint(pos):
                self.setup_flip("sfx")
        elif s == 3:
            self.setup_click_look(pos)
        elif s == SETUP_STEPS:
            if SETUP_INSTALL.collidepoint(pos):
                self.finish_setup("builds")
            elif SETUP_FOLDER.collidepoint(pos):
                self.finish_setup("folder")
            elif SETUP_LATER.collidepoint(pos):
                self.finish_setup("game")

    def setup_click_look(self, pos):
        for (code, _), rect in zip(ACCENTS, SETUP_SWATCH):
            if rect.collidepoint(pos):
                return self.set_accent(code)
        if SETUP_ANIM.collidepoint(pos):
            return self.setup_flip("animations")
        if SETUP_BG_ROW.collidepoint(pos):
            return self.open_setup_list("menu_bg", MENU_BG_ITEMS, self.cfg["menu_bg"], self.set_menu_bg, SETUP_BG_ROW)
        if SETUP_MUSIC_ROW.collidepoint(pos):
            return self.open_setup_list("menu_music", MUSIC_ITEMS, self.cfg["menu_music"], self.set_music, SETUP_MUSIC_ROW)
        for key, rect in zip(LAYOUT_ORDER, SETUP_LAYOUT):
            if rect.collidepoint(pos):
                self.play("select")
                return self.set_layout(key)


class ManageMixin:
    """The MANAGE tab: the mods installed in the game folder."""

    def manage_click(self, pos):
        if MAN_CHECK.collidepoint(pos):
            return self.open_check()
        if not MAN_DELETE.collidepoint(pos):
            self.delete_armed = False
        i = self.card_at(pos)
        start = self.man_page * PER_PAGE
        if i is not None and start + i < len(self.man_items):
            self.man_sel ^= {self.man_items[start + i]["path"]}
        elif MAN_BACK.collidepoint(pos):
            self.go_tab("game")
        elif MAN_PREV.collidepoint(pos) and self.man_page > 0:
            self.man_page -= 1
            self.restart_reveal()
        elif MAN_NEXT.collidepoint(pos) and (self.man_page + 1) * PER_PAGE < len(self.man_items):
            self.man_page += 1
            self.restart_reveal()
        elif MAN_TOGGLE.collidepoint(pos):
            self.toggle_selected()
        elif MAN_DELETE.collidepoint(pos):
            self.delete_selected()

    def open_manage(self):
        if not os.path.isdir(self.cfg["game_dir"]):
            return self.set_status(later("st_choose_game_first"))
        self.go_tab("manage")
        self.man_page, self.man_sel, self.delete_armed = 0, set(), False
        self.refresh_manage()
        self.restart_reveal()
        self.set_status(later("st_mods_installed", n=len(self.man_items)))

    def refresh_manage(self):
        self.man_items = scan_mods(self.cfg["game_dir"])
        self.man_page = min(self.man_page, max(0, (len(self.man_items) - 1) // PER_PAGE))

    def toggle_selected(self):
        if not self.man_sel:
            return self.set_status(later("st_nothing_selected"))
        done, errors = 0, 0
        for it in self.man_items:
            if it["path"] in self.man_sel:
                try:
                    set_enabled(self.cfg["game_dir"], it, enable=it["off"])
                    done += 1
                except OSError:
                    errors += 1
        self.man_sel = set()
        self.refresh_manage()
        self.set_status(lambda: tr("st_switched", n=done) + (tr("st_errors", n=errors) if errors else ""))

    def delete_selected(self):
        if not self.man_sel:
            return self.set_status(later("st_nothing_selected"))
        if not self.delete_armed:
            self.delete_armed = True
            return self.set_status(later("st_confirm_delete", n=len(self.man_sel)))
        self.delete_armed = False
        done = 0
        for it in self.man_items:
            if it["path"] in self.man_sel:
                try:
                    shutil.rmtree(it["path"])
                    done += 1
                except OSError:
                    pass
        self.man_sel = set()
        self.refresh_manage()
        self.set_status(later("st_deleted", n=done))

    def draw_manage(self):
        self.panel(*PANEL)
        self.text(tr("manage_title", n=len(self.man_items)), self.f_body, self.accent, 455, 44)
        if not self.man_items:
            self.text(tr("manage_empty"), self.f_small, GREY, 455, 200)
        start = self.man_page * PER_PAGE
        self.draw_cards(self.man_items[start:start + PER_PAGE], lambda it: it["path"] in self.man_sel,
                        picture=self.draw_installed_picture)
        self.button(MAN_BACK, tr("btn_back"), BLACK, WHITE)
        self.button(MAN_PREV, tr("btn_prev"), BLACK, WHITE)
        self.button(MAN_NEXT, tr("btn_next"), BLACK, WHITE)
        self.button(MAN_TOGGLE, tr("btn_on_off"), self.accent, BLACK)
        self.button(MAN_DELETE, tr("btn_confirm_delete") if self.delete_armed else tr("btn_delete"), RED, WHITE)
        self.button(MAN_CHECK, tr("btn_check"), self.accent, BLACK)
