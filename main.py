if __name__ == '__main__':
    import logging
    import os
    import sys

    portable = getattr(sys, 'frozen', False)
    if portable:
        os.chdir(os.path.dirname(sys.executable))
        os.environ['OK_DISABLE_PYAPPIFY'] = '1'
        os.environ.setdefault('OK_WW_RUNTIME', 'rust')
        from ok_script_runtime import RUST_CORE_VERSION

        # Prevent PyAppify from displaying a parent directory's Git branch.
        os.environ['PYAPPIFY_APP_VERSION'] = f'Rust {RUST_CORE_VERSION}'

    import pyappify

    # Older CMD-only updaters write only inside data/apps/ok-ww.
    if not portable and hasattr(pyappify, 'install_portable_launcher') and pyappify.is_package_install():
        try:
            pyappify.install_portable_launcher()
        except (OSError, RuntimeError, ValueError) as error:
            logging.warning("Unable to install the portable launcher. The CMD still works. %s", error)

    from config import config
    from src.ok_script_runtime import install as install_rust_runtime
    from ok import OK

    install_rust_runtime()
    ok = OK(config)
    ok.start()
