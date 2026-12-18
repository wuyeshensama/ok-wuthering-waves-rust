# -*- mode: python ; coding: utf-8 -*-
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_submodules


def collect_namespace_submodules(root, name):
    """Collect modules in PEP 420 packages that pkgutil.iter_modules skips."""
    result = [name]
    base = Path(root)
    for path in base.rglob('*.py'):
        relative = path.relative_to(base).with_suffix('')
        if relative.name == '__init__':
            relative = relative.parent
        parts = relative.parts
        if not parts:
            continue
        module = name + '.' + '.'.join(parts)
        result.append(module)
    return sorted(set(result))


datas = [
    ('assets', 'assets'),
    ('icons', 'icons'),
    ('i18n', 'i18n'),
    ('readme', 'readme'),
    ('ok_templates', 'ok_templates'),
    ('ok_script_runtime.pyd', '.'),
]
datas += collect_data_files('ok')
datas += collect_data_files('onnxocr')
datas += collect_data_files('openvino')

hiddenimports = [
    'src.globals', 'src.scene.WWScene',
    'src.ok_script_runtime', 'ok_script_runtime',
    'PySide6.QtCore', 'PySide6.QtGui', 'PySide6.QtWidgets',
    'onnxocr', 'onnxocr.onnx_paddleocr', 'openvino',
    'pynput.keyboard._win32', 'pynput.mouse._win32',
    'win32api', 'win32gui', 'win32con',
    'win32process', 'win32event', 'win32clipboard',
]
hiddenimports += collect_submodules('ok')
hiddenimports += collect_submodules('src')
hiddenimports += collect_namespace_submodules('src/task', 'src.task')
hiddenimports += collect_namespace_submodules('src/char', 'src.char')
hiddenimports += collect_namespace_submodules('src/combat', 'src.combat')
hiddenimports += collect_namespace_submodules('src/scene', 'src.scene')

a = Analysis(
    ['main.py'],
    pathex=['.'],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='ok-ww',
    debug=False,
    bootloader_ignore_signals=False,
    uac_admin=True,
    contents_directory='.',
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    icon='icons/icon.ico',
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='ok-ww-rust-exe',
)
