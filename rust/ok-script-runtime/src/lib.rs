use pyo3::prelude::*;

fn wraps(index: isize, count: usize) -> bool {
    index == count as isize - 1
}

#[pyfunction]
fn select_task(executor: &Bound<'_, PyAny>) -> PyResult<(Option<Py<PyAny>>, bool, bool)> {
    for task in executor.getattr("onetime_tasks")?.try_iter()? {
        let task = task?;
        if task.getattr("enabled")?.is_truthy()? {
            return Ok((Some(task.unbind()), true, false));
        }
    }

    let mut cycled = false;
    let count = executor.getattr("trigger_tasks")?.len()?;
    for _ in 0..count {
        let index = executor.getattr("trigger_task_index")?.extract::<isize>()?;
        if wraps(index, executor.getattr("trigger_tasks")?.len()?) {
            executor.setattr("trigger_task_index", -1)?;
            executor.call_method0("trigger_sleep")?;
            cycled = true;
        }
        let next = executor.getattr("trigger_task_index")?.extract::<isize>()? + 1;
        executor.setattr("trigger_task_index", next)?;
        let task = executor.getattr("trigger_tasks")?.get_item(next)?;
        if task.getattr("enabled")?.is_truthy()?
            && task.call_method0("should_trigger")?.is_truthy()?
        {
            return Ok((Some(task.unbind()), cycled, true));
        }
    }
    Ok((None, cycled, false))
}

#[pymodule]
fn ok_script_runtime(module: &Bound<'_, PyModule>) -> PyResult<()> {
    module.add_function(wrap_pyfunction!(select_task, module)?)?;
    module.add("RUST_CORE_VERSION", env!("CARGO_PKG_VERSION"))?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::wraps;

    #[test]
    fn first_scan_does_not_sleep_but_returning_to_the_first_task_does() {
        for count in 1..=6 {
            let boundaries: Vec<_> = (-1..count as isize).filter(|&i| wraps(i, count)).collect();
            assert_eq!(boundaries, [count as isize - 1]);
        }
    }
}
