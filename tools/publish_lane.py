#!/usr/bin/env python3
"""One publish from any lane (import, flags, page, night), rebased onto the newest database backup (30 Nov).

Owner 30 Nov: "I don't want flags to block this session's publishes and vice versa. There has to be a way for them to run
concurrently: import, flags and page updates"; to the plan (database backup inside every publish + a "publishing now" marker):
"Yeah lets implement those."
Each session has its own questions.db (CLAUDE.md "Fresh session"). A publish rebuilds the whole bank from the database it runs on, so it
must run on the NEWEST backup plus this lane's own changes, never on a copy that may lack another lane's rows. The sequence, under the
publish lock (tools/publish_lock.py, page db progress/publish), is CLAUDE.md "Publish procedure":

  python3 tools/publish_lane.py begin --lane import|flags|page|night [--delta FILE ...] [--backup-dir DIR | --backup-name NAME]
         [--reviews-export DIR] [--lock-doc FILE] [--only restore|build] [--dry-run]
    1. git fetch + merge origin/main. Conflicts in DERIVED files (rebuilt below) take origin's copy; any other conflict stops.
    2. the database: --backup-dir DIR (the newest Drive backup's parts + SHA256SUMS, downloaded by the session) is joined in place of
       the current one (which is moved to archive/); --backup-name NAME instead skips the download when NAME is the backup this
       database already is (work/db_from.txt): the session saw no newer one on Drive.
    3. replay: every flag_edits script not yet in the database (tools/flag_edits.py apply), then the import deltas: --delta FILE, and
       every delta in state/work/import/delta/ of a batch no longer held (one whose publish did not finish elsewhere). A conflict stops.
    4. rebuild derived state: integrity.py, build_bank.py, bank_split.py, inventory.py, tikz_sources.py; with --reviews-export DIR (the
       `reviews` export) also image_lifecycle.py + bank_split.py (CLAUDE.md "Publish procedure" L3).
    5. fetch_published.py --verify (the packs this checkout holds are the live ones), then tools/prepublish.sh (exit 0 = 0 blockers).
    --only restore stops after 3 and --only build starts at 4: the night run makes its own database changes (cover check, rescan,
    difficulty ratings) in between, on the newest backup and under the lock (NIGHT.md).
  Then the session publishes (CLAUDE.md "Publish procedure" step 3), and:
  python3 tools/publish_lane.py end [--dry-run]
    batch_check --mark-published (commit), db_backup.py split (the backup is PART of every publish), a copy of the published database as
    the next delta's base, then prints the Drive upload + superseded renames, the push, and the lock release.
Exit non-zero with a message at the first failure. Each step is printed; --dry-run prints them and runs nothing that writes or uses
the network.
"""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import paths  # repo locations (tools/paths.py)
import glob, json, os, shutil, subprocess, sys
import db_delta as dd

P = paths.P
STATE = paths.W + 'publish_lane.json'
import db_backup
DELTA_BASE = paths.W + 'delta_base.txt'  # the copy of the last published database: --base for the next import delta
# Files every publish regenerates: on a merge conflict origin's copy is taken and rebuilt in step 4 / by mark-published
DERIVED = ('site/review.html', 'site/data/bank.json', 'site/data/bank/', 'site/data/inventory.json', 'site/data/inventory_files.json',
           'site/data/progress.json', 'site/project/tikz_sources.json', 'dbtext/', 'state/work/published_manifest.json')
# build_bank comes after every database write of the publish (replay above; integrity.py's fixes here), owner 30 Nov: "how can it show as
# fixed but the bank not be republishes"; batch_check blocks a bank built from another state of the database
REBUILD = [['tools/integrity.py'], ['tools/tikz_sources.py'], ['tools/build_bank.py'], ['tools/bank_split.py'], ['tools/inventory.py']]
DRY = '--dry-run' in sys.argv
ENV = {**os.environ, 'TZ': 'Australia/Sydney', 'QG_LANE_PUBLISH': '1'}   # batch_check: a bank not built from this database is a blocker


