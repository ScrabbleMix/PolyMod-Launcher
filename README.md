# PolyMod Launcher (FNF Launcher)

A launcher for **Friday Night Funkin' V-Slice** (PolyMod). Install the game builds, browse, search and install mods from GameBanana, manage your mods and start the game, all from one window.

This is an unofficial fan tool. It is not affiliated with the Friday Night Funkin' team or GameBanana.

## Features

* **First setup**: on the first start the launcher asks for the language, whether to close itself when a game starts, the sounds and the look, and then offers to install a build or add one from a folder
* **Builds**: install Friday Night Funkin' V-Slice, Psych Engine or Codename Engine from their GitHub releases (the zip for your system), or add a build that is already unpacked on your computer. Choose the build that LAUNCH starts, or delete a build from disk
* **Mods from GameBanana**: browse the mod feed, search by name, filter by category, engine and "Hide installed", and sort by default, newest, most liked or most viewed
* **Best of today**: the most liked mod added or updated in the last 24 hours, shown as a banner on the main screens and as the first card of the first MODS page
* **Mod page**: description, gallery, files and comments
* **Downloads**: download one or several mods at once. Mods without a zip archive are not downloaded
* **Bookmarks**: star mods to keep them in a separate Bookmarks list
* **Installed mods**: enable, disable or delete them (deleting asks for confirmation)
* **Mod check**: finds files shared by enabled mods (conflicts) and looks for newer versions of GameBanana mods. An update moves the old version into a backup folder
* **Game journal**: every launch is logged with its build, its enabled mods and the time, and the stats show what you played most
* **Warnings on Windows** before a game starts, when `lime.ndll` or the Visual C++ runtime is missing
* **1-click install from GameBanana** (Windows): the install button on a mod page opens this launcher on that mod's page. See [GameBanana 1-click install](#gamebanana-1-click-install)
* Interface in English, Português (BR), Русский and Español
* Background (Dynamic, Christmas, or PicoBG with an animated video), menu music (Fresh, Up In Flames, Bro, Eggnog, Eggnog Erect), interface sounds, button colors and button position. Smooth animations, sounds and music can be switched off

## Requirements

* Python 3.14 (the version the launcher is developed on)
* pygame-ce, listed in [requirements.txt](requirements.txt)
* tkinter, used by the folder picker. It comes with Python on Windows and macOS. On Linux install it with your package manager, for example `sudo apt install python3-tk`
* Pillow (recommended): reads the animated bookmark icon. Without it the bookmark animation uses the `BookmarkAnimSheet.png` strip instead
* opencv-python (optional): plays the animated PicoBG background. It also needs `assets/PicoBGLoop.mp4`

pygame-ce and the classic `pygame` package both provide the `pygame` module, so they cannot be used together. If classic pygame is installed, remove it first with `pip uninstall pygame`.

## Installation

Download the repository from GitHub (Code → Download ZIP) or clone it, then open a terminal in its folder.

```bash
python -m venv .venv
```

Activate the virtual environment:

* Windows: `.venv\\Scripts\\activate`
* macOS / Linux: `source .venv/bin/activate`

Install the requirements and start the launcher:

```bash
pip install -r requirements.txt
python fnf\_launcher.py
```

Keep all the `.py` files (`fnf\_launcher.py`, `core.py`, `services.py`, `screens.py`, `app.py`) and the `assets/` folder in one folder.

## First start

On the first start the setup opens. It goes through the same settings as OPTIONS, one step at a time:

1. Language
2. Close the launcher when a game starts
3. Sounds: background music and launcher sounds
4. Appearance: button color, smooth animations, menu background, menu music and button position

On the last page choose **Install a build** (V-Slice, Psych Engine or Codename Engine from GitHub), **Add from folder** (a build you already have) or **Later**. **Skip setup** ends the setup at any step. You can change every setting later in OPTIONS.

Installing or adding a build also sets the game folder. If you need to change it, open OPTIONS and press **Browse...**, then choose the folder that contains the game file itself (for example `Funkin.exe` for V-Slice on Windows).

## GameBanana 1-click install

On a mod page on GameBanana, the 1-click install button for this launcher sends a `polymod:` link. On Windows, the launcher registers that link for your Windows user when the **1-click install links** switch in OPTIONS is on. The switch is on by default, and no administrator rights are needed.

