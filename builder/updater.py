"""Updates the standalone app from its GitHub releases: finds a newer release, downloads its zip and checks it against the SHA-256 GitHub
publishes, and unpacks it into the app's own data folder (home()). The folder the person unzipped the app into is never written to: the app
there hands over to the newest unpacked version when its window starts (current(), hand_over()), and a launch record (launch.json) lets it
stop doing so when that version never came up. Asking GitHub sends nothing about the person or the PC. Everything here fails with UpdateError,
a message a person can read; a check that can't reach GitHub just finds nothing.

What a later build must keep, for apps already out there to find it, take it and hand over to it:
- its tag, which says which build it is: builder-<version>[-<label>]-<yyyy>-<mm>-<dd>[.<n>] (TAG). Builds are ordered by version, date
  and counter, not by label: an app takes only a build that sorts after its own, so every zip put out needs a tag of its own (a later
  date, or .<n> on the same day), a mended one too
- its zip named after that tag, 3Dii-U-Builder-<the rest of the tag>.zip, as an asset with GitHub's sha256 digest in a published release,
  neither draft nor prerelease, among the repository's 100 newest. The release's own tag is free: a release's zip is replaced as games
  are finished, and an app takes the newest build it finds under any release. Its title and notes are what the app shows for the build,
  so they are brought up to date with the zip. (A zip named otherwise, like 3Dii U Builder*.zip, is the build its release's tag names.)
- the zip's one top folder "3Dii U Builder", holding "3Dii U Builder.exe"
- _internal/files.txt (the number of files), _internal/stamp.txt equal to engine/stamp.txt, and _internal/release.txt holding the tag
- launch.json format 1: tag, exe relative to home(), state, since, failed; and launch.lock as the lock around it"""
import contextlib
import hashlib
import json
import os
import platform
import re
import shutil
import stat
import subprocess
import sys
import threading
import time
import zipfile
from dataclasses import dataclass

import credits

SOURCE = credits.SOURCE.rstrip('/')
API = 'https://api.github.com/repos/' + SOURCE.split('github.com/', 1)[1] + '/releases?per_page=100'  # all GitHub gives in one answer
DOWNLOADS = SOURCE + '/releases/download/'  # the only place a zip is fetched from
HEADERS = {'User-Agent': '3DiiU-Builder', 'Accept': 'application/vnd.github+json'}
TIMEOUT, MAX_LIST, PIECE = 8, 2 << 20, 1 << 20
TOP = '3Dii U Builder'  # the zip's one top folder
TOP_NAME = '3Dii-U Builder MOD'
TOP = TOP_NAME + '.app' if sys.platform == 'darwin' else TOP_NAME
EXE = (os.path.join('Contents', 'MacOS', TOP_NAME) if sys.platform == 'darwin'
       else (TOP_NAME + '.exe' if os.name == 'nt' else TOP_NAME))
TAG = re.compile(r'builder-([0-9]+(?:\.[0-9]+)*)(?:-[a-z]+)?-([0-9]{4})-([0-9]{2})-([0-9]{2})(?:\.([0-9]+))?')
SEMVER_TAG = re.compile(r'v([0-9]+\.[0-9]+\.[0-9]+)(?:[-_]?mod)?', re.IGNORECASE)
DIGEST = re.compile(r'sha256:([0-9a-f]{64})')
_IS_WIN_LEGACY = (os.name == 'nt' and sys.version_info < (3, 9))
ASSET = re.compile(
    r'3Dii[-. ]U[-. ]Builder.*macOS.*\.zip' if sys.platform == 'darwin'
    else (r'3Dii[-. ]U[-. ]Builder.*Linux.*\.zip' if sys.platform.startswith('linux')
          else (r'3Dii[-. ]U[-. ]Builder.*Legacy.*\.zip' if _IS_WIN_LEGACY
                else r'3Dii[-. ]U[-. ]Builder(?!.*(?:macOS|Linux|Legacy)).*\.zip')),
    re.IGNORECASE,
)
NAMED = re.compile(r'3Dii-U-Builder-(.+)\.zip')  # a zip named after its build's tag, as make_app.py names a release's
RECORD, RECORD_LOCK = 'launch.json', 'launch.lock'
TRYING = 120  # seconds a handed-over version has to show its window: a fresh 620 MB app's first start under an antivirus is slow
DIED = 4  # seconds after a hand-over in which the version exiting means it failed: a window that comes up stays up far longer
LOCK_WAIT = 5  # seconds to wait for another process's turn at the record
STALE = 24 * 3600
HANDED_OVER = 'THREEDII_HANDED_OVER'


