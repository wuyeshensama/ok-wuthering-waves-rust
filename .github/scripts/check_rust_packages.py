import sys
from pathlib import Path
from zipfile import ZipFile


def verify_packages(directory, tag, runtime):
    adapter = 'src/ok_script_runtime.py'
    for profile in ('China', 'Global'):
        package = directory / f'ok-ww-win32-{profile}-full-{tag}.zip'
        with ZipFile(package) as archive:
            roots = [name.removesuffix(adapter) for name in archive.namelist()
                     if name.endswith('/' + adapter)]
            if len(roots) != 1 or roots[0] + 'main.py' not in archive.namelist():
                raise ValueError(f'{package}: expected one application with {adapter} and main.py')
            if archive.read(roots[0] + 'ok_script_runtime.pyd') != runtime:
                raise ValueError(f'{package}: Rust extension differs from the tested build')
            print(f'Checked Rust runtime in {package.name}')


if __name__ == '__main__':
    verify_packages(Path('pyappify_dist'), sys.argv[1], Path('ok_script_runtime.pyd').read_bytes())
