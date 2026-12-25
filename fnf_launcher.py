"""Start the launcher with: python fnf_launcher.py. The other files of the launcher are next to this file."""
import os
import sys
import traceback
from urllib.parse import unquote


def folder_dialog():
    import tkinter as tk
    from tkinter import filedialog
    args = sys.argv
    at = args.index("--pick-folder")
    title = args[at + 1] if len(args) > at + 1 else "Choose the game folder"
    root = tk.Tk()
    root.withdraw()
    chosen = filedialog.askdirectory(title=title) or ""
    if sys.stdout is not None:
        sys.stdout.write(chosen)


if "--pick-folder" in sys.argv:
    folder_dialog()
    sys.exit(0)


ASSETS_FOLDER = os.path.join(getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__))), "assets")
if not os.path.isdir(ASSETS_FOLDER):
    sys.exit("Не найдена папка assets. Положите её рядом с fnf_launcher.py, в одну папку с остальными файлами "
             "лаунчера. Ожидалась здесь: " + ASSETS_FOLDER)


def link_argument():
    """The polymod: link the launcher was started with, if any (Windows passes it as the argument)."""
    for arg in sys.argv[1:]:
        text = unquote(arg.strip().strip('"'))
        if text.lower().startswith("polymod"):
            return text
    return None


LINK = link_argument()
if LINK:
    from core import send_link_to_open_launcher
    if send_link_to_open_launcher(LINK):
        sys.exit(0)


from app import App
from core import install_error_log, write_log


if __name__ == "__main__":
    install_error_log()
    try:
        App(LINK).run()
    except Exception:
        write_log(traceback.format_exc())
        raise