class UpdateError(Exception):
    """what went wrong, said for the person using the app"""


@dataclass
class Release:
    tag: str
    title: str
    notes: str
    url: str
    size: int
    sha256: str


def tag_key(tag):
    """builder-1.0-beta-2026-11-12(.2) or v2.0.0 as (version, date, same-day counter), which sort the way the releases came out; None for a tag that
    isn't the app's (deps-1)"""
    if not isinstance(tag, str):
        return None
    m = TAG.fullmatch(tag)
    if m:
        return tuple(int(n) for n in m[1].split('.')), (int(m[2]), int(m[3]), int(m[4])), int(m[5] or 0)
    m = SEMVER_TAG.fullmatch(tag)
    if m:
        return tuple(int(n) for n in m[1].split('.')), (0, 0, 0), 0
    return None


def build_tag(release_tag, asset):
    """The build a release's zip is: the one its name gives (3Dii-U-Builder-1.0.1-2026-11-20.zip is builder-1.0.1-2026-11-20), else the
    release's own tag. None if neither is a build's tag."""
    named = NAMED.fullmatch(asset)
    for tag in ('builder-' + named[1] if named else None, release_tag):
        if tag_key(tag):
            return tag
    return None


_MAC_ARCH_CACHE = None


def _macos_hardware_arch():
    """Real Mac CPU architecture ('arm64' or 'x86_64'). Detects Apple Silicon even when running x86_64 under Rosetta 2
    so v2.4.0 (combined) seamlessly auto-migrates Apple Silicon Macs to native arm64 builds from v2.5.0 onward."""
    global _MAC_ARCH_CACHE
    if _MAC_ARCH_CACHE is not None:
        return _MAC_ARCH_CACHE
    mach = (platform.machine() or '').lower()
    if mach in ('arm64', 'aarch64'):
        _MAC_ARCH_CACHE = 'arm64'
        return _MAC_ARCH_CACHE
    if sys.platform == 'darwin':
        try:
            r = subprocess.run(['sysctl', '-n', 'sysctl.proc_translated'],
                               capture_output=True, text=True, timeout=2)
            if r.returncode == 0 and r.stdout.strip() == '1':
                _MAC_ARCH_CACHE = 'arm64'
                return _MAC_ARCH_CACHE
        except Exception:
            pass
    _MAC_ARCH_CACHE = 'x86_64'
    return _MAC_ARCH_CACHE


def _macos_asset_priority(name):
    """Returns 2 for exact native arch match (v2.5.0+ split), 1 for legacy combined macOS zip (v2.4.0), 0 for wrong arch."""
    if sys.platform != 'darwin':
        return 1
    low = (name or '').lower()
    is_arm = any(tok in low for tok in ('arm64', 'aarch64', 'apple-silicon', 'applesilicon'))
    is_x64 = any(tok in low for tok in ('x86_64', 'x64', 'intel'))
    hw = _macos_hardware_arch()
    if is_arm and not is_x64:
        return 2 if hw == 'arm64' else 0
    if is_x64 and not is_arm:
        return 2 if hw == 'x86_64' else 0
    return 1  # combined / universal macOS archive


