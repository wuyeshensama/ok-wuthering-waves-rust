if __name__ == '__main__':
    from config import config
    from src.ok_script_runtime import install as install_rust_runtime
    from ok import OK

    install_rust_runtime()

    config = config
    config['debug'] = True
    # config['click_screenshots_folder'] = "click_screenshots"  # debug用 点击后截图文件夹]
    ok = OK(config)
    ok.start()
