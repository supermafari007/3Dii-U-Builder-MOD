"""Builds the standalone 3Dii U Builder with PyInstaller: builder/dist/3Dii U Builder/3Dii U Builder.exe, which runs anywhere, with no Python
and no toolchain installed.

The app is one program (app.py): the window, the build (--pipeline), and python.exe's part for the repository's tool scripts the build runs.
Its engine/ folder holds what a build needs, in the repository's own layout: the recompiler, runtime and port sources, the build scripts,
devkitPro, the shader compilers, and what the games' runs learned: where their code starts and the render states they met, with the vertex
programs they ran named by fingerprints (shaderlogs.py), as those are the games' own code. None of the games' code or data goes in.
The 3DS system archives aren't in it: they are each user's own files, imported from their emulator into the work folder.
Run: python builder/make_app.py [--release <tag>] (needs the toolchain installed here, as the shader generator is built for the app).
--release: this build's tag, like builder-1.0.0-mod-2026-11-20. The app carries it and its zip is named after it, which is how an app out
there knows a newer build from its own, whichever release the zip is put under, and hands over to one it downloaded (updater.py); a build
without it never updates itself."""
import glob
import json
import os
import shutil
import sys
import time
import types

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)  # python -P leaves the script's folder off the path
import shaderlogs  # noqa: E402

ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, 'dist')
WINDOWS = os.name == 'nt'
MAC = sys.platform == 'darwin'
LINUX = sys.platform.startswith('linux')
EXE = '.exe' if WINDOWS else ''
DEVKITPRO = os.environ.get('THREEDII_DEVKITPRO') or ('C:/devkitPro/opt/devkitpro' if WINDOWS else '/opt/devkitpro')
MAKEROM = os.path.join(HERE, 'bin', 'makerom' + EXE)
FALLBACK_PLATFORM = 'windows-x86_64' if WINDOWS else ('macos-x86_64' if MAC else 'linux-x86_64')
ENGINE_DIRS = ('third_party/3ds-link', 'tools', 'phase0/tools', 'phase0/title_code', 'port', 'third_party/stb',
               'third_party/3dsrecomp/runtime', 'third_party/3dsrecomp/tools', 'third_party/3dsrecomp/games',
               f'third_party/cafeglsl_fallback/{FALLBACK_PLATFORM}', 'third_party/nlohmann', 'third_party/system_archives',
               'toolchain/network_ppc', 'third_party/cafeglsl_ppc/cafeglsl-1.0.0-rc1-wiiu-ppc', 'toolchain/aac_ppc')
ENGINE_FILES = (('builder/multiplayer-defaults.json', 'third_party/cafeglsl/glslcompiler.exe', 'third_party/cafeglsl/libwinpthread-1.dll', 'third_party/cafeglsl/zlib1.dll', 'third_party/3dsrecomp/LICENSE')
                if WINDOWS else ('builder/multiplayer-defaults.json', 'third_party/cafeglsl/glslcompiler', 'third_party/3dsrecomp/LICENSE'))
WORK = os.path.join(HERE, 'build_app')  # PyInstaller's own work folder, gone afterwards
NAME = '3Dii-U Builder MOD'
# what the build's scripts import that the window's code doesn't (they're run from the repository by path, so PyInstaller can't see them)
SCRIPT_MODULES = ('urllib.request', 'ssl',  # covers.py, when the window is the frozen app
                  'wave',  # tools/make_boot_sound.py, for the window's start-up sound
                  'argparse', 'bisect', 'builtins', 'csv', 'concurrent.futures', 'filecmp', 'glob', 'hashlib', 'mmap', 'runpy', 'shlex', 'zlib',
                  'cryptography.hazmat.primitives.ciphers')  # the last for phase0/tools/pack_wup.py, which packs the WUP
EXCLUDE = ('numpy', 'tkinter', 'PySide6.QtWebEngineCore', 'PySide6.QtWebEngineWidgets', 'PySide6.QtWebEngineQuick', 'PySide6.QtPdf',
           'PySide6.QtMultimedia', 'PySide6.Qt3DCore', 'PySide6.QtCharts', 'PySide6.QtDataVisualization', 'PySide6.QtGraphs', 'PySide6.QtQuick3D')
# PyInstaller takes every Qt Quick module along; the window imports only QtQuick's own (Controls, Layouts, Shapes, Effects, Particles)
KEEP_QML = ('QtQuick', 'QtQml')
DROP_QT = ('Qt6WebEngine', 'Qt6Pdf', 'Qt6Quick3D', 'Qt63D', 'Qt6Charts', 'Qt6DataVisualization', 'Qt6Graphs', 'Qt6Location', 'Qt6Multimedia',
           'Qt6Positioning', 'Qt6RemoteObjects', 'Qt6Scxml', 'Qt6StateMachine', 'Qt6Sensors', 'Qt6Test', 'Qt6TextToSpeech', 'Qt6WebChannel',
           'Qt6WebSockets', 'Qt6WebView', 'Qt6SpatialAudio', 'Qt6VirtualKeyboard', 'Qt6Bluetooth', 'Qt6Nfc', 'Qt6SerialPort', 'QtWebEngineProcess',
           'opengl32sw')