def newest(releases, skip=()):
    """The newest build among the published releases' zips that GitHub vouches for: uploaded whole, with a digest and a download from this
    repository. Anything else is skipped, as a zip can't be checked without its digest, and so is any build in skip. None if there is
    none. Its title is the release's with the build's date, which tells one zip of a release from the next."""
    best = None
    best_prio = 0
    for r in releases if isinstance(releases, list) else ():
        if not isinstance(r, dict) or r.get('draft') or r.get('prerelease'):
            continue
        for a in r.get('assets') or ():
            digest = DIGEST.fullmatch(str(a.get('digest') or '')) if isinstance(a, dict) and a.get('state', 'uploaded') == 'uploaded' else None
            name, url, size = digest and str(a.get('name', '')), digest and a.get('browser_download_url'), digest and a.get('size')
            tag = digest and ASSET.fullmatch(name) and build_tag(r.get('tag_name'), name)
            prio = _macos_asset_priority(name) if tag else 0
            if (tag and prio > 0 and tag not in skip and isinstance(url, str) and url.startswith(DOWNLOADS) and isinstance(size, int) and size > 0
                    and (not best or (tag_key(tag), prio) > (tag_key(best.tag), best_prio))):
                date = tag_key(tag)[1]
                base_title = r.get('name') or tag
                title = '{}, {}-{:02}-{:02}'.format(base_title, *date) if date != (0, 0, 0) else base_title
                best = Release(tag, title, str(r.get('body') or ''), url, size, digest[1])
                best_prio = prio
    return best


def check(own_tag, opener=None, skip_failed=True):
    """The release to offer, if one is newer than own_tag (an app with no tag is a development build: any release is newer). None when up to
    date, offline, or GitHub answers anything unexpected. A release that failed to start here before is passed over for the next newer one,
    unless skip_failed is False (the person asked to try it again)."""
    try:
        import urllib.request  # here, not above: app.py imports this module at every start, and ssl is slow to load
        with (opener or urllib.request.urlopen)(urllib.request.Request(API, headers=HEADERS), timeout=TIMEOUT) as r:
            data = r.read(MAX_LIST + 1)
        if len(data) > MAX_LIST:
            return None
        release = newest(json.loads(data), failed_tags() if skip_failed else ())
        mine = tag_key(own_tag)
        return release if release and (mine is None or tag_key(release.tag) > mine) else None
    except Exception:  # an update check must never be why the app fails
        return None


def clear_read_only(func, path, _):
    """rmtree's error handler: a read-only file (some zips carry the flag) is made writable and removed after all"""
    os.chmod(path, stat.S_IWRITE)
    func(path)


def remove(path):
    """deletes a file or folder if it's there, best effort"""
    try:
        if os.path.isdir(path) and not os.path.islink(path):
            shutil.rmtree(path, **{'onexc' if sys.version_info >= (3, 12) else 'onerror': clear_read_only})
        elif os.path.lexists(path):
            try:
                os.remove(path)
            except PermissionError:
                os.chmod(path, stat.S_IWRITE)
                os.remove(path)
    except OSError:
        pass


def long_path(path):
    """The app's engine nests deep (devkitPPC's headers): unpacked under a folder in AppData its paths pass Windows' 260 characters, which
    only the \\\\?\\ form lets past."""
    path = os.path.abspath(path)
    return '\\\\?\\' + path if os.name == 'nt' and not path.startswith('\\\\') else path


def discard(path, tag):
    """Removes a version's folder by renaming it to trash-<tag>-<pid> first: Windows refuses that while any file in it is open, so a version
    that is running is left alone. Whether it was taken."""
    trash = os.path.join(os.path.dirname(path), f'trash-{tag}-{os.getpid()}')
    remove(long_path(trash))
    try:
        os.rename(long_path(path), long_path(trash))
    except OSError:
        return False
    remove(long_path(trash))
    return True


def need_room(folder, size, what):
    """refuses before a download or unpack fills the drive halfway"""
    free = shutil.disk_usage(folder).free
    if free < size:
        raise UpdateError(f'No hay espacio libre suficiente para {what}: necesita {size / 2**30:.1f} GB en esa unidad, y '
                          f'{free / 2**30:.1f}  GB están libres. Libera espacio e inténtalo de nuevo.')


