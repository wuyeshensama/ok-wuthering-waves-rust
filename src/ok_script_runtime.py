import logging
import os

from ok.task.TaskExecutor import TaskExecutor


logger = logging.getLogger(__name__)
_upstream_next_task = TaskExecutor.next_task


def install():
    mode = os.environ.get('OK_WW_RUNTIME', 'auto')
    if mode not in ('auto', 'upstream', 'rust'):
        raise ValueError('OK_WW_RUNTIME must be auto, upstream or rust')

    if mode == 'upstream':
        TaskExecutor.next_task = _upstream_next_task
        return

    try:
        from ok_script_runtime import select_task
    except ImportError as error:
        if mode == 'rust':
            raise ImportError('Build ok_script_runtime.pyd with rust/build-runtime.ps1') from error
        TaskExecutor.next_task = _upstream_next_task
        logger.warning('Using upstream scheduler: %s', error)
        return

    if TaskExecutor.next_task is not _upstream_next_task:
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

    TaskExecutor.next_task = next_task
    logger.info('Using Rust scheduler')
