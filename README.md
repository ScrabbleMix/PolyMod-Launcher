# PolyMod Launcher (FNF Launcher)

A launcher for **Friday Night Funkin'**. Install the game builds, browse, search and install mods from GameBanana, manage your mods and start the game, all from one window.

This is an unofficial fan tool. It is not affiliated with the Friday Night Funkin' team or GameBanana.

## Features

- **First setup**: on the first start the launcher asks for the language, whether to close itself when a game starts, the sounds and the look, and then offers to install a build or add one from a folder
- **Builds**: install Friday Night Funkin' V-Slice, Psych Engine or Codename Engine from their GitHub releases (the zip for your system), or add a build that is already unpacked on your computer. Choose the build that LAUNCH starts, or delete a build from disk
- **Mods from GameBanana**: browse the mod feed, search by name, filter by category, engine and "Hide installed", and sort by default, newest, most liked or most viewed
- **Best of today**: the most liked mod added or updated in the last 24 hours, shown as a banner on the main screens and as the first card of the first MODS page
- **Mod page**: description, gallery, files and comments
- **Downloads**: download one or several mods at once. Mods without a zip archive are not downloaded
- **Bookmarks**: star mods to keep them in a separate Bookmarks list
- **Installed mods**: enable, disable or delete them (deleting asks for confirmation)
- **Mod check**: finds files shared by enabled mods (conflicts) and looks for newer versions of GameBanana mods. An update moves the old version into a backup folder
- **Game journal**: every launch is logged with its build, its enabled mods and the time, and the stats show what you played most
- **Warnings on Windows** before a game starts, when `lime.ndll` or the Visual C++ runtime is missing
- **1-click install from GameBanana** (Windows): the 1-Click button on a mod page downloads the mod and installs it into your game's mods folder, and a card shows the progress. See [GameBanana 1-click install](#gamebanana-1-click-install)
- Interface in English, Português (BR), Русский and Español
- Background (Dynamic, Christmas, or PicoBG with an animated video), menu music (Fresh, Up In Flames, Bro, Eggnog, Eggnog Erect), interface sounds, button colors and button position. Smooth animations, sounds and music can be switched off

## Requirements

- Python 3.14 (the version the launcher is developed on)
- pygame-ce, listed in [requirements.txt](requirements.txt)
- tkinter, used by the folder picker. It comes with Python on Windows and macOS. On Linux install it with your package manager, for example `sudo apt install python3-tk`
- Pillow (recommended): reads the animated bookmark icon (`BookmarkAnim.gif`).
- opencv-python (optional): plays the animated PicoBG background. It also needs `assets/PicoBGLoop.mp4`

pygame-ce and the classic `pygame` package both provide the `pygame` module, so they cannot be used together. If classic pygame is installed, remove it first with `pip uninstall pygame`.

## Installation

Download the repository from GitHub (Code → Download ZIP) or clone it, then open a terminal in its folder.

```bash
python -m venv .venv
```

Activate the virtual environment:

- Windows: `.venv\Scripts\activate`
- macOS / Linux: `source .venv/bin/activate`

Install the requirements and start the launcher:

```bash
pip install -r requirements.txt
python fnf_launcher.py
```

Keep all the `.py` files (`fnf_launcher.py`, `core.py`, `services.py`, `screens.py`, `app.py`) and the `assets/` folder in one folder.

## First start

On the first start the setup opens. It goes through the same settings as OPTIONS, one step at a time:

1. Language
2. Close the launcher when a game starts
3. Sounds: background music and launcher sounds
4. Appearance: button color, smooth animations, menu background, menu music and button position

On the last page choose **Install a build** (V-Slice, Psych Engine or Codename Engine from GitHub), **Add from folder** (a build you already have) or **Later**. **Skip setup** ends the setup at any step. You can change every setting later in OPTIONS.

Installing or adding a build also sets the game folder. If you need to change it, open OPTIONS and press **Browse...**, then choose the folder that contains the game file itself (for example `Funkin.exe` for V-Slice on Windows).

## GameBanana 1-click install

The 1-Click button on a mod page sends a `polymod:` link to the launcher. On Windows the launcher registers that link for your Windows user when the **1-click install links** switch in OPTIONS is on. The switch is on by default, and no administrator rights are needed.

Choose the game folder in OPTIONS first: the mod is installed into the `mods` folder of that game.

When you press the button, the launcher downloads the mod's archive from GameBanana and installs it. A card in the top right corner shows the name of the mod, the progress and the stage. Press **Cancel** on the card while the archive downloads to stop it; then nothing is installed. One 1-Click download runs at a time: while one is running, the status line says so and a second link is not started.

Only links to GameBanana itself are downloaded from. Only ZIP archives can be installed for now: RAR and 7z are not supported yet.

