# Rust 调度版本测试包

## 快速开始

1. 解压 `ok-ww-rust-test.zip` 到一个普通目录。
2. 在该目录中用 PowerShell 运行：

```powershell
.\run-rust-test.ps1
```

请使用 Windows x64 和 CPython 3.12。脚本会创建 `.venv`，安装 `requirements.txt` 中的依赖，然后启动 `main.py`。测试包默认强制加载 Rust，扩展不可用时会报错。对照原版时，先在 PowerShell 中执行 `$env:OK_WW_RUNTIME = 'upstream'`。执行 `Remove-Item Env:OK_WW_RUNTIME` 后恢复脚本默认值。

Rust 选择普通一次性任务和触发任务，并计算空闲时的等待时长。实际等待、唤醒、游戏识别和设备输入仍由 `ok-script` 和 OK-WW 执行。

## 指定任务

```powershell
.\run-rust-test.ps1 -t DailyTask
```

测试前请先阅读软件 README 中关于使用风险和个人用途的说明，并在确认目标游戏窗口、账号状态和按键配置后再启动。自动化可能影响游戏账号；本包不会自动登录账号或启动任务。

## 产物边界

这是携带 Rust 扩展的 Windows 源码测试包，不是独立 EXE 安装器。包内保留了 `src`、`assets`、`ok_templates`、原版启动入口和依赖清单；省略 Git 历史、虚拟环境、开发文档/技能、测试集、CodeGraph 本地数据库和 Rust 编译缓存。首次启动需要联网下载 Python 依赖，且需要本机具备 Rust 扩展对应的 Windows x64 / CPython 3.12 环境。