def _rm_any(p):
    if os.path.islink(p) or os.path.isfile(p):
        os.unlink(p)
    elif os.path.isdir(p):
        shutil.rmtree(p)


def prune(qt):
    """what the window never loads, out of the app's PySide6 folder"""
    freed = 0
    qml_dir = os.path.join(qt, 'qml')
    if os.path.isdir(qml_dir) and not os.path.islink(qml_dir):
        for d in os.listdir(qml_dir):
            if d not in KEEP_QML:
                p = os.path.join(qml_dir, d)
                if not os.path.islink(p):
                    freed += sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(p) for f in fs if not os.path.islink(os.path.join(r, f)))
                _rm_any(p)
    if os.path.isdir(qt):
        for name in os.listdir(qt):
            p = os.path.join(qt, name)
            if (os.path.isfile(p) or os.path.islink(p)) and name.startswith(DROP_QT):
                if not os.path.islink(p):
                    freed += os.path.getsize(p)
                _rm_any(p)
    # ui/Main.qml uses the Basic style alone, and FluentWinUI3's images have the app's deepest paths, past what Extract All unzips in deep folders
    for d in ('translations', 'resources', *(os.path.join('qml', 'QtQuick', 'Controls', s) for s in
                                             ('FluentWinUI3', 'Fusion', 'Imagine', 'Material', 'Native', 'Universal', 'Windows', 'designer'))):
        p = os.path.join(qt, d)
        if os.path.lexists(p):
            if os.path.isdir(p) and not os.path.islink(p):
                freed += sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(p) for f in fs if not os.path.islink(os.path.join(r, f)))
            _rm_any(p)
    return freed


def shadergen():
    """the shader generator, built with this PC's host compiler (LLVM and MinGW) through build3ds, as the app has none"""
    import importlib.util
    spec = importlib.util.spec_from_file_location('build3ds', os.path.join(ROOT, 'tools', 'win', 'build3ds.py'))
    b3 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(b3)
    b3.WORK = os.path.join(ROOT, 'build_mac_builder' if MAC else 'build_win_builder').replace('\\', '/')
    return b3.build_shadergen(types.SimpleNamespace(jobs=max(2, (os.cpu_count() or 4) - 2), force=False, extra_flags=None, only=None, opt=None))


def bundle_logs(src, dst):
    """A game's shader logs as the app ships them (shaderlogs.py): fragment records as they are, each vertex record as a fingerprint or a recipe,
    as its program words are the game's code. dvlb.bin is that code too, and the other_ files are other games' copies: the build makes both again
    from the dump. Returns (records as recipes, records left out)."""
    logs, out = os.path.join(src, 'shader_logs'), os.path.join(dst, 'shader_logs')
    os.makedirs(out, exist_ok=True)
    catalog = os.path.join(logs, 'observed_fragments.json')
    if os.path.isfile(catalog):
        shutil.copy2(catalog, out)
    dvlb = os.path.join(logs, 'dvlb.bin')
    progs = shaderlogs.programs(dvlb) if os.path.isfile(dvlb) else set()
    recipes, shipped = 0, set()
    for f in [f for f in os.listdir(logs) if f.endswith('.vsr')]:  # made from a dump this repository doesn't keep (shaderlogs.py --recipes)
        shutil.copy2(os.path.join(logs, f), os.path.join(out, f))
        with open(os.path.join(logs, f), 'rb') as h:
            made = list(shaderlogs.recipes(h.read()))
        shipped.update((entry, fp, tail) for entry, fp, tail, _, _ in made)
        recipes += len(made)
    for f in [f for f in os.listdir(logs) if f.endswith('.vsf')]:  # pre-split vertex/geometry shader fingerprints
        shutil.copy2(os.path.join(logs, f), os.path.join(out, f))
    srcs, cache, left = shaderlogs.sources(src), {}, 0  # a tested game's own code.bin and romfs.bin
    for f in os.listdir(logs):
        if not f.endswith('.bin') or f in ('dvlb.bin', 'neighborhood_fs.bin') or f.startswith('other_'):
            continue
        with open(os.path.join(logs, f), 'rb') as h:
            frag, vsf, vsr, missing = shaderlogs.split(h.read(), progs, srcs, cache, covered=shipped)
        made = list(shaderlogs.recipes(vsr))
        recipes += len(made)
        shipped.update((entry, fp, tail) for entry, fp, tail, _, _ in made)
        left += len(missing)
        for name, data in ((f, frag), (f[:-4] + '.vsf', vsf), (f[:-4] + '.vsr', vsr)):
            if data:
                with open(os.path.join(out, name), 'wb') as h:
                    h.write(data)
    shaderlogs.close(srcs)
    return recipes, left