Clicking the button opens the launcher and shows that mod's page. The launcher does not download or install the mod by itself: press **Download** on the page, as usual. If the launcher is already open, the link is passed to it. Turn the switch off to remove the registration.

The launcher reads `polymod:` followed by a GameBanana file link ending in `,Mod,<mod ID>`, a mod page link (`gamebanana.com/mods/<mod ID>`) or the mod ID itself. Links to games, tools or sounds are not mod links. If a link is not understood, the status line shows it and `launcher\_log.txt` keeps it.

GameBanana shows the button only for installers it knows about. To test the link without the website, press **Win + R** and enter `polymod:https://gamebanana.com/mmdl/1,Mod,<mod ID>`, where the mod ID is the number in a mod's page address (`gamebanana.com/mods/<mod ID>`).

## Using the launcher

* **GAME**: **LAUNCH** starts the selected build. The **NewGame** button opens the builds page, the journal button opens the game journal, and the **MODS** button opens your installed mods.
* **MODS** (main menu): browse GameBanana. Type a name in the search box and press Enter. Click a card to open its mod page, and tick its checkbox to select it for **Download selected** or **Download page**. The switch at the top changes between GameBanana and Bookmarks.
* **Installed mods**: enable, disable or delete mods. **Mod check** looks for conflicts between enabled mods and for updates (**Check updates**).
* **Builds**: install a build, add one from a folder, choose the one for GAME, or delete it from disk. Installed builds are kept in `\~/FNF\_Builds`.
* **Game journal**: the launches and the stats. Clearing it takes a second click.
* **OPTIONS**: game folder (**Browse...**), language (click the Language row to switch it), close the launcher on game start, the 1-click install links switch, sounds, button color, menu background, menu music, button position, smooth animations and **Reset settings**.
* **F11** switches fullscreen, **Esc** leaves fullscreen.

The first time you use a category or engine filter, the launcher downloads the full mod list once and keeps it for 7 days, so this takes a moment.

The **Best of today** banner is picked from the newest mods on GameBanana. It is not GameBanana's own ranking, so it can differ from the website.

## Assets

The launcher loads its pictures, fonts and sounds from the `assets/` folder next to `fnf\_launcher.py`. If the folder is missing, the launcher stops with a message about it. If a required file is missing, the launcher closes at start and the error is written to `launcher\_log.txt`.

**Required**

|File|Used for|
|-|-|
|`FunkinOptions.otf`|English font|
|`menuDesat.png`|background|
|`FNF\_logo.png`|logo on the GAME screen|
|`GameButton.png`, `GameButtonSelected.png`|GAME button in the main menu|
|`ModsButton.png`, `ModsButtonSelected.png`|MODS button in the main menu|
|`OptionsButton.png`, `OptionsButtonSelected.png`|OPTIONS button in the main menu|
|`ButtonMods.png`|button that opens the installed mods|
|`ButtonLaunch.png`|LAUNCH button|

**Optional** (the launcher works without them)

|File|Used for|
|-|-|
|`difficultyFont.ttf`|font for Português, Русский and Español (the English font is used if it is missing)|
|`NewGameButton.png`|NewGame button (the button is blank if it is missing)|
|`GameJournal.png`|journal button|
|`LauncherLogo.png`|window icon|
|`ButtonsDownPos.png`, `ButtonsLeftPos.png`, `ButtonsRightPos.png`, `ButtonsUpPos.png`|pictures in the button position list|
|`TimeIcon.png`, `viewsIcon.png`, `likesIcon.png`, `downloadsIcon.png`|small icons on mod cards and download buttons|
|`NotBookmarkIcon.png`, `BookmarkIcon.png`, `SelectedIcon.png`|bookmark and checkbox icons|
|`BookmarkAnim.gif`|animated bookmark icon (needs Pillow)|
|`BGMusic.mp3`, `BGMusicPico.mp3`, `BGMusicBro.ogg`, `BGMusicEggnog.ogg`, `BGMusicEggnogErect.ogg`|menu music (the default track plays if the chosen file is missing)|
|`BGchristmas.png`|Christmas menu background (the Dynamic background is used if it is missing)|
|`PicoBGLoop.mp4`|animated PicoBG background (needs opencv-python)|
|`CS\_select.ogg`, `CS\_confirm.ogg`|interface sounds|

The buttons of the main menu, the mods button and the LAUNCH button can be translated. Put a picture with the same name into `assets/pt/`, `assets/ru/` or `assets/es/`, and the launcher uses it for that language.

