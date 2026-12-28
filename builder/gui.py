"""The builder's window. ui/Main.qml draws it; App holds what it shows and does what its buttons ask, running pipeline.py for the build.

Questions come up inside the window one at a time: a choice that asks several things is a generator that yields each question and is sent the
answer (App.run_flow), and messages wait their turn in the same queue."""
from __future__ import annotations
import base64
import datetime
import json
import os
import platform
import queue
import shutil
import subprocess
import sys
import tempfile
import threading

from qt_compat import IS_QT5, exec_app, shiboken, QtCore, QtGui, QtQml, QtQuick, QtWidgets
QBuffer = QtCore.QBuffer
QFileSystemWatcher = QtCore.QFileSystemWatcher
QIODevice = QtCore.QIODevice
QObject = QtCore.QObject
Property = QtCore.Property
QSize = QtCore.QSize
QStandardPaths = QtCore.QStandardPaths
Qt = QtCore.Qt
QTimer = QtCore.QTimer
QUrl = QtCore.QUrl
Signal = QtCore.Signal
Slot = QtCore.Slot
QColor = QtGui.QColor
QFont = QtGui.QFont
QFontDatabase = QtGui.QFontDatabase
QGuiApplication = QtGui.QGuiApplication
QIcon = QtGui.QIcon
QImage = QtGui.QImage
QPixmap = QtGui.QPixmap
QQmlApplicationEngine = QtQml.QQmlApplicationEngine
QQuickWindow = QtQuick.QQuickWindow
QApplication = QtWidgets.QApplication
QFileDialog = QtWidgets.QFileDialog
QInputDialog = QtWidgets.QInputDialog

import covers
import credits
import ctgp7
import decrypt
import dumps
import i18n
import mods
import modsite
import pipeline
import reports
import saves
import transfer_tools
import compat_sync
import updater
import user_files

APP, VERSION = '3Dii-U Builder MOD', '2.4.0 MOD'
SETTINGS_DIR = '3Dii-U Builder MOD'
LEGACY_SETTINGS_DIR = '3Dii U Builder'
_HERE_RAW = os.path.dirname(os.path.abspath(__file__))
HERE = os.path.dirname(_HERE_RAW) if _HERE_RAW.lower().endswith('.zip') else _HERE_RAW
FROZEN = getattr(sys, 'frozen', False)
WIN = sys.platform == 'win32'
NO_WINDOW = 0x08000000 if WIN else 0  # the build's compilers would each open a console window otherwise
DUMPS = 'Juegos de 3DS (*.3ds *.cci *.cia *.cxi *.app);;Todos los archivos (*.*)'
DUMP_EXTS = ('.3ds', '.cci', '.cia', '.cxi', '.app')
STAGE_OF = {n: i for i, (n, _) in enumerate(pipeline.STAGES)}
NO_ART = "Icono del juego"
NO_ICON_ART = 'Igual que la portada'  # the Wii U Menu icon without a picture of its own
NO_BEZEL = 'Fondo negro'  # the GamePad beside the screens without a picture
NO_PAD_ART = 'Igual que en TV'  # the GamePad's start-up screen without a picture of its own
NO_SAVE = 'Ninguna (crear partida nueva)'  # no 3DS save packed in
NO_GAME_SOUND = 'Sonido general'  # a game without a start-up sound of its own: the one for every game, if there is one
BOOT_SOUND = os.path.join(os.path.dirname(pipeline.ARCHIVES), 'boot_sound.btsnd')  # where every build picks it up (tools/make_game_title.py)
GAME_SOUNDS = os.path.join(os.path.dirname(BOOT_SOUND), 'boot_sounds')  # a game's own, <title id>.btsnd
LIBRARY_MAX = 200  # games the Games page remembers
# What each of "Your Files" is and how to get it from your own consoles: the Info buttons, and the message when one is missing.
# Testers asked what the system files were and how to get seeddb.bin (Nov 9 and 10).
HELP = {
    'keys': ('Claves de 3DS',
             'Dos archivos de tu consola 3DS necesarios para abrir volcados cifrados: boot9.bin y seeddb.bin. Los volcados ya descifrados no los requieren.\n\n'
             'Ambos se obtienen con GodMode9 en una 3DS con custom firmware (boot9strap):\n'
             '•  boot9.bin: entra en [M:] MEMORY VIRTUAL, selecciona boot9.bin y presiona Y. Luego abre [0:] SDCARD, presiona Y de nuevo y elige Copy.\n'
             '•  seeddb.bin: presiona HOME, selecciona More... y después Build support files. Se guardará en gm9/out dentro de la tarjeta SD.\n\n'
             'En tu PC, coloca ambos archivos en una misma carpeta (por defecto, .3ds dentro de tu carpeta de usuario) o presiona «Carpeta» para seleccionarla.'),
    'otp': ('otp.bin de Wii U',
            'Un archivo de exactamente 1024 bytes extraído de tu consola Wii U. El juego se empaqueta con la clave común de este archivo para que tu consola pueda instalarlo. El programa nunca muestra ni almacena esa clave.\n\n'
            'En una Wii U con Aroma, ejecuta Wii U NAND Dumper, elige Dump OTP y se guardará otp.bin en la tarjeta SD. Si ya hiciste una copia de seguridad de la NAND, otp.bin estará incluido en ella.\n\n'
            'En tu PC, presiona «Archivo» y selecciónalo.'),
    'system': ('Archivos del sistema de 3DS',
               'Archivos internos de la consola 3DS requeridos por los juegos: la fuente compartida del sistema, los recursos gráficos para dibujar Miis y la lista de palabras del sistema. No vienen dentro de los volcados de juegos, por lo que el programa los integra automáticamente en cada compilación.\n\n'
               'Puedes obtenerlos de tu 3DS de cualquiera de estas dos formas:\n'
               '•  Con el emulador Azahar: usa File > Set Up System Files conectando Artic Setup Tool desde tu 3DS. El programa los detectará automáticamente.\n'
               '•  Con GodMode9 en tu 3DS: entra en [1:] SYSNAND CTRNAND > title y copia las carpetas 0004009b (fuente y datos de Mii) y 000400db (lista de palabras) a tu tarjeta SD usando Y > Copy. Luego, en tu PC, presiona «Carpeta» aquí y selecciona la carpeta 0004009b.\n\n'
               'Solo necesitas configurarlos una vez; se conservarán para todas las compilaciones futuras.'),
}


# ---- settings, the PC's drives, and words for what was chosen
def settings_file():
    base = os.environ.get('APPDATA') if WIN else os.path.join(os.path.expanduser('~'), '.config')
    return os.path.join(base or HERE, SETTINGS_DIR, 'settings.json')


def error_log_path():
    """Root folder log.txt (beside 3Dii U Builder.exe), created only on build failure and deleted after a successful build."""
    root = os.path.dirname(os.path.abspath(sys.executable)) if FROZEN else os.path.dirname(HERE)
    return os.path.join(root, 'log.txt')


_DEFAULT_BUILDS_NAMES = {
    'es': 'Compilados',
    'en': 'Builds',
    'pt': 'Compilados',
    'fr': 'Compilations',
    'de': 'Erstellt',
    'it': 'Compilati',
    'nl': 'Gebouwd',
    'ja': 'ビルド済み',
}


def default_builds_dir():
    """Default compiled WUP output folder in the app installation root, localized to the OS system language."""
    root = os.path.dirname(os.path.abspath(sys.executable)) if FROZEN else os.path.dirname(HERE)
    sys_lang = i18n.detect_windows_language()
    folder_name = _DEFAULT_BUILDS_NAMES.get(sys_lang, 'Builds')
    return os.path.join(root, folder_name)


def covers_folder():
    return os.path.join(os.path.dirname(settings_file()), 'covers')


FROM_SGDB, FROM_TDB = 'De SteamGridDB', 'De GameTDB'


def picked(path):
    """whether a picture is one the player chose, not one fetched into the covers folder (covers.py)"""
    return bool(path) and os.path.dirname(os.path.abspath(path)) != os.path.abspath(covers_folder())


def source(path):
    """a picture's line in the window: where it was fetched from, or its file's name"""
    if picked(path):
        return os.path.basename(path)
    return FROM_SGDB if os.path.basename(path).startswith('sgdb_') else FROM_TDB


def load_settings():
    sf = settings_file()
    if os.path.isfile(sf):
        try:
            return json.load(open(sf, encoding='utf-8'))
        except (OSError, ValueError):
            return {}
    base = os.environ.get('APPDATA') if WIN else os.path.join(os.path.expanduser('~'), '.config')
    old_dir = os.path.join(base or HERE, LEGACY_SETTINGS_DIR)
    old_sf = os.path.join(old_dir, 'settings.json')
    if os.path.isfile(old_sf):
        try:
            data = json.load(open(old_sf, encoding='utf-8'))
            if isinstance(data, dict):
                os.makedirs(os.path.dirname(sf), exist_ok=True)
                old_cov = os.path.join(old_dir, 'covers')
                new_cov = covers_folder()
                if os.path.isdir(old_cov) and not os.path.exists(new_cov):
                    try:
                        shutil.copytree(old_cov, new_cov)
                    except OSError:
                        pass
                save_settings(data)
                return data
        except (OSError, ValueError):
            pass
    return {}


def save_settings(s):
    os.makedirs(os.path.dirname(settings_file()), exist_ok=True)
    json.dump(s, open(settings_file(), 'w', encoding='utf-8'), indent=1)


def emulator_folders(everywhere=True):
    """Folders with a 3DS NAND, where the system archives (shared font, Mii data) can come from: Azahar's, Citra's and Lime3DS's user folders,
    then (everywhere) any folder a few levels down in Downloads, Desktop and Documents, whatever its name: a portable emulator's user folder,
    or a copy of one. A Miitopia built without them stopped on the console, the files being in such a copy in Downloads (Nov 9)."""
    home = os.path.expanduser('~')
    base = os.environ.get('APPDATA', '') if WIN else os.path.join(home, '.local', 'share')
    names = ('Azahar', 'Citra', 'Lime3DS') if WIN else ('azahar-emu', 'citra-emu', 'lime3ds-emu')
    found = [p for p in (os.path.join(base, n) for n in names) if dumps.nand_titles(p)]
    if not everywhere:
        return found
    places = (QStandardPaths.StandardLocation.DownloadLocation, QStandardPaths.StandardLocation.DesktopLocation,
              QStandardPaths.StandardLocation.DocumentsLocation)
    tops = [QStandardPaths.writableLocation(p) for p in places]  # where Windows really keeps them (OneDrive, moved), then where they usually are
    tops += [os.path.join(home, d) for d in ('Downloads', 'Desktop', 'Documents')]
    seen = set()
    for top in tops:
        if top and os.path.normcase(os.path.abspath(top)) not in seen:
            seen.add(os.path.normcase(os.path.abspath(top)))
            found += nands_below(top, 3)  # deeper costs seconds on a big Downloads folder, and these sit near the top
    return found


def nands_below(top, depth):
    """the folders holding a 3DS NAND up to depth levels below top; one that holds a NAND isn't searched further"""
    found, level = [], [top]
    for _ in range(depth):
        below = []
        for folder in level:
            try:
                subs = [e.path for e in os.scandir(folder) if e.is_dir(follow_symlinks=False)]
            except OSError:
                continue
            for sub in subs:
                if dumps.nand_titles(sub):
                    found.append(sub)
                else:
                    below.append(sub)
        level = below
    return found


def sd_cards():
    """removable drives, the ones already set up for a Wii U first"""
    found = []
    if WIN:
        import ctypes
        mask = ctypes.windll.kernel32.GetLogicalDrives()
        for i in range(26):
            root = f'{chr(65 + i)}:\\'
            if mask >> i & 1 and ctypes.windll.kernel32.GetDriveTypeW(root) == 2:  # DRIVE_REMOVABLE
                found.append(root)
    elif sys.platform == 'darwin':
        if os.path.isdir('/Volumes'):
            for d in sorted(os.listdir('/Volumes')):
                p = os.path.join('/Volumes', d)
                if os.path.isdir(p) and not os.path.islink(p) and d not in ('Macintosh HD', 'Recovery', 'Preboot', 'VM', 'Update'):
                    found.append(p)
    else:
        user = os.environ.get('USER', '')
        for base in (f'/media/{user}', f'/run/media/{user}'):
            if os.path.isdir(base):
                found += [os.path.join(base, d) for d in sorted(os.listdir(base))]
    return sorted(found, key=lambda d: not os.path.isdir(os.path.join(d, 'wiiu')))


def describe(d):
    if d is None:
        return ''
    v = f'v{d.version >> 10}.{d.version >> 4 & 63}.{d.version & 15}'
    return f'{v}, {d.size >> 20} MB' if d.kind == 'update' else f'{len([c for c in d.cia.contents if c[4] is not None])} contenidos, {d.size >> 20} MB' \
        if d.cia else f'{d.size >> 20} MB'


def otp_ok(path):
    return user_files.check_otp(path) is None


