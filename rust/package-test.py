import hashlib
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT.parent / 'ok-ww-rust-test.zip'
PREFIX = 'ok-ww-rust-test'

files = {
    'LICENSE.txt', 'README.md', 'config.py', 'requirements.txt', 'pyappify.yml',
    'main.py', 'main_debug.py', 'main_web.py', 'main_web_debug.py', 'main_updater.py',
    'run-rust-test.ps1', 'rust/TESTING.zh-CN.md', 'ok_script_runtime.pyd', 'src/ok_script_runtime.py',
}
tracked = subprocess.check_output(
    ['git', 'ls-files', '-z', '--', 'src', 'assets', 'icons', 'i18n', 'readme', 'ok_templates'], cwd=ROOT,
)
files.update(name for name in tracked.decode('utf-8').split('\0') if name and not name.endswith('/.gitignore'))
for name in files:
    path = ROOT / name
    if not path.is_file() or path.resolve() != path or path == OUTPUT:
        raise SystemExit(f'Invalid or missing bundle input: {name}')

OUTPUT.parent.mkdir(parents=True, exist_ok=True)
with zipfile.ZipFile(OUTPUT, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=1) as archive:
    for name in sorted(files):
        archive.write(ROOT / name, f'{PREFIX}/{name}')

with OUTPUT.open('rb') as stream:
    digest = hashlib.file_digest(stream, 'sha256').hexdigest()
checksum = OUTPUT.with_suffix(OUTPUT.suffix + '.sha256')
checksum.write_text(f'{digest}  {OUTPUT.name}\n', encoding='ascii')
print(f'Bundle: {OUTPUT}')
print(f'Files: {len(files)}')
print(f'Size: {OUTPUT.stat().st_size / (1024 ** 2):.1f} MiB')
print(f'SHA-256: {digest}')
print(f'Checksum: {checksum}')
