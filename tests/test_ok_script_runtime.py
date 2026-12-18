import itertools
import os
import sys
import threading
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ok.task.TaskExecutor import TaskExecutor
from ok.task.task import BaseTask

from src.ok_script_runtime import install


class Task:
    name = 'test'

    def __init__(self, enabled=True, ready=True):
        self.enabled = enabled
        self.ready = ready
        self.calls = 0

    def should_trigger(self):
        self.calls += 1
        return self.ready


def executor():
    with patch.object(TaskExecutor, 'init_default_ocr'), patch.object(TaskExecutor, 'load_tr'):
        return TaskExecutor(SimpleNamespace(), config={}, exit_event=threading.Event(),
                            global_config=SimpleNamespace(get_config=lambda _: {'Trigger Interval': 1}))


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(TaskExecutor, 'next_task', TaskExecutor.next_task))
        self.enterContext(patch.object(TaskExecutor, 'next_trigger_delay', TaskExecutor.next_trigger_delay))
        self.enterContext(patch.dict(os.environ, OK_WW_RUNTIME='auto'))

    def test_missing_or_old_extension_keeps_upstream(self):
        original = TaskExecutor.next_task, TaskExecutor.next_trigger_delay
        for module in (None, SimpleNamespace(), SimpleNamespace(select_task=lambda ex: None)):
            with self.subTest(module=module), patch.dict(sys.modules, ok_script_runtime=module):
                install()
                self.assertEqual((TaskExecutor.next_task, TaskExecutor.next_trigger_delay), original)
                with patch.dict(os.environ, OK_WW_RUNTIME='rust'), self.assertRaises(ImportError):
                    install()
                self.assertEqual((TaskExecutor.next_task, TaskExecutor.next_trigger_delay), original)

    def test_upstream_opt_out(self):
        original = TaskExecutor.next_task
        os.environ['OK_WW_RUNTIME'] = 'upstream'
        install()
        self.assertIs(TaskExecutor.next_task, original)

    def test_unknown_mode_fails_at_startup(self):
        os.environ['OK_WW_RUNTIME'] = 'rsut'
        with self.assertRaises(ValueError):
            install()