Before installing, the launcher checks the archive for programs (`.exe`, `.dll`, `.msi`, `.com`, `.scr`, `.jar`) and scripts for the system (`.bat`, `.cmd`, `.ps1`, `.vbs`, `.lnk`, `.sh`, `.reg`). If it finds any, a prompt asks whether to install anyway, and cancelling installs nothing. Game scripts such as `.hx` and `.lua` are not treated as programs.

A 1-Click link looks like `polymod:https://gamebanana.com/mmdl/1844870,Mod,566597`. The number after `mmdl/` is the file ID, `Mod` is the type, and the last number is the mod ID. The launcher needs all three, so a link of another type (for example `Sound`) is not installed. Angle brackets around the numbers are ignored.

To try a link without the website, press Win + R and enter it. Plain mod page links, such as `https://gamebanana.com/mods/566597`, open the mod's page without downloading anything.

Turn the switch off to remove the registration.

## Using the launcher

- **GAME**: **LAUNCH** starts the selected build. The **NewGame** button opens the builds page, the journal button opens the game journal, and the **MODS** button opens your installed mods.
- **MODS** (main menu): browse GameBanana. Type a name in the search box and press Enter. The search uses GameBanana's own search and the mod list of the game; a mod whose name is exactly what you typed is listed first. If a mod is not found, paste its page link (for example `https://gamebanana.com/mods/566597`) into the search box and press Enter to open it. Click a card to open its mod page, and tick its checkbox to select it for **Download selected** or **Download page**. The switch at the top changes between GameBanana and Bookmarks.
- **Installed mods**: enable, disable or delete mods. **Mod check** looks for conflicts between enabled mods and for updates (**Check updates**).
- **Builds**: install a build, add one from a folder, choose the one for GAME, or delete it from disk. Installed builds are kept in `~/FNF_Builds`.
- **Game journal**: the launches and the stats. Clearing it takes a second click.
- **OPTIONS**: game folder (**Browse...**), language (click the Language row to switch it), close the launcher on game start, the 1-click install links switch, sounds, button color, menu background, menu music, button position, smooth animations and **Reset settings**.
- **F11** switches fullscreen, **Esc** leaves fullscreen.

The first time you use a category or engine filter, the launcher downloads the full mod list once and keeps it for 7 days, so this takes a moment.

The **Best of today** banner is picked from the newest mods on GameBanana. It is not GameBanana's own ranking, so it can differ from the website.

## Assets

The launcher loads its pictures, fonts and sounds from the `assets/` folder next to `fnf_launcher.py`. If the folder is missing, the launcher stops with a message about it. If a required file is missing, the launcher closes at start and the error is written to `launcher_log.txt`.

**Required**

| File | Used for |
| --- | --- |
| `FunkinOptions.otf` | English font |
| `menuDesat.png` | background |
| `FNF_logo.png` | logo on the GAME screen |
| `GameButton.png`, `GameButtonSelected.png` | GAME button in the main menu |
| `ModsButton.png`, `ModsButtonSelected.png` | MODS button in the main menu |
| `OptionsButton.png`, `OptionsButtonSelected.png` | OPTIONS button in the main menu |
| `ButtonMods.png` | button that opens the installed mods |
| `ButtonLaunch.png` | LAUNCH button |

**Optional** (the launcher works without them)

| File | Used for |
| --- | --- |
| `difficultyFont.ttf` | font for Português, Русский and Español (the English font is used if it is missing) |
| `NewGameButton.png` | NewGame button (the button is blank if it is missing) |
| `GameJournal.png` | journal button |
| `LauncherLogo.png` | window icon |
| `ButtonsDownPos.png`, `ButtonsLeftPos.png`, `ButtonsRightPos.png`, `ButtonsUpPos.png` | pictures in the button position list |
| `TimeIcon.png`, `viewsIcon.png`, `likesIcon.png`, `downloadsIcon.png` | small icons on mod cards and download buttons |
| `NotBookmarkIcon.png`, `BookmarkIcon.png`, `SelectedIcon.png` | bookmark and checkbox icons |
| `BookmarkAnim.gif` | animated bookmark icon (needs Pillow) |
| `BGMusic.mp3`, `BGMusicPico.mp3`, `BGMusicBro.ogg`, `BGMusicEggnog.ogg`, `BGMusicEggnogErect.ogg` | menu music (the default track plays if the chosen file is missing) |
| `BGchristmas.png` | Christmas menu background (the Dynamic background is used if it is missing) |
| `PicoBGLoop.mp4` | animated PicoBG background (needs opencv-python) |
| `CS_select.ogg`, `CS_confirm.ogg` | interface sounds |

The buttons of the main menu, the mods button and the LAUNCH button can be translated. Put a picture with the same name into `assets/pt/`, `assets/ru/` or `assets/es/`, and the launcher uses it for that language.

## Project structure