def download(release, folder, progress=None, cancelled=None, opener=None):
    """Downloads the release's zip into folder as <tag>.zip and returns its path, once its size and SHA-256 match what GitHub published.
    None when cancelled before the last piece. A part file is never left behind, and two windows never write the same one. A whole
    <tag>.zip already there (an update whose unpacking was cut short) is used without downloading it again."""
    if not release.url.startswith(DOWNLOADS) or not tag_key(release.tag):
        raise UpdateError('Esa actualización no procede del repositorio de 3Dii U, por lo que no se descargó.')
    path = os.path.join(folder, release.tag + '.zip')
    if whole(path, release):  # downloaded before, and its unpacking was cut short: used as it is
        if progress:
            progress(release.size, release.size)
        return path
    try:
        os.makedirs(folder, exist_ok=True)
        need_room(folder, 4 * release.size, 'the update')  # the zip, and the app unpacked from it at about three times its size
    except OSError as e:
        raise UpdateError(f'No se puede guardar la actualización en {folder}: {e}')
    part = os.path.join(folder, f'{release.tag}.{os.getpid()}.zip.part')
    done, sha, stopped = 0, hashlib.sha256(), False
    try:
        import urllib.request  # here, not above: app.py imports this module at every start, and ssl is slow to load
        request = urllib.request.Request(release.url, headers={'User-Agent': HEADERS['User-Agent']})
        with (opener or urllib.request.urlopen)(request, timeout=30) as r, open(part, 'wb') as f:
            while True:
                if cancelled and cancelled():
                    stopped = True
                    break
                piece = r.read(PIECE)
                if not piece:
                    break
                done += len(piece)
                if done > release.size:
                    raise UpdateError('La descarga supera el tamaño indicado por la versión publicada, por lo que se descartó. Vuelve a intentarlo más tarde.')
                sha.update(piece)
                f.write(piece)
                if progress:
                    progress(done, release.size)
        if stopped and done < release.size:
            remove(part)
            return None
        if done != release.size or sha.hexdigest() != release.sha256:
            raise UpdateError('La descarga no coincide con la versión publicada (se interrumpió antes de tiempo o cambió durante la transferencia), por lo que se descartó. '
                              'Vuelve a intentarlo.')
        os.replace(part, path)
        return path
    except UpdateError:
        remove(part)
        raise
    except Exception as e:
        remove(part)
        raise UpdateError(f'La descarga se detuvo: {e}. Comprueba la conexión y vuelve a intentarlo.')


def whole(path, release):
    """whether path is already the release's zip: its size and SHA-256 are the ones GitHub published"""
    try:
        if os.path.getsize(path) != release.size:
            return False
        sha = hashlib.sha256()
        with open(path, 'rb') as f:
            for piece in iter(lambda: f.read(PIECE), b''):
                sha.update(piece)
        return sha.hexdigest() == release.sha256
    except OSError:
        return False


def _runtime_meta_dir(app):
    if sys.platform == 'darwin':
        for rel in (os.path.join('Contents', 'Frameworks'), os.path.join('Contents', 'Resources'), os.path.join('Contents', 'MacOS')):
            p = os.path.join(app, rel)
            if os.path.isfile(os.path.join(p, 'files.txt')) or os.path.isfile(os.path.join(p, 'stamp.txt')):
                return p
        return os.path.join(app, 'Contents', 'Frameworks')
    return os.path.join(app, '_internal')


def _engine_dir(app):
    return os.path.join(app, 'Contents', 'Resources', 'engine') if sys.platform == 'darwin' else os.path.join(app, 'engine')


def verify(app):
    """The checks app.py makes at start-up, made on a freshly unpacked version before it's used: the whole app arrived, as one version"""
    meta = _runtime_meta_dir(app)
    eng = _engine_dir(app)
    try:
        with open(os.path.join(meta, 'files.txt')) as f:
            want = int(f.read())
        with open(os.path.join(meta, 'stamp.txt')) as f, open(os.path.join(eng, 'stamp.txt')) as g:
            same = f.read() == g.read()
    except (OSError, ValueError):
        raise UpdateError('La actualización está incompleta: faltan archivos que la aplicación necesita.')
    if not os.path.isfile(os.path.join(app, EXE)):
        raise UpdateError('La actualización está incompleta: falta la propia aplicación.')
    if sum(len(fs) for _, _, fs in os.walk(app)) < want:
        raise UpdateError('La actualización está incompleta: faltan algunos archivos. Es posible que un antivirus los haya eliminado.')
    if not same:
        raise UpdateError('La actualización contiene partes de dos versiones de la aplicación, por lo que no se utilizó.')