class RustSelectionTests(unittest.TestCase):
    def setUp(self):
        self.upstream = TaskExecutor.next_task
        self.upstream_delay = TaskExecutor.next_trigger_delay
        self.enterContext(patch.object(TaskExecutor, 'next_task', self.upstream))
        self.enterContext(patch.object(TaskExecutor, 'next_trigger_delay', self.upstream_delay))
        required = os.environ.get('OK_WW_RUNTIME') == 'rust'
        self.enterContext(patch.dict(os.environ, OK_WW_RUNTIME='rust'))
        try:
            install()
        except ImportError:
            if required:
                raise
            self.skipTest('Build the Rust extension to test native selection')
        self.assertIsNot(TaskExecutor.next_task, self.upstream)
        self.executor = executor()

    def test_deadline_crossed_during_wrap(self):
        ex = self.executor
        task = Task()
        task.trigger_interval = 1.0
        task.last_trigger_time = 10.0
        task.should_trigger = lambda: BaseTask.should_trigger(task)
        ex.trigger_tasks = [task]
        ex.trigger_task_index = 0
        clock = SimpleNamespace(now=10.9995)

        def sleep(delay):
            self.assertEqual(ex.trigger_task_index, -1)
            clock.now += delay

        ex.sleep = sleep
        with patch.object(sys.modules[BaseTask.__module__], 'time', SimpleNamespace(time=lambda: clock.now)):
            self.assertEqual(ex.next_task(), (task, True, True))
        self.assertEqual(task.last_trigger_time, clock.now)
        self.assertEqual(ex.trigger_task_index, 0)

    def test_wrap_mid_scan_observes_changes_during_sleep(self):
        ex = self.executor
        first, second, last = Task(False), Task(), Task(ready=False)
        ex.trigger_tasks = [first, second, last]
        ex.trigger_task_index = 1
        ex.sleep = lambda _: setattr(first, 'enabled', True)
        self.assertEqual(ex.next_task(), (first, True, True))
        self.assertEqual((first.calls, second.calls, last.calls), (1, 0, 1))

    def test_auto_installs_and_upstream_restores_original(self):
        os.environ['OK_WW_RUNTIME'] = 'upstream'
        install()
        self.assertIs(TaskExecutor.next_task, self.upstream)
        self.assertIs(TaskExecutor.next_trigger_delay, self.upstream_delay)
        del os.environ['OK_WW_RUNTIME']
        install()
        self.assertIsNot(TaskExecutor.next_task, self.upstream)
        self.assertIsNot(TaskExecutor.next_trigger_delay, self.upstream_delay)
        self.assertEqual(self.executor.next_task(), (None, False, False))

    def test_delay_matches_upstream(self):
        ex = self.executor
        self.assertIsNot(TaskExecutor.next_trigger_delay, self.upstream_delay)
        disabled = SimpleNamespace(enabled=False)
        immediate = SimpleNamespace(enabled=True, trigger_interval=0)
        negative = SimpleNamespace(enabled=True, trigger_interval=-1)
        slow = SimpleNamespace(enabled=True, trigger_interval=5, last_trigger_time=10.0)
        fast = SimpleNamespace(enabled=True, trigger_interval=0.1, last_trigger_time=10.0)
        for tasks in ([], [disabled, immediate, negative], [slow], [fast, slow], [slow, disabled, fast]):
            ex.trigger_tasks = tasks
            for now in (9.0, 10.0, 10.05, 10.1, 12.0, 15.0, 20.0):
                with self.subTest(tasks=tasks, now=now), patch('time.time', return_value=now):
                    self.assertEqual(ex.next_trigger_delay(default=0.25), self.upstream_delay(ex, 0.25))
        ex.trigger_tasks = []
        self.assertIsNone(ex.next_trigger_delay(None))

    def test_idle_executor_waits_until_next_deadline(self):
        ex = self.executor
        ex.paused = False
        ex.trigger_tasks = [Task(ready=False)]
        ex.trigger_tasks[0].trigger_interval = 5
        ex.trigger_tasks[0].last_trigger_time = 10
        waits = []

        def wait(timeout, version):
            waits.append((timeout, version))
            ex.stop()

        with patch('time.time', return_value=12.0), patch.object(ex, 'destroy'), \
                patch.object(ex, '_wait_for_activity', wait):
            ex.execute()
        self.assertEqual(waits, [(3.0, 0)])

    def test_stop_interrupts_real_idle_wait(self):
        ex = self.executor
        ex.paused = False
        task = Task(ready=False)
        task.trigger_interval = 60
        task.last_trigger_time = time.time()
        ex.trigger_tasks = [task]
        waiting = threading.Event()
        condition = ex._wake_condition
        original_wait = condition.wait

        def wait(timeout):
            waiting.set()
            return original_wait(timeout)

        with patch.object(condition, 'wait', wait), patch.object(ex, 'destroy') as destroy:
            thread = threading.Thread(target=ex.execute, daemon=True)
            thread.start()
            try:
                self.assertTrue(waiting.wait(timeout=3))
            finally:
                ex.stop()
                thread.join(timeout=3)
            self.assertFalse(thread.is_alive())
            destroy.assert_called_once_with()

    def test_sleep_can_replace_the_trigger_list_and_reset_the_cursor(self):
        ex = self.executor
        ex.trigger_tasks = [Task()]
        ex.trigger_task_index = 0
        replacement = Task()

        def replace_tasks(_):
            ex.trigger_tasks = [Task(), replacement]
            ex.trigger_task_index = 0

        ex.sleep = replace_tasks
        self.assertEqual(ex.next_task(), (replacement, True, True))
        self.assertEqual(ex.trigger_task_index, 1)

    def test_priority_exit_and_repeat_install(self):
        ex = self.executor
        installed = TaskExecutor.next_task
        install()
        self.assertIs(TaskExecutor.next_task, installed)
        queued, normal, trigger = Task(), Task(), Task()
        ex.onetime_task_queue = [Task(False), queued]
        ex.onetime_tasks = [Task(False), normal]
        ex.trigger_tasks = [trigger]
        ex.exit_event.set()
        self.assertEqual(ex.next_task(), (None, False, False))
        ex.exit_event.clear()
        self.assertEqual(ex.next_task(), (queued, True, False))
        self.assertEqual(ex.onetime_task_queue, [])
        self.assertEqual(ex.next_task(), (normal, True, False))
        normal.enabled = False
        self.assertEqual(ex.next_task(), (trigger, False, True))

    def test_callback_exception_leaves_cursor_on_failed_task(self):
        ex = self.executor
        failing = Task()
        failing.should_trigger = lambda: 1 / 0
        second = Task(enabled=1, ready='yes')
        ex.trigger_tasks = [failing, second]
        with self.assertRaises(ZeroDivisionError):
            ex.next_task()
        self.assertEqual(ex.trigger_task_index, 0)
        self.assertEqual(ex.next_task(), (second, False, True))

    def test_static_selection_matches_upstream(self):
        ex = self.executor
        sleeps = []
        ex.sleep = sleeps.append

        def scan(select, index):
            ex.trigger_task_index = index
            sleeps.clear()
            for task in ex.trigger_tasks:
                task.calls = 0
            return (select(ex), ex.trigger_task_index, tuple(sleeps), tuple(t.calls for t in ex.trigger_tasks))

        for size in range(7):
            for states in itertools.product(range(3), repeat=size):
                ex.trigger_tasks = [Task(state > 0, state == 2) for state in states]
                for index in range(-1, size):
                    self.assertEqual(scan(TaskExecutor.next_task, index), scan(self.upstream, index),
                                     (states, index))


if __name__ == '__main__':
    unittest.main()
