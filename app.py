"""The window of the launcher: the MODS tab, the builds page, the mod page, and the App class that combines all parts."""

import io
import math
import os
import queue
import re
import shutil
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
import zipfile
from collections import Counter

import pygame

from core import ASSETS, BLACK, BTN_A, BTN_B, BTN_C, BTN_D, BUILDS_DIR, BUILD_PER_PAGE, BUILD_ROW_H, BUILD_ROW_Y, BUILD_SOURCES, CARD_BG, CARD_H, CARD_W, CAT_ALL, CAT_NEXT, CAT_PICK, CAT_PREV, CHIP_BG, CHIP_CAT, CHIP_HIDE, CHIP_RESET, CHIP_SORT, COVER_H, COVER_W, DD_ROW, DD_ROWS, GAP_X, GAP_Y, GREEN, GREY, GRID_X, GRID_Y, H, LAYER_H, L_DELETE, L_NEXT, L_PREV, L_REMOVE, L_USE, MODS_DIR, MOD_BACK, MOD_CNEXT, MOD_CPREV, MOD_NEXT_IMG, MOD_PREV_IMG, MOD_SITE, PANEL, PER_PAGE, RED, RELEASE_PER_PAGE, RELEASE_ROW_H, RELEASE_ROW_Y, SEARCH_RECT, SORT_KEYS, SOURCE_ORDER, SRC_BTNS, W, WHITE, card_badge, clip_text, find_game, fit_cover, fit_inside, fmt_num, folder_size, format_size, found_text, inside_builds_dir, later, load_cfg, load_icon, make_app_icon, mix, mod_file_button, mod_thumb, pick_folder, remove_tree, safe, set_language, tr
from screens import BaseMixin, ManageMixin, OptionsMixin, ScreenMixin, SetupMixin
from services import INDEX_LOCK, MOD_PAGE_URL, comment_item, cover_url, download_to, fetch_comments, fetch_mod_page, fetch_releases, filter_mods, get_bytes, get_json, install_file, install_mod, installed_keys, load_index, mod_cover, mod_name, mod_page_info, search_mods, unique_dir


from core import game_root, is_within
from core import listen_for_links, mod_id_from_link, set_link_registration
from core import BACKUP_DIR, CHK_ALL, CHK_BACK, CHK_NEXT, CHK_PER_PAGE, CHK_PREV, CHK_ROW_H, CHK_ROW_Y, CHK_RUN, chk_btn, write_log
from core import JN_BACK, JN_CLEAR, JN_NEXT, JN_PER_PAGE, JN_PREV, JN_ROW_Y, fmt_duration, jn_row, journal_stats, load_journal, save_journal
from services import ENGINE_PATTERNS, check_updates, find_conflicts, is_installed, replace_mod, scan_mods
from services import download, fetch_profile, install_zip_file, suspicious_files
from core import BLACK, CHIP_BG, MODS_DIR, W, H, WHITE, is_gamebanana_url, parse_install_link, later, tr
from core import CHIP_ENGINE, CHIP_SOURCE, HERO_MARK, HERO_OPEN, HERO_PICK, HERO_PIC, HERO_RECT, MODS_BACK, MODS_CARD_W, MODS_COLS, MODS_GAP
from core import MODS_NEXT, MODS_PAGE_LABEL, MODS_PREV, MOD_PER_PAGE, SEL_CLEAR, BOOKMARK_FIELDS, card_check, card_cover_h
from core import card_rect, card_star, fmt_age, fit_size, load_bookmarks, mods_grid, toggle_bookmark
from core import MOD_DESC, MOD_GALLERY, MOD_MARK, MOD_THUMBS_PER_PAGE
from core import BOOKMARK_FRAME_MS, BOOKMARK_GIF, BOOKMARK_SHEET, read_gif_frames


STAT_ICONS = {"clock": "TimeIcon.png", "heart": "likesIcon.png", "eye": "viewsIcon.png"}

MODS_BG = (20, 16, 12)


def default_filters():
    return {"cat": "", "sort": "default", "hide": False, "engine": ""}