def safe_name(name):
    """a zip member that can only land inside the app's own top folder"""
    parts = name.replace('\\', '/').split('/')
    return parts[0] == TOP and ':' not in name and '..' not in parts and not name.startswith(('/', '\\'))


def unpack(zip_path, folder):
    """Unpacks <tag>.zip into folder/<tag>/ and returns the app folder inside, once it passes verify() and says it is that release. It is
    unpacked beside, as <tag>.unpacking-<pid>, and renamed into place, so a failure leaves nothing behind, and a version of the same tag
    that is running is never taken from under it. A zip with any member that could land outside its folder is refused whole."""
    tag = os.path.basename(zip_path)[:-len('.zip')]
    if not zip_path.endswith('.zip') or not tag_key(tag):
        raise UpdateError('Ese archivo no es una actualización de 3Dii U Builder.')
    dest, work = os.path.join(folder, tag), os.path.join(folder, f'{tag}.unpacking-{os.getpid()}')
    remove(long_path(work))
    try:
        os.makedirs(folder, exist_ok=True)
        with zipfile.ZipFile(zip_path) as z:
            members = z.infolist()
            if not members or not all(safe_name(m.filename) for m in members):
                raise UpdateError('El ZIP de la actualización contiene archivos fuera de la carpeta de la aplicación, por lo que no se utilizó.')
            need_room(folder, sum(m.file_size for m in members) + (256 << 20), 'unpacking the update')
            if sys.platform == 'darwin':
                os.makedirs(work, exist_ok=True)
                subprocess.run(['/usr/bin/ditto', '-xk', zip_path, work], check=True)
            else:
                z.extractall(long_path(work))
        unpacked_app = long_path(os.path.join(work, TOP))
        verify(unpacked_app)
        try:
            with open(os.path.join(_runtime_meta_dir(unpacked_app), 'release.txt')) as f:
                labelled = f.read(200).strip()
        except OSError:
            labelled = ''
        if labelled and labelled != tag:  # a version runs by the tag it was built with: under another one it would be offered itself as an update
            raise UpdateError('La actualización está identificada como otra versión, por lo que no se utilizó.')
        if os.path.lexists(dest) and not discard(dest, tag):
            raise UpdateError('Esa versión está en uso: cierra las demás ventanas de la aplicación y vuelve a intentarlo.')
        os.rename(long_path(work), long_path(dest))
        return os.path.join(dest, TOP)
    except UpdateError:
        remove(long_path(work))
        raise
    except Exception as e:
        remove(long_path(work))
        raise UpdateError(f'No se pudo descomprimir la actualización: {e}')


def _mod_home():
    """Isolated data folder for 3Dii-U Builder MOD updates (never collides with official 3Dii U Builder)."""
    if sys.platform == 'darwin':
        return os.path.join(os.path.expanduser('~'), 'Library', 'Application Support', '3Dii-U Builder MOD', 'app')
    base = os.environ.get('LOCALAPPDATA') or os.path.join(os.path.expanduser('~'), '.local', 'share')
    return os.path.join(base, '3Dii-U Builder MOD', 'app')


def _legacy_home():
    """Folder used by v2.1.0 and earlier MOD builds before full isolation from official 3Dii U Builder."""
    if sys.platform == 'darwin':
        return os.path.join(os.path.expanduser('~'), 'Library', 'Application Support', '3Dii U Builder', 'app')
    base = os.environ.get('LOCALAPPDATA') or os.path.join(os.path.expanduser('~'), '.local', 'share')
    return os.path.join(base, '3Dii U Builder', 'app')


def home():
    """Where downloaded versions live: in the MOD's own isolated data folder, unless this process itself was
    launched from the legacy v2.1.0 update folder (so v2.1.0 hand-overs confirm 'ok' and future updates stay
    reachable without reverting to v2.1.0)."""
    leg = _legacy_home()
    if inside(running_from(), leg):
        return leg
    return _mod_home()


