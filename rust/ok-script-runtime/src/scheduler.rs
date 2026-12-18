#[derive(Debug, PartialEq)]
pub enum Step {
    Sleep,
    Check(isize),
}

#[derive(PartialEq)]
enum Phase {
    FirstPass,
    Waking,
    Wrapped,
}

pub struct TriggerScan {
    remaining: usize,
    phase: Phase,
}

impl TriggerScan {
    pub fn new(count: usize) -> Self {
        Self {
            remaining: count,
            phase: Phase::FirstPass,
        }
    }

    pub fn has_next(&self) -> bool {
        self.remaining > 0
    }

    pub fn cycled(&self) -> bool {
        self.phase != Phase::FirstPass
    }

    pub fn step(&mut self, cursor: isize, current_count: usize) -> Step {
        if self.phase == Phase::Waking {
            self.phase = Phase::Wrapped;
        } else if cursor == current_count as isize - 1 {
            self.phase = Phase::Waking;
            return Step::Sleep;
        }
        self.remaining -= 1;
        Step::Check(cursor.saturating_add(1))
    }
}

pub struct Timer {
    pub interval: f64,
    pub last_trigger: f64,
}

pub fn next_delay<E>(
    now: f64,
    timers: impl Iterator<Item = Result<Timer, E>>,
) -> Result<Option<f64>, E> {
    let mut earliest: Option<f64> = None;
    for timer in timers {
        let timer = timer?;
        let delay = (timer.interval - (now - timer.last_trigger)).max(0.0);
        earliest = Some(earliest.map_or(delay, |old| old.min(delay)));
    }
    Ok(earliest)
}

#[cfg(test)]
mod tests {
    use super::{Step::*, Timer, TriggerScan, next_delay};

    #[test]
    fn empty_scan_never_wraps() {
        let scan = TriggerScan::new(0);
        assert!(!scan.has_next());
        assert!(!scan.cycled());
    }

    #[test]
    fn first_pass_does_not_sleep() {
        let mut scan = TriggerScan::new(2);
        assert_eq!(scan.step(-1, 2), Check(0));
        assert_eq!(scan.step(0, 2), Check(1));
        assert!(!scan.has_next());
        assert!(!scan.cycled());
    }

    #[test]
    fn wrap_does_not_consume_a_check() {
        let mut scan = TriggerScan::new(3);
        assert_eq!(scan.step(1, 3), Check(2));
        assert_eq!(scan.step(2, 3), Sleep);
        assert_eq!(scan.step(-1, 3), Check(0));
        assert_eq!(scan.step(0, 3), Check(1));
        assert!(!scan.has_next());
        assert!(scan.cycled());
    }

    #[test]
    fn wake_uses_live_cursor_but_not_a_new_scan_budget() {
        let mut scan = TriggerScan::new(1);
        assert_eq!(scan.step(0, 1), Sleep);
        assert_eq!(scan.step(1, 4), Check(2));
        assert!(!scan.has_next());
    }

    #[test]
    fn delay_uses_earliest_timer_and_never_goes_negative() {
        let delay = |now| {
            let timers = [5.0, 2.0, 8.0].into_iter().map(|interval| {
                Ok::<_, ()>(Timer {
                    interval,
                    last_trigger: 10.0,
                })
            });
            next_delay(now, timers).unwrap()
        };
        assert_eq!(delay(11.0), Some(1.0));
        assert_eq!(delay(12.0), Some(0.0));
        assert_eq!(delay(16.0), Some(0.0));
        assert_eq!(delay(9.0), Some(3.0));
    }

    #[test]
    fn no_timers_and_a_due_timer_are_distinct() {
        assert_eq!(next_delay::<()>(10.0, std::iter::empty()), Ok(None));
        let due = Timer {
            interval: 1.0,
            last_trigger: 0.0,
        };
        assert_eq!(
            next_delay(10.0, [Ok(due), Err("invalid timer")].into_iter()),
            Err("invalid timer")
        );
    }
}