def bundle_engine(engine):
    """the build engine, in the repository's layout, so the app builds wherever it is"""
    def skip(folder, names):  # caches, links WSL left that Windows can't open (third_party/3dsrecomp/games/*/profile.txt), and the tools
        # for testing on this PC's own console (its address, this PC's paths), which no build runs
        console = os.path.normcase(folder) == os.path.normcase(os.path.join(ROOT, 'tools'))
        out = []
        for n in names:
            if n == '__pycache__' or n.endswith('.pyc') or (console and n.startswith('console_')):
                out.append(n)
                continue
            p = os.path.join(folder, n)
            st = os.lstat(p)
            if WINDOWS and getattr(st, 'st_file_attributes', 0) & 0x400:
                out.append(n)
        return out
    for d in ENGINE_DIRS:
        shutil.copytree(os.path.join(ROOT, d), os.path.join(engine, d), ignore=skip, symlinks=not WINDOWS)
    for f in ENGINE_FILES:
        os.makedirs(os.path.dirname(os.path.join(engine, f)), exist_ok=True)
        shutil.copy2(os.path.join(ROOT, f), os.path.join(engine, f))
    recipes = left = 0
    for g in sorted(os.listdir(os.path.join(ROOT, 'games'))):  # what runs learned: where code starts, the render states they met
        src, dst = os.path.join(ROOT, 'games', g), os.path.join(engine, 'games', g)
        if os.path.isfile(os.path.join(src, 'functions.txt')):
            os.makedirs(dst, exist_ok=True)
            shutil.copy2(os.path.join(src, 'functions.txt'), dst)
        if os.path.isdir(os.path.join(src, 'shader_logs')):
            made, missing = bundle_logs(src, dst)
            recipes, left = recipes + made, left + missing
    print(f'shader logs: {recipes} vertex records as recipes, {left} left out, their programs in no file of the dump to find them by')
    # libstdc++'s policy-based data structures: nothing here uses them, and theirs are the deepest paths, past what Windows can copy in a deep folder
    dkp_ignore = shutil.ignore_patterns('pb_ds', 'pacman') if MAC else shutil.ignore_patterns('pb_ds')
    shutil.copytree(DEVKITPRO, os.path.join(engine, 'devkitpro'), ignore=dkp_ignore, symlinks=not WINDOWS)
    os.makedirs(os.path.join(engine, 'bin'))
    shutil.copy2(shadergen(), os.path.join(engine, 'bin', 'shadergen' + EXE))
    with open(os.path.join(engine, 'stamp.txt'), 'w') as f:  # which engine this is: app.py starts the compiled cache over for another one
        f.write(str(time.time_ns()))
    return sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(engine) for f in fs if not os.path.islink(os.path.join(r, f)))