def running_from():
    """the folder of the exe this process is (or .app bundle root on macOS)"""
    d = os.path.dirname(os.path.abspath(sys.executable))
    if sys.platform == 'darwin' and os.path.basename(d) == 'MacOS':
        contents = os.path.dirname(d)
        if os.path.basename(contents) == 'Contents':
            return os.path.dirname(contents)
    return d


def same_path(a, b):
    """whether two paths name the same folder, as Windows compares them"""
    return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))


def inside(path, folder):
    """whether path is folder or lies under it"""
    try:
        return same_path(os.path.commonpath([os.path.abspath(path), os.path.abspath(folder)]), folder)
    except ValueError:  # on another drive
        return False


def runs_from_home():
    """whether this process is a downloaded version, rather than the app the person unzipped"""
    return inside(running_from(), home())




@contextlib.contextmanager
def record_lock():
    """Yields whether this process holds launch.lock, so two starts or windows reading and rewriting the record never lose each other's
    change. Windows releases it if the process dies. Not held within LOCK_WAIT: the caller writes nothing."""
    f = None
    try:
        f = open(os.path.join(home(), RECORD_LOCK), 'a+')
        deadline = time.monotonic() + LOCK_WAIT
        while True:
            try:
                f.seek(0)
                if os.name == 'nt':
                    import msvcrt
                    msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError:
                if time.monotonic() > deadline:
                    f.close()
                    f = None
                    break
                time.sleep(0.05)
    except OSError:
        f = None
    try:
        yield f is not None
    finally:
        if f:
            try:
                f.seek(0)
                if os.name == 'nt':
                    import msvcrt
                    msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
            except OSError:
                pass
            f.close()


def read_record():
    """the launch record activate() wrote, or None"""
    try:
        with open(os.path.join(home(), RECORD)) as f:
            record = json.loads(f.read(1 << 16))
        return record if isinstance(record, dict) and record.get('format') == 1 else None
    except Exception:
        return None


def failed_tags(record=None):
    """the releases that failed to start here, from the record"""
    record = record if record is not None else read_record()
    failed = record.get('failed') if record else None
    return [t for t in failed if tag_key(t)][-20:] if isinstance(failed, list) else []


def write_record(record, state):
    """Writes the record with this state, now, keeping its list of failed releases (and adding its own tag when it failed). Replaced whole,
    so a crash leaves the old record or the new one; a temporary file of its own per process. Called with record_lock() held. Whether it
    was written."""
    failed = failed_tags(record)
    if state == 'failed' and record.get('tag') not in failed:
        failed.append(record.get('tag'))
    path = os.path.join(home(), RECORD)
    temp = f'{path}.{os.getpid()}.tmp'
    try:
        with open(temp, 'w') as f:
            json.dump({**record, 'format': 1, 'state': state, 'since': time.time(), 'failed': failed}, f)
            f.flush()
            os.fsync(f.fileno())
        for last in [False] * 19 + [True]:  # a reader (tidy, check) may have the record open for a moment: Windows refuses the replace meanwhile
            try:
                os.replace(temp, path)
                return True
            except PermissionError:
                if last:
                    raise
                time.sleep(0.05)
    except OSError:
        remove(temp)
        return False


def record_exe(record):
    """the record's exe as a path inside home(), or None for one that would lead anywhere else"""
    rel = record.get('exe')
    if not isinstance(rel, str) or not rel or os.path.isabs(rel) or os.path.splitdrive(rel)[0] or rel.startswith(('/', '\\')):
        return None
    if '..' in rel.replace('\\', '/').split('/'):
        return None
    path = os.path.abspath(os.path.join(home(), rel))
    return path if inside(path, home()) and not same_path(path, home()) else None


