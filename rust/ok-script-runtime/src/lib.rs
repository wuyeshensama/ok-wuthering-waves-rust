mod scheduler;

use pyo3::prelude::*;
use scheduler::{Step, Timer, TriggerScan, next_delay};

#[pyfunction]
fn select_task(executor: &Bound<'_, PyAny>) -> PyResult<(Option<Py<PyAny>>, bool, bool)> {
    for task in executor.getattr("onetime_tasks")?.try_iter()? {
        let task = task?;
        if task.getattr("enabled")?.is_truthy()? {
            return Ok((Some(task.unbind()), true, false));
        }
    }

    let mut scan = TriggerScan::new(executor.getattr("trigger_tasks")?.len()?);
    while scan.has_next() {
        let cursor = executor.getattr("trigger_task_index")?.extract::<isize>()?;
        let tasks = executor.getattr("trigger_tasks")?;
        match scan.step(cursor, tasks.len()?) {
            Step::Sleep => {
                executor.setattr("trigger_task_index", -1)?;
                executor.call_method0("trigger_sleep")?;
            }
            Step::Check(index) => {
                executor.setattr("trigger_task_index", index)?;
                let task = tasks.get_item(index)?;
                if task.getattr("enabled")?.is_truthy()?
                    && task.call_method0("should_trigger")?.is_truthy()?
                {
                    return Ok((Some(task.unbind()), scan.cycled(), true));
                }
            }
        }
    }
    Ok((None, scan.cycled(), false))
}

fn active_timer(task: Bound<'_, PyAny>) -> PyResult<Option<Timer>> {
    if !task.getattr("enabled")?.is_truthy()? {
        return Ok(None);
    }
    let interval = task.getattr("trigger_interval")?.extract::<f64>()?;
    if interval > 0.0 {
        let last_trigger = task.getattr("last_trigger_time")?.extract::<f64>()?;
        return Ok(Some(Timer {
            interval,
            last_trigger,
        }));
    }
    Ok(None)
}

#[pyfunction]
fn next_trigger_delay(tasks: &Bound<'_, PyAny>, now: f64) -> PyResult<Option<f64>> {
    let timers = tasks
        .try_iter()?
        .filter_map(|task| task.and_then(active_timer).transpose());
    next_delay(now, timers)
}

#[pymodule]
fn ok_script_runtime(module: &Bound<'_, PyModule>) -> PyResult<()> {
    module.add_function(wrap_pyfunction!(select_task, module)?)?;
    module.add_function(wrap_pyfunction!(next_trigger_delay, module)?)?;
    module.add("RUST_CORE_VERSION", env!("CARGO_PKG_VERSION"))?;
    Ok(())
}
