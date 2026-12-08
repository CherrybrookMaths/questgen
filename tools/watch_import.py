#!/usr/bin/env python3
"""Keep the supervising session busy while a detached import runs, and restart the driver if it died (8 Dec).
Owner 8 Dec: "why does it keep getting killed? Find a way to prevent it when jobs like import are running".
Why: the cloud session's machine is stopped while the session is idle (no turn running) and booted again on the next message or
scheduled check-in; every process on it dies, the detached run_batch.py included (2 Dec s21 three times; 8 Dec b25 at about 21:20, the
machine's uptime said it booted at 21:43 when the owner's message arrived). A session that stays in a turn is not stopped (1 Dec s20 ran
3 h with the session busy and never restarted). So the session that started the import calls this in the foreground, again and again,
until it prints DONE or STOPPED: each call blocks for at most --minutes (default 9, under the 10-minute tool limit) and returns early
when something changes.
  TZ=Australia/Sydney python3 tools/watch_import.py <batch> [--minutes 9]
Prints one line per change: the step the driver is on, RESUMED <step> (driver gone with no EXIT line: started again from that step with
work/<batch>/start.sh, which every run of this kind must have: it takes the step to resume from as $1), DONE (EXIT 0), STOPPED (EXIT
non-zero: read work/<batch>/driver.log). Exit code 0 = still running, 10 = DONE, 11 = STOPPED.
"""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import paths  # repo locations (tools/paths.py)
import argparse, re, subprocess, sys, time

ap = argparse.ArgumentParser()
ap.add_argument('batch')
ap.add_argument('--minutes', type=float, default=9)
A = ap.parse_args()
D = paths.ROOT / 'work' / A.batch
LOG = D / 'driver.log'
START = D / 'start.sh'


def state():
    """(last step started, exit code or None) from the driver log."""
    txt = LOG.read_text(errors='replace') if LOG.exists() else ''
    steps = re.findall(r'^\[[^\]]+\] (\w+) \.\.\.$', txt, re.M)
    ex = re.findall(r'^EXIT (\d+)', txt, re.M)
    return (steps[-1] if steps else None), (int(ex[-1]) if ex else None)


def running():
    return subprocess.run(['pgrep', '-f', f'run_batch.py {A.batch} '], capture_output=True).returncode == 0


def say(msg):
    print(time.strftime('%H:%M'), msg, flush=True)


end = time.time() + A.minutes * 60
step0, _ = state()
say(f'{A.batch}: on {step0}' + ('' if running() else ' (driver not running)'))
while True:
    step, ex = state()
    # exit lines are appended by start.sh after the driver ends; a resume appends a new run, so only an EXIT after the last step counts
    txt = LOG.read_text(errors='replace') if LOG.exists() else ''
    last_exit_after_step = ex is not None and txt.rfind('\nEXIT ') > txt.rfind(f'] {step} ...') if step else ex is not None
    if last_exit_after_step and not running():
        if ex == 0:
            say(f'DONE {A.batch} (EXIT 0)'); sys.exit(10)
        say(f'STOPPED {A.batch} at {step} (EXIT {ex}): read {LOG}'); sys.exit(11)
    if not running() and not last_exit_after_step:
        if not START.exists():
            say(f'driver gone and no {START}: resume by hand from {step}'); sys.exit(11)
        subprocess.Popen(['setsid', 'nohup', str(START), step or ''], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         cwd=paths.ROOT, start_new_session=True)
        say(f'RESUMED {A.batch} from {step}')
        time.sleep(20)
    if step != step0:
        say(f'{A.batch}: now on {step}'); sys.exit(0)
    if time.time() >= end:
        say(f'{A.batch}: still on {step}'); sys.exit(0)
    time.sleep(30)
