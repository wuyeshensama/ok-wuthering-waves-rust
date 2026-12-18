# Rust 任务选择器

在 Windows x64 仓库根目录使用 CPython 3.12 和 Rust stable。构建脚本优先使用项目 `.venv`，也可用 `PYO3_PYTHON` 指定解释器。

```powershell
cargo test --locked --manifest-path rust/ok-script-runtime/Cargo.toml
.\rust\build-runtime.ps1
$env:OK_WW_RUNTIME = 'rust'
.\.venv\Scripts\python.exe run_test.py tests/test_ok_script_runtime.py
Remove-Item Env:OK_WW_RUNTIME
```

脚本将编译结果复制到根目录的 `ok_script_runtime.pyd`。从 0.2.0 或更早的版本升级时需要重新构建。0.3.0 必须同时提供 `select_task(executor)` 和 `next_trigger_delay(tasks, now)`。

`src/scheduler.rs` 只依赖 Rust 标准库，负责轮转和最早到期时间的计算。`src/lib.rs` 通过 PyO3 读写执行器状态并调用 Python 任务。时间单位为秒，与上游 `time.time()` 一致。

[Python 适配器](../../src/ok_script_runtime.py)处理退出及加锁队列。Rust 先检查普通一次性任务，再轮转触发任务。索引只保存在 `executor.trigger_task_index`。跨轮时，Rust 先重置索引并调用 `trigger_sleep()`，再判断任务是否到期。

详见[运行模式与分发路径](../../docs/development/rust-ok-script-runtime.zh-CN.md)。