class ModsMixin:
    """The MODS tab: the GameBanana catalog, filters, search, cards and downloads."""

    def card_at(self, pos):
        for i in range(PER_PAGE):
            x = GRID_X + (i % 3) * (CARD_W + GAP_X)
            y = GRID_Y + (i // 3) * (CARD_H + GAP_Y)
            if pygame.Rect(x, y, CARD_W, CARD_H).collidepoint(pos):
                return i
        return None

    def mod_card_at(self, pos):
        """The index on this page of the card under pos, or None."""
        hero = self.hero_shown()
        for k in range(MOD_PER_PAGE):
            if card_rect(k, hero).collidepoint(pos):
                return k
        return None

    def hero_shown(self):
        """The best mod of the day heads the plain GameBanana list, on its first page only."""
        return (self.source_mode == "web" and not self.active_query and not self.listing and self.page == 1
                and not self.filters_active() and self.best_state == "ready" and bool(self.best))

    def toggle_pick(self, rec):
        rid = rec.get("_idRow")
        if rid is None:
            return
        if rid in self.selected:
            del self.selected[rid]
        else:
            self.selected[rid] = rec
        self.play("select")

    def mark_bookmark(self, rec):
        rid = rec.get("_idRow")
        if rid is None:
            return
        on = toggle_bookmark(rec)
        self.bm_ids = {m.get("_idRow") for m in load_bookmarks()}
        if on and self.cfg["animations"]:
            self.bm_anim[rid] = pygame.time.get_ticks()
        else:
            self.bm_anim.pop(rid, None)
        self.play("select")
        self.set_status(later("bm_added" if on else "bm_removed", name=rec.get("_sName") or "?"))
        if self.source_mode == "bookmarks":
            self.refresh_view()


    def switch_source(self):
        """Switches between the GameBanana browse and the bookmarks. Both start on the first page."""
        self.source_mode = "bookmarks" if self.source_mode == "web" else "web"
        self.query, self.active_query, self.editing = "", "", False
        self.page, self.selected = 1, {}
        self.refresh_view()


    def mods_click(self, p):
        if MODS_BACK.collidepoint(p):
            self.play("select")
            return self.go_tab("game")
        if CHIP_SOURCE.collidepoint(p):
            self.play("select")
            return self.switch_source()
        for rect, key in ((CHIP_CAT, "cat"), (CHIP_ENGINE, "engine"), (CHIP_SORT, "sort")):
            if rect.collidepoint(p):
                self.play("select")
                return self.open_dropdown(key)
        if CHIP_HIDE.collidepoint(p):
            self.play("select")
            self.filters["hide"] = not self.filters["hide"]
            return self.refresh_view()
        if CHIP_RESET.collidepoint(p):
            self.play("select")
            self.filters = default_filters()
            return self.refresh_view()
        hero = self.hero_shown()
        if hero:
            rec = self.best
            if HERO_OPEN.collidepoint(p) or HERO_PIC.collidepoint(p):
                self.play("select")
                return self.open_mod_page(rec)
            if HERO_PICK.collidepoint(p):
                return self.toggle_pick(rec)
            if HERO_MARK.collidepoint(p):
                return self.mark_bookmark(rec)
        if SEL_CLEAR.collidepoint(p):
            if self.selected:
                self.play("select")
                self.selected = {}
            return
        k = self.mod_card_at(p)
        if k is not None and k < len(self.mods):
            rec = self.mods[k]
            card = card_rect(k, hero)
            if card_star(card).collidepoint(p):
                return self.mark_bookmark(rec)
            if card_check(card).collidepoint(p):
                return self.toggle_pick(rec)
            self.play("select")
            return self.open_mod_page(rec)
        if MODS_PREV.collidepoint(p):
            self.change_page(-1)
        elif MODS_NEXT.collidepoint(p):
            self.change_page(1)
        elif CAT_PICK.collidepoint(p):
            self.download(list(self.selected.values()))
        elif CAT_ALL.collidepoint(p):
            self.download(list(self.mods))


    def progress_for(self, rid):
        def progress(msg):
            self.jobs.put(lambda: self.set_status(msg) if rid == self.req else None)
        return progress

    def request_failed(self, rid, err):
        if rid == self.req:
            if isinstance(err, urllib.error.HTTPError):
                self.set_status(later("st_search_refused", code=err.code))
            else:
                self.set_status(later("st_no_connection", e=err))

    def start_search(self):
        self.active_query = self.query.strip()
        self.page, self.selected = 1, {}
        self.source_mode = "web"
        if not self.active_query:
            return self.refresh_view()
        q = self.active_query
        by_id = re.search(r"/mods/(\d+)", q) or re.fullmatch(r"(\d{5,})", q)
        if by_id:
            return self.open_mod(int(by_id.group(1)))
        self.req += 1
        rid = self.req
        self.source, self.hits, self.mods, self.listing = None, [], [], True
        self.set_status(later("st_searching", q=q))

        def job():
            try:
                hits, kind, total = search_mods(q, self.progress_for(rid))
                self.jobs.put(lambda: self.show_hits(
                    rid, hits, lambda n: found_text(n, kind, total)))
            except Exception as e:
                err = e
                self.jobs.put(lambda: self.request_failed(rid, err))

        threading.Thread(target=job, daemon=True).start()

    def open_mod(self, mod_id):
        self.req += 1
        rid = self.req
        self.source, self.hits, self.mods, self.listing = None, [], [], True
        self.set_status(later("st_loading_mod", id=mod_id))

        def job():
            name = mod_name(mod_id)
            rec = {"_idRow": mod_id, "_sName": name or f"Mod {mod_id}", "cover": None,
                   "cat": "", "date": 0, "likes": 0, "views": 0}
            self.jobs.put(lambda: self.show_hits(
                rid, [rec], lambda n: later("st_mod_found") if name else later("st_mod_unknown")))

        threading.Thread(target=job, daemon=True).start()

    def show_hits(self, rid, hits, status):
        if rid != self.req:
            return
        self.source, self.page = hits, 1
        self.apply_view()
        self.set_status(status(len(self.hits)))

    def show_mods(self, rid, page, mods):
        if rid != self.req:
            return
        self.mods = mods
        self.restart_reveal()
        self.set_status(later("st_page", page=page, n=len(mods)))

    def load_page(self):
        """Browse mode: GameBanana's own pages, fast, no filters."""
        self.req += 1
        rid, page = self.req, self.page
        if page == 1:
            self.maybe_load_best()
        self.set_status(later("st_loading_page", page=page))

        def job():
            try:
                mods = fetch_mod_page(page, MOD_PER_PAGE)
                self.jobs.put(lambda: self.show_mods(rid, page, mods))
            except Exception as e:
                err = e
                self.jobs.put(lambda: self.request_failed(rid, err))

        threading.Thread(target=job, daemon=True).start()

    def filters_active(self):
        f = self.filters
        return bool(f["cat"]) or f["sort"] != "default" or f["hide"] or bool(f.get("engine"))

    def refresh_view(self):
        """Rebuilds the list after the query, the filters or the game folder changed."""
        self.page = 1
        if self.source_mode == "bookmarks" and not self.active_query:
            self.req += 1
            self.source = load_bookmarks()
            return self.apply_view()
        if self.active_query:
            if self.source is not None:
                self.apply_view()
            return
        if self.filters_active():
            self.req += 1
            if self.catalog is None:
                self.set_status(later("st_loading_list"))
                return self.ensure_catalog(self.refresh_view)
            self.source = self.catalog
            return self.apply_view()
        self.listing, self.source = False, None
        self.load_page()

    def apply_view(self):
        ids, names = installed_keys(self.cfg["game_dir"]) if self.filters["hide"] else (set(), set())
        self.hits = filter_mods(self.source or [], self.filters, ids, names)
        self.listing = True
        self.show_hit_page()
        self.restart_reveal()
        self.set_status(later("st_matches", n=len(self.hits)))

    def show_hit_page(self):
        self.mods = self.hits[(self.page - 1) * MOD_PER_PAGE:self.page * MOD_PER_PAGE]
        self.request_covers(self.mods)

    def change_page(self, step):
        new = self.page + step
        if new < 1 or (self.listing and (new - 1) * MOD_PER_PAGE >= len(self.hits)):
            return
        self.page = new
        if self.listing:
            self.show_hit_page()
            self.restart_reveal()
        else:
            self.load_page()

    def ensure_catalog(self, then=None):
        """Loads the full mod index once (it is cached on disk), then runs the callbacks waiting for it."""
        if then is not None:
            self.catalog_waiters.append(then)
        if self.catalog is not None:
            waiters, self.catalog_waiters = self.catalog_waiters, []
            for fn in waiters:
                fn()
            return
        if self.catalog_busy:
            return
        self.catalog_busy = True

        def progress(msg):
            self.jobs.put(lambda: self.set_status(msg))

        def job():
            try:
                with INDEX_LOCK:
                    mods = load_index(progress)
                self.jobs.put(lambda: self.catalog_ready(mods))
            except Exception as e:
                err = e
                self.jobs.put(lambda: self.catalog_failed(err))

        threading.Thread(target=job, daemon=True).start()

    def catalog_ready(self, mods):
        self.catalog, self.catalog_busy = mods, False
        self.ensure_catalog()

    def catalog_failed(self, err):
        self.catalog_busy, self.catalog_waiters = False, []
        self.set_status(later("st_no_connection", e=err))

    def open_dropdown(self, key):
        if key == "cat":
            if self.catalog is None:
                self.set_status(later("st_loading_list"))
                return self.ensure_catalog(lambda: self.open_dropdown("cat"))
            counts = Counter(m.get("cat") for m in self.catalog if m.get("cat"))
            items = [("", tr("flt_all"))] + [(c, f"{c} ({n})") for c, n in counts.most_common()]
            rect = CHIP_CAT
        elif key == "engine":
            items = [("", tr("flt_all"))] + [(name, name) for name, _ in ENGINE_PATTERNS]
            rect = CHIP_ENGINE
        else:
            items = [(k, tr("sort_" + k)) for k in SORT_KEYS]
            rect = CHIP_SORT
        self.dropdown = {"key": key, "items": items, "rect": rect, "scroll": 0}


    def dd_box(self):
        dd = self.dropdown
        rows = min(len(dd["items"]), DD_ROWS)
        r = dd["rect"]
        h = rows * DD_ROW + 4
        y = r.y - h - 4 if dd.get("up") else r.bottom + 4
        return pygame.Rect(r.x, y, max(r.w, 300), h)

    def dropdown_click(self, pos):
        dd = self.dropdown
        box = self.dd_box()
        if not box.collidepoint(pos):
            return False
        visible = dd["items"][dd["scroll"]:dd["scroll"] + DD_ROWS]
        i = (pos[1] - box.y - 2) // DD_ROW
        if 0 <= i < len(visible):
            self.dropdown = None
            self.play("select")
            if "apply" in dd:
                dd["apply"](visible[i][0])
            else:
                self.filters[dd["key"]] = visible[i][0]
                self.refresh_view()
        return True

    def scroll_dropdown(self, step):
        dd = self.dropdown
        dd["scroll"] = max(0, min(len(dd["items"]) - DD_ROWS, dd["scroll"] + step))

    def request_covers(self, items):
        for it in items:
            mid = it.get("_idRow")
            if not mid or it.get("cover"):
                continue
            if mid in self.cover_known:
                it["cover"] = self.cover_known[mid]
            elif mid not in self.cover_asked:
                self.cover_asked.add(mid)
                threading.Thread(target=self.cover_job, args=(mid,), daemon=True).start()

    def cover_job(self, mid):
        with self.cover_slots:
            url = mod_cover(mid)
        self.jobs.put(lambda: self.cover_found(mid, url))

    def cover_found(self, mid, url):
        if url is None:
            self.cover_asked.discard(mid)
            return
        if not url:
            return
        self.cover_known[mid] = url
        for it in self.hits:
            if it.get("_idRow") == mid:
                it["cover"] = url

    def download(self, mods):
        folder = self.cfg["game_dir"]
        if not os.path.isdir(folder):
            return self.set_status(later("st_choose_game_first"))
        if not mods:
            return self.set_status(later("st_nothing_selected"))
        if self.dl_busy:
            return self.set_status(later("dl_busy"))
        self.play("confirm")
        mods_dir = os.path.join(folder, MODS_DIR)
        n = len(mods)
        self.dl_busy, self.dl_state = True, {"i": 0, "n": n, "frac": 0.0, "k": None, "rids": [m.get("_idRow") for m in mods]}
        self.dl_done = set()

        def say(msg):
            self.jobs.put(lambda: self.set_status(msg))

        def job():
            try:
                os.makedirs(mods_dir, exist_ok=True)
                for i, m in enumerate(mods):
                    def piece(done, total, i=i):
                        self.jobs.put(lambda: self.dl_piece(i, n, done, total))
                    try:
                        install_mod(m, mods_dir, say, piece)
                    except Exception as e:
                        say(later("st_error", name=m.get("_sName", "?"), e=e))
                say(later("st_done"))
            finally:
                self.jobs.put(self.dl_finished)

        self.set_status(later("st_downloading", n=n))
        threading.Thread(target=job, daemon=True).start()

    def fetch_cover(self, url):
        if url in self.covers or url in self.loading:
            return
        self.loading.add(url)

        def job():
            try:
                data = get_bytes(url)
            except Exception:
                data = None
            self.jobs.put(lambda: self.cover_ready(url, data))

        threading.Thread(target=job, daemon=True).start()

    def cover_ready(self, url, data):
        self.loading.discard(url)
        try:
            ext = os.path.splitext(urllib.parse.urlparse(url).path)[1][1:].lower() or "jpg"
            img = pygame.image.load(io.BytesIO(data), "cover." + ext).convert()
            self.covers[url] = fit_cover(img, COVER_W, COVER_H)
            self.raw_covers[url] = img
        except Exception:
            self.covers[url] = False
            self.raw_covers[url] = False

    def draw_mods(self):
        pygame.draw.rect(self.screen, MODS_BG, (0, 0, W, H))
        self.draw_topbar()
        self.draw_filters()
        hero = self.hero_shown()
        if hero:
            self.draw_hero()
        if not self.mods:
            top = mods_grid(hero)[0]
            if self.source_mode == "bookmarks" and not self.active_query:
                empty = tr("bm_empty")
            elif self.listing and self.source is not None:
                empty = tr("st_no_match")
            else:
                empty = tr("mods_empty")
            self.text(empty, self.f_small, GREY, 24, top + 20)
        for k, rec in enumerate(self.mods[:MOD_PER_PAGE]):
            self.draw_mod_card(k, rec, hero)
        self.draw_bottom_bar()
        self.draw_status_line()
        self.draw_dropdown()


    def draw_topbar(self):
        self.button(MODS_BACK, tr("mods_back"), BLACK, WHITE)
        self.draw_search()
        f = self.filters
        self.chip(CHIP_CAT, f"{tr('flt_category')}: {f['cat'] or tr('flt_all')}", bool(f["cat"]))
        bm = self.source_mode == "bookmarks"
        self.chip(CHIP_SOURCE, tr("src_bm") if bm else tr("src_web"), bm)

    def draw_filters(self):
        f = self.filters
        self.chip(CHIP_ENGINE, f"{tr('flt_engine')}: {f.get('engine') or tr('flt_all')}", bool(f.get("engine")))
        self.chip(CHIP_SORT, f"{tr('flt_sort')}: {tr('sort_' + f['sort'])}", f["sort"] != "default")
        self.chip(CHIP_HIDE, f"{tr('flt_hide')}: {tr('on') if f['hide'] else tr('off')}", f["hide"])
        self.chip(CHIP_RESET, tr("flt_reset"), False)
        if self.listing and self.source is not None:
            self.text(tr("mods_count", n=len(self.hits)), self.f_small, GREY, 900, 74)



    def chip(self, rect, label, active):
        pygame.draw.rect(self.screen, CHIP_BG, rect)
        pygame.draw.rect(self.screen, self.accent if active else GREY, rect, 2)
        color = self.accent if active else WHITE
        img = self.fit_font(label, 22, rect.w - 14).render(label, True, color)
        self.screen.blit(img, img.get_rect(center=rect.center))

    def draw_dropdown(self):
        dd = self.dropdown
        if not dd:
            return
        box = self.dd_box()
        pygame.draw.rect(self.screen, CHIP_BG, box)
        pygame.draw.rect(self.screen, self.accent, box, 2)
        mouse = self.local(pygame.mouse.get_pos())
        current = dd["current"] if "current" in dd else self.filters.get(dd["key"])
        for i, (value, label) in enumerate(dd["items"][dd["scroll"]:dd["scroll"] + DD_ROWS]):
            row = pygame.Rect(box.x + 2, box.y + 2 + i * DD_ROW, box.w - 4, DD_ROW)
            hot = row.collidepoint(mouse)
            if hot:
                pygame.draw.rect(self.screen, self.accent, row)
            color = BLACK if hot else (self.accent if value == current else WHITE)
            fit = self.setup_fit if self.tab == "setup" else self.fit_font
            img = fit(label, 22, row.w - 14).render(label, True, color)
            self.screen.blit(img, (row.x + 8, row.centery - img.get_height() // 2))

    def draw_engine_chip(self, engine, x, y, max_w, base=16):
        """A small label with the engine a mod was made for. It sits on the picture of the mod."""
        img = self.fit_font(engine, base, max_w - 10).render(engine, True, BLACK)
        box = pygame.Rect(x, y, img.get_width() + 10, img.get_height() + 4)
        pygame.draw.rect(self.screen, self.accent, box)
        self.screen.blit(img, (box.x + 5, box.y + 2))

    def draw_hero(self):
        """The best mod of the day: its picture, its name and the buttons that open, pick or bookmark it."""
        rec = self.best
        pygame.draw.rect(self.screen, CHIP_BG, HERO_RECT)
        url = rec.get("banner")
        pic = self.banners.get(url) if url else None
        if pic:
            self.screen.blit(fit_size(pic, HERO_PIC.size), HERO_PIC.topleft)
        else:
            pygame.draw.rect(self.screen, (40, 32, 18), HERO_PIC)
            if url:
                self.fetch_banner(url)
        tag = self.fit_font(tr("best_title"), 22, HERO_PIC.w - 20).render(tr("best_title"), True, BLACK)
        tag_box = pygame.Rect(HERO_PIC.x + 8, HERO_PIC.y + 8, tag.get_width() + 16, tag.get_height() + 6)
        pygame.draw.rect(self.screen, self.accent, tag_box)
        self.screen.blit(tag, tag.get_rect(center=tag_box.center))
        self.text(clip_text(self.f_body, rec.get("_sName") or "?", HERO_RECT.w - 300), self.f_body, WHITE, 290, 116)
        parts = [tr("card_by", a=rec["author"]) if rec.get("author") else "", tr("best_likes", n=rec.get("likes") or 0)]
        self.text(clip_text(self.f_tiny, " · ".join(p for p in parts if p), HERO_RECT.w - 300), self.f_tiny, GREY, 290, 166)
        sel = rec.get("_idRow") in self.selected
        self.button(HERO_OPEN, tr("hero_open"), self.accent, BLACK)
        self.button(HERO_PICK, tr("hero_pick"), self.accent if sel else BLACK, BLACK if sel else WHITE)
        marked = rec.get("_idRow") in self.bm_ids
        self.button(HERO_MARK, tr("bm_remove") if marked else tr("bm_add"), BLACK, WHITE)
        pygame.draw.rect(self.screen, self.accent if sel else GREY, HERO_RECT, 2 if sel else 1)

    def draw_mod_card(self, k, rec, hero):
        """One card: the picture with the engine, the star and the checkbox, then the name, the author and the stats."""
        r = self.reveal(k)
        card = card_rect(k, hero)
        card = pygame.Rect(card.x, card.y + round((1 - r) * 14), card.w, card.h)
        rid = rec.get("_idRow")
        sel = rid in self.selected
        s = self.ease(("card", rid), 1.0 if sel else 0.0, 14.0)
        cover_h = card_cover_h(card)
        pygame.draw.rect(self.screen, mix(CARD_BG, self.accent, 0.08 + 0.25 * s), card)
        self.draw_card_cover(cover_url(rec), pygame.Rect(card.x, card.y, card.w, cover_h))
        if rec.get("engine"):
            self.draw_engine_chip(rec["engine"], card.x + 8, card.y + 8, card.w - 80)
        self.draw_bookmark(card_star(card), rid, rid in self.bm_ids)
        self.draw_checkbox(card_check(card), sel)
        name = rec.get("name") or rec.get("_sName") or "???"
        self.text(clip_text(self.f_small, name, card.w - 12), self.f_small, WHITE, card.x + 4, card.y + cover_h + 4)
        if rec.get("author"):
            self.text(clip_text(self.f_tiny, tr("card_by", a=rec["author"]), card.w - 12), self.f_tiny, GREY,
                      card.x + 4, card.y + cover_h + 30)
        self.draw_card_meta(card, rec)
        ids, names = self.installed_now()
        if is_installed(rec, ids, names):
            pygame.draw.rect(self.screen, self.accent, pygame.Rect(card.right - 24, card.bottom - 24, 16, 16))
            pygame.draw.rect(self.screen, BLACK, pygame.Rect(card.right - 20, card.bottom - 20, 8, 8))
        p = self.tile_progress(rid)
        if p is not None:
            bar = pygame.Rect(card.x, card.bottom - 4, card.w, 4)
            pygame.draw.rect(self.screen, BLACK, bar)
            pygame.draw.rect(self.screen, self.accent, (bar.x, bar.y, round(bar.w * p), bar.h))
        hot = card.collidepoint(self.local(pygame.mouse.get_pos()))
        pygame.draw.rect(self.screen, self.accent if sel else (GREY if hot else CHIP_BG), card, 2)
        if r < 1:
            shade = pygame.Surface((card.w, card.h))
            shade.fill(BLACK)
            shade.set_alpha(round((1 - r) * 255))
            self.screen.blit(shade, card.topleft)

    def draw_card_meta(self, card, rec):
        """The stats line under a card: the age, the likes and the views, and a mark when the mod is installed."""
        y = card.bottom - 26
        x = card.x + 4
        age = fmt_age(rec.get("date"))
        if age:
            x = self.meta_item(x, y, "clock", age)
        x = self.meta_item(x, y, "heart", str(rec.get("likes") or 0))
        self.meta_item(x, y, "eye", str(rec.get("views") or 0))

    def meta_item(self, x, y, icon, text):
        self.draw_icon(icon, x, y)
        self.text(text, self.f_tiny, GREY, x + 18, y - 1)
        return x + 18 + self.f_tiny.size(text)[0] + 14

    def draw_icon(self, kind, x, y):
        pic = self.icon(STAT_ICONS[kind], (14, 14), GREY) if kind in STAT_ICONS else None
        if pic is not None:
            self.screen.blit(pic, (x, y))
            return
        c = GREY
        if kind == "clock":
            pygame.draw.circle(self.screen, c, (x + 7, y + 8), 6, 1)
            pygame.draw.line(self.screen, c, (x + 7, y + 8), (x + 7, y + 4), 1)
            pygame.draw.line(self.screen, c, (x + 7, y + 8), (x + 10, y + 8), 1)
        elif kind == "heart":
            pygame.draw.circle(self.screen, c, (x + 4, y + 5), 4)
            pygame.draw.circle(self.screen, c, (x + 10, y + 5), 4)
            pygame.draw.polygon(self.screen, c, [(x, y + 6), (x + 14, y + 6), (x + 7, y + 14)])
        elif kind == "eye":
            pygame.draw.polygon(self.screen, c, [(x, y + 8), (x + 7, y + 2), (x + 14, y + 8), (x + 7, y + 14)], 1)
            pygame.draw.circle(self.screen, c, (x + 7, y + 8), 2)

    def bookmark_frames(self, size):
        """The frames of the bookmark animation, scaled to size (square). They come from BookmarkAnim.gif when Pillow can
        read it, otherwise from the strip BookmarkAnimSheet.png; with neither there is no animation, only the change."""
        key = ("bookmark_frames", size)
        if key not in self.icon_cache:
            if "bookmark_gif" not in self.raw_icons:
                self.raw_icons["bookmark_gif"] = read_gif_frames(os.path.join(ASSETS, BOOKMARK_GIF))
            frames = [pygame.transform.smoothscale(f, (size, size)) for f in self.raw_icons["bookmark_gif"]]
            if not frames:
                strip = self.raw_icon(BOOKMARK_SHEET)
                if strip:
                    n = max(1, strip.get_width() // max(1, strip.get_height()))
                    scaled = pygame.transform.smoothscale(strip, (n * size, size))
                    frames = [scaled.subsurface(pygame.Rect(i * size, 0, size, size)) for i in range(n)]
            self.icon_cache[key] = frames
        return self.icon_cache[key]


    def draw_bookmark(self, rect, rid, on):
        """The bookmark sign: the grey ribbon when the mod is not on the list, the yellow one when it is, and, right
        after the mod was added, the ribbon filling up (when animations are on)."""
        started = self.bm_anim.get(rid) if rid is not None and self.cfg["animations"] else None
        if on and started is not None:
            frames = self.bookmark_frames(rect.w)
            step = (pygame.time.get_ticks() - started) // BOOKMARK_FRAME_MS
            if step < len(frames):
                self.screen.blit(frames[step], rect)
                return
            self.bm_anim.pop(rid, None)
        pic = self.icon("BookmarkIcon.png" if on else "NotBookmarkIcon.png", (rect.w, rect.h))
        if pic is not None:
            self.screen.blit(pic, rect)
        else:
            self.draw_star(rect, on)

    def draw_star(self, rect, on):
        cx, cy = rect.center
        pts = []
        for i in range(10):
            ang = -math.pi / 2 + i * math.pi / 5
            rad = 13 if i % 2 == 0 else 5.5
            pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
        pygame.draw.polygon(self.screen, self.accent if on else GREY, pts, 0 if on else 2)

    def draw_checkbox(self, rect, on):
        pygame.draw.rect(self.screen, CHIP_BG, rect)
        pygame.draw.rect(self.screen, self.accent if on else GREY, rect, 2)
        if on:
            pic = self.icon("SelectedIcon.png", (rect.w - 6, rect.h - 6))
            if pic is not None:
                self.screen.blit(pic, (rect.x + 3, rect.y + 3))
            else:
                pygame.draw.lines(self.screen, self.accent, False,
                                  [(rect.x + 5, rect.y + 12), (rect.x + 10, rect.y + 17), (rect.x + 19, rect.y + 7)], 3)


    def draw_card_cover(self, url, rect):
        key = (url, rect.w, rect.h)
        img = self.card_covers.get(key) if url else None
        if img is None and url:
            raw = self.raw_covers.get(url)
            if raw:
                if len(self.card_covers) > 400:
                    self.card_covers.clear()
                img = self.card_covers[key] = fit_cover(raw, rect.w, rect.h)
            else:
                self.fetch_cover(url)
        if img:
            self.screen.blit(img, rect)
        else:
            pygame.draw.rect(self.screen, (40, 32, 18), rect)

    def draw_bottom_bar(self):
        self.button(MODS_PREV, tr("btn_prev"), BLACK, WHITE)
        self.text(tr("page_n", n=self.page), self.f_small, WHITE, MODS_PAGE_LABEL.x + 6, MODS_PAGE_LABEL.y + 10)
        self.button(MODS_NEXT, tr("btn_next"), BLACK, WHITE)
        n = len(self.selected)
        self.text(tr("sel_count", n=n), self.f_small, self.accent if n else GREY, 400, 741)
        if n:
            self.button(SEL_CLEAR, tr("sel_clear"), BLACK, WHITE)
        if self.dl_busy and self.dl_state and self.dl_state.get("k") is None:
            self.draw_dl_button(CAT_PICK, self.dl_state)
        else:
            self.button(CAT_PICK, tr("btn_download_selected", n=n), self.accent, BLACK, icon="downloadsIcon.png")
        self.button(CAT_ALL, tr("btn_download_page"), BLACK, WHITE, icon="downloadsIcon.png")

    def draw_status_line(self):
        self.text(clip_text(self.f_small, self.status_text(), 1232), self.f_small, self.accent, 24, 704)



    def draw_cards(self, items, is_selected, picture=None):
        for i, it in enumerate(items):
            r = self.reveal(i)
            x = GRID_X + (i % 3) * (CARD_W + GAP_X)
            y = GRID_Y + (i // 3) * (CARD_H + GAP_Y) + round((1 - r) * 14)
            sel, off = is_selected(it), bool(it.get("off"))
            s = self.ease(("sel", it.get("_idRow") or it.get("path")), 1.0 if sel else 0.0, 14.0)
            pygame.draw.rect(self.screen, mix(CARD_BG, self.accent, s), (x, y, CARD_W, CARD_H))
            rect = pygame.Rect(x + 6, y + 8, COVER_W, COVER_H)
            if picture:
                picture(it, rect)
            else:
                self.draw_cover(cover_url(it), rect)
            if it.get("engine"):
                self.draw_engine_chip(it["engine"], x + 8, y + 10, COVER_W - 12)
            name = it.get("name") or it.get("_sName") or "???"
            if off:
                name = tr("off_tag") + name
            color = mix(GREY if off else WHITE, BLACK, s)
            self.draw_wrapped(name[:70], self.f_tiny, color, x + 110, y + 8, CARD_W - 118, 3)
            if picture is None and it.get("_idRow"):
                badge = pygame.Rect(x + 6 + COVER_W - 24, y + 8 + COVER_H - 24, 22, 22)
                pygame.draw.rect(self.screen, CHIP_BG, badge)
                pygame.draw.rect(self.screen, self.accent, badge, 1)
                self.text("i", self.f_tiny, WHITE, badge.x + 8, badge.y + 1)
            if r < 1:
                shade = pygame.Surface((CARD_W, CARD_H))
                shade.fill(BLACK)
                shade.set_alpha(round((1 - r) * 255))
                self.screen.blit(shade, (x, y))

    def draw_installed_picture(self, it, rect):
        icon = os.path.join(it["path"], "_polymod_icon.png")
        if icon not in self.covers:
            self.covers[icon] = load_icon(icon)
        img = self.covers[icon]
        if img:
            self.screen.blit(img, img.get_rect(center=rect.center))
        else:
            self.draw_cover(cover_url(it), rect)

    def draw_cover(self, url, rect):
        img = self.covers.get(url) if url else None
        if img:
            self.screen.blit(img, rect)
            return
        if url:
            self.fetch_cover(url)
        pygame.draw.rect(self.screen, (40, 32, 18), rect)

    def draw_search(self):
        r = SEARCH_RECT
        pygame.draw.rect(self.screen, CHIP_BG, r)
        pygame.draw.rect(self.screen, self.accent if self.editing else GREY, r, 2)
        if self.query or self.editing:
            self.text((self.query + ("|" if self.editing else ""))[-60:], self.f_small, WHITE, r.x + 10, r.y + 11)
        else:
            self.text(tr("search_hint"), self.f_small, GREY, r.x + 10, r.y + 11)

class BuildsMixin:
    """The BUILDS page: installed builds, installing new ones and deleting them."""

    def build_name(self):
        path = self.cfg["game_dir"]
        for b in self.cfg["builds"]:
            if is_within(path, b["path"]):
                return b["name"]
        return os.path.basename(os.path.normpath(path)) or path

    def kind_label(self, kind):
        return BUILD_SOURCES[kind][1] if kind in BUILD_SOURCES else tr("builds_kind_custom")

    def add_build(self, name, kind, path):
        """Adds a build to the list (or renames the known one) and makes it the GAME build."""
        for b in self.cfg["builds"]:
            if os.path.normcase(b["path"]) == os.path.normcase(path):
                b["name"], b["kind"] = name, kind
                break
        else:
            self.cfg["builds"].append({"name": name, "kind": kind, "path": path})
        self.set_game_dir(path)

    def remove_build(self, i):
        del self.cfg["builds"][i]
        self.save()
        self.set_status(later("builds_removed"))

    def browse_build(self):
        title = tr("st_choose_window")

        def job():
            path = pick_folder(title)
            self.jobs.put(lambda: self.build_picked(path))

        self.set_status(later("st_choose_window"))
        threading.Thread(target=job, daemon=True).start()

    def build_picked(self, path):
        if path:
            self.add_build(os.path.basename(os.path.normpath(path)) or path, "custom", path)
            self.set_status(later("builds_used", name=self.build_name()))

    def open_source(self, src):
        if self.binstalling:
            return self.set_status(later("builds_busy"))
        self.bmode, self.bsrc = "releases", src
        self.breleases, self.brel_err, self.rsel, self.rpage = None, None, -1, 0
        repo = BUILD_SOURCES[src][0]

        def job():
            try:
                rels, err = fetch_releases(repo), None
            except Exception as e:
                rels, err = [], str(e)
            self.jobs.put(lambda: self.releases_ready(src, rels, err))

        threading.Thread(target=job, daemon=True).start()

    def releases_ready(self, src, rels, err):
        if src == self.bsrc and self.bmode == "releases":
            self.breleases, self.brel_err = rels, err

    def start_install(self):
        if self.binstalling:
            return self.set_status(later("builds_busy"))
        rels = self.breleases or []
        if not 0 <= self.rsel < len(rels):
            return self.set_status(later("builds_pick_version"))
        rel, src = rels[self.rsel], self.bsrc
        name = "%s %s" % (BUILD_SOURCES[src][1], rel["tag"])
        target = unique_dir(os.path.join(BUILDS_DIR, safe("%s-%s" % (src, rel["tag"]))))
        self.binstalling, self.bprogress = True, 0.0
        self.set_status(lambda: tr("builds_installing", name=name, p=round(self.bprogress * 100)))

        def job():
            zip_path = None
            try:
                os.makedirs(BUILDS_DIR, exist_ok=True)
                fd, zip_path = tempfile.mkstemp(suffix=".zip", dir=BUILDS_DIR)
                os.close(fd)
                download_to(rel["url"], zip_path, self.set_progress)
                os.makedirs(target, exist_ok=True)
                with zipfile.ZipFile(zip_path) as z:
                    z.extractall(target)
                self.jobs.put(lambda: self.install_done(src, name, target))
            except Exception as e:
                msg = str(e)
                shutil.rmtree(target, ignore_errors=True)
                self.jobs.put(lambda: self.install_failed(msg))
            finally:
                if zip_path and os.path.exists(zip_path):
                    os.remove(zip_path)

        threading.Thread(target=job, daemon=True).start()

    def set_progress(self, done, total):
        self.bprogress = done / total if total else 0.0

    def install_done(self, src, name, path):
        self.binstalling, self.bmode = False, "list"
        self.add_build(name, src, path)
        self.set_status(later("builds_done", name=name))

    def install_failed(self, msg):
        self.binstalling = False
        self.set_status(later("builds_failed", e=msg))

    def draw_builds(self):
        self.panel(*PANEL)
        self.text(tr("builds_title"), self.f_body, self.accent, 455, 44)
        if self.cfg["game_dir"]:
            label = tr("builds_current", name=self.build_name())
        else:
            label = tr("builds_none")
        self.text_fit(label, 22, GREEN if self.exe else GREY, 455, 92, 780)
        if self.bmode == "releases":
            self.draw_releases()
        else:
            self.draw_installed()

    def draw_installed(self):
        builds = self.cfg["builds"]
        self.text(tr("builds_installed"), self.f_small, GREY, 455, 120)
        if not builds:
            self.text(tr("builds_empty"), self.f_small, GREY, 455, BUILD_ROW_Y + 6)
        start = self.bpage * BUILD_PER_PAGE
        for n, b in enumerate(builds[start:start + BUILD_PER_PAGE]):
            row = pygame.Rect(440, BUILD_ROW_Y + n * BUILD_ROW_H, 760, BUILD_ROW_H - 6)
            chosen = start + n == self.bsel
            current = b["path"] == self.cfg["game_dir"]
            pygame.draw.rect(self.screen, CHIP_BG, row)
            pygame.draw.rect(self.screen, self.accent if chosen else GREY, row, 2 if chosen else 1)
            self.text_fit(b["name"], 22, WHITE, row.x + 12, row.y + 9, 480)
            tag = tr("builds_now") if current else self.kind_label(b["kind"])
            img = self.f_tiny.render(tag, True, self.accent if current else GREY)
            self.screen.blit(img, (row.right - img.get_width() - 12, row.y + 12))
            size = self.f_tiny.render(self.build_size_text(b["path"]), True, GREY)
            self.screen.blit(size, (row.right - img.get_width() - 12 - 16 - size.get_width(), row.y + 12))
        self.text(tr("builds_add"), self.f_small, GREY, 455, 418)
        for i, src in enumerate(SOURCE_ORDER):
            label = tr("builds_add_folder") if src == "folder" else BUILD_SOURCES[src][1]
            self.button(SRC_BTNS[i], label, BLACK, WHITE)
        chosen = 0 <= self.bsel < len(builds)
        self.button(L_USE, tr("builds_use"), self.accent if chosen else GREY, BLACK)
        self.button(L_REMOVE, tr("builds_remove"), RED if chosen else GREY, WHITE)
        if chosen and self.build_delete_armed(self.bsel):
            self.button(L_DELETE, tr("btn_confirm_delete"), (200, 40, 40), WHITE)
        else:
            self.button(L_DELETE, tr("builds_delete"), RED if chosen else GREY, WHITE)
        self.button(L_PREV, tr("btn_prev"), BLACK, WHITE)
        self.button(L_NEXT, tr("btn_next"), BLACK, WHITE)

    def draw_releases(self):
        self.text_fit(tr("builds_release_title", name=BUILD_SOURCES[self.bsrc][1]), 22, self.accent,
                      455, 118, 780)
        rels = self.breleases
        if rels is None:
            self.text(tr("builds_loading"), self.f_small, GREY, 455, RELEASE_ROW_Y + 4)
        elif self.brel_err:
            self.text_fit(tr("builds_fetch_failed", e=self.brel_err), 22, RED, 455, RELEASE_ROW_Y + 4, 780)
        elif not rels:
            self.text(tr("builds_no_versions"), self.f_small, GREY, 455, RELEASE_ROW_Y + 4)
        start = self.rpage * RELEASE_PER_PAGE
        for n, rel in enumerate((rels or [])[start:start + RELEASE_PER_PAGE]):
            row = pygame.Rect(440, RELEASE_ROW_Y + n * RELEASE_ROW_H, 760, RELEASE_ROW_H - 6)
            chosen = start + n == self.rsel
            pygame.draw.rect(self.screen, CHIP_BG, row)
            pygame.draw.rect(self.screen, self.accent if chosen else GREY, row, 2 if chosen else 1)
            self.text_fit(rel["tag"] + "   " + rel["date"], 22, WHITE, row.x + 12, row.y + 9, 560)
            if rel.get("size"):
                img = self.f_tiny.render("%d MB" % round(rel["size"] / 1e6), True, GREY)
                self.screen.blit(img, (row.right - img.get_width() - 12, row.y + 12))
        if self.binstalling:
            pygame.draw.rect(self.screen, CHIP_BG, (440, 532, 760, 14))
            pygame.draw.rect(self.screen, self.accent, (440, 532, round(760 * self.bprogress), 14))
        self.button(BTN_A, tr("btn_back"), BLACK, WHITE)
        self.button(BTN_B, tr("builds_install"), self.accent if self.rsel >= 0 else GREY, BLACK)
        self.button(BTN_C, tr("btn_prev"), BLACK, WHITE)
        self.button(BTN_D, tr("btn_next"), BLACK, WHITE)

    def builds_click(self, p):
        if self.bmode == "releases":
            return self.releases_click(p)
        builds = self.cfg["builds"]
        start = self.bpage * BUILD_PER_PAGE
        for n in range(len(builds[start:start + BUILD_PER_PAGE])):
            if pygame.Rect(440, BUILD_ROW_Y + n * BUILD_ROW_H, 760, BUILD_ROW_H - 6).collidepoint(p):
                self.bsel = start + n
                self.bdel = None
                return self.play("select")
        for i, src in enumerate(SOURCE_ORDER):
            if SRC_BTNS[i].collidepoint(p):
                self.play("select")
                return self.browse_build() if src == "folder" else self.open_source(src)
        chosen = 0 <= self.bsel < len(builds)
        if not L_DELETE.collidepoint(p):
            self.bdel = None
        if L_USE.collidepoint(p) and chosen:
            self.play("select")
            self.set_game_dir(builds[self.bsel]["path"])
            self.set_status(later("builds_used", name=self.build_name()))
        elif L_REMOVE.collidepoint(p) and chosen:
            self.play("select")
            self.remove_build(self.bsel)
            self.bsel = -1
        elif L_DELETE.collidepoint(p) and chosen:
            self.play("select")
            self.delete_build(self.bsel)
        elif L_PREV.collidepoint(p) and self.bpage > 0:
            self.bpage -= 1
        elif L_NEXT.collidepoint(p) and (self.bpage + 1) * BUILD_PER_PAGE < len(builds):
            self.bpage += 1

    def releases_click(self, p):
        rels = self.breleases or []
        start = self.rpage * RELEASE_PER_PAGE
        for n in range(len(rels[start:start + RELEASE_PER_PAGE])):
            if pygame.Rect(440, RELEASE_ROW_Y + n * RELEASE_ROW_H, 760, RELEASE_ROW_H - 6).collidepoint(p):
                self.rsel = start + n
                return self.play("select")
        if BTN_A.collidepoint(p):
            if self.binstalling:
                return self.set_status(later("builds_busy"))
            self.play("select")
            self.bmode = "list"
        elif BTN_B.collidepoint(p):
            self.play("select")
            self.start_install()
        elif BTN_C.collidepoint(p) and self.rpage > 0:
            self.rpage -= 1
        elif BTN_D.collidepoint(p) and (self.rpage + 1) * RELEASE_PER_PAGE < len(rels):
            self.rpage += 1

    def build_delete_armed(self, i):
        """True for a few seconds after the first click on Delete from disk for build i."""
        return self.bdel is not None and self.bdel[0] == i and pygame.time.get_ticks() - self.bdel[1] < 6000

    def delete_build(self, i):
        """Deletes a build's folder from the disk. The first click asks, the second one deletes."""
        b = self.cfg["builds"][i]
        if self.binstalling:
            return self.set_status(later("builds_busy"))
        if self.games_running:
            return self.set_status(later("builds_delete_running"))
        if not inside_builds_dir(b["path"]):
            return self.set_status(later("builds_delete_custom"))
        if not self.build_delete_armed(i):
            self.bdel = (i, pygame.time.get_ticks())
            return self.set_status(later("builds_delete_ask", name=b["name"]))
        self.bdel = None
        path, name = b["path"], b["name"]
        self.binstalling = True

        def job():
            try:
                remove_tree(path)
                self.jobs.put(lambda: self.build_deleted(path, name, None))
            except Exception as e:
                msg = str(e)
                self.jobs.put(lambda: self.build_deleted(path, name, msg))

        self.set_status(later("builds_deleting", name=name))
        threading.Thread(target=job, daemon=True).start()

    def build_deleted(self, path, name, err):
        self.binstalling = False
        if err is not None:
            return self.set_status(later("builds_delete_failed", e=err))
        self.cfg["builds"] = [b for b in self.cfg["builds"] if b["path"] != path]
        if is_within(self.cfg["game_dir"], path):
            self.cfg["game_dir"], self.exe = "", None
        self.bsel = -1
        self.save()
        self.set_status(later("builds_deleted", name=name))

    def build_size_text(self, path):
        """The size of a build on the disk. It is counted in the background, "..." shows while it is counted."""
        if path in self.build_sizes:
            return format_size(self.build_sizes[path])
        if not self.sizes_running:
            self.sizes_running = True
            todo = [b["path"] for b in self.cfg["builds"] if b["path"] not in self.build_sizes]

            def job():
                for p in todo:
                    size = folder_size(p)
                    self.jobs.put(lambda p=p, size=size: self.size_ready(p, size))
                self.jobs.put(self.sizes_done)

            threading.Thread(target=job, daemon=True).start()
        return "..."

    def size_ready(self, path, size):
        self.build_sizes[path] = size

    def sizes_done(self):
        self.sizes_running = False

class ModPageMixin:
    """The mod page: pictures, counts, comments and files of one mod."""

    def open_mod_page(self, rec):
        """Opens the page of a mod. Its profile, comments and pictures are loaded in the background."""
        mod_id = rec.get("_idRow")
        self.mod_rec, self.mod_info, self.mod_error = rec, None, None
        self.mod_idx, self.mod_cpage = 0, 0
        self.go_tab("mod")

        def job():
            try:
                profile = get_json(f"https://gamebanana.com/apiv11/Mod/{mod_id}/ProfilePage")
                comments = None
                if isinstance(profile.get("_aComments"), list):
                    comments = [comment_item(c) for c in profile["_aComments"] if isinstance(c, dict)]
                if comments is None:
                    comments = fetch_comments(mod_id)
                info = mod_page_info(profile, rec, comments)
                self.jobs.put(lambda: self.mod_ready(mod_id, info, None))
            except Exception as e:
                msg = str(e)
                self.jobs.put(lambda: self.mod_ready(mod_id, None, msg))

        threading.Thread(target=job, daemon=True).start()

    def mod_ready(self, mod_id, info, err):
        if self.tab != "mod" or self.mod_rec is None or self.mod_rec.get("_idRow") != mod_id:
            return
        self.mod_info, self.mod_error = info, err

    def mod_meta(self):
        """The mod as the install code needs it: id, name and cover picture."""
        rec, info = self.mod_rec or {}, self.mod_info or {}
        return {"_idRow": rec.get("_idRow"), "_sName": info.get("name") or rec.get("_sName") or "",
                "cover": rec.get("cover")}

    def download_mod_file(self, f, k=None):
        """Installs a zip file of the mod into the mods folder of the GAME build. Other formats open in the browser."""
        if not f["name"].lower().endswith(".zip"):
            webbrowser.open(f["url"])
            return self.set_status(later("mod_not_zip"))
        folder = self.cfg["game_dir"]
        if not os.path.isdir(folder):
            return self.set_status(later("st_choose_game_first"))
        if self.dl_busy:
            return self.set_status(later("dl_busy"))
        mods_dir = os.path.join(folder, MODS_DIR)
        mod = self.mod_meta()
        self.play("confirm")
        self.dl_busy, self.dl_state = True, {"i": 0, "n": 1, "frac": 0.0, "k": k}

        def say(msg):
            self.jobs.put(lambda: self.set_status(msg))

        def piece(done, total):
            self.jobs.put(lambda: self.dl_piece(0, 1, done, total))

        def job():
            try:
                os.makedirs(mods_dir, exist_ok=True)
                try:
                    install_file(mod, f, mods_dir, say, piece)
                except Exception as e:
                    say(later("st_error", name=mod["_sName"], e=e))
                say(later("st_done"))
            finally:
                self.jobs.put(self.dl_finished)

        self.set_status(later("st_downloading", n=1))
        threading.Thread(target=job, daemon=True).start()

    def fetch_shot(self, url):
        key = ("shot", url)
        if url in self.shots or key in self.loading:
            return
        self.loading.add(key)

        def job():
            try:
                data = get_bytes(url)
            except Exception:
                data = None
            self.jobs.put(lambda: self.shot_ready(url, data))

        threading.Thread(target=job, daemon=True).start()

    def shot_ready(self, url, data):
        self.loading.discard(("shot", url))
        if len(self.shots) > 24:
            self.shots, self.shot_cache = {}, {}
        try:
            ext = os.path.splitext(urllib.parse.urlparse(url).path)[1][1:].lower() or "jpg"
            self.shots[url] = pygame.image.load(io.BytesIO(data), "shot." + ext).convert()
        except Exception:
            self.shots[url] = False

    def mod_image(self, url, w, h):
        """A picture of a mod fitted into a w x h box, or None while it is loading."""
        key = (url, w, h)
        if key not in self.shot_cache:
            raw = self.shots.get(url)
            if raw is None:
                self.fetch_shot(url)
                return None
            self.shot_cache[key] = fit_inside(raw, w, h) if raw else False
        return self.shot_cache[key] or None

    def draw_mod(self):
        """The page of one mod on the whole window: the gallery and the description on the left, the stats, the files
        and the comments on the right."""
        pygame.draw.rect(self.screen, MODS_BG, (0, 0, W, H))
        info, rec = self.mod_info, self.mod_rec or {}
        name = (info or {}).get("name") or rec.get("_sName") or ""
        self.button(MOD_BACK, tr("mods_back"), BLACK, WHITE)
        self.text_fit(name, 30, self.accent, 160, 16, 610)
        if info and info.get("engine"):
            self.draw_engine_chip(info["engine"], 790, 22, 130, base=18)
        self.draw_bookmark(MOD_MARK, rec.get("_idRow"), rec.get("_idRow") in self.bm_ids)
        self.button(MOD_SITE, tr("mod_open_site"), self.accent, BLACK)
        pygame.draw.rect(self.screen, (10, 8, 6), MOD_GALLERY)
        images = (info or {}).get("images") or []
        if info is None:
            if self.mod_error:
                self.text_fit(tr("mod_error", e=self.mod_error), 22, RED, MOD_GALLERY.x + 16, MOD_GALLERY.centery - 12, MOD_GALLERY.w - 32)
            else:
                self.text(tr("mod_loading"), self.f_small, GREY, MOD_GALLERY.x + 16, MOD_GALLERY.centery - 12)
        elif not images:
            self.text(tr("mod_no_images"), self.f_small, GREY, MOD_GALLERY.x + 16, MOD_GALLERY.centery - 12)
        else:
            idx = min(self.mod_idx, len(images) - 1)
            pic = self.mod_image(images[idx][0], MOD_GALLERY.w, MOD_GALLERY.h)
            if pic:
                self.screen.blit(pic, pic.get_rect(center=MOD_GALLERY.center))
            else:
                self.text(tr("mod_loading"), self.f_small, GREY, MOD_GALLERY.x + 16, MOD_GALLERY.centery - 12)
            self.button(MOD_PREV_IMG, "<", BLACK, WHITE)
            self.button(MOD_NEXT_IMG, ">", BLACK, WHITE)
            self.text("%d / %d" % (idx + 1, len(images)), self.f_tiny, GREY, MOD_GALLERY.x, MOD_GALLERY.bottom + 4)
            page = idx // MOD_THUMBS_PER_PAGE
            for k, (_, small) in enumerate(images[page * MOD_THUMBS_PER_PAGE:(page + 1) * MOD_THUMBS_PER_PAGE]):
                r = mod_thumb(k)
                pygame.draw.rect(self.screen, CHIP_BG, r)
                thumb = self.mod_image(small, r.w, r.h)
                if thumb:
                    self.screen.blit(thumb, thumb.get_rect(center=r.center))
                chosen = page * MOD_THUMBS_PER_PAGE + k == idx
                pygame.draw.rect(self.screen, self.accent if chosen else GREY, r, 2 if chosen else 1)
        desc = (info or {}).get("desc") or ""
        if desc:
            self.draw_wrapped(desc, self.f_small, GREY, MOD_DESC.x, MOD_DESC.y, MOD_DESC.w, 5, line_h=24)
        likes = (info or {}).get("likes") if info else rec.get("likes")
        views = (info or {}).get("views") if info else rec.get("views")
        stats = [(likes, "mod_stat_likes"), (views, "mod_stat_views"),
                 ((info or {}).get("downloads"), "mod_stat_downloads"), ((info or {}).get("comments_count"), "mod_stat_comments")]
        for k, (value, label) in enumerate(stats):
            r = pygame.Rect(790 + (k % 2) * 236, 72 + (k // 2) * 50, 230, 44)
            pygame.draw.rect(self.screen, CHIP_BG, r)
            number = fmt_num(value or 0)
            self.text(number, self.f_small, self.accent, r.x + 12, r.y + 10)
            self.text(tr(label), self.f_tiny, GREY, r.x + 16 + self.f_small.size(number)[0], r.y + 14)
        if info and info.get("author"):
            self.text(clip_text(self.f_small, tr("mod_author", name=info["author"]), 466), self.f_small, GREY, 790, 178)
        self.text(tr("mod_files"), self.f_small, self.accent, 790, 214)
        files = (info or {}).get("files") or []
        if info is None:
            self.text(tr("mod_loading"), self.f_tiny, GREY, 790, 244)
        elif not files:
            self.text(tr("mod_no_files"), self.f_tiny, GREY, 790, 244)
        for k, f in enumerate(files[:4]):
            r = pygame.Rect(790, 238 + k * 56, 466, 50)
            pygame.draw.rect(self.screen, CHIP_BG, r)
            pygame.draw.rect(self.screen, GREY, r, 1)
            self.text_fit(f["name"], 20, WHITE, r.x + 10, r.y + 5, 320)
            meta = format_size(f["size"]) if f.get("size") else ""
            if f.get("downloads") is not None:
                meta += ("  " if meta else "") + fmt_num(f["downloads"]) + " " + tr("mod_stat_downloads")
            self.text(clip_text(self.f_tiny, meta, 320), self.f_tiny, GREY, r.x + 10, r.y + 28)
            if self.dl_busy and self.dl_state and self.dl_state.get("k") == k:
                self.draw_dl_button(mod_file_button(k), self.dl_state, "%d%%" % round(self.dl_state["frac"] * 100))
            else:
                self.button(mod_file_button(k), tr("mod_download"), self.accent, BLACK, icon="downloadsIcon.png")
        comments = (info or {}).get("comments")
        head = tr("mod_comments") + ("" if comments is None else " (%d)" % len(comments))
        self.text(head, self.f_small, self.accent, 790, 468)
        if info is None:
            self.text(tr("mod_loading"), self.f_tiny, GREY, 790, 500)
        elif comments is None:
            self.draw_wrapped(tr("mod_comments_unavailable"), self.f_tiny, GREY, 790, 500, 466, 2, line_h=20)
        elif not comments:
            self.text(tr("mod_no_comments"), self.f_tiny, GREY, 790, 500)
        else:
            y = 496
            for c in comments[self.mod_cpage * 3:self.mod_cpage * 3 + 3]:
                if c.get("author"):
                    self.text(clip_text(self.f_tiny, c["author"], 466), self.f_tiny, self.accent, 790, y)
                self.draw_wrapped(c.get("text") or "", self.f_tiny, WHITE, 790, y + 18, 466, 2, line_h=18)
                y += 62
            if len(comments) > 3:
                self.button(MOD_CPREV, tr("btn_prev"), BLACK, WHITE)
                self.button(MOD_CNEXT, tr("btn_next"), BLACK, WHITE)
                self.text(tr("page_n", n=self.mod_cpage + 1), self.f_tiny, GREY, MOD_CPREV.right + 14, MOD_CPREV.y + 12)
        self.text(clip_text(self.f_small, self.status_text(), 1232), self.f_small, self.accent, 24, 744)

    def mod_bookmark_rec(self):
        """The mod on this page, as a bookmark record."""
        rec, info = self.mod_rec or {}, self.mod_info or {}
        return {"_idRow": rec.get("_idRow"), "_sName": info.get("name") or rec.get("_sName") or "",
                "cover": rec.get("cover"), "cat": rec.get("cat") or "", "engine": info.get("engine") or rec.get("engine"),
                "likes": info.get("likes") or rec.get("likes") or 0, "views": info.get("views") or rec.get("views") or 0,
                "date": rec.get("date") or 0, "author": info.get("author") or ""}


    def mod_click(self, p):
        if MOD_BACK.collidepoint(p):
            self.play("select")
            return self.go_tab("mods")
        if MOD_SITE.collidepoint(p):
            self.play("select")
            return webbrowser.open(MOD_PAGE_URL.format(id=self.mod_rec.get("_idRow")))
        if MOD_MARK.collidepoint(p):
            return self.mark_bookmark(self.mod_bookmark_rec())
        info = self.mod_info
        if info is None:
            return
        images, files = info["images"], info["files"]
        comments = info["comments"] or []
        if MOD_PREV_IMG.collidepoint(p) and self.mod_idx > 0:
            self.mod_idx -= 1
            return self.play("select")
        if MOD_NEXT_IMG.collidepoint(p) and self.mod_idx < len(images) - 1:
            self.mod_idx += 1
            return self.play("select")
        page = self.mod_idx // MOD_THUMBS_PER_PAGE
        for k in range(len(images[page * MOD_THUMBS_PER_PAGE:(page + 1) * MOD_THUMBS_PER_PAGE])):
            if mod_thumb(k).collidepoint(p):
                self.mod_idx = page * MOD_THUMBS_PER_PAGE + k
                return self.play("select")
        for k in range(min(4, len(files))):
            if mod_file_button(k).collidepoint(p):
                return self.download_mod_file(files[k], k)
        if MOD_CPREV.collidepoint(p) and self.mod_cpage > 0:
            self.mod_cpage -= 1
            self.play("select")
        elif MOD_CNEXT.collidepoint(p) and (self.mod_cpage + 1) * 3 < len(comments):
            self.mod_cpage += 1
            self.play("select")



class CheckMixin:
    """The MOD CHECK page: the installed mods that have a newer zip on GameBanana, the files that two enabled mods
    both contain, and the buttons that update the mods (the old versions are kept in the backup folder)."""

    def open_check(self):
        game = self.cfg["game_dir"]
        if not os.path.isdir(game):
            return self.set_status(later("st_choose_game_first"))
        self.go_tab("check")
        self.chk_page = 0
        self.chk_unknown = sum(1 for it in scan_mods(game) if not it.get("id"))
        self.restart_reveal()
        self.scan_conflicts()
        self.set_status(later("check_hint"))

    def check_rows(self):
        return [("upd", e) for e in self.chk_upd] + [("conf", c) for c in self.chk_conf]

    def check_pages(self):
        return max(0, (len(self.check_rows()) - 1) // CHK_PER_PAGE)

    def scan_conflicts(self):
        game = self.cfg["game_dir"]
        self.chk_loading = True

        def job():
            try:
                rows = find_conflicts(game)
            except Exception as e:
                write_log("mod check, conflicts: " + str(e))
                rows = []
            self.jobs.put(lambda: self.conflicts_ready(rows))

        threading.Thread(target=job, daemon=True).start()

    def conflicts_ready(self, rows):
        self.chk_loading, self.chk_conf = False, rows
        self.chk_page = min(self.chk_page, self.check_pages())

    def check_click(self, p):
        start = self.chk_page * CHK_PER_PAGE
        for k, (kind, entry) in enumerate(self.check_rows()[start:start + CHK_PER_PAGE]):
            if kind == "upd" and chk_btn(k).collidepoint(p):
                return self.start_updates([entry])
        if CHK_BACK.collidepoint(p):
            self.go_tab("manage")
            self.refresh_manage()
            self.restart_reveal()
        elif CHK_PREV.collidepoint(p) and self.chk_page > 0:
            self.chk_page -= 1
            self.restart_reveal()
        elif CHK_NEXT.collidepoint(p) and self.chk_page < self.check_pages():
            self.chk_page += 1
            self.restart_reveal()
        elif CHK_RUN.collidepoint(p):
            self.start_check()
        elif CHK_ALL.collidepoint(p):
            self.start_updates(list(self.chk_upd))

    def start_check(self):
        game = self.cfg["game_dir"]
        if not os.path.isdir(game):
            return self.set_status(later("st_choose_game_first"))
        if self.chk_busy:
            return self.set_status(later("st_check_busy"))
        self.chk_busy = True
        self.play("confirm")
        items = scan_mods(game)

        def progress(i, n):
            self.jobs.put(lambda: self.set_status(later("st_check_progress", i=i + 1, n=n)))

        def job():
            try:
                updates, failed, _ = check_updates(items, progress)
                self.jobs.put(lambda: self.check_found(updates, failed))
            except Exception as e:
                msg = str(e)
                self.jobs.put(lambda: self.check_failed(msg))

        self.set_status(later("st_check_progress", i=0, n=sum(1 for it in items if it.get("id"))))
        threading.Thread(target=job, daemon=True).start()

    def check_found(self, updates, failed):
        self.chk_busy, self.chk_checked = False, True
        self.chk_upd = [{"item": it, "newest": newest} for it, newest in updates]
        self.chk_page = min(self.chk_page, self.check_pages())
        if updates or failed:
            self.set_status(later("st_check_found", n=len(updates), f=len(failed)))
        else:
            self.set_status(later("st_check_clean"))

    def check_failed(self, msg):
        self.chk_busy = False
        self.set_status(later("st_check_err", e=msg))

    def start_updates(self, entries):
        game = self.cfg["game_dir"]
        if not entries:
            return self.set_status(later("st_check_clean") if self.chk_checked else later("check_hint"))
        if self.chk_busy:
            return self.set_status(later("st_check_busy"))
        if self.games_running:
            return self.set_status(later("st_check_game"))
        self.chk_busy = True
        self.play("confirm")
        todo = [(e["item"]["folder"], e["item"]["off"], e["newest"]) for e in entries]

        def job():
            done, errors, conf = [], [], []
            try:
                now = {(it["folder"], it["off"]): it for it in scan_mods(game)}
                for folder, off, newest in todo:
                    item = now.get((folder, off))
                    name = item["name"] if item else folder
                    self.jobs.put(lambda n=name: self.set_status(later("st_update_one", name=n)))
                    try:
                        if item is None:
                            raise FileNotFoundError(folder)
                        replace_mod(game, item, newest)
                        done.append((folder, off, name))
                    except Exception as e:
                        write_log("mod update failed for %s: %s" % (name, e))
                        errors.append((name, str(e)))
                conf = find_conflicts(game)
            except Exception as e:
                write_log("mod update: " + str(e))
                errors.append(("?", str(e)))
            self.jobs.put(lambda: self.updates_done(done, errors, conf))

        threading.Thread(target=job, daemon=True).start()

    def updates_done(self, done, errors, conf):
        self.chk_busy = False
        gone = {(folder, off) for folder, off, _ in done}
        self.chk_upd = [e for e in self.chk_upd if (e["item"]["folder"], e["item"]["off"]) not in gone]
        self.chk_conf, self.chk_loading = conf, False
        self.chk_page = min(self.chk_page, self.check_pages())
        self.refresh_manage()
        if len(done) == 1 and not errors:
            self.set_status(later("st_update_ok", name=done[0][2], dir=BACKUP_DIR))
        elif len(errors) == 1 and not done:
            self.set_status(later("st_update_err", name=errors[0][0], e=errors[0][1]))
        else:
            self.set_status(later("st_update_all", n=len(done), e=len(errors)))

    def draw_check(self):
        self.panel(*PANEL)
        self.text(tr("check_title"), self.f_body, self.accent, 455, 44)
        found = len(self.chk_upd) if self.chk_checked else "?"
        conf = "…" if self.chk_loading else len(self.chk_conf)
        self.text(tr("check_summary", u=found, c=conf, x=self.chk_unknown), self.f_small, GREY, 455, 84)
        rows = self.check_rows()
        if not rows:
            key = "check_scanning" if self.chk_loading else ("check_none" if self.chk_checked else "check_hint")
            self.text(tr(key), self.f_small, GREY, 455, CHK_ROW_Y)
        start = self.chk_page * CHK_PER_PAGE
        for k, (kind, entry) in enumerate(rows[start:start + CHK_PER_PAGE]):
            y = CHK_ROW_Y + k * CHK_ROW_H
            pygame.draw.rect(self.screen, CARD_BG, (455, y, 760, CHK_ROW_H - 8))
            if kind == "upd":
                self.text(clip_text(self.f_small, entry["item"]["name"], 740), self.f_small, WHITE, 470, y + 6)
                line = tr("check_upd_row", file=entry["newest"].get("_sFile") or "")
                self.text(clip_text(self.f_tiny, line, 740), self.f_tiny, GREY, 470, y + 30)
                self.button(chk_btn(k), tr("btn_update"), self.accent, BLACK)
            else:
                title = "%s  +  %s" % (entry["a"], entry["b"])
                self.text(clip_text(self.f_small, title, 740), self.f_small, WHITE, 470, y + 6)
                line = tr("check_conf_row", n=entry["count"], ex=entry["example"])
                self.text(clip_text(self.f_tiny, line, 740), self.f_tiny, GREY, 470, y + 30)
        self.button(CHK_BACK, tr("btn_back"), BLACK, WHITE)
        self.button(CHK_PREV, tr("btn_prev"), BLACK, WHITE)
        self.button(CHK_NEXT, tr("btn_next"), BLACK, WHITE)
        self.button(CHK_RUN, tr("btn_check_updates"), self.accent, BLACK)
        self.button(CHK_ALL, tr("btn_update_all"), GREEN, BLACK)


class ProgressMixin:
    """The progress of downloads: the download button of the MODS page and the file buttons of a mod page fill up
    as the files come in. Also the marks of the mods that are installed."""

    def dl_piece(self, i, n, done, total):
        if self.dl_state is None:
            return
        self.dl_state.update(i=i, n=n, frac=(done / total) if total else 0.0)
        rids = self.dl_state.get("rids") or []
        if total and done >= total and i < len(rids):
            self.dl_done.add(rids[i])

    def tile_progress(self, rid):
        """How the download of a tile stands: 0 while it waits in the batch, the fraction of its file while it comes
        in, 1 once it is done, and None when no download is about it."""
        if rid in self.dl_done:
            return 1.0
        st = self.dl_state
        if not self.dl_busy or not st or st.get("k") is not None or rid not in (st.get("rids") or []):
            return None
        i = st["rids"].index(rid)
        if i == st["i"]:
            return st["frac"]
        return 0.0 if i > st["i"] else None

    def dl_finished(self):
        self.dl_busy, self.dl_state = False, None
        self.inst = None

    def draw_dl_button(self, rect, state, label=None):
        """A download button that doubles as its progress bar: the accent fills it from the left."""
        overall = (state["i"] + state["frac"]) / max(1, state["n"])
        pygame.draw.rect(self.screen, BLACK, rect)
        filled = pygame.Rect(rect.x, rect.y, round(rect.w * overall), rect.h)
        pygame.draw.rect(self.screen, self.accent, filled)
        pygame.draw.rect(self.screen, GREY, rect, 1)
        text = label or tr("dl_progress", i=state["i"] + 1, n=state["n"], p=round(state["frac"] * 100))
        font = self.fit_font(text, 22, rect.w - 12)
        pos = font.render(text, True, WHITE).get_rect(center=rect.center)
        self.screen.blit(font.render(text, True, WHITE), pos)
        self.screen.set_clip(filled)
        self.screen.blit(font.render(text, True, BLACK), pos)
        self.screen.set_clip(None)

    def installed_now(self):
        """The ids and names of the installed mods, counted again every two seconds (the folder can change)."""
        game = self.cfg["game_dir"]
        now = pygame.time.get_ticks()
        if self.inst is None or self.inst[0] != game or now - self.inst[1] > 2000:
            ids, names = installed_keys(game)
            self.inst = (game, now, ids, names)
        return self.inst[2], self.inst[3]

    def draw_tick(self, x, y):
        """A small mark on the cover of a card whose mod is installed."""
        box = pygame.Rect(x + 6 + COVER_W - 18, y + 6, 14, 14)
        pygame.draw.rect(self.screen, self.accent, box)
        pygame.draw.rect(self.screen, BLACK, pygame.Rect(box.x + 3, box.y + 3, 8, 8))


class JournalMixin:
    """The GAME JOURNAL page: one row per launch of the game, the totals, and the mods that were on in each launch."""

    def open_journal(self):
        self.jn_rows = sorted(load_journal(), key=lambda s: s.get("start", 0), reverse=True)
        self.jn_stats = journal_stats(self.jn_rows)
        self.jn_page, self.jn_armed = 0, None
        self.go_tab("journal")
        self.restart_reveal()

    def journal_click(self, p):
        start = self.jn_page * JN_PER_PAGE
        for k, s in enumerate(self.jn_rows[start:start + JN_PER_PAGE]):
            if jn_row(k).collidepoint(p):
                self.play("select")
                names = s.get("mods") or []
                if not names:
                    return self.set_status(later("jn_no_mods"))
                return self.set_status(later("jn_mods_list", m=", ".join(names)[:150]))
        if JN_BACK.collidepoint(p):
            self.play("select")
            self.go_tab("game")
        elif JN_PREV.collidepoint(p) and self.jn_page > 0:
            self.jn_page -= 1
            self.restart_reveal()
        elif JN_NEXT.collidepoint(p) and (self.jn_page + 1) * JN_PER_PAGE < len(self.jn_rows):
            self.jn_page += 1
            self.restart_reveal()
        elif JN_CLEAR.collidepoint(p):
            self.journal_clear()

    def journal_clear(self):
        """Clearing takes two clicks within six seconds, like deleting a build."""
        if not self.jn_rows:
            return self.set_status(later("jn_empty"))
        now = pygame.time.get_ticks()
        if self.jn_armed is None or now - self.jn_armed > 6000:
            self.jn_armed = now
            return self.set_status(later("st_journal_clear_ask"))
        try:
            save_journal([])
        except OSError as e:
            write_log("journal clear: " + str(e))
        self.open_journal()
        self.set_status(later("st_journal_cleared"))

    def draw_journal(self):
        self.panel(*PANEL)
        self.text(tr("journal_title"), self.f_body, self.accent, 455, 44)
        st = self.jn_stats
        self.text_fit(tr("journal_stats", t=fmt_duration(st["total"]), n=st["count"], b=st["fav"] or "-"),
                      22, GREY, 455, 84, 760)
        for x, key in ((470, "jn_col_when"), (700, "jn_col_build"), (1000, "jn_col_mods"), (1100, "jn_col_time")):
            self.text(tr(key), self.f_tiny, self.accent, x, 140)
        if not self.jn_rows:
            self.text(tr("jn_empty"), self.f_small, GREY, 455, JN_ROW_Y)
        start = self.jn_page * JN_PER_PAGE
        for k, s in enumerate(self.jn_rows[start:start + JN_PER_PAGE]):
            r = jn_row(k)
            pygame.draw.rect(self.screen, CARD_BG, r)
            when = time.strftime("%d.%m.%Y %H:%M", time.localtime(s.get("start", 0)))
            dur = None if s.get("end") is None else max(0, s["end"] - s["start"])
            self.text(when, self.f_small, WHITE, r.x + 10, r.y + 12)
            self.text(clip_text(self.f_small, s.get("build") or "?", 250), self.f_small, WHITE, 700, r.y + 12)
            self.text(tr("jn_mods_n", n=len(s.get("mods") or [])), self.f_small, GREY, 1000, r.y + 12)
            self.text(fmt_duration(dur), self.f_small, self.accent if dur is not None else GREY, 1100, r.y + 12)
        self.button(JN_BACK, tr("btn_back"), BLACK, WHITE)
        self.button(JN_PREV, tr("btn_prev"), BLACK, WHITE)
        self.button(JN_NEXT, tr("btn_next"), BLACK, WHITE)
        self.button(JN_CLEAR, tr("btn_clear_again") if self.jn_armed is not None else tr("btn_clear"), RED, WHITE)


class LinkCancelled(Exception):
    """Raised in the download thread when the user presses Cancel on the 1-Click card."""


class App(BaseMixin, ScreenMixin, OptionsMixin, SetupMixin, ModsMixin, ManageMixin, BuildsMixin, ModPageMixin, CheckMixin, ProgressMixin, JournalMixin):
    link_job = None
    modal = None
    link_card = None
    link_cancel = None
    """The window: it combines the parts above and runs the main loop."""

    def __init__(self, link=None):
        pygame.init()
        logo = os.path.join(ASSETS, "LauncherLogo.png")
        if os.path.isfile(logo):
            try:
                pygame.display.set_icon(make_app_icon(logo))
            except Exception:
                pass
        self.screen = pygame.display.set_mode((W, H), pygame.RESIZABLE | pygame.SCALED)
        pygame.display.set_caption("PolyMod Launcher (FNF Launcher)")
        pygame.key.start_text_input()
        self.cfg = load_cfg()
        set_language(self.cfg["lang"])
        self.jobs = queue.Queue()
        self.tab, self.status, self.running = "game", "", True
        if not self.cfg["setup_done"]:
            self.start_setup()
        self.status_t0 = 0
        self.fullscreen = False
        self.games_running = 0
        self.exe = find_game(self.cfg["game_dir"])
        if self.exe:
            self.cfg["game_dir"] = game_root(self.cfg["game_dir"], self.exe)
        self.query, self.active_query, self.editing = "", "", False
        self.req = 0
        self.source, self.hits, self.listing = None, [], False
        self.page, self.mods, self.selected = 1, [], {}
        self.filters = default_filters()
        self.dropdown = None
        self.catalog, self.catalog_busy, self.catalog_waiters = None, False, []
        self.man_items, self.man_sel, self.man_page, self.delete_armed = [], set(), 0, False
        self.covers, self.loading, self.raw_covers, self.card_covers = {}, set(), {}, {}
        self.bm_ids = {m.get("_idRow") for m in load_bookmarks()}
        self.source_mode = "web"
        self.cover_known, self.cover_asked = {}, set()
        self.cover_slots = threading.Semaphore(4)
        self.anim, self.dt, self.reveal_t0 = {}, 0.016, 0
        self.font_cache = {}
        self.banners = {}
        self.best, self.best_state, self.best_t0 = None, "idle", 0
        self.layer = pygame.Surface((W, LAYER_H), pygame.SRCALPHA)
        self.geo = {}
        self.opt_scroll = 0
        self.video, self.video_failed = None, False
        self.bmode, self.bsrc, self.breleases, self.brel_err = "list", None, None, None
        self.bsel, self.bpage, self.rsel, self.rpage = -1, 0, -1, 0
        self.binstalling, self.bprogress = False, 0.0
        self.bdel = None
        self.build_sizes, self.sizes_running = {}, False
        self.mod_rec, self.mod_info, self.mod_error = None, None, None
        self.mod_idx, self.mod_cpage = 0, 0
        self.shots, self.shot_cache = {}, {}
        self.chk_upd, self.chk_conf, self.chk_page = [], [], 0
        self.chk_busy, self.chk_loading, self.chk_checked, self.chk_unknown = False, False, False, 0
        self.dl_busy, self.dl_state, self.inst = False, None, None
        self.jn_rows, self.jn_page, self.jn_armed = [], 0, None
        self.jn_stats = journal_stats([])
        self.dl_done = set()
        self.icon_cache, self.raw_icons, self.bm_anim = {}, {}, {}
        self.opt_target, self.opt_drag = 0, False
        self.load_assets()
        self.update_geo()
        self.apply_music()
        self.load_page()

        self.sync_link_registration()
        listen_for_links(lambda text: self.jobs.put(lambda: self.open_link(text)))
        if link:
            self.jobs.put(lambda: self.open_link(link))

    def sync_link_registration(self):
        """Keeps the polymod: link pointing at this launcher while the GameBanana 1-click setting is on (Windows)."""
        try:
            set_link_registration(self.cfg["gb_links"])
        except Exception as err:
            self.set_status(later("st_link_error", e=err))

    def open_link(self, text):
        """A 1-Click link downloads and installs its mod; a mod page link opens that mod's page."""
        install = parse_install_link(text)
        if install is not None:
            self.focus_window()
            return self.start_install_link(install)
        if "mmdl" in text.lower():
            write_log("File link not understood: " + ascii(text))
            shown = ascii(text)[1:-1]
            shown = shown if len(shown) <= 70 else shown[:67] + "..."
            return self.set_status(later("st_link_file_bad", link=shown))
        mod_id = mod_id_from_link(text)
        if mod_id is None:
            write_log("Link not understood: " + ascii(text))
            shown = ascii(text)[1:-1]
            shown = shown if len(shown) <= 70 else shown[:67] + "..."
            return self.set_status(later("st_link_bad", link=shown))
        self.focus_window()
        self.open_mod_directly(mod_id)

    def start_install_link(self, info):
        """A 1-Click button on a GameBanana mod page: the archive it points to is downloaded and installed."""
        if not is_gamebanana_url(info["url"]):
            return self.set_status(later("st_dl_host"))
        if self.link_job is not None:
            return self.set_status(later("st_dl_busy"))
        if not self.cfg["game_dir"]:
            return self.set_status(later("st_dl_no_folder"))
        self.link_job = info["id"]
        self.link_cancel = threading.Event()
        self.link_card = {"name": f"Mod {info['id']}", "stage": "download", "pct": None, "error": None, "hide_at": None}
        self.anim["link_card"] = 0.0
        mods_dir = os.path.join(self.cfg["game_dir"], MODS_DIR)
        threading.Thread(target=self.link_download, args=(info, mods_dir), daemon=True).start()

    def link_download(self, info, mods_dir):
        """Runs in a thread: downloads the archive, then installs it, or asks first when it holds programs or scripts."""
        name, tmp_dir = f"Mod {info['id']}", None
        cancel = self.link_cancel
        try:
            try:
                rec = dict(fetch_profile(info["id"]))
            except Exception:
                rec = {}
            rec["_idRow"] = info["id"]
            rec.setdefault("_sName", name)
            name = rec["_sName"]
            self.jobs.put(lambda n=name: self.link_set(name=n))
            tmp_dir = tempfile.mkdtemp(prefix="polymod_")
            path = os.path.join(tmp_dir, "mod.zip")
            last = [-1]

            def progress(done, total):
                if cancel is not None and cancel.is_set():
                    raise LinkCancelled()
                if total:
                    pct = done * 100 // total
                    if pct != last[0]:
                        last[0] = pct
                        self.jobs.put(lambda p=pct: self.link_set(pct=p))

            download(info["url"], path, progress)
            self.jobs.put(lambda: self.link_set(stage="check"))
            if not zipfile.is_zipfile(path):
                shutil.rmtree(tmp_dir, ignore_errors=True)
                text = later("st_dl_not_zip", name=name)
                return self.jobs.put(lambda t=text: self.link_end(t))
            suspicious = suspicious_files(path)
            if suspicious:
                return self.jobs.put(lambda: self.ask_install(rec, path, tmp_dir, mods_dir, suspicious))
            self.link_install(rec, path, tmp_dir, mods_dir)
        except LinkCancelled:
            if tmp_dir:
                shutil.rmtree(tmp_dir, ignore_errors=True)
            text = later("st_dl_cancelled", name=name)
            self.jobs.put(lambda t=text: self.link_end(t, stage="cancelled"))
        except Exception as err:
            if tmp_dir:
                shutil.rmtree(tmp_dir, ignore_errors=True)
            text = later("st_dl_failed", name=name, error=err)
            self.jobs.put(lambda t=text: self.link_end(t))

    def link_install(self, rec, path, tmp_dir, mods_dir):
        """Runs in a thread: installs a downloaded archive into the mods folder and reports the result."""
        name = rec["_sName"]
        try:
            self.jobs.put(lambda: self.link_set(stage="install"))
            install_zip_file(path, rec, mods_dir, say=lambda text: self.jobs.put(lambda t=text: self.set_status(t)))
            self.jobs.put(lambda: self.link_end(None))
        except Exception as err:
            text = later("st_dl_failed", name=name, error=err)
            self.jobs.put(lambda t=text: self.link_end(t))
        finally:
            shutil.rmtree(tmp_dir, ignore_errors=True)

    def link_end(self, text, stage="error"):
        """Frees the download slot. The card shows the result; the status line shows the message, if there is one."""
        self.link_job = None
        self.link_cancel = None
        if self.link_card is not None:
            if text is None:
                self.link_card.update(stage="done", hide_at=time.time() + 4)
            else:
                self.link_card.update(stage=stage, error=text,
                                      hide_at=time.time() + 3 if stage == "cancelled" else None)
        if text is not None:
            self.set_status(text)

    def ask_install(self, rec, path, tmp_dir, mods_dir, suspicious):
        """The continue prompt: the archive holds programs or scripts, so it is installed only if the user agrees."""
        self.link_set(stage="confirm")
        self.modal = {"title": "modal_title", "text": "modal_text",
                      "files": ", ".join(suspicious[:6]) + (" ..." if len(suspicious) > 6 else ""),
                      "yes": lambda: self.run_link_install(rec, path, tmp_dir, mods_dir),
                      "no": lambda: self.cancel_link(rec, tmp_dir)}

    def run_link_install(self, rec, path, tmp_dir, mods_dir):
        threading.Thread(target=self.link_install, args=(rec, path, tmp_dir, mods_dir), daemon=True).start()

    def cancel_link(self, rec, tmp_dir):
        shutil.rmtree(tmp_dir, ignore_errors=True)
        self.link_end(later("st_dl_cancelled", name=rec["_sName"]), stage="cancelled")

    def modal_rects(self):
        box = pygame.Rect(W // 2 - 380, H // 2 - 150, 760, 300)
        return box, pygame.Rect(box.x + 60, box.bottom - 80, 300, 56), pygame.Rect(box.right - 360, box.bottom - 80, 300, 56)

    def modal_click(self, pos):
        _, yes, no = self.modal_rects()
        if yes.collidepoint(pos) or no.collidepoint(pos):
            choice = self.modal["yes" if yes.collidepoint(pos) else "no"]
            self.modal = None
            self.play("select")
            choice()

    def draw_modal(self):
        box, yes, no = self.modal_rects()
        veil = pygame.Surface((W, H), pygame.SRCALPHA)
        veil.fill((0, 0, 0, 150))
        self.screen.blit(veil, (0, 0))
        self.panel(box.x, box.y, box.w, box.h)
        self.setup_text(tr(self.modal["title"]), 40, WHITE, box.x + 30, box.y + 24, box.w - 60)
        self.draw_wrapped(tr(self.modal["text"], files=self.modal["files"]), self.setup_font(30), WHITE,
                          box.x + 30, box.y + 96, box.w - 60, 4, 36)
        self.setup_button(yes, tr("modal_install"), self.accent, BLACK, 28)
        self.setup_button(no, tr("modal_cancel"), CHIP_BG, WHITE, 28)

    def link_set(self, **fields):
        """Main thread only: updates the 1-Click card while it is shown."""
        if self.link_card is not None:
            self.link_card.update(fields)

    def link_card_rect(self):
        return pygame.Rect(W - 340, 164, 320, 150)

    def link_card_button(self, box):
        """The one button: Cancel while downloading, Close when finished; none while the work cannot be stopped."""
        if self.link_card["stage"] in ("check", "install", "confirm"):
            return None
        return pygame.Rect(box.x + 14, box.y + 106, box.w - 28, 34)

    def link_stage_text(self, card):
        stage = card["stage"]
        if stage == "download":
            return tr("card_download", pct=card["pct"]) if card["pct"] is not None else tr("card_download_unknown")
        if stage in ("check", "install", "confirm", "done", "cancelled"):
            return tr({"check": "card_check", "install": "card_install", "confirm": "card_confirm",
                       "done": "card_done", "cancelled": "card_cancelled"}[stage])
        error = card["error"]
        return error() if callable(error) else (error or "")

    def draw_link_card(self):
        """The 1-Click card in the top right corner: the mod, the stage, a progress bar and one button."""
        card = self.link_card
        if card.get("hide_at") and time.time() >= card["hide_at"]:
            self.link_card = None
            return
        t = self.ease("link_card", 1.0, 10.0)
        rect = self.link_card_rect()
        box = pygame.Rect(rect.x, rect.y + round((1 - t) * 14), rect.w, rect.h)
        self.panel(box.x, box.y, box.w, box.h)
        self.setup_text(card["name"], 26, self.accent, box.x + 14, box.y + 12, box.w - 28)
        self.setup_text(self.link_stage_text(card), 20, WHITE, box.x + 14, box.y + 46, box.w - 28)
        bar = pygame.Rect(box.x + 14, box.y + 84, box.w - 28, 12)
        pygame.draw.rect(self.screen, CHIP_BG, bar)
        stage = card["stage"]
        if stage == "done":
            pygame.draw.rect(self.screen, self.accent, bar)
        elif stage == "download" and card["pct"] is not None:
            pygame.draw.rect(self.screen, self.accent, pygame.Rect(bar.x, bar.y, bar.w * card["pct"] // 100, bar.h))
        elif stage in ("download", "check", "install"):
            block = bar.w * 3 // 10
            offset = int(pygame.time.get_ticks() / 12) % (bar.w - block)
            pygame.draw.rect(self.screen, self.accent, pygame.Rect(bar.x + offset, bar.y, block, bar.h))
        button = self.link_card_button(box)
        if button is not None:
            if stage == "download":
                self.setup_button(button, tr("card_cancel"), CHIP_BG, WHITE, 22)
            else:
                self.setup_button(button, tr("card_close"), self.accent, BLACK, 22)

    def link_card_click(self, pos):
        """A click on the card's button: Cancel stops the download, Close hides the card. True when it was the card."""
        card = self.link_card
        if card is None:
            return False
        button = self.link_card_button(self.link_card_rect())
        if button is None or not button.collidepoint(pos):
            return False
        if card["stage"] == "download":
            if self.link_cancel is not None:
                self.link_cancel.set()
        else:
            self.link_card = None
        self.play("select")
        return True

    def open_mod_directly(self, mod_id):
        self.set_status(later("st_loading_mod", id=mod_id))

        def job():
            name = mod_name(mod_id)
            rec = {"_idRow": mod_id, "_sName": name or f"Mod {mod_id}", "cover": None,
                   "cat": "", "date": 0, "likes": 0, "views": 0}
            self.jobs.put(lambda: self.open_mod_page(rec))

        threading.Thread(target=job, daemon=True).start()

    def focus_window(self):
        """Brings the launcher window to the front on Windows, as far as Windows allows it."""
        if os.name != "nt":
            return
        try:
            import ctypes
            hwnd = pygame.display.get_wm_info()["window"]
            ctypes.windll.user32.ShowWindow(hwnd, 9)
            ctypes.windll.user32.SetForegroundWindow(hwnd)
        except Exception:
            pass

    def run(self):
        clock = pygame.time.Clock()
        while self.running:
            self.dt = min(clock.tick(60) / 1000, 0.05)
            self.maybe_load_best()
            for e in pygame.event.get():
                self.on_event(e)
            while not self.jobs.empty():
                self.jobs.get()()
            self.draw()
            if self.link_card is not None:
                self.draw_link_card()
            if self.modal:
                self.draw_modal()
            pygame.display.flip()
        pygame.quit()