def make_icon(path):
    """the window's icon as a Windows .ico or macOS .icns"""
    os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
    from qt_compat import QtGui
    QtGui.QGuiApplication(['make_app'])
    import gui
    if WINDOWS:
        from PIL import Image
        png = path + '.png'
        gui.draw_icon(256).save(png)
        Image.open(png).save(path, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
        os.remove(png)
        return
    if LINUX:
        gui.draw_icon(256).save(path)
        return
    import subprocess
    iconset = path[:-5] + '.iconset'
    os.makedirs(iconset, exist_ok=True)
    for size, name in ((16, 'icon_16x16.png'), (32, 'icon_16x16@2x.png'), (32, 'icon_32x32.png'), (64, 'icon_32x32@2x.png'),
                       (128, 'icon_128x128.png'), (256, 'icon_128x128@2x.png'), (256, 'icon_256x256.png'), (512, 'icon_256x256@2x.png'),
                       (512, 'icon_512x512.png'), (1024, 'icon_512x512@2x.png')):
        if not gui.draw_icon(size).save(os.path.join(iconset, name)):
            raise RuntimeError(f'Could not create macOS icon image {name}')
    subprocess.run(['/usr/bin/iconutil', '-c', 'icns', '-o', path, iconset], check=True)
    shutil.rmtree(iconset, ignore_errors=True)


def runtime_dir(app):
    if MAC:
        for part in ('Frameworks', 'MacOS', 'Resources'):
            for suffix in ('_internal', ''):
                p = os.path.join(app, 'Contents', part, suffix) if suffix else os.path.join(app, 'Contents', part)
                if os.path.isdir(os.path.join(p, 'PySide6')):
                    return os.path.normpath(p)
        return os.path.join(app, 'Contents', 'Frameworks')
    internal = os.path.join(app, '_internal')
    return internal if os.path.isdir(internal) else app


def engine_dir(app):
    return os.path.join(app, 'Contents', 'Resources', 'engine') if MAC else os.path.join(app, 'engine')


def app_resources(app):
    return os.path.join(app, 'Contents', 'Resources') if MAC else app


def sign_macos_app(app, verify=False):
    import subprocess
    args = ['/usr/bin/codesign', '--verify', '--deep', '--strict', app] if verify else ['/usr/bin/codesign', '--force', '--deep', '--sign', '-', app]
    subprocess.run(args, check=True)


def _make_dmg_background(path, version_str, scale=1):
    """Render a sleek 660x400 (x scale) MOD dark-slate + cyan arrow background PNG at 72*scale DPI."""
    os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
    from PySide6.QtCore import QPointF, QRectF, Qt
    from PySide6.QtGui import QColor, QFont, QGuiApplication, QImage, QLinearGradient, QPainter, QPainterPath, QPen
    _qapp = QGuiApplication.instance() or QGuiApplication([])
    W, H = 660, 400
    img = QImage(W * scale, H * scale, QImage.Format_RGB888)
    # 72 DPI = 2835 dots/meter (critical: macOS Finder scales PNGs by 72/DPI, so 96 DPI shrinks to 75%!)
    dpm = int(round(2834.64567 * scale))
    img.setDotsPerMeterX(dpm)
    img.setDotsPerMeterY(dpm)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    p.setRenderHint(QPainter.SmoothPixmapTransform)
    p.setRenderHint(QPainter.TextAntialiasing)
    if scale != 1:
        p.scale(scale, scale)

    # Dark slate gradient background matching the MOD app
    bg = QLinearGradient(0, 0, 0, H)
    bg.setColorAt(0.0, QColor('#10192B'))
    bg.setColorAt(1.0, QColor('#0A0F1A'))
    p.fillRect(0, 0, W, H, bg)

    # Top header bar + Wii U Cyan -> Nintendo Red stripe
    p.fillRect(0, 0, W, 72, QColor('#13223A'))
    stripe = QLinearGradient(0, 0, W, 0)
    stripe.setColorAt(0.0, QColor('#00BCEB'))
    stripe.setColorAt(0.72, QColor('#00D4FF'))
    stripe.setColorAt(1.0, QColor('#E01B24'))
    p.fillRect(0, 72, W, 3, stripe)

    # Title + subtitle
    tf = QFont('Helvetica Neue')
    tf.setPixelSize(24)
    tf.setWeight(QFont.Bold)
    p.setFont(tf)
    p.setPen(QColor('#F4F7FC'))
    p.drawText(QRectF(28, 14, 520, 34), Qt.AlignLeft | Qt.AlignVCenter, f'3Dii-U Builder MOD {version_str}')

    sf = QFont('Helvetica Neue')
    sf.setPixelSize(13)
    p.setFont(sf)
    p.setPen(QColor('#93A8C6'))
    p.drawText(QRectF(28, 45, 580, 22), Qt.AlignLeft | Qt.AlignVCenter, 'Arrastra la app a Aplicaciones  ·  Drag app to Applications')

    # Drop-zone rounded cards behind App (center 175, 198) and Applications (center 485, 198)
    p.setPen(QPen(QColor('#263650'), 1.5))
    p.setBrush(QColor('#141E30'))
    p.drawRoundedRect(QRectF(75, 112, 200, 206), 18, 18)
    p.setPen(QPen(QColor('#00BCEB'), 1.8, Qt.DashLine))
    p.setBrush(QColor('#112338'))
    p.drawRoundedRect(QRectF(385, 112, 200, 206), 18, 18)

    # Subtle light-frosted label pills inside bottom of each card so black/dark Finder labels stay crisp
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(226, 232, 240, 225))
    p.drawRoundedRect(QRectF(93, 260, 164, 34), 8, 8)
    p.drawRoundedRect(QRectF(418, 260, 134, 34), 8, 8)

    # Crisp glowing cyan arrow between App and Applications (x=290..370, y=200)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(0, 188, 235, 38))
    p.drawRoundedRect(QRectF(284, 185, 92, 30), 15, 15)
    arrow = QPainterPath()
    arrow.moveTo(294, 193)
    arrow.lineTo(342, 193)
    arrow.lineTo(342, 181)
    arrow.lineTo(370, 200)
    arrow.lineTo(342, 219)
    arrow.lineTo(342, 207)
    arrow.lineTo(294, 207)
    arrow.closeSubpath()
    ag = QLinearGradient(294, 200, 370, 200)
    ag.setColorAt(0.0, QColor('#00BCEB'))
    ag.setColorAt(1.0, QColor('#38E8FF'))
    p.setBrush(ag)
    p.drawPath(arrow)

    # Bottom footer hint
    ff = QFont('Helvetica Neue')
    ff.setPixelSize(11)
    p.setFont(ff)
    p.setPen(QColor('#647A99'))
    p.drawText(QRectF(0, 355, W, 28), Qt.AlignCenter, 'macOS 14 Sonoma+ (Intel & Apple Silicon)  ·  3Dii-U Builder MOD')
    p.end()
    img.save(path, 'PNG')