def activate(app):
    """Makes an unpacked, verified version (home()/<tag>/3Dii U Builder, from unpack()) the one the app hands over to from its next start,
    and removes its zip. Activating a release that failed before is a deliberate retry: it leaves the failed list."""
    app = os.path.abspath(app)
    tag = os.path.basename(os.path.dirname(app))
    if os.path.basename(app) != TOP or not tag_key(tag) or not same_path(os.path.dirname(os.path.dirname(app)), home()):
        raise UpdateError('Esa no es una actualización descargada, por lo que no se estableció como versión de ejecución.')
    verify(long_path(app))
    with record_lock() as held:
        written = held and write_record({'tag': tag, 'exe': os.path.relpath(os.path.join(app, EXE), home()),
                                         'failed': [t for t in failed_tags() if t != tag]}, 'new')
    if not written:
        raise UpdateError('No se pudo establecer la actualización como versión de ejecución: no se puede escribir en su carpeta o hay otra ventana de la aplicación '
                          'utilizándola. Vuelve a intentarlo.')
    remove(os.path.join(home(), tag + '.zip'))


def activated():
    """The tag of the version the launch record points the app at (new, trying or ok, with its exe there), or ''. Reads only; never
    fails."""
    try:
        record = read_record()
        exe = record and record.get('state') in ('new', 'trying', 'ok') and tag_key(record.get('tag')) and record_exe(record)
        return record['tag'] if exe and os.path.isfile(exe) else ''
    except Exception:
        return ''


def current(own):
    """The exe to hand over to, or None, keeping the record's state: a version is tried ('trying') and must confirm, through started(),
    within TRYING seconds that its window came up ('ok'); one that never did is set aside ('failed') at the next start, so a version that
    crashes or hangs before its window costs one start, not every one. Only a version newer than own (a development build, with no tag,
    never hands over), whose exe is there. Nothing else is checked: the version checks itself as it starts. Never hands over without
    recording it."""
    try:
        mine = tag_key(own)
        if not mine:
            return None
        with record_lock() as held:
            record = held and read_record()
            theirs = record and tag_key(record.get('tag'))
            exe = theirs and record_exe(record)
            if not theirs or theirs <= mine or not exe or not os.path.isfile(exe) or same_path(os.path.dirname(exe), running_from()):
                return None
            since, state = record.get('since'), record.get('state')
            if state == 'trying':
                if isinstance(since, (int, float)) and abs(time.time() - since) <= TRYING:
                    return exe  # another start is under way
                write_record(record, 'failed')
                return None
            if state in ('new', 'ok'):
                return exe if write_record(record, 'trying') else None
            return None
    except Exception:  # whatever is wrong with an update, the app still starts as itself
        return None


def confirm():
    """the hand-over to this downloaded version worked, and the next start makes it again. Whether it was recorded."""
    try:
        with record_lock() as held:
            record = held and read_record()
            if record and runs_from_home() and record.get('tag') == own_tag() and record.get('state') == 'trying':
                return write_record(record, 'ok')
    except Exception:
        pass
    return False


def started():
    """Called by the window once it has been shown: confirms the hand-over, then clears old versions on a thread of its own, as removing
    thousands of files under an antivirus can take tens of seconds. Never fails."""
    try:
        confirm()
        threading.Thread(target=tidy, daemon=True).start()
    except Exception:
        pass


def set_aside():
    """For a downloaded version that finds itself damaged: the next start opens the app the person unzipped, and the release isn't offered
    again unless the person asks. Whether it was set aside."""
    try:
        with record_lock() as held:
            record, own = held and read_record(), own_tag()
            if not record or (own and record.get('tag') != own):  # the record is about a newer version than this one: not this one's to judge
                return False
            return write_record(record, 'failed')
    except Exception:
        return False


held_version = None  # the lock file this process keeps open in its own version folder, for its whole life


def hold_version():
    """A downloaded version keeps a file open in its own folder while it runs: Windows then refuses to rename the folder, so discard() and
    unpack() leave it alone, whatever Windows would do with the running exe itself. Locks other processes left behind are removed: one
    still open can't be. The app the person unzipped holds nothing and writes nothing. Never fails."""
    global held_version
    try:
        folder = os.path.dirname(running_from())
        if held_version or not runs_from_home() or not tag_key(os.path.basename(folder)):
            return
        if os.name == 'nt':  # elsewhere an open file can be deleted, so another process's lock is never touched
            for name in os.listdir(folder):
                if name.startswith('in-use-') and name.endswith('.lock'):
                    remove(os.path.join(folder, name))
        held_version = open(os.path.join(folder, f'in-use-{os.getpid()}.lock'), 'a')
    except Exception:
        pass