def short(path, n=46, end=False):
    """a path cut to n characters from the middle (or the end), for labels"""
    if len(path) <= n:
        return path
    return path[:n - 3] + '...' if end else path[:n // 2 - 1] + '...' + path[-(n // 2 - 2):]


# ---- pictures
def png_url(img):
    buf = QBuffer()
    buf.open(QIODevice.WriteOnly)
    img.save(buf, 'PNG')
    return 'data:image/png;base64,' + base64.b64encode(bytes(buf.data())).decode()


def upscale_3ds_icon(rows, target_size=256):
    """Upscale a 48x48 3DS SMDH icon to Wii U HD quality (128x128 / 256x256):
    1) Edge-directed 2x pass (soft EPX/Scale2x) smooths diagonal stair-stepping on cartoon outlines.
    2) Smooth bicubic resampling to 128x128 (native Wii U iconTex size).
    3) Edge-clamped unsharp mask restores crisp micro-contrast without ringing halos.
    4) Optional smooth scale to target_size for HiDPI UI preview."""
    h = len(rows)
    w = len(rows[0]) if h else 0
    if not w or not h:
        return QImage()

    def _dist(a, b):
        return abs(a[0] - b[0]) + abs(a[1] - b[1]) + abs(a[2] - b[2])

    def _blend(a, b, p):
        # 70% edge-pair average + 30% center pixel for smooth, halo-free diagonals
        return (
            (a[0] + b[0]) * 7 // 20 + p[0] * 3 // 10,
            (a[1] + b[1]) * 7 // 20 + p[1] * 3 // 10,
            (a[2] + b[2]) * 7 // 20 + p[2] * 3 // 10,
        )

    # Pass 1: Edge-directed 2x (48x48 -> 96x96)
    buf96 = bytearray(w * 2 * h * 2 * 3)
    stride96 = w * 2 * 3
    for y in range(h):
        row = rows[y]
        row_u = rows[y - 1] if y > 0 else row
        row_d = rows[y + 1] if y + 1 < h else row
        y2 = y * 2
        off0 = y2 * stride96
        off1 = (y2 + 1) * stride96
        for x in range(w):
            p = row[x]
            u = row_u[x]
            d = row_d[x]
            l = row[x - 1] if x > 0 else p
            r = row[x + 1] if x + 1 < w else p
            if _dist(u, d) > 36 and _dist(l, r) > 36:
                tl = _blend(u, l, p) if _dist(u, l) < 62 else p
                tr = _blend(u, r, p) if _dist(u, r) < 62 else p
                bl = _blend(d, l, p) if _dist(d, l) < 62 else p
                br = _blend(d, r, p) if _dist(d, r) < 62 else p
            else:
                tl = tr = bl = br = p
            x6 = x * 6
            buf96[off0 + x6:off0 + x6 + 6] = bytes((tl[0], tl[1], tl[2], tr[0], tr[1], tr[2]))
            buf96[off1 + x6:off1 + x6 + 6] = bytes((bl[0], bl[1], bl[2], br[0], br[1], br[2]))

    img96 = QImage(bytes(buf96), w * 2, h * 2, stride96, QImage.Format_RGB888).copy()
    img128 = img96.scaled(128, 128, Qt.IgnoreAspectRatio, Qt.SmoothTransformation).convertToFormat(QImage.Format_RGB888)

    # Pass 2: Clamped unsharp mask at 128x128 for crisp Wii U icon clarity
    s = 128
    bpl = img128.bytesPerLine()
    raw = bytes(img128.constBits())
    grid = [[(raw[y * bpl + x * 3], raw[y * bpl + x * 3 + 1], raw[y * bpl + x * 3 + 2]) for x in range(s)] for y in range(s)]
    out = bytearray(s * s * 3)
    for y in range(s):
        ym = y - 1 if y > 0 else 0
        yp = y + 1 if y + 1 < s else s - 1
        ry, rym, ryp = grid[y], grid[ym], grid[yp]
        base = y * s * 3
        for x in range(s):
            xm = x - 1 if x > 0 else 0
            xp = x + 1 if x + 1 < s else s - 1
            c = ry[x]
            u, d, l, r = rym[x], ryp[x], ry[xm], ry[xp]
            idx = base + x * 3
            for ch in range(3):
                blur = (c[ch] * 4 + u[ch] + d[ch] + l[ch] + r[ch]) >> 3
                val = c[ch] + ((c[ch] - blur) * 11 // 10)
                lo = min(c[ch], u[ch], d[ch], l[ch], r[ch])
                hi = max(c[ch], u[ch], d[ch], l[ch], r[ch])
                if val < lo:
                    val = lo
                elif val > hi:
                    val = hi
                out[idx + ch] = 0 if val < 0 else (255 if val > 255 else val)

    sharp128 = QImage(bytes(out), s, s, s * 3, QImage.Format_RGB888).copy()
    if target_size and target_size != 128:
        return sharp128.scaled(target_size, target_size, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
    return sharp128


def icon_url(rows):
    """a game's 48x48 icon (rows of RGB) upscaled to crisp HD quality for the UI"""
    return png_url(upscale_3ds_icon(rows, 256))


def save_hq_rom_icon(dump):
    """Save a crisp 128x128 HQ-upscaled PNG of the ROM's original 48x48 SMDH icon for Wii U packaging."""
    if not dump or not getattr(dump, 'icon', None):
        return None
    try:
        folder = covers_folder()
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, f'rom_hq_{dump.title_id:016x}.png')
        upscale_3ds_icon(dump.icon, 128).save(path, 'PNG')
        return path
    except OSError:
        return None


def strip_3ds_box_banner(path):
    """Detect and cleanly crop the white right-side 'Nintendo 3DS' case spine from 3DS box-art covers,
    framing only the game illustration. Non-box images (without the white right spine) are returned unchanged."""
    if not path or not os.path.isfile(path):
        return path
    base = os.path.basename(path)
    if base.startswith(('clean_art_', 'rom_hq_')):
        return path
    img = QImage(path)
    if img.isNull():
        return path
    w, h = img.width(), img.height()
    if w < 120 or h < 120:
        return path
    ratio = w / float(h)
    # 3DS box covers sit around 1.00 - 1.25 aspect ratio (typical ~1.12)
    if not (0.94 <= ratio <= 1.28):
        return path
    rgb = img.convertToFormat(QImage.Format_RGB888)
    bpl = rgb.bytesPerLine()
    raw = bytes(rgb.constBits())

    def col_whiteness(x):
        step = max(1, h // 90)
        white = 0
        total = 0
        for y in range(int(h * 0.06), int(h * 0.94), step):
            idx = y * bpl + x * 3
            r, g, b = raw[idx], raw[idx + 1], raw[idx + 2]
            if r >= 212 and g >= 212 and b >= 212 and max(r, g, b) - min(r, g, b) <= 28:
                white += 1
            total += 1
        return white / float(total) if total else 0.0

    # Measure average whiteness in the rightmost Nintendo 3DS spine strip (89%..98% of width)
    x_start, x_end = int(w * 0.89), max(int(w * 0.89) + 1, int(w * 0.98))
    sample_cols = range(x_start, x_end, max(1, (x_end - x_start) // 10))
    avg_white = sum(col_whiteness(x) for x in sample_cols) / float(len(list(sample_cols)))
    if avg_white < 0.56:
        return path  # No white 3DS side strip detected -> keep original image intact

    # Walk leftward from 90% down to 80% to find where the illustration begins
    cut_x = int(w * 0.87)
    for x in range(int(w * 0.90), int(w * 0.80), -1):
        if col_whiteness(x) < 0.42:
            cut_x = max(1, x - 2)  # trim 2px seam line cleanly
            break

    # Also trim thin outer white case border (up to 3% on left/top/bottom) if present
    left_x = 0
    for x in range(0, int(w * 0.03)):
        if col_whiteness(x) < 0.55:
            left_x = x
            break

    def row_whiteness(y):
        step = max(1, cut_x // 90)
        white = 0
        total = 0
        for x in range(left_x, cut_x, step):
            idx = y * bpl + x * 3
            r, g, b = raw[idx], raw[idx + 1], raw[idx + 2]
            if r >= 212 and g >= 212 and b >= 212 and max(r, g, b) - min(r, g, b) <= 28:
                white += 1
            total += 1
        return white / float(total) if total else 0.0

    top_y = 0
    for y in range(0, int(h * 0.03)):
        if row_whiteness(y) < 0.55:
            top_y = y
            break
    bot_y = h
    for y in range(h - 1, int(h * 0.96), -1):
        if row_whiteness(y) < 0.55:
            bot_y = y + 1
            break

    cropped = img.copy(left_x, top_y, max(32, cut_x - left_x), max(32, bot_y - top_y))
    try:
        import hashlib
        st = os.stat(path)
        key = hashlib.md5(f'{os.path.abspath(path)}|{st.st_mtime_ns}|{st.st_size}'.encode('utf-8')).hexdigest()[:12]
        folder = covers_folder()
        os.makedirs(folder, exist_ok=True)
        out_path = os.path.join(folder, f'clean_art_{key}.png')
        if not os.path.isfile(out_path):
            cropped.save(out_path, 'PNG')
        return out_path
    except OSError:
        return path


def draw_icon(size):
    """the app's icon, the 3Dii U MOD emblem at size x size: the window's and the exe's (make_app.py)"""
    emblem = os.path.join(HERE, 'logo_emblem.png')
    img = QImage(emblem if os.path.isfile(emblem) else os.path.join(HERE, 'icon.png'))
    return img.scaled(size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation).convertToFormat(QImage.Format_ARGB32)


def theme():
    families = set(QFontDatabase().families() if IS_QT5 else QFontDatabase.families())
    body = next((f for f in ('Segoe UI Variable Text', 'Segoe UI', 'Cantarell', 'Noto Sans') if f in families), '')
    display = next((f for f in ('Segoe UI Variable Display', 'Segoe UI', 'Cantarell') if f in families), body)
    # the Wii U Menu's glass: grey cards with a curved gloss, grey text, cyan for chosen and red for missing; dark is the same glass inverted
    light = {'pageTop': '#ffffff', 'pageBottom': '#eef1f0', 'card': '#cbd2d0', 'gloss': '#dde1e0', 'shadow': '#40000000',
             'title': '#7e8b88', 'sub': '#a8b3b0', 'label': '#6c7976', 'subLabel': '#a3aeab',
             'cyanBase': '#9fdde8', 'cyanText': '#35b5cb', 'redBase': '#eba3aa', 'redText': '#c93a4c', 'greyBase': '#bfc7c5', 'greyText': '#6c7976',
             'lightRed': '#c9283c', 'lightCyan': '#2fb4cc', 'lightGreen': '#3aa856', 'lightGrey': '#aab4b1', 'socket': '#98a3a0',
             'tileGloss': '#ffffff', 'tileBase': '#cdd3d1', 'plus': '#8b9996', 'buildText': '#3c4846',
             'rail': '#e6e9e8', 'railTop': '#dde1e0', 'railActive': '#f3f5f4', 'railLine': '#fbfcfc', 'railEdge': '#cfd5d3', 'railText': '#7b8885',
             'help': '#5c6a67', 'helpActive': '#6e7d7a', 'helpText': '#ffffff', 'helpRing': '#3c4846', 'helpFace': '#ffffff',
             'keycap': '#ffffff', 'keycapBase': '#c3cac8', 'keycapSide': '#a3aeab', 'keycapGlyph': '#a9b4b1', 'tileRim': '#e4e8e7', 'tileEdge': '#b9c3c0',
             'red': '#d6394b', 'cyan': '#3dbdd6', 'builder': '#7b8885', 'ds': '#e5959f', 'screen': '#ffffff', 'dotFrom': '#e8a4ad', 'dotMid': '#c9c3d8',
             'dotTo': '#a9dde7', 'pad': '#8fdbe7', 'dim': '#73000000', 'logBg': '#e9eceb', 'logText': '#4a5654'}
    dark = dict(light, pageTop='#20272a', pageBottom='#1a2023', card='#313b3e', gloss='#3b4649', shadow='#80000000',
                title='#d7dedc', sub='#8f9c99', label='#c5cecb', subLabel='#8b9895',
                cyanBase='#1f6f80', cyanText='#9fe6f2', redBase='#7a2a34', redText='#ffb3bb', greyBase='#4a5558', greyText='#d0d7d5',
                lightGrey='#5f6c6f', socket='#1d2427', tileGloss='#5f6c6f', tileBase='#2e383b', plus='#5a6769', buildText='#d7dedc',
                rail='#2a3336', railTop='#252d30', railActive='#344043', railLine='#1d2427', railEdge='#1d2427', railText='#c5cecb',
                help='#11181a', helpActive='#1f2a2d', helpRing='#000000', helpFace='#d7dedc',
                keycap='#5a6669', keycapBase='#3a4548', keycapSide='#263033', keycapGlyph='#8f9c99', tileRim='#45524f', tileEdge='#252e31', builder='#c9d1cf', screen='#2a3336',
                dim='#a6000000', logBg='#1d2427', logText='#c5cecb')
    return {'font': body, 'display': display, 'mono': 'Cascadia Mono' if 'Cascadia Mono' in families else 'Consolas', 'light': light, 'dark': dark}


# ---- what the window shows, and what its buttons do
class App(QObject):
    changed = Signal()
    coverReady = Signal(str, str, str)  # title id, the picture's path, the icon's: from fetch_cover's thread
    releaseReady = Signal(str, str)  # title id and GameTDB release line: from fetch_cover's thread
    layoutWanted = Signal(str)  # setLayout: run() swaps the window
    keyRefused = Signal()  # SteamGridDB turned the key down: from fetch_cover's thread
    updateEvent = Signal(str, object)  # what, value: from the updater's worker threads, the value passed as it is
    logChanged = Signal()
    gamesDirReady = Signal(int, list)  # scan generation, list of discovered 3DS games
    ttEvent = Signal(str, object)  # Wii U Transfer Tools worker events
    buildsCompleted = Signal()  # emitted when single build or full queue finishes cleanly
    queueChanged = Signal()  # dedicated signal for queue list so ListView never resets on unrelated UI updates
    queueCoverReady = Signal(str, str, str)  # tid_hex, cover_path, release_text for queued games
    gamesDirCoverReady = Signal(str, str)  # path, cover_url for Games Directory items
    reportDone = Signal(bool, str)  # Google Sheets report submission callback
    gbResults = Signal(list, bool, str, bool)  # items, has_more, status, append
    gbDownloadDone = Signal(bool, str)
    gbProgress = Signal(str)
    lanPluginDone = Signal(bool, str, str)

    def _p(kind, name, notify=changed):
        return Property(kind, lambda self: self._s[name], notify=notify)

    hasGame, gameName, maker, badge, known = _p(bool, 'hasGame'), _p(str, 'gameName'), _p(str, 'maker'), _p(str, 'badge'), _p(bool, 'known')
    note, meta, icon = _p(str, 'note'), _p(str, 'meta'), _p(str, 'icon')
    releaseText = _p(str, 'releaseText')
    updateText, hasUpdate, dlcText, hasDlc = _p(str, 'updateText'), _p(bool, 'hasUpdate'), _p(str, 'dlcText'), _p(bool, 'hasDlc')
    modText, hasMod = _p(str, 'modText'), _p(bool, 'hasMod')
    separateMod, vanillaSave = _p(bool, 'separateMod'), _p(bool, 'vanillaSave')
    gbOpen, gbBusy, gbStatus, gbMore = _p(bool, 'gbOpen'), _p(bool, 'gbBusy'), _p(str, 'gbStatus'), _p(bool, 'gbMore')
    gbItems = _p('QVariantList', 'gbItems')
    reportOpen, reportBusy, reportStatus, reportOk = _p(bool, 'reportOpen'), _p(bool, 'reportBusy'), _p(str, 'reportStatus'), _p(bool, 'reportOk')
    artText, hasArt, artUrl = _p(str, 'artText'), _p(bool, 'hasArt'), _p(str, 'artUrl')
    iconText, hasIconArt, iconArtUrl, tileUrl = _p(str, 'iconText'), _p(bool, 'hasIconArt'), _p(str, 'iconArtUrl'), _p(str, 'tileUrl')
    bezelText, hasBezel = _p(str, 'bezelText'), _p(bool, 'hasBezel')
    padArtText, hasPadArt, padArtUrl, gameSoundText, hasGameSound = _p(str, 'padArtText'), _p(bool, 'hasPadArt'), _p(str, 'padArtUrl'), _p(str, 'gameSoundText'), _p(bool, 'hasGameSound')
    bootSoundMode, outputFormat = _p(str, 'bootSoundMode'), _p(str, 'outputFormat')
    saveText, hasSave = _p(str, 'saveText'), _p(bool, 'hasSave')
    ONLINE_PLAY_AVAILABLE = False
    isMk7, mk7Online, mk7NeedUpdate, onlinePlayAvailable = _p(bool, 'isMk7'), _p(bool, 'mk7Online'), _p(bool, 'mk7NeedUpdate'), _p(bool, 'onlinePlayAvailable')
    isMarioKart7, ctgp7Enabled, ctgp7Valid = _p(bool, 'isMarioKart7'), _p(bool, 'ctgp7Enabled'), _p(bool, 'ctgp7Valid')
    ctgp7Summary, ctgp7Path = _p(str, 'ctgp7Summary'), _p(str, 'ctgp7Path')
    hdPackAvailable, hdPackEnabled = _p(bool, 'hdPackAvailable'), _p(bool, 'hdPackEnabled')
    hdPackPath, hdPackInfo = _p(str, 'hdPackPath'), _p(str, 'hdPackInfo')
    lanMultiplayer = _p(bool, 'lanMultiplayer')
    lanPluginBusy = _p(bool, 'lanPluginBusy')
    workDirPath, workDirStats = _p(str, 'workDirPath'), _p(str, 'workDirStats')
    artKeySet, soundSet, soundCustom, artStyle, perfMode, perfJobs, perfMaxJobs, isMac = _p(bool, 'artKeySet'), _p(bool, 'soundSet'), _p(bool, 'soundCustom'), _p(str, 'artStyle'), _p(str, 'perfMode'), _p(int, 'perfJobs'), _p(int, 'perfMaxJobs'), _p(bool, 'isMac')
    library = _p('QVariantList', 'library')
    templateUrl = _p(str, 'templateUrl')
    logoUrl = _p(str, 'logoUrl')
    keysOk, keysNeeded, keysText, otpOk, otpText = _p(bool, 'keysOk'), _p(bool, 'keysNeeded'), _p(str, 'keysText'), _p(bool, 'otpOk'), _p(str, 'otpText')
    sysOk, sysText = _p(bool, 'sysOk'), _p(str, 'sysText')
    target, destText, cards = _p(str, 'target'), _p(str, 'destText'), _p('QVariantList', 'cards')
    building, view = _p(bool, 'building'), _p(str, 'view')
    stages, stage, failed, progress, detail = _p('QVariantList', 'stages'), _p(int, 'stage'), _p(bool, 'failed'), _p(float, 'progress'), _p(str, 'detail')
    log = _p(str, 'log', logChanged)
    resultText, where, dialog = _p(str, 'resultText'), _p(str, 'where'), _p('QVariant', 'dialog')
    games, others, version, rootOk = _p('QVariantList', 'games'), _p('QVariantList', 'others'), _p(str, 'version'), _p(bool, 'rootOk')
    compatItems = _p('QVariantList', 'compatItems')
    compatWiiuCount, compatCemuCount, compatLimitedCount, compatTotalCount = _p(int, 'compatWiiuCount'), _p(int, 'compatCemuCount'), _p(int, 'compatLimitedCount'), _p(int, 'compatTotalCount')
    compatMatchCount, compatHasMore = _p(int, 'compatMatchCount'), _p(bool, 'compatHasMore')
    compatSyncing, compatSyncStatus = _p(bool, 'compatSyncing'), _p(str, 'compatSyncStatus')
    qrAndroidUrl, androidApkUrl, ttLatestVersion = _p(str, 'qrAndroidUrl'), _p(str, 'androidApkUrl'), _p(str, 'ttLatestVersion')
    ttSourceDir, ttPackages, ttUsingTempDir = _p(str, 'ttSourceDir'), _p('QVariantList', 'ttPackages'), _p(bool, 'ttUsingTempDir')
    ttServerRunning, ttLocalIp, ttServerPort = _p(bool, 'ttServerRunning'), _p(str, 'ttLocalIp'), _p(int, 'ttServerPort')
    ttClients, ttSpeedText, ttCurrentPkg = _p(int, 'ttClients'), _p(str, 'ttSpeedText'), _p(str, 'ttCurrentPkg')
    ttDrives, ttSelectedUsb, ttSelectedSd = _p('QVariantList', 'ttDrives'), _p(str, 'ttSelectedUsb'), _p(str, 'ttSelectedSd')
    ttAndroidDevices, ttSelectedAndroidId, ttManualAndroidDir = _p('QVariantList', 'ttAndroidDevices'), _p(str, 'ttSelectedAndroidId'), _p(str, 'ttManualAndroidDir')
    ttAndroidWifiRunning, ttAndroidWifiUrl, ttAndroidWifiQrUrl = _p(bool, 'ttAndroidWifiRunning'), _p(str, 'ttAndroidWifiUrl'), _p(str, 'ttAndroidWifiQrUrl')
    ttBusy, ttProgress, ttStatusText, ttDoneText, ttErrorText = _p(bool, 'ttBusy'), _p(float, 'ttProgress'), _p(str, 'ttStatusText'), _p(str, 'ttDoneText'), _p(str, 'ttErrorText')
    ttSdInstalling, ttSdInstallMsg = _p(bool, 'ttSdInstalling'), _p(str, 'ttSdInstallMsg')
    faq, themeMode, dark = _p('QVariantList', 'faq'), _p(str, 'themeMode'), _p(bool, 'dark')
    updateState, updateTitle, updateNotes, updateProgress = _p(str, 'updateState'), _p(str, 'updateTitle'), _p(str, 'updateNotes'), _p(int, 'updateProgress')
    updateMessage, releaseTag, updateSetAside = _p(str, 'updateMessage'), _p(str, 'releaseTag'), _p(bool, 'updateSetAside')
    uiLang, uiLangPref, tr = _p(str, 'uiLang'), _p(str, 'uiLangPref'), _p('QVariantMap', 'tr')
    languages = _p('QVariantList', 'languages')
    gamesDir, gamesDirItems, gamesDirScanning, gamesDirOpen = _p(str, 'gamesDir'), _p('QVariantList', 'gamesDirItems'), _p(bool, 'gamesDirScanning'), _p(bool, 'gamesDirOpen')
    queueItems = _p('QVariantList', 'queueItems', queueChanged)
    queueRunning, queueCount = _p(bool, 'queueRunning'), _p(int, 'queueCount')
    ttWuhbOnly = _p(bool, 'ttWuhbOnly')
    hasWaitingQueue = _p(bool, 'hasWaitingQueue')
    editingQueueIndex, editingQueueName = _p(int, 'editingQueueIndex'), _p(str, 'editingQueueName')
    hasRomIcon, iconFromRom = _p(bool, 'hasRomIcon'), _p(bool, 'iconFromRom')
    sourceUrl, originalUrl = _p(str, 'sourceUrl'), _p(str, 'originalUrl')
    cacheSizeText, newLogoUrl = _p(str, 'cacheSizeText'), _p(str, 'newLogoUrl')
    boot9Ok, seeddbOk = _p(bool, 'boot9Ok'), _p(bool, 'seeddbOk')
    gameTitleId, gameRegion = _p(str, 'gameTitleId'), _p(str, 'gameRegion')
    del _p

    def __init__(self):
        super().__init__()
        self.st = load_settings()
        if not self.st.get('keys'):
            self.st['keys'] = decrypt.KEYS_DEFAULT
        if not self.st.get('folder'):
            def_dir = default_builds_dir()
            try:
                os.makedirs(def_dir, exist_ok=True)
            except OSError:
                pass
            self.st['folder'] = def_dir
        if not self.st.get('target'):
            self.st['target'] = 'folder'
        decrypt.use_keys(self.st['keys'])
        self.game = self.update = self.dlc = self.mod = self.art = self.icon_art = None  # the mod, the banner art and the icon art are paths
        self.rom_hq_icon = None  # 128x128 HQ upscaled PNG of the ROM's original 48x48 SMDH icon
        self.bezel = None  # the GamePad's picture beside the screens, a path
        self.pad_art = self.game_sound = None  # the GamePad's start-up picture and the game's start-up sound (a .btsnd), paths
        self.save_in = None  # the folder of a 3DS save to pack into the build (saves.py)
        self.refused_key = None  # the SteamGridDB key it turned down, if it did (fetch_cover)
        self.proc, self.result, self.cancelled = None, None, False
        self.lines, self.log_lines, self.dialogs, self.flow = queue.Queue(), [], [], None
        self._compat_raw = json.load(open(os.path.join(HERE, 'compat.json'), encoding='utf-8'))
        # Fast startup: defer loading the large 2,170-entry catalog_3ds.json until after the first frame paints
        self._catalog_raw = []
        theme_mode = self.st.get('theme') or 'system'
        ui_lang_pref = self.st.get('ui_lang', 'auto')
        ui_lang = i18n.resolve_language(ui_lang_pref)
        faq = i18n.FAQ.get(ui_lang, i18n.FAQ['en'])
        self._compat_tab = 'wiiu'
        self._compat_query = ''
        self._compat_limit = 60
        # Defer heavy compat.json / catalog_3ds.json parsing until right after first frame
        self._compat_wiiu, self._compat_cemu, self._compat_limited, self._compat_all = [], [], [], []
        init_items, init_match, init_more = [], 0, False
        games_dir = self.st.get('games_dir', '')
        if games_dir and not os.path.isdir(games_dir):
            games_dir = ''
        self._queue_jobs = []  # internal build snapshots
        self._queue_active = -1
        self._editing_queue_idx = -1
        self._dir_scan_gen = 0
        # One-time migration: prioritize Jingle ROM as default boot sound
        if not self.st.get('boot_sound_jingle_v1'):
            self.st['boot_sound_mode'] = 'jingle'
            self.st['boot_sound_jingle_v1'] = True
            save_settings(self.st)
        self._dir_cache = {}
        self._s = dict(hasGame=False, gameName='', maker='', badge='', known=False, icon='', meta='',
                       note='Selecciona un juego de 3DS para comenzar. El programa leerá su título e icono y te permitirá agregar actualizaciones, DLC o mods.', releaseText='',
                       updateText='Ninguno', hasUpdate=False, dlcText='Ninguno', hasDlc=False, modText='Ninguno', hasMod=False, artText=NO_ART, hasArt=False, artUrl='', iconText=NO_ART, hasIconArt=False, iconArtUrl='', tileUrl='', bezelText=NO_BEZEL, hasBezel=False, padArtText=NO_PAD_ART, hasPadArt=False, padArtUrl='', templateUrl=QUrl.fromLocalFile(os.path.join(pipeline.ROOT, 'phase0', 'title_code', 'meta', 'nintendo_3ds_template.png')).toString(), gameSoundText=NO_GAME_SOUND, hasGameSound=False, bootSoundMode=self.st.get('boot_sound_mode', 'jingle'), outputFormat=self.st.get('output_format', 'wup'), saveText=NO_SAVE, hasSave=False, isMk7=False, isMarioKart7=False, ctgp7Enabled=False, ctgp7Valid=False, ctgp7Summary='', ctgp7Path='', mk7Online=bool(self.ONLINE_PLAY_AVAILABLE and self.st.get('mk7_pretendo_online', False)), mk7NeedUpdate=False, onlinePlayAvailable=self.ONLINE_PLAY_AVAILABLE, artKeySet=bool(self.st.get('sgdb_key')), soundSet=os.path.isfile(BOOT_SOUND) or os.path.isfile(os.path.join(pipeline.ROOT, 'phase0', 'title_code', 'meta', 'bootSound.btsnd')), soundCustom=os.path.isfile(BOOT_SOUND), artStyle=self.st.get('art_style', 'console'), perfMode=self.st.get('perf_mode', 'balanced'), perfJobs=max(2, (os.cpu_count() or 4) - 2), perfMaxJobs=(os.cpu_count() or 4), isMac=(sys.platform == 'darwin'), library=[], keysOk=False, keysNeeded=False, keysText='', otpOk=False,
                       otpText='', sysOk=False, sysText='', target=self.st.get('target', 'card'), destText='', cards=[], building=False, view='form', stages=[],
                       stage=-1, failed=False, progress=0.0, detail='', log='', resultText='', where='', dialog=None, version=VERSION,
                       rootOk=bool(pipeline.ROOT) and os.path.isfile(os.path.join(pipeline.ROOT, 'tools', 'win', 'build3ds.py')),
                       games=[],
                       others=[],
                       compatItems=init_items,
                       compatWiiuCount=len(self._compat_wiiu),
                       compatCemuCount=len(self._compat_cemu),
                       compatLimitedCount=len(self._compat_limited),
                       compatTotalCount=len(self._compat_all),
                       compatMatchCount=init_match,
                       compatHasMore=init_more,
                       compatSyncing=False,
                       compatSyncStatus='',
                       qrAndroidUrl=QUrl.fromLocalFile(os.path.join(HERE, 'qr_android_apk.png')).toString(),
                       androidApkUrl=transfer_tools.ANDROID_APK_URL,
                       ttLatestVersion=transfer_tools.DEFAULT_TT_VERSION,
                       ttSourceDir=self.st.get('folder') or default_builds_dir(),
                       ttPackages=[], ttUsingTempDir=False,
                       ttServerRunning=False, ttLocalIp='...', ttServerPort=transfer_tools.TCP_PORT,
                       ttClients=0, ttSpeedText='0 MB/s', ttCurrentPkg='',
                       ttDrives=[], ttSelectedUsb='', ttSelectedSd='',
                       ttAndroidDevices=[], ttSelectedAndroidId='', ttManualAndroidDir='',
                       ttAndroidWifiRunning=False, ttAndroidWifiUrl='', ttAndroidWifiQrUrl='',
                       ttBusy=False, ttProgress=0.0, ttStatusText='', ttDoneText='', ttErrorText='', ttWuhbOnly=False,
                       ttSdInstalling=False, ttSdInstallMsg='',
                       faq=faq, themeMode=theme_mode if theme_mode in ('system', 'light', 'dark') else 'system', dark=True,
                       updateState='', updateTitle='', updateNotes='', updateProgress=0, updateMessage='', releaseTag=updater.own_tag(),
                       updateSetAside=False,
                       uiLangPref=ui_lang_pref, uiLang=ui_lang, tr=i18n.STRINGS[ui_lang], languages=i18n.LANGUAGE_META,
                       gamesDir=games_dir, gamesDirItems=[], gamesDirScanning=False, gamesDirOpen=False,
                       queueItems=[], queueRunning=False, queueCount=0, hasWaitingQueue=False, editingQueueIndex=-1, editingQueueName='', hasRomIcon=False, iconFromRom=False, cacheSizeText='...',
                       newLogoUrl=QUrl.fromLocalFile(os.path.join(HERE, 'logo_emblem.png')).toString(),
                       sourceUrl=credits.SOURCE, originalUrl=credits.ORIGINAL,
                       boot9Ok=False, seeddbOk=False, gameTitleId='', gameRegion='',
                       reportOpen=False, reportBusy=False, reportStatus='', reportOk=False,
                       separateMod=False, vanillaSave=False,
                       hdPackAvailable=False, hdPackEnabled=False, hdPackPath='', hdPackInfo='',
                       lanMultiplayer=False, lanPluginBusy=False,
                       workDirPath='', workDirStats='',
                       gbOpen=False, gbBusy=False, gbStatus='', gbMore=False, gbItems=[])
        self._s['templateUrl'] = QUrl.fromLocalFile(os.path.join(pipeline.ROOT, 'phase0', 'title_code', 'meta', 'nintendo_3ds_template_clean.png')).toString()
        self._s['logoUrl'] = QUrl.fromLocalFile(os.path.join(pipeline.ROOT, 'phase0', 'title_code', 'meta', 'nintendo_3ds_logo.png')).toString()
        self._s['perfJobs'] = self._perf_jobs()
        if self.st.get('work_dir') and os.path.isdir(self.st['work_dir']):
            os.environ['THREEDII_WORK'] = self.st['work_dir']
        self._s['workDirPath'] = self._active_work_dir()
        self.release, self.update_job, self.check_job, self.update_stop, self.shown, self.ask_again = None, None, None, threading.Event(), False, False
        self.set(updateSetAside=self.set_aside(updater.failed_tags()))
        ready = updater.activated()  # a version downloaded before (Later, or a start with Shift held) is ready without a check
        if updater.tag_key(self._s['releaseTag']) and updater.tag_key(ready) and updater.tag_key(ready) > updater.tag_key(self._s['releaseTag']):
            self.set(updateState='ready', updateTitle=ready)
        self.updateEvent.connect(self.update_event)
        self.auto_check = QTimer(self, singleShot=True, interval=2500)  # runs in background shortly after startup without slowing launch
        self.auto_check.timeout.connect(lambda: self.check_update(False))
        if hasattr(QGuiApplication.styleHints(), 'colorSchemeChanged'):
            QGuiApplication.styleHints().colorSchemeChanged.connect(self.apply_theme)  # "system" follows Windows switching while the window is open
        self.apply_theme()
        self.coverReady.connect(self.cover_ready)
        self.releaseReady.connect(self.release_ready)
        self.keyRefused.connect(self.key_refused)
        self.gamesDirReady.connect(self._on_games_dir_ready)
        self.ttEvent.connect(self._on_tt_event)
        self.queueCoverReady.connect(self._on_queue_cover_ready)
        self.gamesDirCoverReady.connect(self._on_games_dir_cover_ready)
        self.reportDone.connect(self._on_report_done)
        self.gbResults.connect(self._on_gb_results)
        self.gbDownloadDone.connect(self._on_gb_download_done)
        self.gbProgress.connect(self._on_gb_progress)
        self.lanPluginDone.connect(self._on_lan_plugin_done)
        self._gb_game_id = None
        self._gb_page = 1
        self._gb_query = ''
        self._tt_server = None
        self._tt_android_http = None
        self._tt_temp_dir = ''
        self._tt_cancel = threading.Event()
        self._tt_timer = QTimer(self, interval=800)
        self._tt_timer.timeout.connect(self._poll_tt_server)
        self._dir_watcher = QFileSystemWatcher(self)
        self._dir_watcher.directoryChanged.connect(self._on_games_dir_fs_change)
        self._dir_debounce = QTimer(self, singleShot=True, interval=650)
        self._dir_debounce.timeout.connect(self._scan_games_dir_async)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.poll)
        # Fast startup: defer disk/SD/library scans until right after the window paints its first frame
        QTimer.singleShot(35, self._deferred_startup)

    def _deferred_startup(self):
        self.refresh_library()
        self.refresh_cards()
        self.refresh_files()
        if self._s['gamesDir']:
            self._setup_games_dir_watcher(self._s['gamesDir'])
            self._scan_games_dir_async()
        # Load compatibility catalog & local IP right after window is visible
        QTimer.singleShot(60, self._deferred_compat_and_net)
        threading.Thread(target=self._bg_startup_housekeeping, daemon=True).start()

    def _bg_startup_housekeeping(self):
        # Clean leftover builder_work temp files silently in background (never touches Recycle Bin or caches)
        if not self._s.get('building'):
            self._silent_clean_temp(background=False)
        self._scan_cache_size()
        self._refresh_work_stats()

    def _deferred_compat_and_net(self):
        # Load cached OTA compatibility list immediately if available (no network wait)
        cached = compat_sync.load_cached_feed(os.path.dirname(settings_file()))
        if cached:
            self._compat_raw = cached['compat']
            i18n.set_live_compat_notes(cached.get('i18n'))
        if not self._catalog_raw:
            try:
                with open(os.path.join(HERE, 'catalog_3ds.json'), encoding='utf-8') as f:
                    self._catalog_raw = json.load(f)
            except (OSError, ValueError):
                self._catalog_raw = []
        ui_lang = self._s.get('uiLang', 'es')
        self._compat_wiiu, self._compat_cemu, self._compat_limited, self._compat_all = self._build_compat_data(ui_lang)
        items, match, more = self._slice_compat()
        self.set(
            compatItems=items,
            compatWiiuCount=len(self._compat_wiiu),
            compatCemuCount=len(self._compat_cemu),
            compatLimitedCount=len(self._compat_limited),
            compatTotalCount=len(self._compat_all),
            compatMatchCount=match,
            compatHasMore=more,
            ttLocalIp=transfer_tools.get_local_ip(),
        )
        # Silent background OTA check via ETag (0 ms startup impact)
        threading.Thread(target=self._sync_compat_worker, args=(False,), daemon=True).start()

    def _apply_compat_feed_ui(self, status: str, feed: dict | None, updated_at: str, manual: bool):
        lang = self._s.get('uiLang', 'es')
        tr = i18n.STRINGS.get(lang, i18n.STRINGS['en'])
        if status == 'updated' and feed:
            self._compat_raw = feed['compat']
            i18n.set_live_compat_notes(feed.get('i18n'))
            self._compat_wiiu, self._compat_cemu, self._compat_limited, self._compat_all = self._build_compat_data(lang)
            items, match, more = self._slice_compat()
            self.set(
                compatItems=items,
                compatWiiuCount=len(self._compat_wiiu),
                compatCemuCount=len(self._compat_cemu),
                compatLimitedCount=len(self._compat_limited),
                compatTotalCount=len(self._compat_all),
                compatMatchCount=match,
                compatHasMore=more,
                compatSyncing=False,
                compatSyncStatus=tr['compat_sync_ok'].format(date=updated_at or '—'),
            )
            if self.game:
                self._refresh_current_game_compat()
        elif status == 'unchanged':
            msg = tr['compat_sync_uptodate'].format(date=updated_at or '—') if (manual or updated_at) else ''
            self.set(compatSyncing=False, compatSyncStatus=msg)
        else:
            self.set(compatSyncing=False, compatSyncStatus=(tr['compat_sync_err'] if manual else self._s.get('compatSyncStatus', '')))

    def _refresh_current_game_compat(self):
        d = self.game
        if not d:
            return
        tid = f'{d.title_id:016X}'
        wiiu_entry = self._compat_raw.get('_wiiu', {}).get(tid)
        top_entry = self._compat_raw.get(tid) if isinstance(self._compat_raw.get(tid), dict) else None
        entry = top_entry or wiiu_entry
        if entry:
            st = entry.get('status', '')
            known = st in ('Plays', 'Complete')
            badge = 'Jugable en Wii U' if known else ('Limitado' if st == 'Limited' else 'Sin probar')
            self.set(known=known, badge=badge)

    def _sync_compat_worker(self, manual: bool):
        status, feed, updated_at = compat_sync.fetch_live_feed(os.path.dirname(settings_file()), force=manual)
        QTimer.singleShot(0, lambda: self._apply_compat_feed_ui(status, feed, updated_at, manual))

    @Slot()
    def refreshCompatList(self):
        if self._s.get('compatSyncing'):
            return
        self.set(compatSyncing=True)
        threading.Thread(target=self._sync_compat_worker, args=(True,), daemon=True).start()

    def _scan_cache_size(self):
        work = os.environ.get('THREEDII_WORK') or pipeline.WORK
        total = 0
        for sub in ('build_win_builder', 'objcache', 'gencache'):
            p = os.path.join(work, sub)
            if os.path.isdir(p):
                for r, _, fs in os.walk(p):
                    for fn in fs:
                        try:
                            total += os.path.getsize(os.path.join(r, fn))
                        except OSError:
                            pass
        txt = f'{total / (1024**3):.2f} GB' if total >= 1024**3 else f'{total / (1024**2):.0f} MB'
        QTimer.singleShot(0, lambda: self.set(cacheSizeText=txt))

    def _thumb_for_code(self, code, cdir, creg=''):
        if not code or len(code) != 4:
            return ''
        local = os.path.join(cdir, code + '.jpg')
        if os.path.isfile(local):
            return QUrl.fromLocalFile(local).toString()
        reg = creg or {'E': 'US', 'A': 'US', 'P': 'EN', 'U': 'EN', 'Z': 'EN', 'J': 'JA', 'F': 'FR', 'D': 'DE', 'S': 'ES', 'I': 'IT', 'K': 'KO', 'W': 'ZH'}.get(code[3], 'US')
        return f'https://art.gametdb.com/3ds/cover/{reg}/{code}.jpg'

    def _build_compat_data(self, lang):
        compat = self._compat_raw
        catalog = self._catalog_raw
        cdir = covers_folder()
        # Verified 4-letter GameTDB codes + exact cover regions from 3dstdb.zip
        pid_codes = {
            '0004000000030100': ('AKDE', 'US'), '0004000000030800': ('AMKE', 'US'), '0004000000032D00': ('ASSE', 'US'),
            '0004000000033500': ('AQEE', 'US'), '0004000000033600': ('AQEP', 'EN'), '0004000000048500': ('AMJE', 'US'),
            '0004000000054000': ('AREE', 'US'), '0004000000055F00': ('AGGE', 'US'), '0004000000062300': ('ASNE', 'US'),
            '0004000000076500': ('AGGP', 'EN'), '000400000007AE00': ('ABEE', 'US'), '0004000000086300': ('EGDE', 'US'),
            '0004000000086400': ('EGDP', 'EN'), '000400000008C300': ('EC6E', 'US'), '00040000000A5E00': ('AG5E', 'US'),
            '00040000000A8500': ('AKKE', 'US'), '00040000000C8C00': ('ARVE', 'US'), '00040000000D5A00': ('AYME', 'US'),
            '00040000000EC300': ('BZLE', 'US'), '00040000000F2F00': ('AL6E', 'US'), '00040000000F8100': ('ATSE', 'US'),
            '000400000010BF00': ('BALE', 'US'), '0004000000123400': ('AQQE', 'US'), '0004000000125500': ('AJRE', 'US'),
            '0004000000132700': ('AYNE', 'US'), '0004000000137E00': ('ABEE', 'US'), '0004000000138F00': ('BHDE', 'US'),
            '0004000000148900': ('BRXP', 'EN'), '0004000000154500': ('JCPE', 'US'), '0004000000183600': ('AT3A', 'US'),
            '0004000000186700': ('JHXA', 'US'), '000400000018A400': ('BPJE', 'US'), '000400000018F200': ('BQ8E', 'US'),
            '0004000000191600': ('KCAE', 'US'), '000400000019BD00': ('BAAE', 'US'), '00040000001AFA00': ('KCKE', 'US'),
            '00040000001B4E00': ('ADQE', 'US'), '00040000001B5000': ('A2AE', 'US'), '00040000001B5100': ('A2BE', 'US'),
            '00040000001B8F00': ('BRME', 'US'), '00040000001BB200': ('A9AE', 'US'), '00040000001C2000': ('AJ8E', 'US'),
            '00040000001C4E00': ('BHRE', 'US'), '00040000001CB100': ('BZPE', 'US'), '00040000001D1400': ('A3RE', 'US'),
            '00040000001D1C00': ('AWXE', 'US'), '00040000001D1E00': ('BE4E', 'US'), '00040000001D6800': ('ALZE', 'US'),
            '00040000001D7100': ('AQ2E', 'US'), '000400000F700200': ('CAFE', 'US'),
            # v2.3.0 expanded Wii U / community-tested GameTDB codes
            '0004000000030D00': ('ADBE', 'US'), '0004000000031C00': ('AWAE', 'US'), '0004000000032400': ('ASDE', 'US'),
            '0004000000035800': ('ARRE', 'US'), '0004000000036300': ('APGE', 'US'), '0004000000036400': ('ARYE', 'US'),
            '0004000000036900': ('AFRE', 'US'), '0004000000038800': ('AMTE', 'US'), '0004000000043800': ('ATLE', 'US'),
            '0004000000043900': ('ACNE', 'US'), '0004000000044500': ('ASGE', 'US'), '0004000000051400': ('ANSE', 'US'),
            '0004000000053700': ('ALTJ', 'JA'), '0004000000057100': ('ASZE', 'US'), '0004000000057600': ('ARME', 'US'),
            '000400000005D700': ('AABE', 'US'), '0004000000061200': ('ANKE', 'US'), '0004000000071D00': ('AFVJ', 'JA'),
            '0004000000078A00': ('AS6J', 'JA'), '000400000007C700': ('AGAE', 'US'), '0004000000081E00': ('AMGE', 'US'),
            '000400000008C400': ('EC6P', 'EN'), '0004000000096600': ('ACFE', 'US'), '00040000000A0500': ('AFEE', 'US'),
            '00040000000A2D00': ('AECE', 'US'), '00040000000AD500': ('AA8E', 'US'), '00040000000AEB00': ('AKGE', 'US'),
            '00040000000B0100': ('AWTE', 'US'), '00040000000C6400': ('AXXE', 'US'), '00040000000C6600': ('JKZE', 'US'),
            '00040000000CCE00': ('AYTE', 'US'), '00040000000CF400': ('AYWE', 'US'), '00040000000D0900': ('BPCE', 'US'),
            '00040000000E7F00': ('BSFE', 'US'), '00040000000EC400': ('BZLP', 'EN'), '00040000000EDF00': ('AXCE', 'US'),
            '00040000000F0D00': ('AEGE', 'US'), '00040000000F1400': ('AGKE', 'US'), '00040000000F2400': ('ANXE', 'US'),
            '00040000000F5600': ('JZPE', 'US'), '000400000010C000': ('BALP', 'EN'), '0004000000111B00': ('ATAE', 'US'),
            '0004000000112600': ('BR3E', 'US'), '000400000011B700': ('BLHE', 'US'), '000400000011C400': ('ECRE', 'US'),
            '000400000011C500': ('ECLE', 'US'), '0004000000126D00': ('AVTE', 'US'), '0004000000127500': ('BSYE', 'US'),
            '000400000012EC00': ('BTLE', 'US'), '000400000012EE00': ('BCUE', 'US'), '0004000000132000': ('BFRE', 'US'),
            '0004000000132500': ('AY6E', 'US'), '0004000000134A00': ('BLDE', 'US'), '0004000000137700': ('AZGE', 'US'),
            '0004000000149100': ('AGFE', 'US'), '0004000000154800': ('BPNE', 'US'), '0004000000159500': ('ADXE', 'US'),
            '000400000015A300': ('AC3E', 'US'), '000400000015D800': ('KFLE', 'US'), '0004000000160C00': ('BX2E', 'US'),
            '0004000000161300': ('BS6E', 'US'), '0004000000167800': ('AYWP', 'EN'), '0004000000169800': ('AGPE', 'US'),
            '000400000016CD00': ('BDVE', 'US'), '000400000016E300': ('BCAE', 'US'), '000400000016ED00': ('BCEE', 'US'),
            '0004000000174400': ('BPXE', 'US'), '0004000000176F00': ('EA3E', 'US'), '000400000017A400': ('BFZE', 'US'),
            '000400000017B200': ('BZEE', 'US'), '000400000017EA00': ('BZHE', 'US'), '0004000000187E00': ('BBPE', 'US'),
            '0004000000188C00': ('AUNE', 'US'), '000400000018AB00': ('KDDE', 'US'), '000400000018EF00': ('AD7E', 'US'),
            '000400000018FF00': ('KD8E', 'US'), '0004000000192000': ('BRWE', 'US'), '0004000000194200': ('BCPE', 'US'),
            '0004000000199200': ('BTZJ', 'JA'), '00040000001A0500': ('AJHP', 'EN'), '00040000001A1D00': ('BF6E', 'US'),
            '00040000001A4100': ('AJNE', 'US'), '00040000001A5600': ('BG8E', 'US'), '00040000001AF800': ('BRCE', 'US'),
            '00040000001B2900': ('BYSE', 'US'), '00040000001B4000': ('AJJE', 'US'), '00040000001B8700': ('BD3E', 'US'),
            '00040000001BCA00': ('AY3E', 'US'), '00040000001BFB00': ('A9AP', 'EN'), '00040000001C1C00': ('AFWE', 'US'),
            '00040000001C7700': ('J2VE', 'US'), '00040000001D1900': ('BGNE', 'US'), '00040000001D4000': ('BLME', 'US'),
            '0004000000934200': ('AC7E', 'US'),
            '00040000001AA900': ('BDLE', 'US'), '00040000000D6B00': ('AZEE', 'US'), '0004000000055400': ('AR5E', 'US'),
        }
        name_to_code = {covers.plain(c['name']): (c['code'], c.get('creg', 'US')) for c in catalog if c.get('name') and c.get('code')}

        def resolve_code(pid, name):
            return pid_codes.get(pid) or name_to_code.get(covers.plain(name or ''), ('', ''))

        def make_item(pid, code, creg, name, ed, status, note, platform):
            return dict(
                id=pid, code=code, name=name, edition=ed, status=status, note=note,
                thumb=self._thumb_for_code(code, cdir, creg),
                thumbFallback=(f'https://art.gametdb.com/3ds/cover/US/{code}.jpg' if code and creg != 'US' else ''),
                platform=platform,
                _q=f'{name} {pid} {code} {ed} {note}'.lower(),
            )

        top_profiles = {k: v for k, v in compat.items() if not k.startswith('_') and isinstance(v, dict)}
        wiiu_extra = compat.get('_wiiu', {}) if isinstance(compat.get('_wiiu'), dict) else {}
        cemu_raw = compat.get('_cemu', {})

        used_fams = set()
        used_names = set()
        wiiu_pids = set()
        wiiu_list = []

        def add_wiiu(pid, g):
            if pid in wiiu_pids:
                return
            wiiu_pids.add(pid)
            nm = g.get('name', '')
            code, creg = resolve_code(pid, nm)
            if code:
                used_fams.add(code[:3])
            if nm:
                used_names.add(covers.plain(nm))
            wiiu_list.append(make_item(
                pid, code, creg, nm,
                i18n.localize_edition(g.get('edition', ''), lang),
                g.get('status', 'Plays'),
                i18n.localize_compat_note('wiiu', pid, g.get('note', ''), lang),
                'wiiu',
            ))

        for pid, g in top_profiles.items():
            if g.get('status') in ('Plays', 'Complete'):
                add_wiiu(pid, g)
        wiiu_limited = []
        wiiu_limited_pids = set()
        for pid, g in wiiu_extra.items():
            if not isinstance(g, dict):
                continue
            st = g.get('status', 'Plays')
            if st in ('Plays', 'Complete'):
                add_wiiu(pid, g)
            elif st == 'Limited' and pid not in wiiu_pids:
                wiiu_limited_pids.add(pid)
                nm = g.get('name', '')
                code, creg = resolve_code(pid, nm)
                if code:
                    used_fams.add(code[:3])
                if nm:
                    used_names.add(covers.plain(nm))
                wiiu_limited.append(make_item(
                    pid, code, creg, nm,
                    i18n.localize_edition(g.get('edition', ''), lang),
                    'Limited',
                    i18n.localize_compat_note('wiiu', pid, g.get('note', ''), lang),
                    'wiiu',
                ))
        wiiu_list.sort(key=lambda x: (x['name'].lower(), x['edition'].lower()))
        wiiu_limited.sort(key=lambda x: (x['name'].lower(), x['edition'].lower()))

        cemu_list = []
        if isinstance(cemu_raw, dict):
            for pid, g in cemu_raw.items():
                if not isinstance(g, dict):
                    continue
                base = top_profiles.get(pid) or wiiu_extra.get(pid) or {}
                nm = g.get('name') or base.get('name', pid)
                code, creg = resolve_code(pid, nm)
                if code:
                    used_fams.add(code[:3])
                if nm:
                    used_names.add(covers.plain(nm))
                cemu_list.append(make_item(
                    pid, code, creg, nm,
                    i18n.localize_edition(g.get('edition') or base.get('edition', ''), lang),
                    g.get('status', 'Plays'),
                    i18n.localize_compat_note('cemu', pid, g.get('note', ''), lang),
                    'cemu',
                ))
            cemu_list.sort(key=lambda x: (x['name'].lower(), x['edition'].lower()))

        cat_note = i18n.STRINGS[lang]['compat_catalog_note']
        # Never duplicate games already verified on Wii U inside Unverified/Limited
        limited_list = list(wiiu_limited) + [g for g in cemu_list if g['status'] == 'Limited' and g['id'] not in wiiu_pids and g['id'] not in wiiu_limited_pids]
        seen_cat = set()
        for item in catalog:
            code = item.get('code', '')
            nm = item.get('name', '')
            pnm = covers.plain(nm)
            if (code and code[:3] in used_fams) or (pnm and pnm in used_names):
                continue
            dedup_key = (code[:3] if code else pnm)
            if dedup_key in seen_cat:
                continue
            seen_cat.add(dedup_key)
            yr = item.get('year', '')
            ed = i18n.localize_edition(item.get('edition', ''), lang)
            ed_txt = f'{ed} · {yr}' if ed and yr else (ed or yr)
            limited_list.append(make_item(
                code, code, item.get('creg', 'US'), nm,
                ed_txt, 'Limited', cat_note, 'catalog',
            ))
        all_list = wiiu_list + [g for g in cemu_list if g['id'] not in wiiu_pids and g['id'] not in wiiu_limited_pids] + wiiu_limited + [g for g in limited_list if g['platform'] == 'catalog']
        return wiiu_list, cemu_list, limited_list, all_list

    def _slice_compat(self):
        tab = self._compat_tab
        src = (self._compat_wiiu if tab == 'wiiu'
               else self._compat_cemu if tab == 'cemu'
               else self._compat_limited if tab == 'limited'
               else self._compat_all)
        q = self._compat_query.strip().lower()
        if q:
            matched = [g for g in src if q in g['_q']]
        else:
            matched = src
        total = len(matched)
        lim = self._compat_limit
        # Strip internal _q before sending slice to QML
        page = [{k: v for k, v in g.items() if k != '_q'} for g in matched[:lim]]
        return page, total, total > lim

    def _emit_compat_slice(self):
        page, total, more = self._slice_compat()
        self.set(
            compatItems=page,
            compatWiiuCount=len(self._compat_wiiu),
            compatCemuCount=len(self._compat_cemu),
            compatLimitedCount=len(self._compat_limited),
            compatTotalCount=len(self._compat_all),
            compatMatchCount=total,
            compatHasMore=more,
        )

    @Slot(str, str)
    def setCompatFilter(self, tab, query):
        self._compat_tab = tab if tab in ('wiiu', 'cemu', 'limited', 'all') else 'wiiu'
        self._compat_query = query or ''
        self._compat_limit = 60
        self._emit_compat_slice()

    @Slot()
    def loadMoreCompat(self):
        if self._s.get('compatHasMore'):
            self._compat_limit += 60
            self._emit_compat_slice()

    @Slot(str)
    def setUiLanguage(self, pref):
        if pref not in ('auto',) + i18n.SUPPORTED_LANGS:
            pref = 'auto'
        self.st['ui_lang'] = pref
        save_settings(self.st)
        lang = i18n.resolve_language(pref)
        self._compat_wiiu, self._compat_cemu, self._compat_limited, self._compat_all = self._build_compat_data(lang)
        page, total, more = self._slice_compat()
        self.set(uiLangPref=pref, uiLang=lang, tr=i18n.STRINGS[lang],
                 faq=i18n.FAQ.get(lang, i18n.FAQ['en']),
                 compatItems=page,
                 compatWiiuCount=len(self._compat_wiiu),
                 compatCemuCount=len(self._compat_cemu),
                 compatLimitedCount=len(self._compat_limited),
                 compatTotalCount=len(self._compat_all),
                 compatMatchCount=total,
                 compatHasMore=more)
        if self.game:
            tid_hex = f'{self.game.title_id:016x}'
            ov = self.st.get('metadata', {}).get(tid_hex, {})
            nm, pub = self.game.pick_name_for_lang(lang)
            if not ov.get('name') and nm:
                self.set(gameName=nm)
            if not ov.get('publisher') and pub:
                self.set(maker=pub)
            threading.Thread(target=self.fetch_release, args=(self.game,), daemon=True).start()

    # ---- Games Directory (indexed folder + real-time watcher + multi-select queue)
    def _setup_games_dir_watcher(self, folder):
        watched = self._dir_watcher.directories()
        if watched:
            self._dir_watcher.removePaths(watched)
        if not folder or not os.path.isdir(folder):
            return
        paths = [folder]
        try:
            with os.scandir(folder) as it:
                for entry in it:
                    if entry.is_dir(follow_symlinks=False):
                        paths.append(entry.path)
                        if len(paths) >= 65:
                            break
        except OSError:
            pass
        self._dir_watcher.addPaths(paths)

    def _on_games_dir_fs_change(self, _path):
        folder = self._s.get('gamesDir', '')
        if folder and os.path.isdir(folder):
            self._setup_games_dir_watcher(folder)
            self._dir_debounce.start()
        else:
            self.set(gamesDirItems=[], gamesDirScanning=False)

    def _pick_games_directory(self, open_modal=False):
        tr = self._s['tr']
        title = tr.get('dir_pick_title', 'Seleccionar carpeta de juegos 3DS')
        start = self._s.get('gamesDir') or os.path.expanduser('~')
        p = QFileDialog.getExistingDirectory(None, title, start)
        if not p or not os.path.isdir(p):
            return False
        self.st['games_dir'] = p
        save_settings(self.st)
        self._dir_cache.clear()
        self.set(gamesDir=p, gamesDirItems=[], gamesDirOpen=bool(open_modal))
        self._setup_games_dir_watcher(p)
        self._scan_games_dir_async()
        return True

    @Slot()
    def openGamesDirectory(self):
        folder = self._s.get('gamesDir', '')
        if not folder or not os.path.isdir(folder):
            self._pick_games_directory(open_modal=True)
            return
        self.set(gamesDirOpen=True)
        if not self._s['gamesDirItems'] and not self._s['gamesDirScanning']:
            self._scan_games_dir_async()

    @Slot()
    def closeGamesDirectory(self):
        self.set(gamesDirOpen=False)

    @Slot()
    def changeGamesDirectory(self):
        self._pick_games_directory(open_modal=True)

    @Slot()
    def chooseGamesDirectoryFromSettings(self):
        self._pick_games_directory(open_modal=False)

    @Slot()
    def clearGamesDirectory(self):
        self.st['games_dir'] = ''
        save_settings(self.st)
        self._dir_cache.clear()
        self._setup_games_dir_watcher('')
        self.set(gamesDir='', gamesDirItems=[], gamesDirScanning=False, gamesDirOpen=False)

    @Slot()
    def refreshGamesDirectory(self):
        folder = self._s.get('gamesDir', '')
        if not folder or not os.path.isdir(folder):
            self.set(gamesDirItems=[], gamesDirScanning=False)
            return
        self._setup_games_dir_watcher(folder)
        self._scan_games_dir_async()

    def _scan_games_dir_async(self):
        folder = self._s.get('gamesDir', '')
        if not folder or not os.path.isdir(folder):
            self.set(gamesDirItems=[], gamesDirScanning=False)
            return
        self._dir_scan_gen += 1
        gen = self._dir_scan_gen
        self.set(gamesDirScanning=True)
        keys_dir = self.st.get('keys', '')
        have_keys = decrypt.have_keys(keys_dir)
        covers_dir = covers_folder()
        saved_meta = dict(self.st.get('metadata', {}))
        saved_icons = dict(self.st.get('icon_art', {}))
        saved_art = dict(self.st.get('art', {}))

        def worker():
            found_files = []
            try:
                base_depth = folder.rstrip(os.sep).count(os.sep)
                for root, dirs, files in os.walk(folder):
                    depth = root.rstrip(os.sep).count(os.sep) - base_depth
                    if depth >= 2:
                        dirs[:] = []
                    for fn in files:
                        if fn.lower().endswith(DUMP_EXTS):
                            found_files.append(os.path.join(root, fn))
            except OSError:
                pass

            items = []
            new_cache = {}
            for path in found_files:
                try:
                    st = os.stat(path)
                except OSError:
                    continue
                ckey = (path, st.st_mtime_ns, st.st_size)
                cached = self._dir_cache.get(ckey)
                if cached is not None:
                    new_cache[ckey] = cached
                    if cached.get('_include', True):
                        items.append(cached['item'])
                    continue

                ext = os.path.splitext(path)[1].upper().lstrip('.')
                sz = st.st_size
                size_txt = f'{sz / (1024**3):.2f} GB' if sz >= 1024**3 else f'{sz / (1024**2):.0f} MB'
                filename = os.path.basename(path)
                fallback_name = os.path.splitext(filename)[0]
                item = dict(
                    path=path, filename=filename, name=fallback_name,
                    product='', titleId='', ext=ext, sizeText=size_txt,
                    icon='', cover='', encrypted=False, known=False, status='',
                )
                include = True
                try:
                    d = dumps.Dump(path)
                    if d.kind not in ('game', 'demo'):
                        include = False
                    else:
                        tid_hex = f'{d.title_id:016x}'
                        enc = d.encrypted()
                        item['product'] = d.product or ''
                        item['titleId'] = f'{d.title_id:016X}'
                        item['encrypted'] = enc
                        if not enc or have_keys:
                            try:
                                decrypt.use_keys(keys_dir)
                                d.read_names()
                            except Exception:
                                pass
                        info = pipeline.profile_for(d) or pipeline.derived(d)
                        ov = saved_meta.get(tid_hex, {})
                        item['name'] = ov.get('name') or d.name or info.get('name') or fallback_name
                        item['known'] = info.get('status') in ('Plays', 'Complete')
                        item['status'] = info.get('status', '')
                        if d.icon:
                            item['icon'] = icon_url(d.icon)
                        art_p = (saved_icons.get(tid_hex) or saved_art.get(tid_hex)
                                 or os.path.join(covers_dir, (covers.game_code(d.product) or '-') + '.jpg'))
                        if art_p and os.path.isfile(art_p):
                            item['cover'] = QUrl.fromLocalFile(art_p).toString()
                except Exception:
                    pass
                entry = dict(_include=include, item=item)
                new_cache[ckey] = entry
                if include:
                    items.append(item)

            items.sort(key=lambda x: x['name'].lower())
            self._dir_cache = new_cache
            self.gamesDirReady.emit(gen, items)
            missing_cov = [(it['path'], it['product']) for it in items if not it.get('cover') and it.get('product')]
            if missing_cov:
                threading.Thread(target=self._fetch_games_dir_covers, args=(gen, missing_cov, covers_dir), daemon=True).start()

        threading.Thread(target=worker, daemon=True).start()

    def _fetch_games_dir_covers(self, gen, missing_cov, covers_dir):
        from concurrent.futures import ThreadPoolExecutor
        def one(pair):
            path, product = pair
            if gen != self._dir_scan_gen:
                return
            try:
                p = covers.cover(product, covers_dir)
                if p and os.path.isfile(p):
                    clean = strip_3ds_box_banner(p)
                    url = QUrl.fromLocalFile(clean if clean and os.path.isfile(clean) else p).toString()
                    self.gamesDirCoverReady.emit(path, url)
            except Exception:
                pass
        with ThreadPoolExecutor(max_workers=4) as ex:
            list(ex.map(one, missing_cov))

    @Slot(str, str)
    def _on_games_dir_cover_ready(self, path, cover_url):
        items = list(self._s.get('gamesDirItems', []))
        changed = False
        for i, it in enumerate(items):
            if it.get('path') == path and not it.get('cover'):
                updated = dict(it)
                updated['cover'] = cover_url
                items[i] = updated
                changed = True
                # Also update cache so rescans keep the cover immediately
                for cval in self._dir_cache.values():
                    if cval.get('item', {}).get('path') == path:
                        cval['item']['cover'] = cover_url
                break
        if changed:
            self.set(gamesDirItems=items)

    @Slot(int, list)
    def _on_games_dir_ready(self, gen, items):
        if gen != self._dir_scan_gen:
            return
        self.set(gamesDirItems=items, gamesDirScanning=False)

    @Slot(str)
    def openFromDirectory(self, path):
        self.set(gamesDirOpen=False)
        if path and os.path.isfile(path):
            self.open_game(path, ask=True)

    @Slot('QVariantList')
    def addMultipleToQueue(self, paths):
        if not paths:
            return
        dest = self.st.get('card', '') if self._s['target'] == 'card' else self.st.get('folder', '')
        covers_dir = covers_folder()
        added = 0
        skipped = []
        need_covers = []
        for path in paths:
            if not path or not os.path.isfile(path):
                continue
            try:
                d = dumps.Dump(path)
                if d.kind not in ('game', 'demo'):
                    skipped.append(os.path.basename(path))
                    continue
                if d.encrypted() and not decrypt.have_keys(self.st['keys']):
                    skipped.append(os.path.basename(path))
                    continue
                decrypt.use_keys(self.st['keys'])
                d.read_names()
            except Exception:
                skipped.append(os.path.basename(path))
                continue

            tid_hex = f'{d.title_id:016x}'
            info = pipeline.profile_for(d) or pipeline.derived(d)
            known = info['status'] in ('Plays', 'Complete')
            ov = self.st.get('metadata', {}).get(tid_hex, {})
            shown_name = ov.get('name', info['name'])
            shown_maker = ov.get('publisher', d.publisher or '')
            badge = ('Completo en Wii U' if info['status'] == 'Complete' else 'Jugable en Wii U') if known else 'Sin probar'
            rom_hq = save_hq_rom_icon(d)
            saved_art = self.st.get('art', {}).get(tid_hex)
            saved_icon = self.st.get('icon_art', {}).get(tid_hex)
            art_p = saved_art if saved_art and os.path.isfile(saved_art) else None
            icon_p = saved_icon if saved_icon and os.path.isfile(saved_icon) else None
            if not art_p:
                cand_cover = os.path.join(covers_dir, (covers.game_code(d.product) or '-') + '.jpg')
                if os.path.isfile(cand_cover):
                    art_p = cand_cover
            need_covers.append((tid_hex, d.product or '', shown_name))
            eff_icon = icon_p or art_p or rom_hq
            icon_u = icon_url(d.icon) if d.icon else ''
            art_clean = strip_3ds_box_banner(eff_icon) if eff_icon and os.path.isfile(eff_icon) else ''
            thumb_u = QUrl.fromLocalFile(art_clean).toString() if art_clean and os.path.isfile(art_clean) else icon_u
            pad_art_p = self.st.get('pad_art', {}).get(tid_hex)
            pad_art_p = pad_art_p if pad_art_p and os.path.isfile(pad_art_p) else None
            sound_p = self.st.get('boot_sound', {}).get(tid_hex)
            sound_p = sound_p if sound_p and os.path.isfile(sound_p) else None
            save_p = self.st.get('save_in', {}).get(tid_hex)
            save_p = save_p if save_p and os.path.isdir(save_p) else None
            extras = []
            if save_p:
                extras.append('Save')
            self._queue_jobs.append(dict(
                tid_hex=tid_hex,
                product=d.product or '',
                name=shown_name,
                maker=shown_maker,
                badge=badge,
                releaseText='',
                icon=icon_u,
                thumb=thumb_u,
                rom_hq_icon=rom_hq,
                icon_from_rom=False,
                game_path=d.path,
                update_path=None,
                dlc_path=None,
                mod=None,
                mod_text='Ninguno',
                art=art_p,
                icon_art=eff_icon,
                raw_icon_art=icon_p,
                pad_art=pad_art_p,
                game_sound=sound_p,
                boot_sound_mode=self._s.get('bootSoundMode') or 'jingle',
                output_format=self._s.get('outputFormat') or 'wup',
                save_in=save_p,
                art_style=self._s['artStyle'],
                target=self._s['target'],
                dest=dest,
                mk7_online=False,
                extras=extras,
                status='waiting',
                progress=0.0,
                stageText='',
            ))
            added += 1
        if added:
            self._sync_queue_view()
            if need_covers:
                threading.Thread(target=self._fetch_queue_covers, args=(need_covers, covers_dir), daemon=True).start()
        self.set(gamesDirOpen=False)
        if skipped and not added:
            self.tell('No se pudieron añadir', 'Algunos volcados están cifrados sin claves o no son juegos válidos: ' + ', '.join(skipped[:3]), 'warn')

    def _fetch_queue_covers(self, items, covers_dir):
        from concurrent.futures import ThreadPoolExecutor
        ui_lang = self._s.get('uiLang', 'es')
        def one(entry):
            tid_hex, product, _name = entry
            cover_p = ''
            rel_txt = ''
            try:
                p = covers.cover(product, covers_dir)
                if p and os.path.isfile(p):
                    cover_p = p
            except Exception:
                pass
            try:
                rel_txt = covers.released(product, covers_dir, lang=ui_lang) or ''
            except Exception:
                pass
            if cover_p or rel_txt:
                self.queueCoverReady.emit(tid_hex, cover_p, rel_txt)
        with ThreadPoolExecutor(max_workers=4) as ex:
            list(ex.map(one, items))

    @Slot(str, str, str)
    def _on_queue_cover_ready(self, tid_hex, cover_path, release_text):
        has_cov = bool(cover_path and os.path.isfile(cover_path))
        art_clean = strip_3ds_box_banner(cover_path) if has_cov else ''
        thumb_u = QUrl.fromLocalFile(art_clean).toString() if art_clean and os.path.isfile(art_clean) else (QUrl.fromLocalFile(cover_path).toString() if has_cov else '')
        dirty = False
        for i, job in enumerate(self._queue_jobs):
            if job.get('tid_hex') == tid_hex:
                if has_cov and not job.get('art'):
                    job['art'] = cover_path
                    if not job.get('raw_icon_art'):
                        job['icon_art'] = cover_path
                    if not job.get('icon_from_rom'):
                        job['thumb'] = thumb_u
                    dirty = True
                if release_text and not job.get('releaseText'):
                    job['releaseText'] = release_text
                if i == self._editing_queue_idx and self.game and f'{self.game.title_id:016x}' == tid_hex:
                    if has_cov and not self.art:
                        self.set_art(cover_path, self.icon_art, remember=False)
                    if release_text and not self._s.get('releaseText'):
                        self.set(releaseText=release_text)
        if dirty:
            self._sync_queue_view()

    @Slot()
    def clearCache(self):
        if self._s['building']:
            return
        work = os.environ.get('THREEDII_WORK') or pipeline.WORK
        for sub in ('build_win_builder', 'objcache', 'gencache'):
            shutil.rmtree(os.path.join(work, sub), ignore_errors=True)
        self.set(cacheSizeText='0 MB')

    def _build_job_snapshot(self):
        dest = self.st.get('card', '') if self._s['target'] == 'card' else self.st.get('folder', '')
        extras = []
        if self.update:
            extras.append('Upd')
        if self.dlc:
            extras.append('DLC')
        if self.mod:
            extras.append('Mod')
        if self.save_in:
            extras.append('Save')
        if self.ONLINE_PLAY_AVAILABLE and self._s['isMk7'] and self._s['mk7Online']:
            extras.append('Online')
        eff_icon_art = self.rom_hq_icon if self._s['iconFromRom'] else (self.icon_art or self.art or self.rom_hq_icon)
        thumb_url = self._s['icon'] if self._s['iconFromRom'] else (self._s['iconArtUrl'] or self._s['artUrl'] or self._s['icon'])
        return dict(
            name=self._s['gameName'],
            maker=self._s['maker'],
            badge=self._s['badge'],
            releaseText=self._s['releaseText'],
            icon=self._s['icon'],
            thumb=thumb_url,
            rom_hq_icon=self.rom_hq_icon,
            icon_from_rom=bool(self._s['iconFromRom']),
            game_path=self.game.path,
            update_path=self.update.path if self.update else None,
            dlc_path=self.dlc.path if self.dlc else None,
            mod=self.mod,
            mod_text=self._s['modText'],
            separate_mod=bool(self._s.get('separateMod')),
            vanilla_save=bool(self._s.get('vanillaSave')),
            art=self.art,
            icon_art=eff_icon_art,
            raw_icon_art=self.icon_art,
            pad_art=self.pad_art,
            game_sound=self.game_sound,
            boot_sound_mode=self._s['bootSoundMode'],
            output_format=self._s['outputFormat'],
            save_in=self.save_in,
            art_style=self._s['artStyle'],
            target=self._s['target'],
            dest=dest,
            mk7_online=bool(self.ONLINE_PLAY_AVAILABLE and self._s['isMk7'] and self._s['mk7Online']),
            ctgp7_path=(self._s['ctgp7Path'] if (self._s['isMarioKart7'] and self._s['ctgp7Enabled'] and self._s['ctgp7Valid']) else None),
            hd_pack_path=(self._s['hdPackPath'] if (self._s.get('hdPackAvailable') and self._s.get('hdPackEnabled') and self._s.get('hdPackPath')) else None),
            lan_multiplayer=bool(self._s.get('lanMultiplayer')),
            extras=extras,
            status='waiting',
            progress=0.0,
            stageText='',
        )

    def _sync_queue_view(self):
        items = [dict(
            name=j['name'], badge=j['badge'], icon=j['icon'],
            thumb=j.get('thumb') or j.get('icon', ''),
            extras=j.get('extras', []),
            editing=(i == self._editing_queue_idx),
            status=j['status'], progress=j['progress'], stageText=j['stageText']
        ) for i, j in enumerate(self._queue_jobs)]
        edit_name = self._queue_jobs[self._editing_queue_idx]['name'] if 0 <= self._editing_queue_idx < len(self._queue_jobs) else ''
        has_wait = any(j['status'] == 'waiting' for j in self._queue_jobs)
        self._s['queueItems'] = items
        self.queueChanged.emit()
        self.set(queueCount=len(items), hasWaitingQueue=has_wait, editingQueueIndex=self._editing_queue_idx, editingQueueName=edit_name)

    def _mk7_missing_update(self):
        return bool(self.ONLINE_PLAY_AVAILABLE and self.game and self.game.title_id in pipeline.MK7_TITLE_IDS and self._s.get('mk7Online')
                    and (not self.update or self.update.version < 3072))

    @Slot()
    def addToQueue(self):
        if not self.game:
            return
        if self._mk7_missing_update():
            self.tell('Actualización v1.2 obligatoria', 'Mario Kart 7 con Online Pretendo requiere adjuntar su Actualización v1.2 antes de añadirlo a la cola.', 'warn')
            return
        if 0 <= self._editing_queue_idx < len(self._queue_jobs):
            self.saveQueueEdit()
            return
        self._queue_jobs.append(self._build_job_snapshot())
        self._sync_queue_view()

    @Slot(int)
    def editQueueItem(self, idx):
        """Load a waiting queue item back into the main editor so the user can adjust extras, art, or options before building."""
        if self._s['building'] or not (0 <= idx < len(self._queue_jobs)):
            return
        job = self._queue_jobs[idx]
        if job['status'] != 'waiting':
            return
        if not os.path.isfile(job['game_path']):
            self.tell('Archivo no encontrado', f'No se encuentra {os.path.basename(job["game_path"])}.', 'warn')
            return
        if not self.game or os.path.normcase(os.path.abspath(self.game.path)) != os.path.normcase(os.path.abspath(job['game_path'])):
            self.open_game(job['game_path'], ask=False)
            if not self.game:
                return
        # Restore exact snapshot settings (preserving auto-fetched art/release when job has none yet)
        self.set_extra('update', self.open_dump(job['update_path']) if job.get('update_path') and os.path.isfile(job['update_path']) else None)
        self.set_extra('dlc', self.open_dump(job['dlc_path']) if job.get('dlc_path') and os.path.isfile(job['dlc_path']) else None)
        if job.get('mod') and os.path.exists(job['mod']):
            what = job.get('mod_text', '').split('  ·  ')[0] if '  ·  ' in job.get('mod_text', '') else 'Mod'
            self.set_extra('mod', job['mod'], what)
        else:
            self.set_extra('mod', None)
        eff_art = job.get('art') if job.get('art') and os.path.isfile(job['art']) else self.art
        eff_icon = job.get('raw_icon_art') if job.get('raw_icon_art') and os.path.isfile(job['raw_icon_art']) else self.icon_art
        self.set_art(eff_art, eff_icon, remember=False)
        self.set_pad_art(job.get('pad_art'), remember=False)
        self.set_game_sound(job.get('game_sound'), remember=False)
        self.set_save(job.get('save_in'), remember=False)
        self.set(
            gameName=job['name'],
            maker=job.get('maker') or self._s['maker'],
            releaseText=job.get('releaseText') or self._s['releaseText'],
            artStyle=job.get('art_style', self._s['artStyle']),
            bootSoundMode=job.get('boot_sound_mode') or self._s.get('bootSoundMode') or 'jingle',
            outputFormat=job.get('output_format') or self._s.get('outputFormat') or 'wup',
            mk7Online=bool(job.get('mk7_online', False)),
            iconFromRom=bool(job.get('icon_from_rom', False)),
        )
        self.set(mk7NeedUpdate=self._mk7_missing_update())
        self._editing_queue_idx = idx
        self._sync_queue_view()

    @Slot()
    def saveQueueEdit(self):
        if not self.game or not (0 <= self._editing_queue_idx < len(self._queue_jobs)):
            self._editing_queue_idx = -1
            self._sync_queue_view()
            return
        if self._mk7_missing_update():
            self.tell('Actualización v1.2 obligatoria', 'Mario Kart 7 con Online Pretendo requiere adjuntar su Actualización v1.2.', 'warn')
            return
        self._queue_jobs[self._editing_queue_idx] = self._build_job_snapshot()
        self._editing_queue_idx = -1
        self._sync_queue_view()

    @Slot()
    def cancelQueueEdit(self):
        self._editing_queue_idx = -1
        self._sync_queue_view()

    @Slot(int)
    def removeFromQueue(self, idx):
        if 0 <= idx < len(self._queue_jobs) and idx != self._queue_active:
            self._queue_jobs.pop(idx)
            if self._queue_active > idx:
                self._queue_active -= 1
            if self._editing_queue_idx == idx:
                self._editing_queue_idx = -1
            elif self._editing_queue_idx > idx:
                self._editing_queue_idx -= 1
            self._sync_queue_view()

    @Slot(int, int)
    def moveQueueItem(self, idx, delta):
        nxt = idx + delta
        if 0 <= idx < len(self._queue_jobs) and 0 <= nxt < len(self._queue_jobs):
            if idx == self._queue_active or nxt == self._queue_active:
                return
            self._queue_jobs[idx], self._queue_jobs[nxt] = self._queue_jobs[nxt], self._queue_jobs[idx]
            if self._editing_queue_idx == idx:
                self._editing_queue_idx = nxt
            elif self._editing_queue_idx == nxt:
                self._editing_queue_idx = idx
            self._sync_queue_view()

    @Slot()
    def clearQueue(self):
        self._editing_queue_idx = -1
        if self._s['building']:
            self._queue_jobs = [j for i, j in enumerate(self._queue_jobs) if i == self._queue_active]
            self._queue_active = 0 if self._queue_jobs else -1
        else:
            self._queue_jobs = []
            self._queue_active = -1
        self._sync_queue_view()

    @Slot()
    def runQueue(self):
        if self._s['building']:
            return
        if 0 <= self._editing_queue_idx < len(self._queue_jobs):
            self.saveQueueEdit()
        nxt = next((i for i, j in enumerate(self._queue_jobs) if j['status'] == 'waiting'), -1)
        if nxt < 0:
            return
        self.set(queueRunning=True)
        self._start_queue_job(nxt)

    def _start_queue_job(self, idx):
        job = self._queue_jobs[idx]
        out_fmt = job.get('output_format') or self._s.get('outputFormat') or 'wup'
        if not self._s['rootOk'] or (out_fmt != 'homebrew' and not otp_ok(self.st.get('otp', ''))):
            self.set(queueRunning=False)
            self.tell('Faltan archivos requeridos', 'Verifica que engine y otp.bin estén configurados antes de iniciar la cola.', 'warn')
            return
        dest = job['dest'] or (self.st.get('card', '') if job['target'] == 'card' else self.st.get('folder', ''))
        if not dest or not os.path.isdir(dest):
            self.set(queueRunning=False)
            self.tell('Destino no válido', 'Selecciona una carpeta WUP o tarjeta SD válida.', 'warn')
            return
        self.find_system(True)
        if not dumps.have_system_archives(pipeline.ARCHIVES):
            self.set(queueRunning=False)
            self.tell('Faltan los archivos del sistema de 3DS', HELP['system'][1], 'warn')
            return
        self._queue_active = idx
        job['status'] = 'running'
        job['progress'] = 0.0
        job['stageText'] = 'Iniciando...'
        self._sync_queue_view()
        argv = [sys.executable, '--pipeline'] if FROZEN else [sys.executable.replace('pythonw.exe', 'python.exe'), '-u', os.path.join(HERE, 'pipeline.py')]
        argv += ['--game', job['game_path'], '--output-format', out_fmt, '--card' if job['target'] == 'card' else '--out', dest, '--keys', self.st['keys'], '--jobs', str(self._perf_jobs())]
        if out_fmt != 'homebrew' or otp_ok(self.st.get('otp', '')):
            argv += ['--otp', self.st['otp']]
        if job['update_path']:
            argv += ['--update', job['update_path']]
        if job['dlc_path']:
            argv += ['--dlc', job['dlc_path']]
        if job['mod']:
            argv += ['--mod', job['mod']]
            if job.get('separate_mod'):
                argv += ['--separate-mod']
                if job.get('vanilla_save'):
                    argv += ['--vanilla-save']
        if job.get('ctgp7_path'):
            argv += ['--ctgp7', job['ctgp7_path']]
        if job.get('hd_pack_path'):
            argv += ['--hd-pack', job['hd_pack_path']]
            if not job['mod'] and job.get('separate_mod'):
                argv += ['--separate-mod']
                if job.get('vanilla_save'):
                    argv += ['--vanilla-save']
        if job.get('lan_multiplayer'):
            argv += ['--lan-multiplayer']
        argv += ['--art-style', job['art_style'], '--ui-lang', self._s['uiLang']]
        if job['art']:
            argv += ['--art', job['art']]
        if job['art_style'] == 'console':
            argv += ['--tdb', covers_folder()]
        argv += ['--name', job['name'], '--publisher', job['maker']]
        if job['icon_art']:
            argv += ['--icon-art', job['icon_art']]
        if job['pad_art']:
            argv += ['--pad-art', job['pad_art']]
        smode = job.get('boot_sound_mode') or self._s.get('bootSoundMode') or 'jingle'
        argv += ['--boot-sound-mode', smode]
        if smode == 'custom' and job['game_sound']:
            argv += ['--boot-sound', job['game_sound']]
        if job['save_in']:
            argv += ['--save', job['save_in']]
        self.log_lines, self.result, self.cancelled = [], None, False
        stages = [i18n.tr_stage(n, self._s['uiLang']) for n, _ in pipeline.stages_for(out_fmt) if n != 'Copying' or job['target'] == 'card']
        self.set(building=True, view='building', stages=stages, stage=0, failed=False, progress=0.0, detail='Iniciando...', log='')
        self.proc = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace',
                                     creationflags=NO_WINDOW, start_new_session=not WIN, env=dict(os.environ, PYTHONIOENCODING='utf-8'))
        threading.Thread(target=self.read, args=(self.proc,), daemon=True).start()
        self.timer.start(100)

    def set(self, **kw):
        self._s.update(kw)
        self.changed.emit()

    # ---- questions and messages, in the window
    def run_flow(self, gen):
        self.flow = gen
        self.step(None)

    def step(self, value):
        try:
            q = self.flow.send(value)
        except StopIteration:
            self.flow = None
            return
        self.dialogs.append(dict(q, flow=True))
        self.show_dialog()

    def tell(self, title, message, tone='info'):
        self.dialogs.append(dict(title=title, message=message, yes='OK', no='', tone=tone, flow=False))
        self.show_dialog()

    def show_dialog(self):
        head = self.dialogs[0] if self.dialogs else None
        self.set(dialog={k: v for k, v in head.items() if k != 'flow'} if head else None)

    @Slot(bool)
    def answer(self, yes):
        if not self.dialogs:
            return
        head = self.dialogs.pop(0)
        self.show_dialog()
        if head['flow'] and self.flow:
            self.step(yes)

    @Slot()
    def about(self):
        self.tell(f'Acerca de {APP}', credits.about(self._s['releaseTag']))

    @Slot(str)
    def setLayout(self, name):
        """the modern window (ui/Main.qml) or the simple one (ui/Simple.qml): kept in the settings, and the window swapped at once (run)"""
        if name not in ('modern', 'simple') or self._s['building']:
            return
        self.st['layout'] = name
        save_settings(self.st)
        self.layoutWanted.emit(name)

    @Slot(str)
    def setArtStyle(self, style):
        """the start-up screens: the art as it is ('picture'), or laid out as the Wii U's Virtual Console ('console')"""
        if style == 'banner':
            style = 'picture'
        if style not in ('picture', 'console'):
            return
        self.st['art_style'] = style
        save_settings(self.st)
        self.set(artStyle=style)

    def _perf_jobs(self):
        cpus = os.cpu_count() or 4
        mode = self._s.get('perfMode', 'balanced')
        if mode == 'conservative':
            return max(1, cpus // 2)
        if mode == 'max':
            return max(1, cpus)
        return max(2, cpus - 2)

    @Slot(str)
    def setPerfMode(self, mode):
        if mode not in ('conservative', 'balanced', 'max'):
            return
        self.st['perf_mode'] = mode
        save_settings(self.st)
        self._s['perfMode'] = mode
        self.set(perfMode=mode, perfJobs=self._perf_jobs())

    @Slot(bool)
    def setMk7Online(self, enabled):
        if not self.ONLINE_PLAY_AVAILABLE:
            self.set(mk7Online=False, mk7NeedUpdate=False)
            return
        self.st['mk7_pretendo_online'] = bool(enabled)
        save_settings(self.st)
        self.set(mk7Online=bool(enabled))
        self.set(mk7NeedUpdate=self._mk7_missing_update())

    def _apply_ctgp7_path(self, path):
        if not path:
            return False
        chk = ctgp7.inspect_ctgp7(path)
        if not chk.get('ok'):
            self.tell('Archivo CTGP-7 no válido', chk.get('error', 'No se pudo leer el paquete CTGP-7.'), 'warn')
            return False
        self.st['ctgp7_path'] = path
        save_settings(self.st)
        self.set(ctgp7Path=path, ctgp7Valid=True, ctgp7Summary=chk.get('summary', ''))
        return True

    @Slot(bool)
    def setCtgp7Enabled(self, enabled):
        # Paused temporarily (Experimental Mode disabled in UI)
        self.set(ctgp7Enabled=False)
        return

    # Canonical HD Texture Pack families (maps regional Title IDs to shared local TXP1 packs)
    _HD_PACK_ALIASES = {
        '0004000000033600': '0004000000033500',  # OoT3D EUR -> USA
        '0004000000033400': '0004000000033500',  # OoT3D JPN -> USA
        '0004000000125600': '0004000000125500',  # MM3D EUR -> USA
        '00040000000D6E00': '0004000000125500',  # MM3D JPN -> USA
        '00040000000EC400': '00040000000EC300',  # ALBW EUR -> USA
        '00040000000EC200': '00040000000EC300',  # ALBW JPN -> USA
    }

    def _find_hd_pack(self, title_id: int):
        tid = f'{title_id:016X}'
        cands = [tid]
        alias = self._HD_PACK_ALIASES.get(tid)
        if alias and alias not in cands:
            cands.append(alias)
        roots = []
        for r in (os.environ.get('THREEDII_WORK'), pipeline.WORK, os.path.join(os.path.dirname(os.path.abspath(sys.executable)), 'hd_packs')):
            if r and r not in roots:
                roots.append(r)
        for base in roots:
            pack_root = base if os.path.basename(base).lower() == 'hd_packs' else os.path.join(base, 'hd_packs')
            for c in cands:
                p = os.path.join(pack_root, c, 'tex_pack.bin')
                if os.path.isfile(p):
                    try:
                        with open(p, 'rb') as fp:
                            hdr = fp.read(8)
                        if len(hdr) >= 8 and hdr[:4] == b'TXP1':
                            cnt = int.from_bytes(hdr[4:8], 'big')
                            mb = os.path.getsize(p) / (1024 * 1024)
                            return p, f'{cnt:,d} tex · {mb:.1f} MB'
                    except OSError:
                        pass
        return '', ''

    @Slot(bool)
    def setHdPackEnabled(self, enabled):
        if not self._s.get('hdPackAvailable'):
            self.set(hdPackEnabled=False)
            return
        self.set(hdPackEnabled=bool(enabled))

    @Slot(bool)
    def setLanMultiplayer(self, enabled):
        self.set(lanMultiplayer=bool(enabled))

    @Slot()
    def downloadLanPlugin3ds(self):
        if self._s.get('lanPluginBusy'):
            return
        lang = self._s.get('uiLang', 'es')
        s = i18n.STRINGS.get(lang, i18n.STRINGS['en'])
        start_dir = self.st.get('folder') or self.st.get('last_dir') or os.path.expanduser('~')
        dest_dir = QFileDialog.getExistingDirectory(
            None, s.get('lan_plugin_pick_title', 'Choose destination folder for Luma3DS Plugin'), start_dir
        )
        if not dest_dir:
            return
        self.set(lanPluginBusy=True)

        def _worker():
            import urllib.request
            try:
                api_url = 'https://api.github.com/repos/supermafari007/3Dii-U-Builder-MOD/releases?per_page=50'
                req = urllib.request.Request(api_url, headers={'User-Agent': '3Dii-U-Builder-MOD', 'Accept': 'application/vnd.github+json'})
                with urllib.request.urlopen(req, timeout=25) as r:
                    rels = json.loads(r.read().decode('utf-8'))
                chosen_tag = ''
                asset_url = ''
                asset_name = '3Dii-U-LAN-Bridge-3DS-Plugin.zip'
                for rel in rels:
                    tag = rel.get('tag_name', '')
                    if not rel.get('draft') and isinstance(tag, str) and tag.startswith('luma-lan-plugin-'):
                        for a in rel.get('assets', []):
                            if a.get('name', '').lower().endswith('.zip'):
                                chosen_tag = tag
                                asset_url = a['browser_download_url']
                                asset_name = a['name']
                                break
                    if asset_url:
                        break
                if not asset_url:
                    raise RuntimeError('No published Luma3DS LAN plugin release found on GitHub.')
                out_path = os.path.join(dest_dir, asset_name)
                req2 = urllib.request.Request(asset_url, headers={'User-Agent': '3Dii-U-Builder-MOD'})
                with urllib.request.urlopen(req2, timeout=60) as r2, open(out_path, 'wb') as out_f:
                    shutil.copyfileobj(r2, out_f)
                self.lanPluginDone.emit(True, chosen_tag, out_path)
            except Exception as e:
                self.lanPluginDone.emit(False, '', str(e))

        threading.Thread(target=_worker, daemon=True).start()

    @Slot(bool, str, str)
    def _on_lan_plugin_done(self, ok, tag, detail):
        self.set(lanPluginBusy=False)
        lang = self._s.get('uiLang', 'es')
        s = i18n.STRINGS.get(lang, i18n.STRINGS['en'])
        if ok:
            self.tell(
                s.get('lan_plugin_ok_title', '3DS Plugin downloaded'),
                s.get('lan_plugin_ok_msg', 'Downloaded ({tag}) to:\n{path}').format(tag=tag, path=detail),
                'info',
            )
        else:
            self.tell(s.get('lan_plugin_err_title', 'Download failed'), detail, 'error')

    def _active_work_dir(self):
        return self.st.get('work_dir') or os.environ.get('THREEDII_WORK') or pipeline.WORK

    def _fmt_bytes(self, n):
        if n >= 1024 ** 3:
            return f'{n / (1024 ** 3):.2f} GB'
        return f'{n / (1024 ** 2):.1f} MB'

    def _refresh_work_stats(self):
        wdir = self._active_work_dir()
        try:
            os.makedirs(wdir, exist_ok=True)
            free_b = shutil.disk_usage(wdir).free
        except OSError:
            free_b = 0
        bw = os.path.join(wdir, 'builder_work')
        temp_b = 0
        if os.path.isdir(bw):
            for dp, _, fns in os.walk(bw):
                for fn in fns:
                    try:
                        temp_b += os.path.getsize(os.path.join(dp, fn))
                    except OSError:
                        pass
        lang = self._s.get('uiLang', 'es')
        tpl = i18n.STRINGS.get(lang, i18n.STRINGS['en']).get('work_free_label', '{free} free · Temp: {temp}')
        stats = tpl.format(free=self._fmt_bytes(free_b), temp=self._fmt_bytes(temp_b))
        self.set(workDirPath=wdir, workDirStats=stats)

    @Slot()
    def pickWorkDir(self):
        cur = self._active_work_dir()
        path = QFileDialog.getExistingDirectory(None, i18n.STRINGS.get(self._s.get('uiLang', 'es'), i18n.STRINGS['en']).get('work_card_title', 'Work Folder'), cur)
        if not path:
            return
        norm = os.path.normpath(path)
        self.st['work_dir'] = norm
        save_settings(self.st)
        os.environ['THREEDII_WORK'] = norm
        self._refresh_work_stats()

    @Slot()
    def cleanTempWork(self):
        if self._s.get('building'):
            return
        freed = self._silent_clean_temp(background=False)
        self._refresh_work_stats()
        lang = self._s.get('uiLang', 'es')
        s = i18n.STRINGS.get(lang, i18n.STRINGS['en'])
        self.tell(
            s.get('work_cleaned_title', 'Temporary files cleaned'),
            s.get('work_cleaned_msg', 'Freed {freed}.').format(freed=self._fmt_bytes(freed)),
            'info',
        )

    def _silent_clean_temp(self, background=True):
        """Silently delete builder_work temporary files directly (bypassing Recycle Bin).
        Preserves gencache, objcache, shadercache, system_archives, and hd_packs."""
        def _do():
            wdir = self._active_work_dir()
            bw = os.path.join(wdir, 'builder_work')
            freed = 0
            if os.path.isdir(bw):
                for dp, _, fns in os.walk(bw):
                    for fn in fns:
                        try:
                            freed += os.path.getsize(os.path.join(dp, fn))
                        except OSError:
                            pass
                shutil.rmtree(bw, ignore_errors=True)
            return freed
        if background:
            def _bg():
                _do()
                self._refresh_work_stats()
            threading.Thread(target=_bg, daemon=True).start()
            return 0
        return _do()

    @Slot()
    def pickCtgp7(self):
        cur = self.st.get('ctgp7_path', '')
        start_dir = (os.path.dirname(cur) if os.path.isfile(cur) else cur) or self.st.get('last_dir', '')
        path, _ = QFileDialog.getOpenFileName(
            None,
            'Seleccionar instalador offline de CTGP-7',
            start_dir,
            'CTGP-7 (*.zip *.3dsx);;Todos los archivos (*)',
        )
        if path:
            self._apply_ctgp7_path(path)

    @Slot()
    def pickCtgp7Folder(self):
        cur = self.st.get('ctgp7_path', '')
        start_dir = (os.path.dirname(cur) if os.path.isfile(cur) else cur) or self.st.get('last_dir', '')
        path = QFileDialog.getExistingDirectory(None, 'Seleccionar carpeta extraída de CTGP-7', start_dir)
        if path:
            self._apply_ctgp7_path(path)

    @Slot(str)
    def setThemeMode(self, mode):
        if mode not in ('system', 'light', 'dark'):
            return
        self.st['theme'] = mode
        save_settings(self.st)
        self.set(themeMode=mode)
        self.apply_theme()

    def apply_theme(self, *_):
        """asks Qt for the chosen scheme, so the native title bar follows it too; Unknown hands "system" back to Windows"""
        hints, mode = QGuiApplication.styleHints(), self._s['themeMode']
        if hasattr(Qt, 'ColorScheme') and hasattr(hints, 'setColorScheme'):
            asked = {'dark': Qt.ColorScheme.Dark, 'light': Qt.ColorScheme.Light}.get(mode, Qt.ColorScheme.Unknown)
            if getattr(self, 'asked', None) != asked:  # setColorScheme signals colorSchemeChanged, which calls this again
                self.asked = asked
                hints.setColorScheme(asked)
            # the mode, not colorScheme() alone: a platform without schemes (offscreen) ignores the request
            self.set(dark=mode == 'dark' or mode == 'system' and hints.colorScheme() == Qt.ColorScheme.Dark)
        else:
            sys_dark = True
            if WIN and mode == 'system':
                try:
                    import winreg
                    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r'Software\Microsoft\Windows\CurrentVersion\Themes\Personalize') as k:
                        sys_dark = (winreg.QueryValueEx(k, 'AppsUseLightTheme')[0] == 0)
                except Exception:
                    sys_dark = True
            self.set(dark=(mode == 'dark') or (mode == 'system' and sys_dark))

    # ---- choosing
    def open_dump(self, path):
        try:
            return dumps.Dump(path)
        except Exception as e:  # a truncated or foreign file can fail anywhere in its headers
            self.tell('No se puede leer el archivo', f'{os.path.basename(path)}: {e if isinstance(e, (dumps.DumpError, OSError)) else "no es un volcado de 3DS compatible"}',
                      'error')
            return None

    @Slot()
    def chooseGame(self):
        if self._s['building']:
            return
        path = QFileDialog.getOpenFileName(None, 'Selecciona un juego de 3DS', self.st.get('last_dir', ''), DUMPS)[0]
        if path:
            self.open_game(path)

    def open_game(self, path, ask=True):
        self.st['last_dir'] = os.path.dirname(path)
        d = self.open_dump(path)
        if d is None:
            return
        if d.kind in ('update', 'dlc'):
            self.tell(f'Eso es {"una actualización" if d.kind == "update" else "DLC"}', 'Primero selecciona el juego. Después se te preguntará por su actualización y DLC.')
            return
        if d.kind not in ('game', 'demo'):
            self.tell('Eso no es un juego', 'Parece ser un título del sistema.', 'error')
            return
        if d.encrypted() and not decrypt.have_keys(self.st['keys']):
            self.tell('Este volcado está cifrado', 'Builder necesita las claves de tu propia 3DS para leerlo. Selecciona la carpeta que contiene boot9.bin y seeddb.bin '
                                                'en Claves de 3DS y vuelve a seleccionar el juego.', 'warn')
            return
        try:
            decrypt.use_keys(self.st['keys'])
            d.read_names(self._s['uiLang'])
        except dumps.DumpError as e:
            self.tell('No se pudo leer este juego', str(e), 'error')
            return
        self.game, self.update, self.dlc, self.mod = d, None, None, None
        self.rom_hq_icon = save_hq_rom_icon(d)
        info = pipeline.profile_for(d) or pipeline.derived(d)
        wiiu_entry = self._compat_raw.get('_wiiu', {}).get(f'{d.title_id:016X}')
        eff_status = info['status'] if info['status'] in ('Plays', 'Complete') else (
            wiiu_entry.get('status', info['status']) if isinstance(wiiu_entry, dict) else info['status']
        )
        known = eff_status in ('Plays', 'Complete')  # compat.json: tested on a real Wii U, or finished there
        overrides = self.st.get('metadata', {}).get(f'{d.title_id:016x}', {})
        shown_name = overrides.get('name') or d.name or info['name']
        shown_publisher = overrides.get('publisher', d.publisher or '')
        info['name'] = shown_name
        info['publisher'] = shown_publisher
        is_mk7_exact = (d.title_id in pipeline.MK7_TITLE_IDS)
        self._orig_mk7_name = shown_name
        self._orig_mk7_maker = shown_publisher
        saved_ctgp7 = self.st.get('ctgp7_path', '') if is_mk7_exact else ''
        ctgp7_ok, ctgp7_sum = False, ''
        if saved_ctgp7 and os.path.exists(saved_ctgp7):
            chk = ctgp7.inspect_ctgp7(saved_ctgp7)
            ctgp7_ok = bool(chk.get('ok'))
            ctgp7_sum = chk.get('summary', '') if ctgp7_ok else ''
        hd_path, hd_info = self._find_hd_pack(d.title_id)
        self.set(hasGame=True, hasRomIcon=bool(self.rom_hq_icon), isMk7=(d.title_id in pipeline.ONLINE_PLAY_TITLE_IDS),
                 isMarioKart7=is_mk7_exact, ctgp7Enabled=False, ctgp7Valid=ctgp7_ok, ctgp7Summary=ctgp7_sum,
                 ctgp7Path=(saved_ctgp7 if ctgp7_ok else ''),
                 hdPackAvailable=bool(hd_path), hdPackEnabled=False, hdPackPath=hd_path, hdPackInfo=hd_info,
                 gameName=shown_name, maker=shown_publisher, releaseText='', known=known, badge=('Completo en Wii U' if eff_status == 'Complete' else 'Jugable en Wii U') if known else 'Sin probar',
                 icon=icon_url(d.icon) if d.icon else '', meta=f'{d.product}  ·  {d.title_id:016X}  ·  {describe(d)}', view='form')
        self.set_extra('update', None)
        self.set_extra('dlc', None)
        self.set_extra('mod', None)
        saved = self.st.get('art', {}).get(f'{d.title_id:016x}')  # a game keeps the banner art chosen for it; '' is "none, on purpose"
        icon = self.st.get('icon_art', {}).get(f'{d.title_id:016x}')
        self.set_art(saved if saved and os.path.isfile(saved) else None, icon if icon and os.path.isfile(icon) else None, remember=False)
        bezel = self.st.get('pad_bezel', {}).get(f'{d.title_id:016x}')
        self.set_bezel(bezel if bezel and os.path.isfile(bezel) else None, remember=False)
        pad_art = self.st.get('pad_art', {}).get(f'{d.title_id:016x}')
        self.set_pad_art(pad_art if pad_art and os.path.isfile(pad_art) else None, remember=False)
        sound = self.st.get('boot_sound', {}).get(f'{d.title_id:016x}')
        self.set_game_sound(sound if sound and os.path.isfile(sound) else None, remember=False)
        save = self.st.get('save_in', {}).get(f'{d.title_id:016x}')
        self.set_save(save if save and os.path.isdir(save) else None, remember=False)
        threading.Thread(target=self.fetch_release, args=(d,), daemon=True).start()
        if saved is None or (saved and not os.path.isfile(saved)):  # nothing chosen yet (or stale path): fetch cover art
            threading.Thread(target=self.fetch_cover, args=(d, info['name']), daemon=True).start()
        self.refresh_files()
        self.remember_game(d, info['name'])
        if ask:  # a game picked again from the library keeps quiet
            self.run_flow(self.extras())

    # ---- the library: the games picked before, as the tiles on the Games page
    def remember_game(self, d, name):
        games = [g for g in self.st.get('library', []) if g['path'] != d.path]
        games.append(dict(path=d.path, name=name, id=f'{d.title_id:016x}', product=d.product or '', icon=icon_url(d.icon) if d.icon else ''))
        self.st['library'] = games[-LIBRARY_MAX:]
        save_settings(self.st)
        self.refresh_library()

    def refresh_library(self):
        """what the window shows of each remembered game: its name, its picture (the cover if this PC has it, else its own icon), and
        which one is open"""
        covers_dir = covers_folder()
        shown = []
        for g in self.st.get('library', []):
            art = (self.st.get('icon_art', {}).get(g['id']) or self.st.get('art', {}).get(g['id'])  # a square icon fills a tile best
                   or os.path.join(covers_dir, (covers.game_code(g['product']) or '-') + '.jpg'))
            art_clean = strip_3ds_box_banner(art) if art and os.path.isfile(art) else ''
            cover = QUrl.fromLocalFile(art_clean).toString() if art_clean and os.path.isfile(art_clean) else ''
            name = self.st.get('metadata', {}).get(g['id'], {}).get('name', g['name'])
            shown.append(dict(path=g['path'], name=name, icon=g['icon'], cover=cover, current=bool(self.game and self.game.path == g['path'])))
        self.set(library=shown)

    @Slot(str)
    def openRecent(self, path):
        if self._s['building'] or (self.game and self.game.path == path):
            return
        if not os.path.isfile(path):
            self.tell('El juego se ha movido', 'El archivo ya no está en su ubicación anterior. Vuelve a seleccionarlo en la página Compilar (Ctrl+O).', 'warn')
            self.forgetGame(path)
            return
        self.open_game(path, ask=False)

    @Slot(str)
    def forgetGame(self, path):
        self.st['library'] = [g for g in self.st.get('library', []) if g['path'] != path]
        save_settings(self.st)
        self.refresh_library()

    def refresh_note(self):
        info = pipeline.profile_for(self.game)
        raw_note = (info.get('note') or '').strip() if info else ''
        if info and info.get('status') in ('Plays', 'Complete') and raw_note:
            note = f'Probado en una Wii U real: {raw_note[0].lower() + raw_note[1:]}'
            if self.update:
                note += ' Se probó sin su actualización: debería funcionar igual con ella, pero todavía nadie lo ha comprobado.'
        elif info and info.get('status') in ('Plays', 'Complete'):
            note = 'Probado en una Wii U real.'
        else:
            note = 'Todavía nadie ha probado este juego en una Wii U: puede que no inicie o que se detenga a mitad de la ejecución.'
        if self.mod:
            note += ' Con un mod no está probado: el mod se incorpora antes de recompilar el juego, por lo que su código se ejecuta como el del propio juego.'
        self.set(note=note)

    def nearby(self):
        """updates and DLC for this game in the folder it came from"""
        found = {}
        folder = os.path.dirname(self.game.path)
        for n in sorted(os.listdir(folder))[:400]:
            p = os.path.join(folder, n)
            if p == self.game.path or not n.lower().endswith(DUMP_EXTS):
                continue
            try:
                d = dumps.Dump(p)
            except Exception:  # anything else in the folder
                continue
            if d.unique == self.game.unique and d.kind in ('update', 'dlc') and (d.kind not in found or d.version > found[d.kind].version):
                found[d.kind] = d
        return found

    def extras(self):
        """the questions after a game is chosen: its update, then its DLC"""
        found, name = self.nearby(), self._s['gameName']
        for kind, what, why in (('update', 'una actualización', 'la versión más reciente del juego, con sus correcciones'),
                                ('dlc', 'DLC', 'su contenido descargable: niveles, objetos y otros extras')):
            d = found.get(kind)
            if d:
                if (yield dict(title=f'Se encontró {what} para {name}', message=f'{describe(d)}  ·  {os.path.basename(d.path)}\n\n¿Quieres utilizarlo? Agrega {why}.',
                               yes='Usarla', no='No, gracias', tone='ask')):
                    self.set_extra(kind, d)
            elif (yield dict(title=f'¿Tienes {what} para {name}?', message=f'Utilizarlo agrega {why}. Selecciona «Lo tengo» para elegir el archivo.',
                             yes='Lo tengo', no='No', tone='ask')):
                self.chooseExtra(kind)
        if (yield dict(title=f'¿Tienes un mod para {name}?', message='Un mod creado para Luma en una 3DS: un .zip o una carpeta que contenga luma/titles/<title id>/ '
                       'en su interior (archivos nuevos, code.ips, code.bps o code.bin). Builder lo incorpora antes de recompilar. Los plugins (.3gx, como CTGP-7) '
                       'no se pueden incorporar.', yes='Tengo uno', no='No', tone='ask')):
            self.chooseMod('zip' if (yield dict(title='¿Un .zip o una carpeta?', message='¿En qué formato está el mod?', yes='Un .zip', no='Una carpeta', tone='ask'))
                           else 'folder')

    @Slot(str)
    def chooseExtra(self, kind):
        what = 'la actualización' if kind == 'update' else 'el DLC'
        path = QFileDialog.getOpenFileName(None, f'Selecciona {what} para {self._s["gameName"]}', os.path.dirname(self.game.path), DUMPS)[0]
        if not path:
            return
        d = self.open_dump(path)
        if d is None:
            return
        if d.kind != kind or d.unique != self.game.unique:
            self.tell(f'Archivo no válido', f'Ese archivo no corresponde a {what} de {self._s["gameName"]}.', 'error')
            return
        self.set_extra(kind, d)

    @Slot(str)
    def chooseMod(self, how):
        start = os.path.dirname(self.game.path)
        if how in ('zip', 'file'):
            path = QFileDialog.getOpenFileName(
                None, f'Selecciona el mod o texture pack para {self._s["gameName"]}', start,
                'Mods & Texture Packs (*.zip *.7z *.rar *.xdelta *.xdelta3 *.vcdiff);;Todos los archivos (*.*)'
            )[0]
        else:
            path = QFileDialog.getExistingDirectory(None, f'Carpeta del mod o texture pack para {self._s["gameName"]}', start)
        if not path:
            return
        self._apply_mod_path(path)

    def _apply_mod_path(self, path):
        if not self.game:
            return
        low = path.lower()
        if os.path.isfile(path) and low.endswith(('.7z', '.rar')):
            import hashlib
            h = hashlib.sha1(f'{os.path.abspath(path)}:{os.path.getsize(path)}'.encode('utf-8', 'replace')).hexdigest()[:12]
            dest = os.path.join(covers_folder(), 'unpacked_mods', f'{os.path.splitext(os.path.basename(path))[0]}_{h}')
            if not os.path.isdir(dest):
                try:
                    modsite.unpack(path, dest)
                except Exception as e:
                    self.tell('No se puede descomprimir ese mod', str(e), 'error')
                    return
            path = dest
        try:
            m = mods.Mod(path, self.game.title_id)
        except (mods.ModError, OSError) as e:
            self.tell('No se puede utilizar ese mod', str(e), 'error')
            return
        parts = (
            ([f'{len(m.romfs)} archivos'] if m.romfs else [])
            + ([f'{m.pictures} texturas'] if getattr(m, 'pictures', 0) else [])
            + ([m.code.rsplit('/', 1)[-1]] if m.code else [])
            + (['exheader'] if m.exheader else [])
            + (['xdelta'] if getattr(m, 'patch', None) else [])
        )
        m.close()
        self.set_extra('mod', path, ', '.join(parts))

    @Slot(bool)
    def setSeparateMod(self, on):
        self.set(separateMod=bool(on), vanillaSave=bool(self._s.get('vanillaSave')) if on else False)

    @Slot(bool)
    def setVanillaSave(self, on):
        self.set(vanillaSave=bool(on) if self._s.get('separateMod') else False)

    def ask_picture(self, title):
        """a picture the player picks, or None"""
        path = QFileDialog.getOpenFileName(None, title, self.st.get('art_folder', ''), 'Imágenes (*.png *.jpg *.jpeg *.bmp *.webp);;Todos los archivos (*.*)')[0]
        if not path:
            return None
        if QImage(path).isNull():
            self.tell("No se puede leer esa imagen", 'Selecciona una imagen PNG o JPEG.', 'error')
            return None
        self.st['art_folder'] = os.path.dirname(path)
        return path

    @Slot()
    def chooseArt(self):
        path = self.ask_picture(f'Imagen para {self._s["gameName"]}, por ejemplo, su portada')
        if path:
            self.set_art(path, self.icon_art if picked(self.icon_art) else None)  # an icon the player picked stays, a fetched one goes with the old art

    @Slot()
    def chooseIcon(self):
        path = self.ask_picture(f'Imagen cuadrada para el icono del menú de Wii U de {self._s["gameName"]}')
        if path:
            self.set(iconFromRom=False)
            self.set_art(self.art, path)

    @Slot()
    def removeArt(self):
        self.set_art(None, removed=True)

    @Slot()
    def removeIcon(self):
        self.set_art(self.art, None)

    @Slot(bool)
    def setIconFromRom(self, from_rom):
        """Toggle Wii U icon between the HD-upscaled 3DS ROM icon (True) and the cropped template/custom art (False)."""
        self.set(iconFromRom=bool(from_rom))

    @Slot()
    def useRomIcon(self):
        """Use the HD-upscaled original 3DS ROM icon as the Wii U Home Menu icon."""
        self.set(iconFromRom=True)

    @Slot()
    def chooseBezel(self):
        path = self.ask_picture(f'Marco u overlay para el GamePad junto a las pantallas de {self._s["gameName"]}: cualquier imagen, ajustada para cubrirlo')
        if path:
            self.set_bezel(path)

    @Slot()
    def removeBezel(self):
        self.set_bezel(None)

    def set_bezel(self, path, remember=True):
        """the picture the GamePad shows where it shows no screen (tools/make_game_title.py, bezel_pixels), remembered for the game"""
        self.bezel = path
        if self.game and remember:
            self.keep_for_game('pad_bezel', path)
        self.set(bezelText=os.path.basename(path) if path else NO_BEZEL, hasBezel=bool(path))

    def keep_for_game(self, key, path):
        """a path chosen for the open game (settings[key][title id]), or forgotten with None"""
        chosen = self.st.setdefault(key, {})
        if path:
            chosen[f'{self.game.title_id:016x}'] = path
        else:
            chosen.pop(f'{self.game.title_id:016x}', None)
        save_settings(self.st)

    @Slot()
    def choosePadArt(self):
        path = self.ask_picture(f'Imagen exclusiva para el inicio de {self._s["gameName"]} en el GamePad, mostrada tal cual')
        if path:
            self.set_pad_art(path)

    @Slot()
    def removePadArt(self):
        self.set_pad_art(None)

    def set_pad_art(self, path, remember=True):
        """the GamePad's start-up screen of its own (tools/make_game_title.py, pad_art), remembered for the game"""
        clean_path = strip_3ds_box_banner(path) if path else None
        self.pad_art = clean_path
        if self.game and remember:
            self.keep_for_game('pad_art', path)
        self.set(padArtText=os.path.basename(path) if path else NO_PAD_ART, hasPadArt=bool(clean_path),
                 padArtUrl=QUrl.fromLocalFile(clean_path).toString() if clean_path else '')

    @Slot()
    def editMetadata(self):
        """Edit the title and publisher shown by the Wii U and the 3DS information screen."""
        if not self.game or self._s['building']:
            return
        title, ok = QInputDialog.getText(None, 'Información del juego', 'Nombre del juego:', text=self._s['gameName'])
        if not ok:
            return
        publisher, ok = QInputDialog.getText(None, 'Información del juego', 'Desarrollador o distribuidor:', text=self._s['maker'])
        if not ok:
            return
        title = ' '.join(title.split())
        publisher = ' '.join(publisher.split())
        if not title:
            self.tell('Falta el nombre del juego', 'Escribe un nombre para mostrarlo en el menú y la pantalla de inicio.', 'warn')
            return
        key = f'{self.game.title_id:016x}'
        self.st.setdefault('metadata', {})[key] = {'name': title, 'publisher': publisher}
        save_settings(self.st)
        self.set(gameName=title, maker=publisher)
        self.refresh_library()

    @Slot(str)
    def setBootSoundMode(self, mode):
        if mode not in ('vc', 'jingle', 'custom'):
            return
        if mode == 'custom' and not self.game_sound and self.game:
            sound = os.path.join(GAME_SOUNDS, f'{self.game.title_id:016x}.btsnd')
            if self.ask_sound(f'Sonido para reproducir al iniciar {self._s["gameName"]}', sound):
                self.set_game_sound(sound)
            else:
                return
        self.st['boot_sound_mode'] = mode
        save_settings(self.st)
        self.set(bootSoundMode=mode)

    @Slot(str)
    def setOutputFormat(self, fmt):
        if fmt not in ('wup', 'homebrew'):
            return
        self.st['output_format'] = fmt
        save_settings(self.st)
        self.set(outputFormat=fmt)

    @Slot()
    def chooseGameSound(self):
        if not self.game:
            return
        sound = os.path.join(GAME_SOUNDS, f'{self.game.title_id:016x}.btsnd')
        if self.ask_sound(f'Sonido para reproducir al iniciar {self._s["gameName"]}', sound):
            self.set_game_sound(sound)
            self.st['boot_sound_mode'] = 'custom'
            save_settings(self.st)
            self.set(bootSoundMode='custom')

    @Slot()
    def removeGameSound(self):
        if self.game_sound:
            try:
                os.remove(self.game_sound)
            except OSError:
                pass  # forgotten either way: the build goes back to the sound for every game
        self.set_game_sound(None)
        if self._s.get('bootSoundMode') == 'custom':
            self.st['boot_sound_mode'] = 'jingle'
            save_settings(self.st)
            self.set(bootSoundMode='jingle')

    def set_game_sound(self, path, remember=True):
        """the game's own start-up sound, a .btsnd made from the player's WAV (tools/make_boot_sound.py), remembered for the game"""
        self.game_sound = path
        if self.game and remember:
            self.keep_for_game('boot_sound', path)
        self.set(gameSoundText='Propio' if path else NO_GAME_SOUND, hasGameSound=bool(path))

    @Slot()
    def bringSave(self):
        """a 3DS save to pack into the game's build, which the game takes in on the console (saves.py)"""
        chosen = QFileDialog.getExistingDirectory(None, f"Carpeta con la partida de {self._s['gameName']}: de Checkpoint, JKSM o un emulador",
                                                  self.st.get('save_folder', ''))
        if not chosen:
            return
        self.st['save_folder'] = os.path.dirname(chosen)
        save_settings(self.st)
        try:
            saves.checked(chosen)
        except (saves.SaveError, OSError) as e:
            self.tell("No se puede utilizar esa carpeta", str(e), 'error')
            return
        self.set_save(chosen)

    @Slot()
    def removeSave(self):
        self.set_save(None)

    def set_save(self, path, remember=True):
        """the folder of the save to pack into the build, remembered for the game"""
        self.save_in = path
        if self.game and remember:
            self.keep_for_game('save_in', path)
        self.set(saveText=os.path.basename(os.path.normpath(path)) if path else NO_SAVE, hasSave=bool(path))

    def fetch_cover(self, game, name):
        """on a thread of its own: the game's banner and icon from SteamGridDB where the player gave a key, its cover from GameTDB otherwise
        and for what SteamGridDB lacks (covers.py), handed to the window's thread when they're here"""
        folder, title_id, key = covers_folder(), f'{game.title_id:016x}', self.st.get('sgdb_key')
        found = {}
        try:
            # a game SteamGridDB doesn't know by this region's name is looked for by the others' (GameTDB's list): Luigi's Mansion 2 is Dark Moon
            also = lambda: covers.other_names(game.product, folder)  # noqa: E731
            found = (covers.steamgriddb(name, key, folder, title_id, also=also) if key and key != self.refused_key else None) or {}
        except covers.BadKey:
            self.refused_key = key  # not asked with again until it's changed, and said once
            self.keyRefused.emit()
        cover = None if found.get('banner') and found.get('icon') else covers.cover(game.product, folder)
        banner, icon = found.get('banner') or cover, found.get('icon') or (cover if found.get('banner') else None)
        if banner or icon:
            self.coverReady.emit(title_id, banner or '', icon or '')

    def fetch_release(self, game):
        """Fetch localized release metadata even when the user already supplied custom artwork."""
        try:
            released = covers.released(game.product, covers_folder(), lang=self._s.get('uiLang', 'es'))
        except (OSError, ValueError):
            released = ''
        self.releaseReady.emit(f'{game.title_id:016x}', released)

    @Slot(str, str)
    def release_ready(self, title_id, released):
        if self.game and f'{self.game.title_id:016x}' == title_id:
            self.set(releaseText=released)

    def cover_ready(self, title_id, path, icon):
        # fetched art where the game has none; an icon the player picked stays
        if self.game and f'{self.game.title_id:016x}' == title_id and not self.art and not self._s['building']:
            self.set_art(path or None, self.icon_art if picked(self.icon_art) else (icon or None))
        self.refresh_library()

    def key_refused(self):
        self.tell("SteamGridDB rechazó la clave", 'Comprueba la clave en la página Ayuda, en Imagen y sonido: es el código largo de steamgriddb.com, en '
                  'Preferences > API. Hasta entonces, las imágenes se obtendrán de GameTDB.', 'warn')

    def set_art(self, path, icon=None, remember=True, removed=False):
        """the pictures this game's start-up screens and Wii U Menu icon are made from, remembered for the game: path for both, or for the
        screens alone where icon is the icon's. removed: the player took the art away, remembered as '' so none is fetched again"""
        clean_art = strip_3ds_box_banner(path) if path else None
        clean_icon = strip_3ds_box_banner(icon) if icon else None
        self.art, self.icon_art = clean_art, clean_icon
        if self.game and remember:
            title, arts, icons = f'{self.game.title_id:016x}', self.st.setdefault('art', {}), self.st.setdefault('icon_art', {})
            if path or removed:
                arts[title] = path or ''
            else:
                arts.pop(title, None)  # none chosen yet: the next time the game opens, its art is looked for again
            if icon:
                icons[title] = icon
            else:
                icons.pop(title, None)
            save_settings(self.st)
        url = lambda p: QUrl.fromLocalFile(p).toString() if p else ''  # noqa: E731
        self.set(artText=source(path) if path else NO_ART, hasArt=bool(clean_art or clean_icon), artUrl=url(clean_art),
                 iconText=source(icon) if icon else NO_ICON_ART if path else NO_ART, hasIconArt=bool(clean_icon), iconArtUrl=url(clean_icon),
                 tileUrl=url(clean_icon or clean_art))  # the Build page's tile: a square icon fills it best
        if remember:
            self.refresh_library()

    @Slot()
    def setArtKey(self):
        key, ok = QInputDialog.getText(None, 'SteamGridDB', 'Tu clave API de SteamGridDB: el código largo que aparece en steamgriddb.com, en Preferences > API.\n'
                                       "La clave permanece en este PC, en los ajustes de Builder. Déjala vacía para dejar de consultar SteamGridDB.")
        if not ok:
            return
        self.st['sgdb_key'] = key.strip()
        save_settings(self.st)
        self.set(artKeySet=bool(self.st['sgdb_key']))
        removed = self.game and self.st.get('art', {}).get(f'{self.game.title_id:016x}') == ''  # on purpose: it stays removed
        if self.game and self.st['sgdb_key'] and not self._s['building'] and not removed and (not self.art or source(self.art) == FROM_TDB):
            # the open game's fetched art, again from the new place; a picture the player chose stays
            self.set_art(None, self.icon_art if picked(self.icon_art) else None, remember=False)
            threading.Thread(target=self.fetch_cover, args=(self.game, self._s['gameName']), daemon=True).start()

    def ask_sound(self, title, to):
        """a sound the player picks, made into a start-up sound at to (tools/make_boot_sound.py); False if none, or after saying why not"""
        path = QFileDialog.getOpenFileName(None, title, self.st.get('sound_folder', ''), 'Sonidos (*.wav *.btsnd);;Todos los archivos (*.*)')[0]
        if not path:
            return False
        self.st['sound_folder'] = os.path.dirname(path)
        save_settings(self.st)
        try:
            data = pipeline.tool('make_boot_sound').boot_sound(path)
            os.makedirs(os.path.dirname(to), exist_ok=True)
            with open(to, 'wb') as f:
                f.write(data)
        except (OSError, ValueError, EOFError, ImportError) as e:
            self.tell("No se puede utilizar ese sonido", f'{e}. Selecciona un archivo WAV: la mayoría de los programas de audio pueden guardarlo en ese formato.', 'error')
            return False
        return True

    @Slot()
    def chooseSound(self):
        if self.ask_sound('Sonido para reproducir al iniciar tus juegos', BOOT_SOUND):
            self.set(soundSet=True, soundCustom=True)

    @Slot()
    def removeSound(self):
        try:
            if os.path.isfile(BOOT_SOUND):
                os.remove(BOOT_SOUND)
        except OSError as e:
            self.tell("No se pudo quitar el sonido", str(e), 'error')
        self.set(soundSet=os.path.isfile(BOOT_SOUND) or os.path.isfile(os.path.join(pipeline.ROOT, 'phase0', 'title_code', 'meta', 'bootSound.btsnd')),
                 soundCustom=os.path.isfile(BOOT_SOUND))

    @Slot(str)
    def removeExtra(self, kind):
        self.set_extra(kind, None)

    def set_extra(self, kind, d, what=''):
        setattr(self, kind, d)
        if kind == 'mod':
            self.set(modText=f'{what}  ·  {os.path.basename(d)}' if d else 'Ninguno', hasMod=d is not None)
            if self.game:
                self.refresh_note()
            return
        text = f'{describe(d)}  ·  {os.path.basename(d.path)}' if d else 'Ninguno'  # the window cuts it to fit
        if kind == 'update':
            self.set(updateText=text, hasUpdate=d is not None)
            self.set(mk7NeedUpdate=self._mk7_missing_update())
            if self.game:
                self.refresh_note()
        else:
            self.set(dlcText=text, hasDlc=d is not None)

    @Slot()
    def chooseKeys(self):
        p = QFileDialog.getExistingDirectory(None, 'Carpeta con las claves de tu 3DS (boot9.bin, seeddb.bin)', self.st['keys'])
        if p:
            if not decrypt.have_keys(p):
                self.tell('No se encontraron las claves', 'Esa carpeta no contiene boot9.bin.', 'warn')
            self.st['keys'] = p
            decrypt.use_keys(p)
            if self.st.get('system') and not dumps.have_system_archives(pipeline.ARCHIVES):
                self.import_system(self.st['system'])  # a 3DS's own copy, chosen before the keys that open it
            self.refresh_files()

    @Slot()
    def chooseSystem(self):
        p = QFileDialog.getExistingDirectory(None, 'Archivos del sistema de tu 3DS: carpeta de usuario de Azahar o carpeta 0004009b copiada desde tu 3DS con GodMode9',
                                             self.st.get('system', ''))
        if p:
            if not self.import_system(p):
                if not self.system_locked:
                    self.tell('No se encontraron archivos del sistema de 3DS', HELP['system'][1], 'warn')
                elif decrypt.have_keys(self.st['keys']):
                    self.tell('No se pudieron abrir esos archivos', f'Esa es la carpeta correcta, pero no se pudieron descifrar sus archivos con el boot9.bin de '
                              f'{self.st["keys"]}. Se pueden abrir con las claves de la misma 3DS desde la que se copiaron.', 'warn')
                else:
                    lang = self._s.get('uiLang', 'es')
                    tr = i18n.STRINGS.get(lang, i18n.STRINGS['en'])
                    self.tell(tr['sys_locked_title'], tr['sys_locked_msg'], 'warn')
            self.refresh_files()

    @Slot(str)
    def explain(self, what):
        lang = self._s.get('uiLang', 'en')
        guides = i18n.HELP_GUIDES.get(lang, i18n.HELP_GUIDES['en'])
        self.tell(*guides.get(what, HELP[what]))

    def _autodetect_emu_sysdata_keys(self, folder):
        """If the user points at an Azahar/AzaharPlus/Citra folder that already has sysdata/boot9.bin locally, adopt it automatically."""
        cur_keys = self.st.get('keys', '')
        if cur_keys and os.path.isfile(os.path.join(cur_keys, 'boot9.bin')):
            return
        p = os.path.abspath(folder)
        for _ in range(5):
            cand = os.path.join(p, 'sysdata')
            if os.path.isfile(os.path.join(cand, 'boot9.bin')):
                self.st['keys'] = cand
                save_settings(self.st)
                decrypt.use_keys(cand)
                return
            parent = os.path.dirname(p)
            if parent == p:
                break
            p = parent

    def import_system(self, folder):
        """the system archives from a folder into the ones every build takes (pipeline.ARCHIVES), once: they stay for the next games"""
        self._autodetect_emu_sysdata_keys(folder)
        tmp = tempfile.mkdtemp(prefix='3diiu_sys_')  # for contents that need decrypting first
        self.system_locked = False  # the folder has them, as a 3DS keeps them, and they didn't decrypt: two testers were told "none there"
        try:
            got = dumps.import_system_archives(folder, pipeline.ARCHIVES, tmp)
        except decrypt.DecryptError:
            got, self.system_locked = [], True
        except (OSError, dumps.DumpError):
            got = []
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        if got or self.system_locked:  # a locked folder is kept: it's read again once the keys are chosen
            self.st['system'] = folder
            save_settings(self.st)
        return got

    def find_system(self, everywhere):
        """the system files from an emulator's folder on this PC, if the builder has none yet"""
        for folder in [] if dumps.have_system_archives(pipeline.ARCHIVES) else emulator_folders(everywhere):
            if self.import_system(folder) and dumps.have_system_archives(pipeline.ARCHIVES):
                break
        self.refresh_files()

    def came_back(self, state):
        """Back in this window, from Azahar's File > Set Up System Files say: what that left is taken without being pointed at, as the help
        says it is. Only the emulators' own folders are looked in, which costs nothing."""
        if state == Qt.ApplicationState.ApplicationActive and not self._s['building']:
            self.find_system(False)

    @Slot()
    def chooseOtp(self):
        p = QFileDialog.getOpenFileName(None, 'Archivo otp.bin de tu Wii U', os.path.dirname(self.st.get('otp', '')), 'otp.bin (otp.bin);;Todos los archivos (*.*)')[0]
        if p:
            self.st['otp'] = p
            self.refresh_files()

    @Slot(str)
    def setTarget(self, t):
        self.st['target'] = t
        self.set(target=t)
        self.refresh_files()

    @Slot()
    def chooseFolder(self):
        p = QFileDialog.getExistingDirectory(None, 'Dónde guardar el WUP', self.st.get('folder', ''))
        if p:
            self.st['folder'] = p
            self.setTarget('folder')

    @Slot(str)
    def pickCard(self, path):
        self.st['card'] = path
        self.setTarget('card')

    @Slot()
    def refreshCards(self):
        self.refresh_cards()
        self.refresh_files()

    def refresh_cards(self):
        cards = sd_cards()
        if self.st.get('card') not in cards:
            self.st['card'] = cards[0] if cards else ''
        self.set(cards=[dict(path=c, label=f'{c}    {"preparada para Wii U" if os.path.isdir(os.path.join(c, "wiiu")) else "unidad extraíble"}') for c in cards])

    def refresh_files(self):
        keys, otp = self.st['keys'], self.st.get('otp', '')
        needed = bool(self.game and self.game.encrypted())
        card, folder = self.st.get('card', ''), self.st.get('folder', '')
        if self._s['target'] == 'card':
            dest = f'{card}   {"Tarjeta de Wii U" if os.path.isdir(os.path.join(card, "wiiu")) else "Tarjeta SD"}' if card else 'No se detectó ninguna tarjeta SD'
        else:
            dest = short(folder, 54) if folder else 'Selecciona una carpeta...'
        have = decrypt.have_keys(keys)
        b9 = os.path.isfile(os.path.join(keys, 'boot9.bin')) if keys else False
        sd = os.path.isfile(os.path.join(keys, 'seeddb.bin')) if keys else False
        system = dumps.have_system_archives(pipeline.ARCHIVES)
        source = short(self.st['system'], 26) if self.st.get('system') else ''
        self.set(sysOk=system, sysText=(source or 'Configurados') if system else 'No configurados',
                 boot9Ok=b9 or have, seeddbOk=sd or have)  # short: the row has its pills beside it
        self.set(keysOk=have, keysNeeded=needed and not have,
                 keysText=short(keys, 26) if have else 'No configuradas' if needed else 'Solo para volcados cifrados',
                 otpOk=otp_ok(otp), otpText=short(otp, 26) if otp_ok(otp) else 'No seleccionado', destText=dest)

    # ---- updates (updater.py): every call that reaches the network or the disk runs on a worker, which reports through updateEvent
    @Slot()
    def windowShown(self):
        """The window's first frame, or run()'s timer when no frame comes: tells updater a downloaded version came up (or every update would
        be set aside after its first use), then, in a released app only, looks for a newer release a few seconds later"""
        if self.shown:
            return
        self.shown = True
        try:  # create()'s connection to every frame: the first was the one wanted
            QObject.disconnect(self.frames)
        except Exception:  # started() must run whatever happens to the connection
            pass
        threading.Thread(target=updater.started, daemon=True).start()  # it waits on the launch record's lock
        self.auto_check.start()

    def set_aside(self, failed):
        """whether a release newer than this app failed to start here: older failures it has moved past aren't worth a note"""
        mine = updater.tag_key(self._s['releaseTag'])
        return any(mine is None or updater.tag_key(t) > mine for t in failed)

    @Slot()
    def checkUpdate(self):
        self.check_update(True)

    def check_update(self, asked):
        """asked: the person pressed Check for updates, so a release that failed to start here before is offered again"""
        if self._s['updateState'] in ('downloading', 'unpacking', 'ready', 'restarting'):
            return  # the About line says what is under way
        if self.check_job and self.check_job.is_alive():
            if asked:  # the automatic check is under way: an asked one follows it, so its answer is shown
                self.ask_again = True
                self.set(updateState='checking', updateMessage='')
            return
        if asked:
            self.set(updateState='checking', updateMessage='')
        own = self._s['releaseTag']

        def job():
            release = updater.check(own, skip_failed=False) if asked else updater.check(own)
            self.updateEvent.emit('checked', (release, asked, updater.failed_tags(), updater.activated()))
        self.check_job = threading.Thread(target=job, daemon=True)
        self.check_job.start()

    @Slot()
    def startUpdate(self):
        """Update, or Try again: the whole update, which also clears a failed mark left on that release"""
        if self._s['updateState'] not in ('available', 'failed') or (self.update_job and self.update_job.is_alive()):
            return
        if not self.release:  # a version made ready before this start, whose restart failed: find its release again
            self.check_update(True)
            return
        release = self.release
        self.update_stop.clear()
        self.set(updateState='downloading', updateProgress=0, updateMessage='')

        def job():
            shown = [-1]

            def progress(done, size):
                percent = min(100, done * 100 // max(1, size))
                if percent != shown[0]:  # a signal per percent, not per piece
                    shown[0] = percent
                    self.updateEvent.emit('progress', percent)
            try:
                zip_path = updater.download(release, updater.home(), progress, self.update_stop.is_set)
                if zip_path is None:
                    self.updateEvent.emit('cancelled', None)
                    return
                self.updateEvent.emit('unpacking', None)
                updater.activate(updater.unpack(zip_path, updater.home()))
                self.updateEvent.emit('ready', updater.failed_tags())
            except updater.UpdateError as e:
                self.updateEvent.emit('failed', str(e))
            except Exception as e:  # anything else is said the same way, and the app carries on
                self.updateEvent.emit('failed', f'La actualización se detuvo: {e}')
        self.update_job = threading.Thread(target=job, daemon=True)
        self.update_job.start()

    @Slot()
    def cancelUpdate(self):
        self.update_stop.set()

    @Slot()
    def laterUpdate(self):
        self.set(updateState='')

    @Slot()
    def restartForUpdate(self):
        if self._s['updateState'] != 'ready':
            return
        if self._s['building']:
            self.tell('Hay una compilación en curso', 'Reinicia cuando termine la compilación o cancélala primero.', 'warn')
            return
        self.set(updateState='restarting', updateMessage='Iniciando la nueva versión...')  # no build starts meanwhile

        def job():
            exe = updater.current(updater.own_tag())
            self.updateEvent.emit('quit' if exe and updater.hand_over(exe, []) else 'restart failed', None)
        self.update_job = threading.Thread(target=job, daemon=True)
        self.update_job.start()

    @Slot(str, object)
    def update_event(self, what, value):
        """a worker's result, on the window's thread"""
        if what == 'checked':
            self.check_job = None  # its last act was to send this: a check asked for meanwhile can start, though the thread may not have ended
            release, asked, failed, ready = value
            self.set(updateSetAside=self.set_aside(failed))
            if self.ask_again and not asked:
                self.ask_again = False
                self.check_update(True)
                return
            if self._s['updateState'] in ('downloading', 'unpacking', 'ready', 'restarting'):
                return
            if release:
                self.release = release
                self.set(updateState='ready' if release.tag == ready else 'available', updateTitle=release.title,
                         updateNotes=release.notes[:400], updateMessage='')  # ready: downloaded already, and Later was pressed
            elif asked:
                self.set(updateState='none')
        elif what == 'progress':
            self.set(updateProgress=value)
        elif what == 'cancelled':
            self.set(updateState='available', updateProgress=0)
        elif what == 'unpacking':
            self.set(updateState='unpacking', updateProgress=100)
        elif what == 'ready':
            self.set(updateState='ready', updateSetAside=self.set_aside(value), updateMessage='')
        elif what == 'failed':
            self.set(updateState='failed', updateMessage=value)
        elif what == 'restart failed':
            self.set(updateState='failed', updateMessage='La nueva versión no se inició, por lo que esta versión seguirá ejecutándose.')
        elif what == 'quit':
            self.stop_for_close()  # a build left running would go on behind the new window
            QApplication.quit()

    # ---- building
    @Slot()
    def build(self):
        if self._s['building'] or self._s['updateState'] == 'restarting':
            return
        # Unified Build button: if there are waiting items in the queue, run the queue automatically
        if any(j['status'] == 'waiting' for j in self._queue_jobs):
            if 0 <= self._editing_queue_idx < len(self._queue_jobs):
                self.saveQueueEdit()
            self.runQueue()
            return
        if not self.game:
            return
        if self._mk7_missing_update():
            self.tell('Actualización v1.2 obligatoria', 'Mario Kart 7 con Online Pretendo requiere adjuntar su Actualización v1.2 antes de compilar.', 'warn')
            return
        if not self._s['rootOk']:
            self.tell('Falta el motor de compilación', 'La carpeta engine, junto a 3Dii U Builder.exe, contiene el recompilador y su cadena de herramientas. Vuelve a copiar '
                                                     'toda la carpeta 3Dii U Builder, incluida la carpeta engine.', 'error')
            return
        out_fmt = self._s.get('outputFormat') or 'wup'
        if out_fmt != 'homebrew' and not otp_ok(self.st.get('otp', '')):
            self.tell('Falta otp.bin', 'Selecciona el otp.bin de tu Wii U (1024 bytes), o cambia el formato a Homebrew (.wuhb).', 'warn')
            return
        dest = self.st.get('card', '') if self._s['target'] == 'card' else self.st.get('folder', '')
        if not dest or not os.path.isdir(dest):
            self.tell('¿Dónde quieres guardarlo?', 'Selecciona una tarjeta SD o una carpeta para el juego.', 'warn')
            return
        self.find_system(True)
        if not dumps.have_system_archives(pipeline.ARCHIVES):
            self.tell('Faltan los archivos del sistema de 3DS', HELP['system'][1], 'warn')
            return
        save_settings(self.st)
        argv = [sys.executable, '--pipeline'] if FROZEN else [sys.executable.replace('pythonw.exe', 'python.exe'), '-u', os.path.join(HERE, 'pipeline.py')]
        argv += ['--game', self.game.path, '--output-format', out_fmt, '--card' if self._s['target'] == 'card' else '--out', dest, '--keys', self.st['keys'], '--jobs', str(self._perf_jobs())]
        if out_fmt != 'homebrew' or otp_ok(self.st.get('otp', '')):
            argv += ['--otp', self.st['otp']]
        for kind in ('update', 'dlc'):
            if getattr(self, kind):
                argv += [f'--{kind}', getattr(self, kind).path]
        if self.mod:
            argv += ['--mod', self.mod]
            if self._s.get('separateMod'):
                argv += ['--separate-mod']
                if self._s.get('vanillaSave'):
                    argv += ['--vanilla-save']
        if self._s.get('isMarioKart7') and self._s.get('ctgp7Enabled'):
            if not (self._s.get('ctgp7Valid') and self._s.get('ctgp7Path') and os.path.exists(self._s['ctgp7Path'])):
                self.tell('Falta el archivo de CTGP-7', 'Selecciona ctgp-7_cia_offline_installer.zip, CTGP-7_Downloader.3dsx o la carpeta de CTGP-7 antes de compilar.', 'warn')
                return
            argv += ['--ctgp7', self._s['ctgp7Path']]
        if self._s.get('hdPackAvailable') and self._s.get('hdPackEnabled') and self._s.get('hdPackPath'):
            argv += ['--hd-pack', self._s['hdPackPath']]
            if not self.mod and self._s.get('separateMod'):
                argv += ['--separate-mod']
                if self._s.get('vanillaSave'):
                    argv += ['--vanilla-save']
        if self._s.get('lanMultiplayer'):
            argv += ['--lan-multiplayer']
        argv += ['--art-style', self._s['artStyle'], '--ui-lang', self._s['uiLang']]
        if self.art:
            argv += ['--art', self.art]
        if self._s['artStyle'] == 'console':
            argv += ['--tdb', covers_folder()]
        argv += ['--name', self._s['gameName'], '--publisher', self._s['maker']]
        eff_icon_art = self.rom_hq_icon if self._s['iconFromRom'] else (self.icon_art or self.art or self.rom_hq_icon)
        if eff_icon_art and os.path.isfile(eff_icon_art):
            argv += ['--icon-art', eff_icon_art]
        if self.bezel:
            argv += ['--pad-bezel', self.bezel]
        if self.pad_art:
            argv += ['--pad-art', self.pad_art]
        smode = self._s.get('bootSoundMode') or 'jingle'
        argv += ['--boot-sound-mode', smode]
        if smode == 'custom' and self.game_sound:
            argv += ['--boot-sound', self.game_sound]
        if self.save_in:
            argv += ['--save', self.save_in]
        self.log_lines, self.result, self.cancelled = [], None, False
        stages = [i18n.tr_stage(n, self._s['uiLang']) for n, _ in pipeline.stages_for(out_fmt) if n != 'Copying' or self._s['target'] == 'card']
        self.set(building=True, view='building', stages=stages, stage=0, failed=False, progress=0.0, detail='Iniciando...', log='')
        self.proc = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace',
                                     creationflags=NO_WINDOW, start_new_session=not WIN, env=dict(os.environ, PYTHONIOENCODING='utf-8'))
        threading.Thread(target=self.read, args=(self.proc,), daemon=True).start()
        self.timer.start(100)

    def read(self, proc):
        for line in proc.stdout:
            self.lines.put(line.rstrip('\n'))
        proc.wait()
        self.lines.put(None)

    def poll(self):
        done, logged, queue_dirty = False, False, False
        try:
            while True:
                line = self.lines.get_nowait()
                if line is None:
                    done = True
                    break
                if line.startswith('@stage '):
                    name = i18n.tr_stage(line[7:], self._s['uiLang'])
                    if name in self._s['stages']:
                        self.set(stage=self._s['stages'].index(name))
                    if 0 <= self._queue_active < len(self._queue_jobs):
                        if self._queue_jobs[self._queue_active]['stageText'] != name:
                            self._queue_jobs[self._queue_active]['stageText'] = name
                            queue_dirty = True
                elif line.startswith('@progress '):
                    p = float(line.split()[1]) / 100
                    self.set(progress=p)  # the pipeline's 0-100; the window's bars go 0 to 1
                    if 0 <= self._queue_active < len(self._queue_jobs):
                        prev = self._queue_jobs[self._queue_active].get('progress', 0.0)
                        if abs(p - prev) >= 0.005 or p in (0.0, 1.0):
                            self._queue_jobs[self._queue_active]['progress'] = p
                            queue_dirty = True
                elif line.startswith(('@done ', '@error ')):
                    self.result = line
                else:
                    self.log_lines.append(line)
                    logged = True
                    if line.strip():
                        self.set(detail=short(line.strip(), 96, end=True))
        except queue.Empty:
            pass
        if queue_dirty:
            self._sync_queue_view()
        if logged:
            self._s['log'] = '\n'.join(self.log_lines[-500:])
            self.logChanged.emit()
        if not done:
            return
        self.timer.stop()
        if 0 <= self._queue_active < len(self._queue_jobs):
            job = self._queue_jobs[self._queue_active]
            if self.result and self.result.startswith('@done '):
                job['status'] = 'done'
                job['progress'] = 1.0
                job['stageText'] = 'OK'
            elif self.cancelled:
                job['status'] = 'waiting'
                job['progress'] = 0.0
                job['stageText'] = ''
            else:
                job['status'] = 'failed'
                job['stageText'] = 'Error'
            self._queue_active = -1
            self._sync_queue_view()
            if not self.cancelled and self._s['queueRunning']:
                nxt = next((i for i, j in enumerate(self._queue_jobs) if j['status'] == 'waiting'), -1)
                if nxt >= 0:
                    self._start_queue_job(nxt)
                    return
            self.set(queueRunning=False)
        if self.result and self.result.startswith('@done '):
            self._clear_error_log()
            where = self.result[6:]
            is_wuhb = where.lower().endswith('.wuhb') or (self._s.get('outputFormat') == 'homebrew')
            msg = (f'{self._s["gameName"]} se guardó en tu tarjeta SD, en install\\{os.path.basename(where)}. Inserta la tarjeta en tu Wii U e instálalo con WUP '
                   f'Installer GX2.' if self._s['target'] == 'card' else
                   f'El paquete se guardó en {where}.')
            self.set(building=False, view='done', stage=len(self._s['stages']), where=where, ttWuhbOnly=is_wuhb,
                     resultText=msg)
            self._reset_after_build()
            self._silent_clean_temp(background=True)
            self.buildsCompleted.emit()
        elif self.cancelled:
            self.set(building=False, view='form')
            self._silent_clean_temp(background=True)
        else:
            rc = getattr(self.proc, 'returncode', None)
            err_msg = self.result[7:] if self.result else f'La compilación se detuvo sin código de éxito (código {rc}).'
            if err_msg:
                self.log_lines.append(f'[ERROR] {err_msg}')
            if rc is not None:
                self.log_lines.append(f'[EXIT CODE] {rc}')
            self._s['log'] = '\n'.join(self.log_lines[-500:])
            self.logChanged.emit()
            self._write_error_log(err_msg)
            self.set(building=False, view='failed', failed=True,
                     resultText=err_msg)
            self._silent_clean_temp(background=True)

    def _reset_after_build(self):
        """Clear both the build queue and the compiler form once compilation finishes and hands off to Wii U Transfer Tools."""
        self._queue_jobs = []
        self._queue_active = -1
        self._editing_queue_idx = -1
        self.game = None
        self.update = self.dlc = self.mod = None
        self.art = self.icon_art = self.pad_art = self.bezel = self.game_sound = self.save_in = None
        self.rom_hq_icon = None
        self._sync_queue_view()
        self.set(
            hasGame=False, hasRomIcon=False, gameName='', maker='', badge='', known=False,
            icon='', meta='', releaseText='',
            updateText='Ninguno', hasUpdate=False, dlcText='Ninguno', hasDlc=False,
            modText='Ninguno', hasMod=False,
            artText=NO_ART, hasArt=False, artUrl='',
            iconText=NO_ART, hasIconArt=False, iconArtUrl='', tileUrl='',
            padArtText=NO_PAD_ART, hasPadArt=False, padArtUrl='',
            gameSoundText=NO_GAME_SOUND, hasGameSound=False,
            saveText=NO_SAVE, hasSave=False,
            isMk7=False, isMarioKart7=False, ctgp7Enabled=False, ctgp7Valid=False, ctgp7Summary='', ctgp7Path='', mk7NeedUpdate=False, iconFromRom=False,
            hdPackAvailable=False, hdPackEnabled=False, hdPackPath='', hdPackInfo='',
            lanMultiplayer=False,
            view='form', building=False, progress=0.0, detail='',
        )

    def _clear_error_log(self):
        """Remove root log.txt once a build succeeds."""
        for p in (error_log_path(), os.path.join(os.environ.get('THREEDII_WORK') or pipeline.WORK, 'log.txt')):
            try:
                if os.path.isfile(p):
                    os.remove(p)
            except OSError:
                pass

    def _write_error_log(self, error_msg):
        """Write a complete diagnostic log.txt in the app root folder when a build fails."""
        stage_idx = self._s.get('stage', -1)
        stages = self._s.get('stages', [])
        stage_name = stages[stage_idx] if 0 <= stage_idx < len(stages) else 'Desconocida'
        header = [
            f'=== {APP} {VERSION} — Registro de error ===',
            f'Fecha:        {datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")}',
            f'Sistema:      {platform.platform()} ({platform.machine()})',
            f'Juego:        {self._s.get("gameName", "")} ({self._s.get("meta", "")})',
            f'Archivo ROM:  {self.game.path if self.game else "-"}',
            f'Actualización:{self.update.path if self.update else "Ninguna"}',
            f'DLC:          {self.dlc.path if self.dlc else "Ninguno"}',
            f'Mod:          {self.mod or "Ninguno"}',
            f'Partida 3DS:  {self.save_in or "Ninguna"}',
            f'Estilo arte:  {self._s.get("artStyle", "")} | Icono ROM: {self._s.get("iconFromRom", False)}',
            f'Destino:      {self._s.get("target", "")} -> {self._s.get("destText", "")}',
            f'Etapa fallo:  {stage_name} ({round(self._s.get("progress", 0.0) * 100)}%)',
            f'Error:        {error_msg}',
            '',
            '--- Salida completa del compilador ---',
        ]
        body = '\n'.join(header + self.log_lines) + '\n'
        for path in (error_log_path(), os.path.join(os.environ.get('THREEDII_WORK') or pipeline.WORK, 'log.txt')):
            try:
                with open(path, 'w', encoding='utf-8') as f:
                    f.write(body)
                return
            except OSError:
                continue

    @Slot()
    def cancel(self):
        if self.proc and self.proc.poll() is None:
            self.cancelled = True
            self.set(detail='Deteniendo...')
            if WIN:  # the build's own compilers go too
                subprocess.run(['taskkill', '/T', '/F', '/PID', str(self.proc.pid)], creationflags=NO_WINDOW, capture_output=True)
            else:
                import signal
                os.killpg(os.getpgid(self.proc.pid), signal.SIGTERM)

    @Slot()
    def back(self):
        self.set(view='form')

    @Slot()
    def openFolder(self):
        where = self._s['where']
        if os.path.isdir(where):
            os.startfile(where) if WIN else subprocess.Popen(['open' if sys.platform == 'darwin' else 'xdg-open', where])

    @Slot(result=bool)
    def busy(self):
        return bool(self.proc and self.proc.poll() is None)

    def stop_for_close(self):
        """the app is quitting: a build and an update download stop with it"""
        self.cancel()
        self.cancelUpdate()
        self._tt_cancel.set()
        if self._tt_server:
            self._tt_server.stop()
        if self._tt_android_http:
            self._tt_android_http.stop()
        # Silent direct deletion of temporary builder_work on exit (never fills Recycle Bin)
        self._silent_clean_temp(background=False)

    # ---- Wii U Transfer Tools (Network NFSA server, USB, SD, Android & SD Installer)
    def _tt_effective_dirs(self):
        """Return directories scanned by Wii U Transfer Tools.
        If user picked a temporary folder inside Transfer Tools, use only that folder temporarily.
        Otherwise, automatically include the compiler's output folder, the default root Builds folder, and SD card."""
        if self._tt_temp_dir and os.path.isdir(self._tt_temp_dir):
            return [self._tt_temp_dir]
        raw = [self.st.get('folder', ''), default_builds_dir(), self.st.get('card', '')]
        out = []
        seen = set()
        for d in raw:
            if d and os.path.isdir(d):
                k = os.path.normcase(os.path.abspath(d))
                if k not in seen:
                    seen.add(k)
                    out.append(d)
        if not out:
            def_dir = default_builds_dir()
            try:
                os.makedirs(def_dir, exist_ok=True)
            except OSError:
                pass
            out.append(def_dir)
        return out

    def _enrich_tt_thumbs(self, pkgs):
        """Attach game cover/icon thumbnails to compiled WUP packages."""
        cdir = covers_folder()
        lib = self.st.get('library', [])
        lib_by_plain = {}
        for g in lib:
            art = (self.st.get('icon_art', {}).get(g['id']) or self.st.get('art', {}).get(g['id'])
                   or os.path.join(cdir, (covers.game_code(g.get('product', '')) or '-') + '.jpg'))
            thumb = QUrl.fromLocalFile(art).toString() if art and os.path.isfile(art) else g.get('icon', '')
            if thumb:
                lib_by_plain[covers.plain(g.get('name', ''))] = thumb
        compat_by_wup = {}
        for pid, info in self._compat_raw.items():
            if not pid.startswith('_') and isinstance(info, dict) and info.get('title_id'):
                compat_by_wup[info['title_id'].upper()] = (pid, info.get('name', ''))
        cat_by_plain = {covers.plain(c['name']): (c['code'], c.get('creg', 'US')) for c in self._catalog_raw if c.get('name') and c.get('code')}
        for p in pkgs:
            thumb = ''
            wup_tid = (p.get('wup_tid') or '').upper()
            cname = p.get('name', '').replace('_', ' ')
            plain_nm = covers.plain(cname)
            if plain_nm in lib_by_plain:
                thumb = lib_by_plain[plain_nm]
            if not thumb and wup_tid in compat_by_wup:
                _pid, nm = compat_by_wup[wup_tid]
                pn = covers.plain(nm)
                if pn in lib_by_plain:
                    thumb = lib_by_plain[pn]
                elif pn in cat_by_plain:
                    code, creg = cat_by_plain[pn]
                    thumb = self._thumb_for_code(code, cdir, creg)
            if not thumb and plain_nm in cat_by_plain:
                code, creg = cat_by_plain[plain_nm]
                thumb = self._thumb_for_code(code, cdir, creg)
            if not thumb and plain_nm:
                # Partial match fallback for shortened folder names (e.g. "BOXBOY" -> "BOXBOY!")
                for k, (code, creg) in cat_by_plain.items():
                    if k.startswith(plain_nm) or plain_nm.startswith(k):
                        if min(len(k), len(plain_nm)) >= 5:
                            thumb = self._thumb_for_code(code, cdir, creg)
                            break
            p['thumb'] = thumb
        return pkgs

    @Slot()
    def refreshTransferTools(self):
        dirs = self._tt_effective_dirs()
        display_src = self._tt_temp_dir if (self._tt_temp_dir and os.path.isdir(self._tt_temp_dir)) else (self.st.get('folder') or default_builds_dir())
        using_temp = bool(self._tt_temp_dir and os.path.isdir(self._tt_temp_dir))
        def worker():
            try:
                pkgs = self._enrich_tt_thumbs(transfer_tools.scan_wup_packages_multi(dirs))
            except Exception:
                pkgs = []
            try:
                drives = transfer_tools.detect_removable_drives()
            except Exception:
                drives = []
            try:
                androids = transfer_tools.detect_android_devices()
            except Exception:
                androids = []
            try:
                ip = transfer_tools.get_local_ip()
            except Exception:
                ip = '127.0.0.1'
            self.ttEvent.emit('scan', dict(src=display_src, using_temp=using_temp, pkgs=pkgs, drives=drives, androids=androids, ip=ip))
            latest = transfer_tools.fetch_latest_release()
            qr_path = ''
            if latest.get('apk_url') and latest.get('apk_url') != transfer_tools.ANDROID_APK_URL:
                qr_path = transfer_tools.ensure_qr_for_url(latest['apk_url'], covers_folder())
            self.ttEvent.emit('latest', dict(version=latest.get('version', transfer_tools.DEFAULT_TT_VERSION),
                                             apk_url=latest.get('apk_url', transfer_tools.ANDROID_APK_URL),
                                             qr_path=qr_path))
        threading.Thread(target=worker, daemon=True).start()

    @Slot()
    def chooseTransferSourceDir(self):
        """Temporarily browse another folder inside Wii U Transfer Tools without altering the compiler's saved output folder."""
        start = self._tt_temp_dir or self.st.get('folder') or default_builds_dir()
        p = QFileDialog.getExistingDirectory(None, self._s['tr'].get('tt_source_dir', 'Compiled games folder (WUP)'), start)
        if p and os.path.isdir(p):
            self._tt_temp_dir = p
            self.set(ttSourceDir=p, ttUsingTempDir=True, ttDoneText='', ttErrorText='')
            if self._tt_server and self._tt_server.is_running:
                self._tt_server.set_root(p, extra_roots=[])
            self.refreshTransferTools()

    @Slot()
    def resetTransferSourceDir(self):
        """Return Wii U Transfer Tools to automatic detection (compiler folder + default Builds folder)."""
        self._tt_temp_dir = ''
        dirs = self._tt_effective_dirs()
        self.set(ttSourceDir=self.st.get('folder') or default_builds_dir(), ttUsingTempDir=False, ttDoneText='', ttErrorText='')
        if self._tt_server and self._tt_server.is_running and dirs:
            self._tt_server.set_root(dirs[0], extra_roots=dirs[1:])
        self.refreshTransferTools()

    @Slot('QVariantList')
    def toggleTransferServer(self, selected_names):
        if self._tt_server and self._tt_server.is_running:
            self._tt_timer.stop()
            self._tt_server.stop()
            self.set(ttServerRunning=False, ttClients=0, ttSpeedText='0 MB/s', ttCurrentPkg='')
            return
        dirs = self._tt_effective_dirs()
        if not dirs:
            self.set(ttErrorText=self._s['tr'].get('tt_no_pkgs', 'No compiled WUP packages found.'))
            return
        allowed = set(str(n) for n in (selected_names or []) if n)
        try:
            self._tt_server = transfer_tools.TransferServer(
                dirs[0], tcp_port=transfer_tools.TCP_PORT,
                allowed_names=allowed or None, extra_roots=dirs[1:],
            )
            self._tt_server.start()
            self._tt_timer.start()
            self.set(ttServerRunning=True, ttLocalIp=transfer_tools.get_local_ip(), ttClients=0, ttSpeedText='0 MB/s', ttCurrentPkg='', ttErrorText='', ttDoneText='')
        except OSError as e:
            self.set(ttServerRunning=False, ttErrorText=str(e))

    def _poll_tt_server(self):
        if not self._tt_server or not self._tt_server.is_running:
            self._tt_timer.stop()
            return
        st = self._tt_server.get_stats(reset_window=True)
        mb_s = st['bytes_sent_window'] / (0.8 * 1024 * 1024)
        self.set(ttClients=st['client_count'], ttSpeedText=f'{mb_s:.1f} MB/s', ttCurrentPkg=st['current_pkg'])

    @Slot(str)
    def selectUsbDrive(self, path):
        self.set(ttSelectedUsb=path, ttErrorText='', ttDoneText='')

    @Slot()
    def chooseUsbDest(self):
        p = QFileDialog.getExistingDirectory(None, self._s['tr'].get('tt_dest_usb', 'USB Drive'), self._s.get('ttSelectedUsb', ''))
        if p:
            self.set(ttSelectedUsb=p, ttErrorText='', ttDoneText='')

    @Slot(str)
    def selectSdDrive(self, path):
        self.set(ttSelectedSd=path, ttErrorText='', ttDoneText='')

    @Slot()
    def chooseSdDest(self):
        p = QFileDialog.getExistingDirectory(None, self._s['tr'].get('tt_dest_sd', 'SD Card'), self._s.get('ttSelectedSd', ''))
        if p:
            self.set(ttSelectedSd=p, ttErrorText='', ttDoneText='')

    @Slot(str)
    def selectAndroidDevice(self, dev_id):
        self.set(ttSelectedAndroidId=dev_id, ttManualAndroidDir='', ttErrorText='', ttDoneText='')

    @Slot()
    def chooseAndroidManualDir(self):
        p = QFileDialog.getExistingDirectory(None, self._s['tr'].get('tt_dest_android', 'Android'), self._s.get('ttManualAndroidDir', ''))
        if p:
            self.set(ttManualAndroidDir=p, ttSelectedAndroidId='', ttErrorText='', ttDoneText='')

    def _resolve_pkg_paths(self, selected_paths):
        paths = [str(p) for p in (selected_paths or []) if p and os.path.isdir(str(p))]
        if not paths:
            paths = [p['path'] for p in self._s.get('ttPackages', []) if p.get('path') and os.path.isdir(p['path'])]
        return paths

    def _start_copy_job(self, paths, mode, dest_info):
        if self._s['ttBusy']:
            return
        if not paths:
            self.set(ttErrorText=self._s['tr'].get('tt_no_pkgs', 'No compiled WUP packages found.'))
            return
        self._tt_cancel.clear()
        self.set(ttBusy=True, ttProgress=0.0, ttStatusText='', ttDoneText='', ttErrorText='')

        def worker():
            try:
                import time as _time
                last_emit = [0.0]
                last_name = ['']

                def prog(frac, name):
                    now = _time.monotonic()
                    # Throttle UI updates (~8/s max) so Qt event loop never freezes during fast USB/SD copies
                    if frac >= 1.0 or name != last_name[0] or (now - last_emit[0]) >= 0.12:
                        last_emit[0] = now
                        last_name[0] = name
                        self.ttEvent.emit('progress', (frac, name))

                if mode == 'android':
                    transfer_tools.copy_packages_to_android(paths, dest_info, prog, self._tt_cancel)
                else:
                    transfer_tools.copy_packages_to_install(paths, dest_info['path'], prog, self._tt_cancel)
                if self._tt_cancel.is_set():
                    self.ttEvent.emit('cancelled', None)
                else:
                    self.ttEvent.emit('done', mode)
            except Exception as e:
                self.ttEvent.emit('error', str(e))
        threading.Thread(target=worker, daemon=True).start()

    @Slot('QVariantList')
    def sendToUsb(self, selected_paths):
        dest = self._s.get('ttSelectedUsb', '')
        if not dest or not os.path.isdir(dest):
            self.set(ttErrorText=self._s['tr'].get('tt_no_drive', 'Select a USB drive'))
            return
        self._start_copy_job(self._resolve_pkg_paths(selected_paths), 'usb', {'path': dest})

    @Slot('QVariantList')
    def sendToSd(self, selected_paths):
        dest = self._s.get('ttSelectedSd', '')
        if not dest or not os.path.isdir(dest):
            self.set(ttErrorText=self._s['tr'].get('tt_no_drive', 'Select an SD card'))
            return
        self._start_copy_job(self._resolve_pkg_paths(selected_paths), 'sd', {'path': dest})

    @Slot('QVariantList')
    def sendToAndroid(self, selected_paths):
        manual = self._s.get('ttManualAndroidDir', '')
        if manual and os.path.isdir(manual):
            self._start_copy_job(self._resolve_pkg_paths(selected_paths), 'android', {'kind': 'folder', 'path': manual})
            return
        sel_id = self._s.get('ttSelectedAndroidId', '')
        dev = next((d for d in self._s.get('ttAndroidDevices', []) if d.get('id') == sel_id), None)
        if not dev and self._s.get('ttAndroidDevices'):
            dev = self._s['ttAndroidDevices'][0]
        if dev:
            self._start_copy_job(self._resolve_pkg_paths(selected_paths), 'android', dev)
            return
        # No Android auto-detected: immediately open native folder picker so the user can pick their device/folder in 1 click
        p = QFileDialog.getExistingDirectory(None, self._s['tr'].get('tt_dest_android', 'Target Android Device'), '')
        if p and os.path.isdir(p):
            self.set(ttManualAndroidDir=p, ttSelectedAndroidId='', ttErrorText='', ttDoneText='')
            self._start_copy_job(self._resolve_pkg_paths(selected_paths), 'android', {'kind': 'folder', 'path': p})

    @Slot('QVariantList')
    def toggleAndroidWifiShare(self, selected_paths):
        if self._tt_android_http and self._tt_android_http.is_running:
            self._tt_android_http.stop()
            self._tt_android_http = None
            self.set(ttAndroidWifiRunning=False, ttAndroidWifiUrl='', ttAndroidWifiQrUrl='')
            return
        paths = self._resolve_pkg_paths(selected_paths)
        if not paths:
            self.set(ttErrorText=self._s['tr'].get('tt_no_pkgs', 'No compiled WUP packages found.'))
            return
        try:
            srv = transfer_tools.AndroidHttpServer(paths, port=transfer_tools.ANDROID_HTTP_PORT)
            url = srv.start()
            self._tt_android_http = srv
            self.set(ttAndroidWifiRunning=True, ttAndroidWifiUrl=url, ttAndroidWifiQrUrl='', ttErrorText='', ttDoneText='')

            def make_qr():
                qr_p = transfer_tools.ensure_qr_for_url(url, covers_folder())
                if qr_p and os.path.isfile(qr_p):
                    self.ttEvent.emit('android_qr', QUrl.fromLocalFile(qr_p).toString())
            threading.Thread(target=make_qr, daemon=True).start()
        except OSError as e:
            self.set(ttAndroidWifiRunning=False, ttErrorText=str(e))

    @Slot()
    def openCompiledFolder(self):
        dirs = self._tt_effective_dirs()
        target = dirs[0] if dirs else default_builds_dir()
        if os.path.isdir(target):
            if WIN:
                os.startfile(target)
            else:
                subprocess.Popen(['xdg-open', target])

    @Slot()
    def cancelTransferCopy(self):
        self._tt_cancel.set()

    @Slot()
    def installTransferToolsToSd(self):
        if self._s['ttSdInstalling']:
            return
        drives = transfer_tools.detect_removable_drives()
        sel_sd = self._s.get('ttSelectedSd', '')
        wiiu_sd = (sel_sd if sel_sd and os.path.isdir(sel_sd) else '') or next((d['path'] for d in drives if d.get('is_wiiu_sd')), '')
        if not wiiu_sd or not os.path.isdir(wiiu_sd):
            wiiu_sd = QFileDialog.getExistingDirectory(None, self._s['tr'].get('tt_pick_sd_title', 'Select your Wii U SD card'), '')
        if not wiiu_sd or not os.path.isdir(wiiu_sd):
            return
        self.set(ttSdInstalling=True, ttSdInstallMsg=self._s['tr'].get('tt_installing_sd', 'Installing Wii U Transfer Tools to SD card...'))

        def worker():
            try:
                ver = transfer_tools.install_wiiu_transfer_tools_to_sd(wiiu_sd)
                self.ttEvent.emit('sd_ok', ver)
            except Exception as e:
                self.ttEvent.emit('sd_err', str(e))
        threading.Thread(target=worker, daemon=True).start()

    @Slot(str, object)
    def _on_tt_event(self, kind, val):
        tr = self._s['tr']
        if kind == 'scan':
            drives = val['drives']
            androids = val['androids']
            usb_cur = self._s.get('ttSelectedUsb', '')
            if not usb_cur or not os.path.isdir(usb_cur):
                non_sd = [d['path'] for d in drives if not d.get('is_wiiu_sd')]
                usb_cur = non_sd[0] if non_sd else (drives[0]['path'] if drives else '')
            sd_cur = self._s.get('ttSelectedSd', '')
            if not sd_cur or not os.path.isdir(sd_cur):
                wiiu_sds = [d['path'] for d in drives if d.get('is_wiiu_sd')]
                sd_cur = wiiu_sds[0] if wiiu_sds else (drives[0]['path'] if drives else '')
            and_id = self._s.get('ttSelectedAndroidId', '')
            if not any(d.get('id') == and_id for d in androids):
                and_id = androids[0]['id'] if androids else ''
            self.set(
                ttSourceDir=val['src'], ttUsingTempDir=bool(val.get('using_temp', False)),
                ttPackages=val['pkgs'], ttDrives=drives,
                ttSelectedUsb=usb_cur, ttSelectedSd=sd_cur,
                ttAndroidDevices=androids, ttSelectedAndroidId=and_id, ttLocalIp=val['ip'],
            )
        elif kind == 'progress':
            frac, name = val
            self.set(ttProgress=float(frac), ttStatusText=name)
        elif kind == 'done':
            msg = tr.get('tt_done_android') if val == 'android' else tr.get('tt_done_wiiu')
            self.set(ttBusy=False, ttProgress=1.0, ttStatusText='', ttDoneText=msg, ttErrorText='')
        elif kind == 'cancelled':
            self.set(ttBusy=False, ttProgress=0.0, ttStatusText='')
        elif kind == 'error':
            self.set(ttBusy=False, ttErrorText=str(val))
        elif kind == 'sd_ok':
            ver_txt = f' (v{val})' if isinstance(val, str) and val and not (':' in val or '\\' in val) else ''
            self.set(ttSdInstalling=False, ttSdInstallMsg=tr.get('tt_installed_sd_ok', 'Wii U Transfer Tools installed on SD card.') + ver_txt)
        elif kind == 'sd_err':
            self.set(ttSdInstalling=False, ttSdInstallMsg=str(val))
        elif kind == 'latest':
            upd = dict(ttLatestVersion=val['version'], androidApkUrl=val['apk_url'])
            if val.get('qr_path') and os.path.isfile(val['qr_path']):
                upd['qrAndroidUrl'] = QUrl.fromLocalFile(val['qr_path']).toString()
            self.set(**upd)
        elif kind == 'android_qr':
            self.set(ttAndroidWifiQrUrl=str(val))

    @Slot()
    def openReportModal(self):
        self.set(reportOpen=True, reportBusy=False, reportStatus='', reportOk=False)

    @Slot()
    def closeReportModal(self):
        if not self._s.get('reportBusy'):
            self.set(reportOpen=False, reportStatus='', reportOk=False)

    @Slot(str, str, str, str, str, bool)
    def submitReport(self, game_title, region_format, category, description, contact, include_log):
        if self._s.get('reportBusy'):
            return
        tr = i18n.STRINGS.get(self._s.get('uiLang', 'es'), i18n.STRINGS['en'])
        if not (game_title or '').strip():
            self.set(reportOk=False, reportStatus=tr.get('rep_err_game', 'Please enter the game title.'))
            return
        if not (description or '').strip():
            self.set(reportOk=False, reportStatus=tr.get('rep_err_desc', 'Please add a short description.'))
            return
        self.set(reportBusy=True, reportOk=False, reportStatus=tr.get('rep_sending', 'Sending...'))
        log_text = self._s.get('log', '') if include_log else ''

        def worker():
            ok, msg = reports.send_report(VERSION, game_title, region_format, category, description, contact, log_text)
            self.reportDone.emit(ok, msg)

        threading.Thread(target=worker, daemon=True).start()

    @Slot(bool, str)
    def _on_report_done(self, ok, msg):
        tr = i18n.STRINGS.get(self._s.get('uiLang', 'es'), i18n.STRINGS['en'])
        if ok:
            self.set(reportBusy=False, reportOk=True,
                     reportStatus=tr.get('rep_ok_sent', 'Report sent!'))
        elif msg == 'not_configured':
            self.set(reportBusy=False, reportOk=False,
                     reportStatus=tr.get('rep_err_cfg', 'REPORT_ENDPOINT_URL is not configured.'))
        else:
            self.set(reportBusy=False, reportOk=False,
                     reportStatus=tr.get('rep_err_send', 'Could not send: ') + str(msg))

    @Slot()
    def openGameBanana(self):
        if not self.game:
            return
        tr = i18n.STRINGS.get(self._s.get('uiLang', 'es'), i18n.STRINGS['en'])
        self._gb_game_id = None
        self._gb_page = 1
        self._gb_query = ''
        self.set(gbOpen=True, gbBusy=True, gbMore=False, gbItems=[], gbStatus=tr.get('gb_loading', 'Searching GameBanana...'))
        names = [self._s.get('gameName', ''), getattr(self.game, 'name', '')]
        names = [n for n in dict.fromkeys(names) if n]
        cache_dir = covers_folder()

        def worker():
            try:
                found, best = modsite.games(names)
                gid = best or (found[0]['id'] if found else None)
                if not gid:
                    self.gbResults.emit([], False, tr.get('gb_empty', 'No mods found on GameBanana for this game.'), False)
                    return
                self._gb_game_id = gid
                items, more = modsite.page(gid, 1, '', cache_dir)
                for it in items:
                    if it.get('picture') and os.path.isfile(it['picture']):
                        it['pictureUrl'] = QUrl.fromLocalFile(it['picture']).toString()
                    else:
                        it['pictureUrl'] = ''
                status = '' if items else tr.get('gb_empty', 'No mods found on GameBanana for this game.')
                self.gbResults.emit(items, bool(more), status, False)
            except Exception as e:
                self.gbResults.emit([], False, str(e), False)

        threading.Thread(target=worker, daemon=True).start()

    @Slot()
    def closeGameBanana(self):
        if not self._s.get('gbBusy'):
            self.set(gbOpen=False, gbStatus='')

    @Slot(str, bool)
    def searchGameBanana(self, query, load_more):
        if not self._gb_game_id or self._s.get('gbBusy'):
            return
        tr = i18n.STRINGS.get(self._s.get('uiLang', 'es'), i18n.STRINGS['en'])
        q = (query or '').strip()
        page_num = (self._gb_page + 1) if load_more else 1
        self._gb_page = page_num
        self._gb_query = q
        self.set(gbBusy=True, gbStatus=tr.get('gb_loading', 'Searching GameBanana...'))
        gid = self._gb_game_id
        cache_dir = covers_folder()

        def worker():
            try:
                items, more = modsite.page(gid, page_num, q, cache_dir)
                for it in items:
                    if it.get('picture') and os.path.isfile(it['picture']):
                        it['pictureUrl'] = QUrl.fromLocalFile(it['picture']).toString()
                    else:
                        it['pictureUrl'] = ''
                status = '' if items else tr.get('gb_empty', 'No mods found.')
                self.gbResults.emit(items, bool(more), status, bool(load_more))
            except Exception as e:
                self.gbResults.emit([], False, str(e), bool(load_more))

        threading.Thread(target=worker, daemon=True).start()

    @Slot(int)
    def downloadGameBananaMod(self, mod_id):
        if self._s.get('gbBusy'):
            return
        tr = i18n.STRINGS.get(self._s.get('uiLang', 'es'), i18n.STRINGS['en'])
        self.set(gbBusy=True, gbStatus=tr.get('gb_downloading', 'Downloading mod...'))
        dest_root = os.path.join(covers_folder(), 'gb_mods')

        def worker():
            try:
                flist = modsite.files(mod_id)
                if not flist:
                    self.gbDownloadDone.emit(False, tr.get('gb_no_files', 'No compatible clean files (.zip/.7z/.rar) found for this mod.'))
                    return
                chosen = flist[0]
                def on_prog(pct):
                    self.gbProgress.emit(f"{tr.get('gb_downloading', 'Downloading mod...')} ({pct}%)")
                local_path = modsite.download(chosen, dest_root, progress=on_prog)
                self.gbDownloadDone.emit(True, local_path)
            except Exception as e:
                self.gbDownloadDone.emit(False, str(e))

        threading.Thread(target=worker, daemon=True).start()

    @Slot(list, bool, str, bool)
    def _on_gb_results(self, items, more, status, append):
        cur = list(self._s.get('gbItems') or []) if append else []
        self.set(gbBusy=False, gbItems=cur + list(items), gbMore=more, gbStatus=status)

    @Slot(str)
    def _on_gb_progress(self, status):
        self.set(gbStatus=status)

    @Slot(bool, str)
    def _on_gb_download_done(self, ok, payload):
        self.set(gbBusy=False)
        if not ok:
            self.set(gbStatus=payload)
            return
        self.set(gbOpen=False, gbStatus='')
        self._apply_mod_path(payload)


def window_qml(layout):
    """the window the settings' layout asks for: the simple one, or the modern one"""
    main_file = 'Main_qt5.qml' if IS_QT5 else 'Main.qml'
    return QUrl.fromLocalFile(os.path.join(HERE, 'ui', 'Simple.qml' if (layout == 'simple' and not IS_QT5) else main_file))


def place(win):
    """a window sized to its screen's free area and centred on it: the modern one 16:9 up to 1280 wide, the simple one at its own size"""
    area = win.screen().availableGeometry()  # its own screen's free area, not the whole desktop: "Build It!" stays above the taskbar
    if win.objectName() == 'simple':
        w, h = min(win.width(), area.width()), min(win.height(), area.height())
        win.setMinimumSize(QSize(min(640, area.width()), min(480, area.height())))
    else:
        w = int(min(1280, area.width() * 0.9, area.height() * 0.9 * 16 / 9))
        h = w * 9 // 16
        win.setMinimumSize(QSize(min(880, area.width()), min(495, area.height())))
    win.setGeometry(area.x() + (area.width() - w) // 2, area.y() + (area.height() - h) // 2, w, h)


def _build_app_icon():
    ico = QIcon()
    for sz in (16, 32, 64, 256):
        ico.addPixmap(QPixmap.fromImage(draw_icon(sz)))
    return ico


def create(argv=None):
    """the application, its window and the App behind it, not yet running"""
    if WIN:
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('3DiiU.Builder.MOD.2.1')
        except Exception:
            pass
    if IS_QT5:
        try:
            QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
            QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
        except Exception:
            pass
    try:
        QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    except Exception:
        pass
    qt = QApplication(argv or sys.argv)
    qt.setApplicationName(APP)
    try:
        _families = set(QFontDatabase().families() if IS_QT5 else QFontDatabase.families())
    except Exception:
        _families = set()
    _ui_font = next((f for f in ('Segoe UI Variable Text', 'Segoe UI', 'Bahnschrift', 'Noto Sans') if f in _families), '')
    if _ui_font:
        fnt = QFont(_ui_font, 10)
        fnt.setStyleStrategy(QFont.PreferAntialias)
        qt.setFont(fnt)
    app_icon = _build_app_icon()
    qt.setWindowIcon(app_icon)
    state = App()
    qt.applicationStateChanged.connect(state.came_back)
    engine = QQmlApplicationEngine()
    engine.rootContext().setContextProperty('app', state)
    engine.rootContext().setContextProperty('T', theme())
    logo_file = os.path.join(HERE, 'logo_256.png')
    engine.rootContext().setContextProperty('appIcon', QUrl.fromLocalFile(logo_file).toString() if os.path.isfile(logo_file) else png_url(draw_icon(512)))
    engine.load(window_qml('modern'))
    if not engine.rootObjects():  # the saved layout's window didn't load: the modern one, so the app always shows one
        state.st['layout'] = 'modern'
        save_settings(state.st)
        engine.load(window_qml('modern'))
    for win in engine.rootObjects():  # its first frame on screen is when it has really been shown (App.windowShown)
        quick = shiboken.wrapInstance(shiboken.getCppPointer(win)[0], QQuickWindow)
        quick.setIcon(app_icon)
        # it comes at every frame, from the render thread: windowShown ends the connection at the first
        state.frames = quick.frameSwapped.connect(state.windowShown, Qt.QueuedConnection)
    return qt, engine, state


def run():
    qt, engine, state = create()
    if not engine.rootObjects():
        return 1
    win = engine.rootObjects()[0]  # loaded hidden, so a check can load it without showing it
    place(win)
    win.showMaximized()

    def swap(layout):  # the other window, shown before this one goes, so the app never has no window
        old = engine.rootObjects()[-1]
        engine.load(window_qml(layout))
        new = engine.rootObjects()[-1]
        if new is old:  # it didn't load: the window stays as it was
            return
        place(new)
        new.show()
        old.close()
        old.deleteLater()
    state.layoutWanted.connect(swap)
    # The first frame is the sign the window came up. A window started minimised draws none, so a timer says it for one that isn't showing.
    # One that is showing and has still drawn nothing is broken, and is left unconfirmed: updater sets that version aside.
    qt.aboutToQuit.connect(state.stop_for_close)  # not a swap: the new window is shown before the old one closes
    QTimer.singleShot(10000, lambda: None if not engine.rootObjects() or engine.rootObjects()[-1].isExposed() else state.windowShown())
    code = exec_app(qt)
    del engine  # before the App it shows, or its bindings read a gone app on the way out
    return code