def make_macos_dmg(app_path, dmg_path, vol_name):
    import subprocess, tempfile, time as _time
    if os.path.exists(dmg_path):
        os.remove(dmg_path)
    ver = vol_name.split()[-1] if vol_name else ''
    with tempfile.TemporaryDirectory(prefix='dmg-work-', dir=os.path.dirname(os.path.abspath(dmg_path))) as work:
        stage = os.path.join(work, 'stage')
        os.makedirs(stage, exist_ok=True)
        dst_app = os.path.join(stage, os.path.basename(app_path))
        subprocess.run(['/usr/bin/ditto', app_path, dst_app], check=True)
        os.symlink('/Applications', os.path.join(stage, 'Applications'))
        bg_dir = os.path.join(stage, '.background')
        os.makedirs(bg_dir, exist_ok=True)
        bg_png = os.path.join(bg_dir, 'bg.png')
        _make_dmg_background(bg_png, ver)

        rw_dmg = os.path.join(work, 'temp_rw.dmg')
        # Compute size with headroom
        total_mb = sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(dst_app) for f in fs if not os.path.islink(os.path.join(r, f))) >> 20
        subprocess.run(['/usr/bin/hdiutil', 'create', '-volname', vol_name, '-srcfolder', stage, '-ov', '-format', 'UDRW', '-size', f'{total_mb + 120}m', rw_dmg], check=True)
        # Mount read-write DMG and style Finder window with AppleScript (background, icon size, positions)
        mount_pt = f'/Volumes/{vol_name}'
        attach = subprocess.run(['/usr/bin/hdiutil', 'attach', '-readwrite', '-noverify', '-noautoopen', rw_dmg], capture_output=True, text=True, check=True)
        dev = next((line.split()[0] for line in attach.stdout.splitlines() if '/Volumes/' in line), None)
        for line in attach.stdout.splitlines():
            if '/Volumes/' in line:
                mount_pt = line.split('\t')[-1].strip()
        try:
            vol_base = os.path.basename(mount_pt)
            app_base = os.path.basename(app_path)
            script = f'''
tell application "Finder"
    tell disk "{vol_base}"
        open
        set current view of container window to icon view
        set toolbar visible of container window to false
        set statusbar visible of container window to false
        set the bounds of container window to {{200, 140, 860, 540}}
        set viewOptions to the icon view options of container window
        set arrangement of viewOptions to not arranged
        set icon size of viewOptions to 104
        set text size of viewOptions to 13
        set background picture of viewOptions to file ".background:bg.png"
        set position of item "{app_base}" of container window to {{175, 215}}
        set position of item "Applications" of container window to {{485, 215}}
        update without registering applications
        delay 2
        close
    end tell
end tell
'''
            try:
                r = subprocess.run(['/usr/bin/osascript', '-e', script], check=False, capture_output=True, text=True, timeout=25)
                if r.returncode != 0:
                    print(f'DMG Finder styling warning (rc={r.returncode}): {r.stderr.strip()}', flush=True)
                else:
                    print('DMG Finder styling applied cleanly.', flush=True)
            except subprocess.TimeoutExpired:
                print('DMG Finder styling timed out (continuing).', flush=True)
            subprocess.run(['/bin/sync'], check=False)
            _time.sleep(1)
        finally:
            if dev:
                subprocess.run(['/usr/bin/hdiutil', 'detach', dev, '-force'], check=False)
        subprocess.run(['/usr/bin/hdiutil', 'convert', rw_dmg, '-format', 'UDZO', '-imagekey', 'zlib-level=9', '-o', dmg_path], check=True)


def make_linux_deb(app_dir, deb_path, version_str, icon_png):
    """Build a standard Debian/Ubuntu/Zorin .deb package installing into /opt/3dii-u-builder-mod with desktop menu entry."""
    import subprocess, tempfile
    with tempfile.TemporaryDirectory(prefix='deb-stage-') as stage:
        opt_dst = os.path.join(stage, 'opt', '3dii-u-builder-mod')
        shutil.copytree(app_dir, opt_dst, symlinks=True)
        bin_dir = os.path.join(stage, 'usr', 'bin')
        os.makedirs(bin_dir, exist_ok=True)
        wrapper = os.path.join(bin_dir, '3dii-u-builder-mod')
        with open(wrapper, 'w', encoding='utf-8') as f:
            f.write('#!/bin/sh\nexec "/opt/3dii-u-builder-mod/3Dii-U Builder MOD" "$@"\n')
        os.chmod(wrapper, 0o755)
        apps_dir = os.path.join(stage, 'usr', 'share', 'applications')
        os.makedirs(apps_dir, exist_ok=True)
        with open(os.path.join(apps_dir, '3dii-u-builder-mod.desktop'), 'w', encoding='utf-8') as f:
            f.write(
                '[Desktop Entry]\n'
                'Type=Application\n'
                'Name=3Dii-U Builder MOD\n'
                'Comment=Compile Nintendo 3DS games into Wii U WUP/WUHB packages\n'
                'Exec=/usr/bin/3dii-u-builder-mod\n'
                'Icon=3dii-u-builder-mod\n'
                'Categories=Game;Utility;\n'
                'Terminal=false\n'
                'StartupWMClass=3Dii-U Builder MOD\n'
            )
        icon_dir = os.path.join(stage, 'usr', 'share', 'icons', 'hicolor', '256x256', 'apps')
        os.makedirs(icon_dir, exist_ok=True)
        shutil.copy2(icon_png, os.path.join(icon_dir, '3dii-u-builder-mod.png'))
        debian_dir = os.path.join(stage, 'DEBIAN')
        os.makedirs(debian_dir, exist_ok=True)
        size_kb = sum(os.path.getsize(os.path.join(r, fn)) for r, _, fs in os.walk(opt_dst) for fn in fs if not os.path.islink(os.path.join(r, fn))) // 1024
        with open(os.path.join(debian_dir, 'control'), 'w', encoding='utf-8') as f:
            f.write(
                f'Package: 3dii-u-builder-mod\n'
                f'Version: {version_str}\n'
                f'Section: utils\n'
                f'Priority: optional\n'
                f'Architecture: amd64\n'
                f'Installed-Size: {size_kb}\n'
                f'Depends: libxcb-cursor0, libgl1, libxkbcommon-x11-0, libdbus-1-3\n'
                f'Maintainer: 3Dii-U Builder MOD <https://github.com/supermafari007/3Dii-U-Builder-MOD>\n'
                f'Description: 3Dii-U Builder MOD - Nintendo 3DS to Wii U native builder\n'
            )
        subprocess.run(['dpkg-deb', '--build', '--root-owner-group', stage, deb_path], check=True)