def may_hand_over(args, environ):
    """Whether a start with these arguments (python's own flags already taken off) may hand over: only a window may. A build or a script
    the window starts must run on that window's own engine, with its output reaching the window. And one hop only: a version started by
    a hand-over never hands over again, however its paths are spelled."""
    return HANDED_OVER not in environ and not (args and (args[0] == '--pipeline' or args[0].endswith('.py')))


def tidy():
    """Removes the downloaded versions, zips and part files this install has moved past, best effort: those older than the current version
    or than this app, and whatever was left unfinished a day ago. Never the current version or this process's own, nor a version a running
    app is using (discard()). Only names an update makes are touched: anything else in home() stays."""
    try:
        record, own = read_record(), tag_key(own_tag())
        pointed = record.get('tag') if record and record.get('state') != 'failed' and tag_key(record.get('tag')) else ''
        if own and pointed and tag_key(pointed) < own:  # this app is newer than what was downloaded before it came
            pointed = ''
        keep = {pointed} | ({os.path.basename(os.path.dirname(running_from()))} if runs_from_home() else set())
        newest = max([k for k in map(tag_key, keep) if k] + ([own] if own else []), default=None)
        for name in os.listdir(home()):
            path = os.path.join(home(), name)
            try:
                stale = time.time() - os.path.getmtime(path) > STALE
                if name.startswith('trash-') or '.unpacking-' in name or (name.startswith(RECORD + '.') and name.endswith('.tmp')):
                    if stale:  # another window's unfinished work while fresh
                        remove(long_path(path))
                    continue
                base = name[:-len('.zip.part')] if name.endswith('.zip.part') else name[:-len('.zip')] if name.endswith('.zip') else name
                head, _, pid = base.rpartition('.')
                tag = head if name.endswith('.zip.part') and pid.isdigit() and tag_key(head) else base
                # When running from legacy shared home, never touch official 3Dii U Builder tags (builder-*)
                if same_path(home(), _legacy_home()) and not SEMVER_TAG.fullmatch(tag):
                    continue
                # a version newer than any known here may be arriving in another window of the app: it's only cleared once it has lain a day
                if tag_key(tag) and tag not in keep and (stale or (newest and tag_key(tag) < newest)):
                    if os.path.isdir(path):
                        discard(path, tag)
                    else:
                        remove(path)
            except OSError:
                continue
    except Exception:
        pass


def fresh_env():
    """The environment for starting another copy of the app: without this one's PyInstaller bootloader state, which a different copy must
    not inherit, nor the engine and work folders this one chose"""
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('_PYI_', 'THREEDII_')) and k.upper() != '_MEIPASS2'}
    env['PYINSTALLER_RESET_ENVIRONMENT'] = '1'
    return env


def hand_over(exe, argv):
    """Starts exe (from current()) with argv, in the caller's working directory, marked as handed over. True once it has stayed up DIED
    seconds, or ended cleanly before that (the person closed its window at once). A version that couldn't start, or ended at once with an
    error, has failed: the record says so, and the caller carries on as itself."""
    try:
        child = subprocess.Popen([exe] + list(argv), env={**fresh_env(), HANDED_OVER: '1'})
    except Exception:
        return False
    try:
        if child.wait(DIED) == 0:
            return True
    except subprocess.TimeoutExpired:
        return True
    try:
        with record_lock() as held:
            record = held and read_record()
            if record and record.get('state') == 'trying':  # current() set it for this exe a moment ago; anything else came after
                write_record(record, 'failed')
    except Exception:
        pass
    return False


def own_tag():
    """the release this app was built as (make_app.py writes it into _internal/release.txt), or '' for a development build"""
    if not getattr(sys, 'frozen', False):
        return ''
    try:
        with open(os.path.join(_runtime_meta_dir(running_from()), 'release.txt')) as f:
            return f.read().strip()
    except OSError:
        return ''
