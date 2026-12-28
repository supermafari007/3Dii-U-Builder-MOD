"""Unified Qt compatibility layer: uses PySide6 (Qt 6) on modern OSes and falls back cleanly to PySide2 (Qt 5.15)
for Windows Legacy (Windows 7 SP1 / 8 / 8.1 / 10 x64)."""
import os
import sys

# Ensure HTTPS requests (GitHub OTA, GameBanana, Reports) trust modern CA certs on Windows 7/8.1
if os.name == 'nt':
    try:
        import certifi
        os.environ.setdefault('SSL_CERT_FILE', certifi.where())
        os.environ.setdefault('REQUESTS_CA_BUNDLE', certifi.where())
    except Exception:
        pass

IS_QT5 = False
QT_LIB = 'PySide6'

try:
    import PySide6 as _qt_pkg
    if os.name == 'nt':
        _d = os.path.dirname(_qt_pkg.__file__)
        if os.path.isdir(_d):
            try:
                os.add_dll_directory(_d)
            except Exception:
                pass
            os.environ['PATH'] = _d + os.pathsep + os.environ.get('PATH', '')
    import shiboken6 as shiboken  # noqa: F401
    from PySide6 import QtCore, QtGui, QtQml, QtQuick, QtWidgets  # noqa: F401
except ImportError:
    IS_QT5 = True
    QT_LIB = 'PySide2'
    import PySide2 as _qt_pkg
    if os.name == 'nt':
        _d = os.path.dirname(_qt_pkg.__file__)
        if os.path.isdir(_d):
            try:
                os.add_dll_directory(_d)
            except Exception:
                pass
            os.environ['PATH'] = _d + os.pathsep + os.environ.get('PATH', '')
    import shiboken2 as shiboken  # noqa: F401
    from PySide2 import QtCore, QtGui, QtQml, QtQuick, QtWidgets  # noqa: F401


def exec_app(app):
    return app.exec_() if hasattr(app, 'exec_') and IS_QT5 else app.exec()