def stage_qt_runtime(app):
    """Keep the Visual C++ runtime that Qt was built and tested with.

    PyInstaller can prefer the interpreter's newer runtime DLLs over the copies
    shipped by PySide6. On Windows, that can make Qt6Core fail to load with
    ERROR_PROC_NOT_FOUND even though every bundled file is present.
    """
    from qt_compat import QT_LIB, IS_QT5
    qt_mod = __import__(QT_LIB)
    source = os.path.dirname(qt_mod.__file__)
    target = runtime_dir(app)
    for name in ('vcruntime140.dll', 'vcruntime140_1.dll', 'msvcp140.dll', 'msvcp140_1.dll', 'msvcp140_2.dll', 'msvcp140_codecvt_ids.dll'):
        src = os.path.join(source, name)
        if os.path.isfile(src):
            shutil.copy2(src, os.path.join(target, name))
    # Windows PySide wheels use the system ICU. PyInstaller can accidentally
    # pick up a different icuuc.dll from MSYS2 on PATH; Qt6Core then fails with
    # ERROR_PROC_NOT_FOUND before the GUI starts. Keep ICU only when PySide's
    # own wheel provides it.
    wheel_files = {name.lower() for name in os.listdir(source)}
    for name in os.listdir(target):
        if name.lower().startswith('icu') and name.lower().endswith('.dll') and name.lower() not in wheel_files:
            os.remove(os.path.join(target, name))


def stage_qml_runtime(app):
    """Ship the Qt Quick QML modules imported by the window.

    PyInstaller collects PySide's Qt DLLs but may leave the QML import tree
    empty. The frozen app then exits before showing a window (QtQuick missing).
    Keep only QtQml and QtQuick, matching prune()'s runtime policy.
    """
    from qt_compat import QT_LIB, IS_QT5
    qt_mod = __import__(QT_LIB)
    package_dir = os.path.dirname(qt_mod.__file__)
    source = os.path.join(HERE, 'qml_runtime') if (WINDOWS and not IS_QT5) else ''
    if not all(os.path.isdir(os.path.join(source, name)) for name in ('QtQml', 'QtQuick')):
        source = next((c for c in (os.path.join(package_dir, 'qml'), os.path.join(package_dir, 'Qt', 'qml'))
                       if all(os.path.isdir(os.path.join(c, name)) for name in ('QtQml', 'QtQuick'))), '')
    qt_dir = package_dir
    qt_target = os.path.join(runtime_dir(app), QT_LIB, 'Qt') if MAC else os.path.join(runtime_dir(app), QT_LIB)
    target = os.path.join(qt_target, 'qml')
    os.makedirs(target, exist_ok=True)
    qml_mods = ('QtQml', 'QtQuick', 'QtQuick.2', 'QtGraphicalEffects', 'Qt') if IS_QT5 else ('QtQml', 'QtQuick')
    for name in qml_mods:
        src, dst = os.path.join(source, name), os.path.join(target, name)
        if os.path.isdir(src):
            shutil.rmtree(dst, ignore_errors=True)
            shutil.copytree(src, dst, symlinks=not WINDOWS)
    if not WINDOWS:
        return
    # QML plugins import Qt libraries dynamically; PyInstaller does not see those
    # imports when it scans Python modules. Copy the Qt DLL dependency closure.
    import pefile
    qt_prefix = 'qt5' if IS_QT5 else 'qt6'
    pending = [os.path.join(root, name) for root, _, files in os.walk(target) for name in files if name.lower().endswith('.dll')]
    checked = set()
    while pending:
        plugin = pending.pop()
        key = os.path.normcase(plugin)
        if key in checked:
            continue
        checked.add(key)
        try:
            pe = pefile.PE(plugin, fast_load=True)
            pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_IMPORT']])
            imports = [entry.dll.decode(errors='replace') for entry in getattr(pe, 'DIRECTORY_ENTRY_IMPORT', ())]
        except (OSError, pefile.PEFormatError):
            continue
        for name in imports:
            if not name.lower().startswith(qt_prefix) or not name.lower().endswith('.dll'):
                continue
            dst = os.path.join(qt_target, name)
            if not os.path.isfile(dst):
                src = os.path.join(qt_dir, name)
                if os.path.isfile(src):
                    shutil.copy2(src, dst)
            if os.path.isfile(dst):
                pending.append(dst)


def unconfirmed(compat, games):
    """the games compat.json calls Complete that have no confirmed shader list under games (shaderlogs.py --confirm): built without it, such a
    game could lose shaders the build it was confirmed with had"""
    def listed(slug):
        path = os.path.join(games, slug, 'shader_logs', shaderlogs.CONFIRMED)
        return os.path.isfile(path) and os.path.getsize(path) > 0
    return sorted(g['slug'] for k, g in compat.items() if not k.startswith('_') and g['status'] == 'Complete' and not listed(g['slug']))


