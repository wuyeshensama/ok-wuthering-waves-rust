# Rust 调度器与 ok-script 的边界

桌面和 Web 的普通、调试入口都在 `OK(config)` 前调用 `src.ok_script_runtime.install()`。直接使用框架的 `run_task()` 不会自动安装钩子。

## 运行模式

`OK_WW_RUNTIME` 在安装钩子时读取。它不改变任务注册、配置或游戏逻辑。

| 值 | 行为 |
| --- | --- |
| `auto`，默认 | 同时导入 `select_task` 和 `next_trigger_delay` 后启用 Rust。扩展缺失、加载失败或接口不全时，记录警告并恢复两个上游方法。 |
| `upstream` | 不加载扩展，使用上游 `TaskExecutor.next_task` 和 `TaskExecutor.next_trigger_delay`。 |
| `rust` | 必须加载新扩展，否则启动时报错。测试包启动脚本默认使用此模式。 |

其他值会触发 `ValueError`。运行中的回调异常直接交给上游处理。选择器不重试，避免重复消费队列或更新触发时间。

## 调度顺序

1. Python 检查退出事件，在执行器锁内取出首个已启用的排队任务。
2. 释放锁后，Rust 的 `select_task(executor)` 先检查 `onetime_tasks`，再扫描 `trigger_tasks`，最多扫描进入本轮时的任务数。
3. 扫到队尾后，先将 `trigger_task_index` 设为 `-1`，执行 `trigger_sleep()`，再检查队首任务。`should_trigger()` 会读写触发时间，不能提前调用。
4. 选择器返回原始 Python 任务对象或 `None`，以及上游定义的 `cycled` 和 `is_trigger_task`。执行器继续负责取帧、任务执行与场景重置。

每次扫描创建一个 `TriggerScan`，只记录剩余检查次数、是否跨轮和是否刚刚等待。索引只由 `TaskExecutor` 保存。等待结束后，选择器重新读取索引和任务列表。Rust 不替换构造函数，也不跨轮缓存任务对象。

## 空闲时的等待时长

没有选中任务时，`TaskExecutor.execute()` 调用 `next_trigger_delay(default=1.0)`。适配器读取一次 `time.time()`，与 Python 任务记录的 `last_trigger_time` 使用同一时钟。Rust 只考虑已启用且间隔为正的任务，返回最短剩余秒数。已到期返回 `0`。没有符合条件的任务时，适配器返回调用方的 `default`，它不是等待上限。

`ok-script` 仍通过 `_wait_for_activity()` 等待。新任务入队和停止信号可以提前唤醒执行器。GUI、设备、OCR 和角色脚本仍使用原框架或项目现有实现。

## 构建与分发

按[构建说明](../../rust/ok-script-runtime/README.zh-CN.md)运行原生测试和执行器对照测试。对照测试使用当前安装的 `ok-script`，不启动游戏。

Windows 发布工作流在 `validate` 构建并测试扩展。`synchronize` 和 `package` 下载同一份 `rust-runtime` 产物。`deploy.txt` 指定更新仓库中的扩展路径。发布前检查 China 和 Global 完整 ZIP 中的扩展是否与测试产物一致。

本地 PyInstaller 使用 `ok-ww-rust.spec`。源码测试包使用 `rust/package-test.py`。两者都需要先构建根目录的 `.pyd`。已有 EXE 不会随源码变化自动更新。