## Project structure

```
fnf\_launcher.py   entry point: start the launcher with this file
core.py           settings, translations, constants, saved data (journal, bookmarks) and helpers
services.py       GameBanana and GitHub requests, installing, updating and checking mods and builds
screens.py        drawing: the GAME and OPTIONS screens, the first setup and the installed mods page
app.py            the window: MODS, builds, mod page, mod check, journal and the App class
assets/           pictures, fonts and sounds
build\_exe.bat     builds PolyMod Launcher.exe on Windows
requirements.txt  Python dependencies
LICENSE           MIT license for the code
README.md
```

## Files the launcher creates

Outside the repository:

* `\~/.fnf\_launcher.json`: your settings
* `\~/.fnf\_mods\_index.json`: the cached mod list, refreshed every 7 days
* `\~/.fnf\_bookmarks.json`: your bookmarks
* `\~/.fnf\_journal.json`: the game journal, the last 300 launches
* `\~/FNF\_Builds/`: builds installed by the launcher, one folder per build
* `launcher\_log.txt` next to `fnf\_launcher.py` (or next to the `.exe`): errors and the log
* Windows only: the `polymod:` link in the registry, under `HKEY\_CURRENT\_USER\\Software\\Classes\\polymod`. It is removed when the 1-click switch is off

Inside the game folder:

* `mods/`: enabled mods
* `mods\_disabled/`: disabled mods
* `mods\_backup/`: old versions of mods that were replaced by an update
* `fnf\_mod.json` inside each mod installed by the launcher, with its GameBanana ID

## Building an executable

**Windows.** Put `build\_exe.bat` next to `fnf\_launcher.py` and the `assets` folder. You can also put an icon file named `PolyMod\_Launcher.ico` or `launcher.ico` there. Double-click `build\_exe.bat`. The result is in `dist\\PolyMod Launcher.exe`.

**macOS and Linux.**

```bash
pip install pyinstaller
pyinstaller --noconfirm --clean --onefile --windowed --name "PolyMod Launcher" --add-data "assets:assets" --collect-all pygame fnf\_launcher.py
```

The result is in `dist/`.

## Troubleshooting

* **The launcher closes right after starting**: open `launcher\_log.txt`. It names the missing file or the error.
* **The launcher stops with a message about the assets folder**: keep the `assets` folder next to `fnf\_launcher.py`.
* **"No game file found in this folder"**: choose the folder that contains the game file itself, for example `Funkin.exe`.
* **"No connection to GameBanana"**: check your internet connection. The status line shows the error.
* **"lime.ndll is missing in the game folder"** (Windows): the antivirus may have removed the file. Restore it from the Windows Security quarantine, or unpack the build again.
* **"Microsoft Visual C++ 2015-2022 (x64) is missing"** (Windows): install the Microsoft Visual C++ 2015–2022 Redistributable (x64) from Microsoft, then restart the game.
* **No folder picker on Linux**: install `python3-tk`.
* **The PicoBG background does not play**: install opencv-python and check that `assets/PicoBGLoop.mp4` exists.
* **A 1-click link does nothing**: turn on **1-click install links** in OPTIONS, start the launcher once, then try again. Links work on Windows only. If the status line says the link is not a mod link, copy the text it shows (or the line in `launcher\_log.txt`) and send it to the author.
* **The bookmark icon does not animate**: turn on **Smooth animations** in OPTIONS. Install Pillow to use the animated GIF version.

## Changelog

See [CHANGELOG.md](CHANGELOG.md) for what changed in each version.

## License

The code is released under the [MIT License](LICENSE).

Friday Night Funkin' and its artwork, music and sounds belong to their creators (ninjamuffin99, PhantomArcade, KawaiSprite and evilsk8r) and are not covered by the MIT License. Mods belong to their authors on GameBanana. Builds belong to their own projects: [V-Slice](https://github.com/FunkinCrew/Funkin), [Psych Engine](https://github.com/ShadowMario/FNF-PsychEngine) and [Codename Engine](https://github.com/CodenameCrew/CodenameEngine).

## Credits

* Friday Night Funkin' and its creators
* [GameBanana](https://gamebanana.com) for the mods
* The teams behind V-Slice, Psych Engine and Codename Engine
* [pygame-ce](https://github.com/pygame-community/pygame-ce)