def release_tag(argv, version):
    """the tag after --release, or default v<semver> (e.g. v2.0.0) so built apps check for updates from this fork's repository"""
    import updater
    if '--release' not in argv:
        num = version.split()[0]
        default = f'v{num}'
        return default if updater.tag_key(default) else ''
    tag = (argv[argv.index('--release') + 1:] + [''])[0]
    version_tag = version.lower().replace(' ', '-')
    num = version.split()[0]
    if not updater.tag_key(tag) or not (tag.startswith(f'builder-{version_tag}-') or tag in (f'v{num}', f'v{num}-mod')):
        sys.exit(f'--release takes this build\'s tag, like v{num} or builder-{version_tag}-2026-11-20')
    return tag


def main():
    import PyInstaller.__main__
    import gui
    from qt_compat import QT_LIB, IS_QT5
    is_legacy = (WINDOWS and IS_QT5) or ('--legacy' in sys.argv)
    out_dir = os.path.join(HERE, 'dist_legacy') if is_legacy else OUT
    work_dir = os.path.join(HERE, 'build_app_legacy') if is_legacy else WORK
    release = release_tag(sys.argv, gui.VERSION)
    with open(os.path.join(HERE, 'compat.json'), encoding='utf-8') as f:
        loose = unconfirmed(json.load(f), os.path.join(ROOT, 'games'))
    if loose:
        sys.exit('Complete in compat.json, but with no confirmed shader list (shaderlogs.py --confirm): ' + ', '.join(loose))
    os.makedirs(work_dir, exist_ok=True)
    ico = os.path.join(work_dir, 'icon.ico' if WINDOWS else ('icon.icns' if MAC else 'icon.png'))
    make_icon(ico)
    app_name = (NAME + '.app') if MAC else NAME
    args = [os.path.join(HERE, 'app.py'), '--name', NAME, '--windowed', '--onedir', '--noconfirm', '--clean', '--distpath', out_dir,
            '--workpath', work_dir, '--specpath', work_dir, '--icon', ico, '--paths', HERE,
            '--add-data', f'{os.path.join(HERE, "ui")}{os.pathsep}ui',
            '--add-data', f'{os.path.join(HERE, "compat.json")}{os.pathsep}.',
            '--add-data', f'{os.path.join(HERE, "catalog_3ds.json")}{os.pathsep}.',
            '--add-data', f'{os.path.join(HERE, "faq.json")}{os.pathsep}.',
            '--add-data', f'{os.path.join(HERE, "icon.png")}{os.pathsep}.',
            '--add-data', f'{os.path.join(HERE, "logo_emblem.png")}{os.pathsep}.',
            '--add-data', f'{os.path.join(HERE, "qr_android_apk.png")}{os.pathsep}.',
            '--add-data', f'{os.path.join(HERE, "HOMEBREW_GUIDE.txt")}{os.pathsep}.',
            '--add-data', f'{os.path.join(HERE, "multiplayer-defaults.json")}{os.pathsep}.',
            '--add-data', f'{MAKEROM}{os.pathsep}bin',
            '--collect-submodules', 'pyctr', '--hidden-import', 'qt_compat', '--hidden-import', 'gui', '--hidden-import', 'i18n', '--hidden-import', 'compat_i18n', '--hidden-import', 'compat_sync', '--hidden-import', 'covers', '--hidden-import', 'mk7_online_id', '--hidden-import', 'cia_to_decrypted_3ds', '--hidden-import', 'transfer_tools', '--hidden-import', 'jingle', '--hidden-import', 'homebrew', '--hidden-import', 'wup_update', '--hidden-import', 'multiplayer', '--hidden-import', 'aroma_support', '--hidden-import', 'ctgp7', '--hidden-import', 'romfs_builder', '--hidden-import', 'oot3d_freecam_patch', '--hidden-import', 'texpack', '--hidden-import', 'xdelta', '--hidden-import', 'modsite', '--hidden-import', 'saveedit']
    if is_legacy:
        args += ['--collect-data', 'certifi']
    if MAC:
        args += ['--target-architecture', 'x86_64']
    for m in SCRIPT_MODULES:
        args += ['--hidden-import', m]
    for m in EXCLUDE:
        args += ['--exclude-module', m]
    PyInstaller.__main__.run(args)
    shutil.rmtree(work_dir, ignore_errors=True)
    app = os.path.join(out_dir, app_name)
    runtime = runtime_dir(app)
    meta_dir = os.path.join(app, '_internal') if (WINDOWS and not os.path.isdir(os.path.join(app, '_internal'))) else runtime
    os.makedirs(meta_dir, exist_ok=True)
    if WINDOWS:
        stage_qt_runtime(app)
    qt_runtime = os.path.join(runtime, QT_LIB, 'Qt') if MAC else os.path.join(runtime, QT_LIB)
    freed = prune(qt_runtime)
    stage_qml_runtime(app)
    if MAC and os.path.isdir(os.path.join(app, 'Contents', 'Resources', 'PySide6', 'Qt')):
        freed += prune(os.path.join(app, 'Contents', 'Resources', 'PySide6', 'Qt'))
    engine = bundle_engine(engine_dir(app))
    print(f'{NAME}: {app} ({freed >> 20} MB of unused Qt left out, engine {engine >> 20} MB)')
    resources = app_resources(app)
    os.makedirs(resources, exist_ok=True)
    with open(os.path.join(HERE, 'app_readme.txt'), encoding='utf-8') as f:
        readme = f.read().replace('{version}', gui.VERSION)
    with open(os.path.join(resources, 'Read me first.txt'), 'w', encoding='utf-8') as f:
        f.write(readme)
    shutil.copyfile(os.path.join(HERE, 'app_notices.txt'), os.path.join(resources, 'Third-party notices.txt'))
    # the app's licence (EUPL-1.2) and every bundled part's notice and full licence text, as the licences ask of a binary release
    shutil.copyfile(os.path.join(ROOT, 'LICENSE'), os.path.join(resources, 'LICENSE.txt'))
    shutil.copyfile(os.path.join(ROOT, 'THIRD_PARTY_LICENSES.md'), os.path.join(resources, 'THIRD_PARTY_LICENSES.md'))
    import user_files
    leaked = user_files.bundled(app)
    if leaked:  # keys and console dumps are each user's own: an app carrying one must never ship
        sys.exit('The app holds files only a user may supply, so it was not packed:\n  ' + '\n  '.join(leaked))
    shutil.copyfile(os.path.join(engine_dir(app), 'stamp.txt'), os.path.join(meta_dir, 'stamp.txt'))  # app.py: one version, not two mixed
    # Remove invalid Windows bfd-plugin libdep.a before counting files.txt and zipping
    bad_libdep = os.path.join(engine_dir(app), 'devkitpro', 'devkitPPC', 'lib', 'bfd-plugins', 'libdep.a')
    if os.path.exists(bad_libdep):
        os.remove(bad_libdep)
    if release:  # updater.py: the release this app is, which an older app checks before it takes it
        with open(os.path.join(meta_dir, 'release.txt'), 'w') as f:
            f.write(release)
    if MAC:
        import plistlib
        plist_p = os.path.join(app, 'Contents', 'Info.plist')
        if os.path.isfile(plist_p):
            with open(plist_p, 'rb') as pf:
                pl = plistlib.load(pf)
            pl['LSMinimumSystemVersion'] = '14.0'
            pl['CFBundleShortVersionString'] = gui.VERSION.split()[0]
            pl['CFBundleVersion'] = gui.VERSION.split()[0]
            pl['NSHighResolutionCapable'] = True
            with open(plist_p, 'wb') as pf:
                plistlib.dump(pl, pf)
        sign_macos_app(app)
    files = sum(len(fs) for _, _, fs in os.walk(app)) + 1  # and files.txt, which app.py checks by that a tester unzipped the whole app
    with open(os.path.join(meta_dir, 'files.txt'), 'w') as f:
        f.write(str(files))
    if MAC:
        sign_macos_app(app)
        actual_files = sum(len(fs) for _, _, fs in os.walk(app))
        if actual_files != files:
            with open(os.path.join(meta_dir, 'files.txt'), 'w') as f:
                f.write(str(actual_files))
            sign_macos_app(app)
        sign_macos_app(app, verify=True)
    for old in glob.glob(os.path.join(out_dir, '*.zip')):  # one zip, this build's
        os.remove(old)
    # a release's zip is named after its tag, which is how the updater knows the build (updater.NAMED), with no spaces for GitHub to change
    ver_clean = gui.VERSION.replace(' MOD', '').strip()
    if MAC:
        import subprocess
        zip_path = os.path.join(out_dir, f'3Dii-U-Builder-MOD-{ver_clean}-macOS.zip')
        subprocess.run(['/usr/bin/ditto', '-c', '-k', '--keepParent', app, zip_path], check=True)
        print(f'for updater (macOS zip): {zip_path} ({os.path.getsize(zip_path) >> 20} MB)')
        dmg_path = os.path.join(out_dir, f'3Dii-U Builder MOD {ver_clean} macOS.dmg')
        make_macos_dmg(app, dmg_path, f'{NAME} {ver_clean}')
        print(f'macOS installer (.dmg): {dmg_path} ({os.path.getsize(dmg_path) >> 20} MB)')
    elif LINUX:
        z = shutil.make_archive(os.path.join(out_dir, f'3Dii-U-Builder-MOD-{ver_clean}-Linux'), 'zip', out_dir, app_name)
        print(f'for updater (Linux zip): {z} ({os.path.getsize(z) >> 20} MB)')
        if shutil.which('dpkg-deb'):
            deb_path = os.path.join(out_dir, f'3Dii-U-Builder-MOD-{ver_clean}-amd64.deb')
            make_linux_deb(app, deb_path, ver_clean, os.path.join(HERE, 'logo_emblem.png'))
            print(f'Linux installer (.deb): {deb_path} ({os.path.getsize(deb_path) >> 20} MB)')
    else:
        if is_legacy:
            zip_name = f'{NAME} {ver_clean} Windows-Legacy'
        else:
            zip_name = release.replace('builder-', '3Dii-U-Builder-', 1) if release.startswith('builder-') else f'{NAME} {ver_clean}'
        z = shutil.make_archive(os.path.join(out_dir, zip_name), 'zip', out_dir, app_name)
        print(f'for testers: {z} ({os.path.getsize(z) >> 20} MB)')


if __name__ == '__main__':
    main()