def say(m): print(m, flush=True)


def stop(m): say('STOP: ' + m); sys.exit(1)


def run(cmd, what, check=True, quiet=False, writes=True):
    say(f'-- {what}: {" ".join(cmd)}')
    if DRY and writes: return 0, ''
    r = subprocess.run(cmd, cwd=P, env=ENV, capture_output=True, text=True)
    out = (r.stdout + r.stderr).strip()
    if out and not quiet: say('   ' + '\n   '.join(out.splitlines()[-12:]))
    if check and r.returncode: stop(f'{what} failed (exit {r.returncode})')
    return r.returncode, out


def py(tool, *a): return [sys.executable, tool, *a]


def merge():
    run(['git', 'fetch', '-q', 'origin', 'main'], 'fetch GitHub')
    rc, out = run(['git', 'merge', '--no-edit', 'origin/main'], 'merge origin/main', check=False)
    if DRY or rc == 0: return
    conf = subprocess.run(['git', 'diff', '--name-only', '--diff-filter=U'], cwd=P, capture_output=True, text=True).stdout.split()
    other = [f for f in conf if not f.startswith(DERIVED)]
    if other:
        run(['git', 'merge', '--abort'], 'abort the merge')
        stop(f'merge conflicts outside the derived files: {other}. Resolve them by hand (they are real edits of two lanes), then begin again')
    for f in conf: run(['git', 'checkout', '--theirs', '--', f], f'take origin\'s {f} (derived: rebuilt below)', quiet=True)
    run(['git', 'add', '--', *conf], 'mark resolved', quiet=True)
    run(['git', 'commit', '--no-edit', '-q'], 'commit the merge')


def restore(bdir, bname):
    have = db_backup.current()   # '' when the database changed since that backup (an unfinished run's edits): restore
    if bname and not bdir:
        if bname != have: stop(f'the newest Drive backup is {bname} but this database is {have or "unknown"}: download its parts and pass --backup-dir')
        say(f'-- database: already the newest backup ({bname}); no download'); return
    if not bdir: stop('no --backup-dir or --backup-name: the publish must start from the newest Drive backup (CLAUDE.md "Publish procedure")')
    sums = glob.glob(os.path.join(bdir, '*SHA256SUMS*'))
    name = os.path.basename(sums[0]).split('.SHA256SUMS')[0] if sums else '?'
    if os.path.exists(paths.DBS):
        say('-- copy this session\'s database to archive/ and remove it (db_backup.py join refuses an existing file)')
        if not DRY: say('   ' + dd.backup(paths.DBS, 'restore')); os.remove(paths.DBS)
    run(py('tools/db_backup.py', 'join', bdir), f'restore {name}')


def replay(deltas):
    run(py('tools/flag_edits.py', 'apply') + (['--dry-run'] if DRY else []), 'flag edit scripts not yet in the database', writes=False)
    import import_hold
    held = set(import_hold.load())
    pending = [f for f in sorted(glob.glob(dd.DELTA_DIR + '*.json*')) if os.path.basename(f).split('.json')[0] not in held]
    for f in dict.fromkeys(list(deltas) + pending):
        name = os.path.basename(f).split('.json')[0]
        if name in held: stop(f'{name} is still held (tools/import_hold.py): release it before publishing its delta')
        run(py('tools/db_delta.py', 'apply', f) + (['--dry-run'] if DRY else []), f'import delta {name}', writes=False)


