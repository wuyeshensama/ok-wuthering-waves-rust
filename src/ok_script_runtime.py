import logging
import os
import time

from ok.task.TaskExecutor import TaskExecutor


logger = logging.getLogger(__name__)
_upstream_next_task = TaskExecutor.next_task
_upstream_delay = TaskExecutor.next_trigger_delay


def install():
    mode = os.environ.get('OK_WW_RUNTIME', 'auto')
    if mode not in ('auto', 'upstream', 'rust'):
        raise ValueError('OK_WW_RUNTIME must be auto, upstream or rust')

    if mode != 'upstream':
        try:
            from ok_script_runtime import next_trigger_delay, select_task
        except ImportError as error:
            if mode == 'rust':
                raise ImportError('Rebuild ok_script_runtime.pyd with rust/build-runtime.ps1') from error
            logger.warning('Using upstream scheduler: %s', error)
            mode = 'upstream'

    if mode == 'upstream':
        TaskExecutor.next_task = _upstream_next_task
        TaskExecutor.next_trigger_delay = _upstream_delay
        return

    if TaskExecutor.next_task is not _upstream_next_task and TaskExecutor.next_trigger_delay is not _upstream_delay:
        return

    def next_task(executor):
        if executor.exit_event.is_set():
            return None, False, False
        with executor.lock:
            while executor.onetime_task_queue:
                task = executor.onetime_task_queue.pop(0)
                if task.enabled:
                    return task, True, False
        return select_task(executor)

    def delay(executor, default=1.0):
        seconds = next_trigger_delay(executor.trigger_tasks, time.time())
        return default if seconds is None else seconds

    TaskExecutor.next_task = next_task
    TaskExecutor.next_trigger_delay = delay
    logger.info('Using Rust scheduler and trigger timer')