```
fnf_launcher.py   entry point: start the launcher with this file
core.py           settings, translations, constants, saved data (journal, bookmarks) and helpers
services.py       GameBanana and GitHub requests, installing, updating and checking mods and builds
screens.py        drawing: the GAME and OPTIONS screens, the first setup and the installed mods page
app.py            the window: MODS, builds, mod page, mod check, journal and the App class
assets/           pictures, fonts and sounds
build_exe.bat     builds PolyMod Launcher.exe on Windows
.github/workflows/build.yml  builds the Windows exe on GitHub
requirements.txt  Python dependencies
LICENSE           MIT license for the code
README.md
```

## Files the launcher creates

Outside the repository:

- `~/.fnf_launcher.json`: your settings
- `~/.fnf_mods_index.json`: the cached mod list, refreshed every 7 days
- `~/.fnf_bookmarks.json`: your bookmarks
- `~/.fnf_journal.json`: the game journal, the last 300 launches
- `~/FNF_Builds/`: builds installed by the launcher, one folder per build
- `launcher_log.txt` next to `fnf_launcher.py` (or next to the `.exe`): errors and the log
- Windows only: the `polymod:` link in the registry, under `HKEY_CURRENT_USER\Software\Classes\polymod`. It is removed when the 1-click switch is off

Inside the game folder:

- `mods/`: enabled mods
- `mods_disabled/`: disabled mods
- `mods_backup/`: old versions of mods that were replaced by an update
- `fnf_mod.json` inside each mod installed by the launcher, with its GameBanana ID

## Building an executable

**Windows.** Put `build_exe.bat` next to `fnf_launcher.py` and the `assets` folder. You can also put an icon file named `PolyMod_Launcher.ico` or `launcher.ico` there. Double-click `build_exe.bat`. The result is in `dist\PolyMod Launcher.exe`.

**macOS and Linux.**

```bash
pip install pyinstaller
pyinstaller --noconfirm --clean --onefile --windowed --name "PolyMod Launcher" --add-data "assets:assets" --collect-all pygame fnf_launcher.py
```

The result is in `dist/`.

**GitHub Actions.** The file `build.yml` builds the Windows exe on GitHub. Put it in the folder `.github/workflows/` of your repository. Use **Actions → Build Windows exe → Run workflow** to build it; the exe is kept with that run as a download. A tag that starts with `v`, for example `v0.14.2`, also creates a GitHub release with the exe. The release notes come from the section with the same version in `CHANGELOG.md` (the heading `## 0.14.2`), so the tag and the heading must match.
## Troubleshooting

- **The launcher closes right after starting**: open `launcher_log.txt`. It names the missing file or the error.
- **The launcher stops with a message about the assets folder**: keep the `assets` folder next to `fnf_launcher.py`.
- **"No game file found in this folder"**: choose the folder that contains the game file itself, for example `Funkin.exe`.
- **"No connection to GameBanana"**: check your internet connection. The status line shows the error.
- **"GameBanana refused the search"**: GameBanana did not accept the search request. Try again later. The lines that start with `search refused` in `launcher_log.txt` show what GameBanana answered.
- **"lime.ndll is missing in the game folder"** (Windows): the antivirus may have removed the file. Restore it from the Windows Security quarantine, or unpack the build again.
- **"Microsoft Visual C++ 2015-2022 (x64) is missing"** (Windows): install the Microsoft Visual C++ 2015–2022 Redistributable (x64) from Microsoft, then restart the game.
- **No folder picker on Linux**: install `python3-tk`.
- **The PicoBG background does not play**: install opencv-python and check that `assets/PicoBGLoop.mp4` exists.
- **A 1-click download does not start**: choose the game folder in OPTIONS first, and wait if another download is still running. RAR and 7z archives cannot be installed yet; the card then says that the file is not a ZIP.
- **A 1-click link does nothing**: turn on **1-click install links** in OPTIONS, start the launcher once, then try again. Links work on Windows only. If the status line says that it could not read the file link, check that the link has the file ID, the type `Mod` and the mod ID, and send the line from `launcher_log.txt` to the author.
- **The bookmark icon does not animate**: turn on **Smooth animations** in OPTIONS. Install Pillow to use the animated GIF version.

## Changelog

See [CHANGELOG.md](CHANGELOG.md) for what changed in each version.

## License

The code is released under the [MIT License](LICENSE).

Friday Night Funkin' and its artwork, music and sounds belong to their creators (ninjamuffin99, PhantomArcade, KawaiSprite and evilsk8r) and are not covered by the MIT License. Mods belong to their authors on GameBanana. Builds belong to their own projects: [V-Slice](https://github.com/FunkinCrew/Funkin), [Psych Engine](https://github.com/ShadowMario/FNF-PsychEngine) and [Codename Engine](https://github.com/CodenameCrew/CodenameEngine).

## Credits

- Friday Night Funkin' and its creators
- [GameBanana](https://gamebanana.com) for the mods
- The teams behind V-Slice, Psych Engine and Codename Engine
- [pygame-ce](https://github.com/pygame-community/pygame-ce)
