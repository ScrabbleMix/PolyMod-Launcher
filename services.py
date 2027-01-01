"""Everything that talks to GameBanana and GitHub: the mod catalog, installing mods and downloading builds."""

import html
import json
import os
import re
import shutil
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from itertools import combinations
from core import write_log

from core import BACKUP_DIR, BEST_WINDOW, COMMON_WORDS, GB_GAME_ID, META_FILE, MODS_DIR, OFF_DIR, SORT_FIELD, UA, compact, later, name_matches, safe, words


def get_json(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def get_bytes(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read(3_000_000)


def download(url, path, progress=None):
    """Saves url to path. progress(done, total) is called after every piece; total is 0 when the server does not say."""
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=120) as r, open(path, "wb") as f:
        total = int(r.headers.get("Content-Length") or 0)
        done = 0
        if progress:
            progress(0, total)
        while chunk := r.read(65536):
            f.write(chunk)
            done += len(chunk)
            if progress:
                progress(done, total)


def _fetch(url, path, progress):
    """download() with the progress callback when there is one (callers that give none work as before)."""
    if progress:
        download(url, path, progress)
    else:
        download(url, path)


INDEX_FILE = os.path.join(os.path.expanduser("~"), ".fnf_mods_index.json")

INDEX_VERSION = 2

INDEX_LOCK = threading.Lock()

MAX_INDEX_PAGES = 1000

ENGINE_PATTERNS = [("V-Slice", r"\bv[- ]?slice\b"), ("Psych Engine", r"\bpsych( engine)?\b"),
                   ("Codename Engine", r"\bcodename( engine)?\b"), ("Kade Engine", r"\bkade( engine)?\b")]


def tag_names(tags):
    """The names in a GameBanana tag list (plain strings or records with a name), as one text."""
    out = []
    for t in tags or []:
        if isinstance(t, str):
            out.append(t)
        elif isinstance(t, dict):
            out.append(str(t.get("_sName") or t.get("_sTag") or ""))
    return " ".join(out)


def plain_text(s):
    """Text with the HTML tags and entities removed."""
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", s or "")).split())


def engine_of(*texts):
    """The engine a mod was made for. The texts are read in order (tags first); in a text the engine named first wins.
    None when the mod does not name one."""
    for text in texts:
        found = []
        for name, pattern in ENGINE_PATTERNS:
            m = re.search(pattern, (text or "").lower())
            if m:
                found.append((m.start(), name))
        if found:
            return min(found)[1]
    return None


CATALOG_LOGGED = []


def named_items(d):
    """The names inside the lists of a record (tags, categories and the like), as 'field=name' texts."""
    named = []
    for k, v in d.items():
        for item in (v if isinstance(v, list) else []):
            label = item.get("_sName") if isinstance(item, dict) else item
            if isinstance(label, str) and label:
                named.append("%s=%s" % (k, label))
    return named


def submitter_name(r):
    """The name of the mod's author. Anything other than a record with a name gives an empty name."""
    sub = r.get("_aSubmitter")
    name = sub.get("_sName") if isinstance(sub, dict) else None
    return str(name) if name else ""


def mod_item(r):
    """What the launcher keeps about a mod: id, name, cover and the fields the filters use."""
    if not CATALOG_LOGGED:
        CATALOG_LOGGED.append(True)
        write_log("catalog record fields: " + ", ".join("%s:%s" % (k, type(v).__name__) for k, v in r.items())
                  + " | names: " + ("; ".join(named_items(r)) or "none"))
    cat = r.get("_aCategory")
    if isinstance(cat, list):
        cat = cat[0] if cat else None
    cat_name = (cat.get("_sName") if isinstance(cat, dict) else "") or ""
    return {"_idRow": r.get("_idRow"), "_sName": r.get("_sName") or "", "cover": cover_url(r),
            "cat": cat_name,
            "date": r.get("_tsDateAdded") or 0, "likes": r.get("_nLikeCount") or 0,
            "views": r.get("_nViewCount") or 0,
            "engine": engine_of(tag_names(r.get("_aTags")), r.get("_sName"), cat_name),
            "author": submitter_name(r)}


def safe_item(r):
    """mod_item for one record. A record that cannot be read is skipped, so one odd record cannot fail a whole list."""
    try:
        return mod_item(r)
    except Exception as e:
        write_log("skipped a record: " + str(e))
        return None


def fetch_mod_page(page, perpage=None):
    url = f"https://gamebanana.com/apiv11/Game/{GB_GAME_ID}/Subfeed?_nPage={page}&_sSort=default"
    url += f"&_nPerpage={perpage}" if perpage else ""
    records = get_json(url).get("_aRecords", [])
    return [m for m in (safe_item(r) for r in records if r.get("_sModelName") == "Mod" and r.get("_idRow")) if m]


def subfeed_url(page, perpage=None):
    url = (f"https://gamebanana.com/apiv11/Game/{GB_GAME_ID}/Subfeed?_nPage={page}"
           f"&_sSort=default&_csvModelInclusions=Mod")
    return url + (f"&_nPerpage={perpage}" if perpage else "")


def banner_url(rec):
    try:
        img = rec["_aPreviewMedia"]["_aImages"][0]
    except (KeyError, IndexError, TypeError):
        return None
    base = img.get("_sBaseUrl")
    file = img.get("_sFile530") or img.get("_sFile") or img.get("_sFile220")
    return f"{base}/{file}" if base and file else None


def fetch_best_today(max_pages=3):
    """The most liked mod added or updated in the last 24 hours, looked for in the newest pages of the feed."""
    cutoff = time.time() - BEST_WINDOW
    fresh = {}
    for page in range(1, max_pages + 1):
        records = get_json(subfeed_url(page)).get("_aRecords", [])
        found = 0
        for r in records:
            stamp = max(r.get("_tsDateAdded") or 0, r.get("_tsDateModified") or 0)
            if (r.get("_sModelName") == "Mod" and r.get("_idRow") and stamp >= cutoff
                    and not r.get("_bHasContentRatings")):
                fresh[r["_idRow"]] = r
                found += 1
        if not records or found == 0:
            break
    if not fresh:
        return None
    top = max(fresh.values(), key=lambda r: (r.get("_nLikeCount") or 0, r.get("_nViewCount") or 0))
    item = mod_item(top)
    item["banner"] = banner_url(top)
    return item


def http_refusal(err):
    """What GameBanana wrote with a refusal, cut short, for the log. It says which part of the request it refused."""
    try:
        return err.read(400).decode("utf-8", "replace").strip()
    except Exception:
        return ""


SEARCH_PAGES = 4  # GameBanana's site search: up to four pages of twenty records
INDEX_PAGES = 3   # Mod/Index for the game: up to three pages of fifty records


def search_words(query):
    """The words of a query that count: the words common to every FNF mod are left out, unless nothing else is left."""
    return [w for w in words(query) if w not in COMMON_WORDS] or words(query)


def fetch_search_pages(url_for, pages):
    """The records of the first pages of a search, one page after another. Reading stops at the last page GameBanana
    reports, or at the first empty page. A short page does not stop it: a page can hold fewer records than asked."""
    records = []
    for page in range(1, pages + 1):
        data = get_json(url_for(page))
        batch = data.get("_aRecords") or []
        records += batch
        if not batch or (data.get("_aMetadata") or {}).get("_bIsComplete") is True:
            break
    return records


def mods_matching(query, records):
    """The mods among the records whose names match the query. A record that cannot be read is skipped."""
    mods = [r for r in records if r.get("_idRow") and r.get("_sModelName", "Mod") == "Mod"
            and name_matches(query, r.get("_sName") or "")]
    return [m for m in (safe_item(r) for r in mods) if m]


def search_site(query):
    """GameBanana's own site search (Util/Search/Results), given the whole query."""
    records = fetch_search_pages(
        lambda page: (f"https://gamebanana.com/apiv11/Util/Search/Results?_sSearchString={urllib.parse.quote(query)}"
                      f"&_csvModelInclusions=Mod&_nPage={page}&_nPerpage=20"), SEARCH_PAGES)
    return mods_matching(query, records)


def search_index(query, word, perpage):
    """Mod/Index for the game, filtered by one word of the name; the names are then checked against the whole query."""
    records = fetch_search_pages(
        lambda page: (f"https://gamebanana.com/apiv11/Mod/Index?_aFilters[Generic_Game]={GB_GAME_ID}"
                      f"&_aFilters[Generic_Name]={urllib.parse.quote(word)}&_nPage={page}&_nPerpage={perpage}"),
        INDEX_PAGES)
    return mods_matching(query, records)


def rank_hits(query, hits):
    """Names that are exactly the query come first, then names that hold every word of it. The rest keep their order."""
    wanted = search_words(query)

    def tier(mod):
        name_words = words(mod.get("_sName") or "")
        if name_words == wanted:
            return 0
        return 1 if all(w in name_words for w in wanted) else 2
    return sorted(hits, key=tier)


def search_remote(query):
    """GameBanana's own answer for a name. The site's search is asked, and Mod/Index for the game with fifty records a
    page (twenty when fifty is refused). The answers are merged, so a mod that one of them misses can still come from
    the other. A refusal is written to the log; the search fails only when GameBanana refuses every request."""
    wanted = search_words(query)
    if not wanted:
        return []
    word = max(wanted, key=len)
    merged, refusal, answered = {}, None, False

    def ask(kind, fetch):
        nonlocal refusal, answered
        try:
            found = fetch()
        except urllib.error.HTTPError as e:
            write_log(f"search refused ({kind}): HTTP {e.code}: {http_refusal(e)}")
            if refusal is None:
                refusal = e
            return False
        answered = True
        for mod in found:
            merged.setdefault(mod["_idRow"], mod)
        write_log(f"search {kind}: {len(found)} mods for {query!r}")
        return True

    ask("site", lambda: search_site(query))
    if not ask("index 50", lambda: search_index(query, word, 50)):
        ask("index 20", lambda: search_index(query, word, 20))
    if not answered:
        raise refusal
    return rank_hits(query, list(merged.values()))


def list_url(page, perpage):
    if perpage:
        return (f"https://gamebanana.com/apiv11/Mod/Index?_aFilters[Generic_Game]={GB_GAME_ID}"
                f"&_nPage={page}&_nPerpage={perpage}")
    return subfeed_url(page)


def pick_perpage():
    for perpage in (50, 20):
        try:
            if get_json(list_url(1, perpage)).get("_aRecords"):
                return perpage
        except urllib.error.HTTPError:
            pass
    return None


def fetch_page(page, perpage):
    for attempt in range(4):
        try:
            return get_json(list_url(page, perpage)).get("_aRecords", [])
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < 3:
                time.sleep(3 * (attempt + 1))
                continue
            if e.code in (400, 404):
                return []
            raise


def read_index():
    try:
        with open(INDEX_FILE, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def save_index(data):
    with open(INDEX_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)


def build_index(progress):
    old = read_index()
    if old and old.get("version") == INDEX_VERSION and "next_page" in old and not old.get("complete"):
        mods, page, perpage = old["mods"], old["next_page"], old.get("perpage")
    else:
        mods, page, perpage = [], 1, pick_perpage()
    seen = {m["_idRow"] for m in mods}
    with ThreadPoolExecutor(max_workers=6) as pool:
        while page <= MAX_INDEX_PAGES:
            batch = list(range(page, page + 24))
            complete, added = False, 0
            for records in pool.map(lambda p: fetch_page(p, perpage), batch):
                if not records:
                    complete = True
                    break
                for r in records:
                    if r.get("_sModelName", "Mod") == "Mod" and r.get("_idRow") and r["_idRow"] not in seen:
                        seen.add(r["_idRow"])
                        item = safe_item(r)
                        if item:
                            mods.append(item)
                        added += 1
            page += len(batch)
            complete = complete or page > MAX_INDEX_PAGES or added == 0
            save_index({"version": INDEX_VERSION, "time": time.time(), "complete": complete,
                        "next_page": page, "perpage": perpage, "mods": mods})
            progress(later("st_building", n=len(mods)))
            if complete:
                break
    return mods


def load_index(progress):
    data = read_index()
    if (data and data.get("version") == INDEX_VERSION and data.get("complete", "next_page" not in data)
            and time.time() - data["time"] < 7 * 24 * 3600):
        return data["mods"]
    return build_index(progress)


def search_mods(query, progress):
    """Returns (hits, kind, total). kind is 'search' for GameBanana's own answer, 'list' for the mods kept on this
    computer. A search never downloads the whole catalog: the list is read only when it is already here."""
    if not compact(query):
        return [], "search", 0
    error = None
    try:
        hits = search_remote(query)
        if hits:
            return hits, "search", len(hits)
    except Exception as e:
        error = e
        write_log("search: " + str(e))
    data = read_index()
    if data and data.get("mods"):
        mods = data["mods"]
        return [dict(m) for m in mods if name_matches(query, m["_sName"])], "list", len(mods)
    if error is not None:
        raise error
    return [], "search", 0


def mod_name(mod_id):
    for url in (f"https://gamebanana.com/apiv11/Mod/{mod_id}/ProfilePage",
                f"https://gamebanana.com/apiv11/Mod/{mod_id}?_csvProperties=_sName"):
        try:
            name = get_json(url).get("_sName")
            if name:
                return name
        except Exception:
            pass
    return None


def mod_files(mod_id):
    error = None
    for url in (f"https://gamebanana.com/apiv11/Mod/{mod_id}?_csvProperties=_aFiles",
                f"https://gamebanana.com/apiv11/Mod/{mod_id}/ProfilePage"):
        try:
            return get_json(url).get("_aFiles") or []
        except Exception as e:
            error = e
    raise error


def cover_url(rec):
    if rec.get("cover"):
        return rec["cover"]
    try:
        img = rec["_aPreviewMedia"]["_aImages"][0]
    except (KeyError, IndexError, TypeError):
        return None
    if not isinstance(img, dict):
        return None
    file = img.get("_sFile220") or img.get("_sFile")
    base = img.get("_sBaseUrl")
    return f"{base}/{file}" if base and file else None


def read_meta(folder):
    try:
        with open(os.path.join(folder, META_FILE), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def scan_mods(game):
    items = []
    if not game or not os.path.isdir(game):
        return items
    for folder, off in ((MODS_DIR, False), (OFF_DIR, True)):
        base = os.path.join(game, folder)
        if not os.path.isdir(base):
            continue
        for name in sorted(os.listdir(base), key=str.lower):
            path = os.path.join(base, name)
            if os.path.isdir(path):
                meta = read_meta(path)
                items.append({"path": path, "folder": name, "off": off,
                              "name": meta.get("name") or name, "cover": meta.get("cover"),
                              "id": meta.get("id")})
    return items


def installed_keys(game):
    """Mod ids and folder names already in the game's mods folders (enabled or disabled)."""
    ids, names = set(), set()
    for it in scan_mods(game):
        names.add(it["folder"].lower())
        if it.get("id"):
            ids.add(it["id"])
    return ids, names


def is_installed(mod, ids, names):
    name = mod.get("_sName") or ""
    return mod.get("_idRow") in ids or (bool(name) and safe(name).lower() in names)


def filter_mods(mods, filters, ids, names):
    out = []
    for m in mods:
        if filters["cat"] and m.get("cat") != filters["cat"]:
            continue
        if filters.get("engine") and m.get("engine") != filters["engine"]:
            continue
        if filters["hide"] and is_installed(m, ids, names):
            continue
        out.append(m)
    field = SORT_FIELD.get(filters["sort"])
    if field:
        out.sort(key=lambda m: m.get(field) or 0, reverse=True)
    return out


def set_enabled(game, item, enable):
    base = os.path.join(game, MODS_DIR if enable else OFF_DIR)
    os.makedirs(base, exist_ok=True)
    dest = os.path.join(base, item["folder"])
    if os.path.exists(dest):
        raise FileExistsError(f"Folder already exists: {item['folder']}")
    shutil.move(item["path"], dest)


def mod_cover(mod_id):
    failed = False
    for url in (f"https://gamebanana.com/apiv11/Mod/{mod_id}?_csvProperties=_aPreviewMedia",
                f"https://gamebanana.com/apiv11/Mod/{mod_id}/ProfilePage"):
        for attempt in range(3):
            try:
                cover = cover_url(get_json(url))
            except urllib.error.HTTPError as e:
                if e.code == 429 and attempt < 2:
                    time.sleep(2 * (attempt + 1))
                    continue
                failed = True
                break
            except Exception:
                failed = True
                break
            if cover:
                return cover
            break
    return None if failed else False


def zip_target(zip_path, mod):
    """The folder a mod's zip unpacks to, and whether the zip holds that folder itself (if not, the folder is named after the mod)."""
    with zipfile.ZipFile(zip_path) as z:
        names = z.namelist()
    tops = {n.split("/")[0] for n in names}
    single = len(tops) == 1 and all("/" in n for n in names)
    return (tops.pop() if single else safe(mod["_sName"])), single


def unpack_mod(zip_path, mod, base, file_id=None):
    """Unpacks a mod's zip into base and writes its info file: the GameBanana id and name, the cover, the file that
    was installed and the time of the install. Returns the mod's folder."""
    target, single = zip_target(zip_path, mod)
    folder = os.path.join(base, target)
    with zipfile.ZipFile(zip_path) as z:
        z.extractall(base if single else folder)
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, META_FILE), "w", encoding="utf-8") as f:
        json.dump({"id": mod["_idRow"], "name": mod["_sName"], "cover": cover_url(mod),
                   "file": file_id, "time": int(time.time())}, f, ensure_ascii=False)
    return folder


def install_zip_file(zip_path, mod, mods_dir, say, file_id=None):
    """Unpacks a mod's zip into the mods folder and writes its info file, as install_mod does."""
    target, _ = zip_target(zip_path, mod)
    off_folder = os.path.join(os.path.dirname(mods_dir), OFF_DIR, target)
    if os.path.exists(os.path.join(mods_dir, target)) or os.path.exists(off_folder):
        say(later("st_already", name=mod["_sName"]))
    else:
        unpack_mod(zip_path, mod, mods_dir, file_id)
        say(later("st_installed", name=mod["_sName"]))


SUSPICIOUS_EXT = (".exe", ".dll", ".bat", ".cmd", ".ps1", ".vbs", ".scr", ".msi", ".lnk", ".com", ".jar", ".sh", ".reg")


def suspicious_files(zip_path):
    """The files of a zip that are programs or scripts. FNF mods have no need for them (game scripts such as .hx and .lua are not listed)."""
    with zipfile.ZipFile(zip_path) as z:
        return [n for n in z.namelist() if n.lower().endswith(SUSPICIOUS_EXT)]


def install_file(mod, f, mods_dir, say, progress=None):
    """Downloads one zip file of a mod and installs it into the mods folder."""
    tmp = os.path.join(tempfile.gettempdir(), safe(f["name"]))
    _fetch(f["url"], tmp, progress)
    try:
        install_zip_file(tmp, mod, mods_dir, say, f.get("id"))
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def install_mod(mod, mods_dir, say, progress=None):
    files = mod_files(mod["_idRow"])
    zips = [f for f in files if (f.get("_sFile") or "").lower().endswith(".zip")]
    if not zips:
        say(later("st_no_zip", name=mod["_sName"]))
        return
    tmp = os.path.join(tempfile.gettempdir(), safe(zips[0]["_sFile"]))
    _fetch(zips[0]["_sDownloadUrl"], tmp, progress)
    install_zip_file(tmp, mod, mods_dir, say, zips[0].get("_idRow"))
    os.remove(tmp)


def latest_zip(files):
    """The newest zip among a mod's files on GameBanana (by upload time, then by id), or None when it has none."""
    zips = [f for f in files or [] if (f.get("_sFile") or "").lower().endswith(".zip") and f.get("_sDownloadUrl")]
    return max(zips, key=lambda f: (f.get("_tsDateAdded") or 0, f.get("_idRow") or 0)) if zips else None


def has_newer(item, newest):
    """True when GameBanana has a newer zip than the one installed. An install that recorded its file is compared by
    file id (ids grow over time); an older install is compared by the upload time with the time it was installed."""
    meta = read_meta(item["path"])
    if meta.get("file") is not None:
        return (newest.get("_idRow") or 0) > meta["file"]
    try:
        installed = meta.get("time") or os.path.getmtime(os.path.join(item["path"], META_FILE))
    except OSError:
        return False
    return (newest.get("_tsDateAdded") or 0) > installed + 60


def fetch_profile(mod_id):
    """A mod's GameBanana profile. A rate limit (HTTP 429) is retried a few times with a short pause."""
    url = f"https://gamebanana.com/apiv11/Mod/{mod_id}/ProfilePage"
    for attempt in range(3):
        try:
            return get_json(url)
        except urllib.error.HTTPError as e:
            if e.code != 429 or attempt == 2:
                raise
            time.sleep(2 * (attempt + 1))
    raise RuntimeError("no answer from GameBanana")


def check_updates(items, progress=None):
    """Looks up every installed mod that came from GameBanana. Returns (updates, failed, unknown): the mods with a newer
    zip as (item, file) pairs, the mods that could not be looked up as (item, error), and how many mods have no
    GameBanana id (they were copied in by hand)."""
    todo = [it for it in items if it.get("id")]
    updates, failed = [], []
    for i, it in enumerate(todo):
        if progress:
            progress(i, len(todo))
        try:
            newest = latest_zip(fetch_profile(it["id"]).get("_aFiles"))
        except Exception as e:
            failed.append((it, str(e)))
            continue
        if newest is not None and has_newer(it, newest):
            updates.append((it, newest))
        time.sleep(0.15)
    return updates, failed, len(items) - len(todo)


def replace_mod(game, item, newest):
    """Puts a mod's newer zip in place of its folder, in the same place (mods or disabled). The old folder is moved to
    the backup folder first and moved back if the new version cannot be unpacked. Returns the new folder."""
    tmp = os.path.join(tempfile.gettempdir(), safe(newest["_sFile"]))
    download(newest["_sDownloadUrl"], tmp)
    try:
        base = os.path.join(game, OFF_DIR if item["off"] else MODS_DIR)
        meta = {"_idRow": item["id"], "_sName": item["name"], "cover": item.get("cover")}
        target, _ = zip_target(tmp, meta)
        for root in (MODS_DIR, OFF_DIR):
            taken = os.path.join(game, root, target)
            if os.path.exists(taken) and os.path.normcase(taken) != os.path.normcase(item["path"]):
                raise FileExistsError(target)
        backup = unique_dir(os.path.join(game, BACKUP_DIR, item["folder"]))
        os.makedirs(os.path.dirname(backup), exist_ok=True)
        shutil.move(item["path"], backup)
        try:
            return unpack_mod(tmp, meta, base, newest.get("_idRow"))
        except Exception:
            shutil.rmtree(os.path.join(base, target), ignore_errors=True)
            shutil.move(backup, item["path"])
            raise
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def find_conflicts(game):
    """The files that two or more enabled mods both contain, as one row per pair of mods, the most shared first.
    Files in a mod's top folder (its info file, pack.json and the like) are not counted, nor are the _polymod files."""
    owners, shown, names = {}, {}, {}
    for it in scan_mods(game):
        if it["off"]:
            continue
        names[it["folder"]] = it["name"]
        for dirpath, _, files in os.walk(it["path"]):
            for fn in files:
                rel = os.path.relpath(os.path.join(dirpath, fn), it["path"]).replace(os.sep, "/")
                if "/" not in rel or fn.lower().startswith("_polymod"):
                    continue
                key = rel.lower()
                shown.setdefault(key, rel)
                owners.setdefault(key, set()).add(it["folder"])
    pairs = {}
    for key, folders in owners.items():
        for a, b in combinations(sorted(folders), 2):
            pairs.setdefault((a, b), []).append(shown[key])
    rows = [{"a": names[a], "b": names[b], "count": len(files), "example": sorted(files)[0]}
            for (a, b), files in pairs.items()]
    rows.sort(key=lambda r: (-r["count"], r["a"].lower(), r["b"].lower()))
    return rows


PLATFORM_WORDS = {"win32": ("windows", "win64", "win32", "win"), "darwin": ("macos", "mac", "osx")}

def pick_asset(release):
    """The zip of a GitHub release that fits this system, or None. update-*.zip files belong to the game's
    autoupdater, not to a fresh install, so they are skipped."""
    zips = [a for a in release.get("assets", [])
            if a.get("name", "").lower().endswith(".zip") and not a.get("name", "").lower().startswith("update")]
    for word in PLATFORM_WORDS.get(sys.platform, ("linux",)):
        for asset in zips:
            if word in asset["name"].lower():
                return asset
    return zips[0] if len(zips) == 1 else None


def fetch_releases(repo):
    """Releases of a GitHub repository that have a zip for this system, newest first."""
    data = get_json("https://api.github.com/repos/%s/releases?per_page=30" % repo)
    out = []
    for rel in data:
        asset = pick_asset(rel)
        if asset:
            out.append({"tag": rel.get("tag_name") or rel.get("name") or "?",
                        "date": (rel.get("published_at") or "")[:10],
                        "url": asset["browser_download_url"], "size": asset.get("size", 0)})
    return out


def download_to(url, path, progress):
    """Saves url to path and reports progress(done, total) after every piece."""
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r, open(path, "wb") as f:
        total = int(r.headers.get("Content-Length") or 0)
        done = 0
        while chunk := r.read(65536):
            f.write(chunk)
            done += len(chunk)
            progress(done, total)


def unique_dir(path):
    out, n = path, 2
    while os.path.exists(out):
        out = "%s (%d)" % (path, n)
        n += 1
    return out


COMMENTS_URL = "https://gamebanana.com/apiv11/Mod/{id}/Comments?_nPage=1&_nPerpage=20"

MOD_PAGE_URL = "https://gamebanana.com/mods/{id}"

def image_url(img, keys):
    """The web address of a GameBanana picture in the first of the given sizes that exists."""
    base = img.get("_sBaseUrl")
    for key in keys:
        if base and img.get(key):
            return f"{base}/{img[key]}"
    return None


def comment_item(c):
    """A comment as the page shows it: the author and one line of text, tags removed."""
    author = c.get("_sAuthorName") or ""
    if not author and isinstance(c.get("_aAuthor"), dict):
        author = c["_aAuthor"].get("_sName") or ""
    text = html.unescape(re.sub(r"<[^>]+>", " ", c.get("_sText") or c.get("_sBody") or ""))
    return {"author": author, "text": " ".join(text.split())}


def fetch_comments(mod_id):
    """The newest comments of a mod, or None when the list cannot be read (the page then offers the site)."""
    try:
        data = get_json(COMMENTS_URL.format(id=mod_id))
    except Exception as e:
        print("GameBanana comments:", e, file=sys.stderr)
        return None
    records = data.get("_aRecords", []) if isinstance(data, dict) else data
    return [comment_item(c) for c in records if isinstance(c, dict)]


def profile_summary(profile, rec):
    """What a mod's profile holds, for the log: its field names, the names inside its tag and category lists,
    and the start of its description. It helps to find where a mod names its engine."""
    fields = ", ".join("%s:%s" % (k, type(v).__name__) for k, v in profile.items())
    return ("mod %s has no engine that the launcher knows. fields: %s. names: %s. text: %s"
            % (rec.get("_idRow"), fields, "; ".join(named_items(profile)[:30]) or "none",
               plain_text(profile.get("_sText"))[:160]))


def mod_page_info(profile, rec, comments):
    """What the mod page shows, read from the profile. Missing fields stay empty; they do not break the page."""
    images = []
    for img in (profile.get("_aPreviewMedia") or {}).get("_aImages") or []:
        full = image_url(img, ("_sFile530", "_sFile220", "_sFile"))
        small = image_url(img, ("_sFile220", "_sFile530", "_sFile"))
        if full:
            images.append((full, small or full))
    files = [{"name": f.get("_sFile") or "file", "size": f.get("_nFilesize") or 0,
              "url": f["_sDownloadUrl"], "downloads": f.get("_nDownloadCount"), "id": f.get("_idRow")}
             for f in profile.get("_aFiles") or [] if f.get("_sDownloadUrl")]
    author = profile.get("_aSubmitter")
    count = profile.get("_nCommentCount")
    if count is None and comments is not None:
        count = len(comments)
    likes = profile.get("_nLikeCount")
    views = profile.get("_nViewCount")
    page_cat = profile.get("_aCategory")
    if isinstance(page_cat, list):
        page_cat = page_cat[0] if page_cat else None
    cat_name = (page_cat.get("_sName") if isinstance(page_cat, dict) else "") or rec.get("cat") or ""
    engine = engine_of(tag_names(profile.get("_aTags")), profile.get("_sName") or rec.get("_sName"),
                       plain_text(profile.get("_sText")), " ".join(f["name"] for f in files), cat_name)
    if engine is None:
        write_log(profile_summary(profile, rec) + " category: " + (cat_name or "none"))
    return {"name": profile.get("_sName") or rec.get("_sName") or "",
            "author": (author.get("_sName") if isinstance(author, dict) else "") or "",
            "likes": likes if likes is not None else rec.get("likes"),
            "views": views if views is not None else rec.get("views"),
            "downloads": profile.get("_nDownloadCount"), "comments_count": count,
            "images": images, "files": files, "comments": comments, "engine": engine,
            "desc": plain_text(profile.get("_sText") or "")[:700]}