def begin():
    a = sys.argv
    def opt(f): return a[a.index(f) + 1] if f in a else None
    lane = opt('--lane')
    if lane not in ('import', 'flags', 'page', 'night'): stop('--lane import|flags|page|night')
    deltas = [a[i + 1] for i, x in enumerate(a) if x == '--delta']
    if opt('--lock-doc'):
        rc, out = run(py('tools/publish_lock.py', 'state', '--doc', opt('--lock-doc')), 'the publish lock', check=False, writes=False)
        if not out.startswith('mine'): stop(f'take the publish lock first (tools/publish_lock.py take): it is {out}')
    elif not DRY: stop('--lock-doc FILE (the saved progress/publish doc): take the publish lock before begin')
    only = opt('--only')   # restore = steps 1-3, build = steps 4-5 (the night run makes its database changes in between, NIGHT.md)
    if only not in (None, 'restore', 'build'): stop('--only restore|build')
    say(f'== publish_lane begin ({lane}{", " + only if only else ""}){" DRY RUN" if DRY else ""}')
    if only != 'build':
        say('1. code'); merge()
        say('2. database'); restore(opt('--backup-dir'), opt('--backup-name'))
        say('3. replay this lane\'s changes and any still missing'); replay(deltas)
    if only == 'restore':
        say('== restored: make this lane\'s database changes now (still under the lock), then publish_lane.py begin --lane ... --only build'); return
    say('4. derived state')
    for c in REBUILD: run(py(*c), c[0])
    if opt('--reviews-export'):   # CLAUDE.md "Publish procedure": papers cleared in Review lose their page scans (job 3)
        run(py('tools/image_lifecycle.py', opt('--reviews-export')), 'image lifecycle (cleared papers)')
        run(py('tools/bank_split.py'), 'bank_split again (which papers still have scans)')
    say('5. checks')
    rc, _ = run(py('tools/fetch_published.py', '--verify'), 'published packs held here are the live ones', check=False)
    if rc: stop('fetch_published --verify: fetch what it names (CLAUDE.md "Fresh session" step 5, or tools/warm_start.py), then begin again')
    run(['bash', 'tools/prepublish.sh'], 'prepublish (build, page test, batch_check)')
    if not DRY: json.dump({'lane': lane, 'deltas': deltas, 'db_from': db_backup.current() or None},
                          open(STATE, 'w'), indent=1)
    say('== begin done: publish now (CLAUDE.md "Publish procedure" L4: publish_set.py --json, Artifact publish), then publish_lane.py end')


def end():
    say(f'== publish_lane end{" DRY RUN" if DRY else ""}')
    run(py('tools/batch_check.py', '--mark-published'), 'record the publish and commit')
    run(py('tools/db_backup.py', 'split'), 'the database backup (part of every publish)')
    parts = sorted(glob.glob(P + 'work/dbparts/*'))
    name = next((os.path.basename(f).split('.SHA256SUMS')[0] for f in parts if 'SHA256SUMS' in f), '<questions_YYYYMMDD-HHMM.db.xz>')
    if not DRY:
        base = dd.backup(paths.DBS, 'published')
        open(DELTA_BASE, 'w').write(base)
        say(f'-- {base}: the base for the next import delta (db_delta.py export ... --base {base})')
    say('Flag lane: before any hand-back, python3 tools/handback_check.py --edits <the run\'s flag_edits script> --diagrams <ids> (FLAGS.md step 4)')
    say('Now, in this order (the lock stays held until the last one):')
    say('  a. Drive: upload every file in work/dbparts/ to the folder "HSC Advanced Question Bank" (id 1mD-XIPf4vrrtJSFybjsjXgl_ezPq2F8S):')
    say('     create_file, base64Content = the "sha256:<hash>:<path>" db_backup.py printed, contentMimeType application/octet-stream')
    say('     (text/plain for the SHA256SUMS file), disableConversionToGoogleType true.')
    say(f'  b. rename the previous set "<name> (superseded <date>, safe to delete)" (never trash). The newest backup is now {name}.')
    say('  c. git -c push.negotiate=true push origin HEAD:main   (and the session branch, if any)')
    say('  d. release the lock: python3 tools/publish_lock.py release --result "<vNNN published>" (then make that ArtifactData call)')
    say('If a or c fails, do NOT release: retry; a lock left behind turns stale after 45 min, and the next lane replays the deltas and')
    say('flag scripts from git, so nothing is lost, but its backup would be older than the live page.')


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    if cmd == 'begin': begin()
    elif cmd == 'end': end()
    else: sys.exit(__doc__)
