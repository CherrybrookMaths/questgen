#!/usr/bin/env python3
"""Bring an already set-up checkout up to date for the next run, doing only what changed (a warm flag session; 30 Nov).

Owner 30 Nov: "add them in, we need to cut publish time down a lot safely" (to: keep the flag-run machine warm; a short test when only
data changed; drop the 120 MB history copy). A fresh container spends ~10-15 min on clone, npm, the database restore and ~140 MB of
image packs before a flag run can start. A standing session (one container that the flag-check tasks wake again and again) keeps all of
that; between runs only these can be stale:
  1. code: git fetch + fast-forward to origin/main (stops if this checkout has commits or edits origin lacks: finish or push them first);
  2. the database: restored only when the newest Drive backup is not the one this database already is (work/db_from.txt);
  3. the published packs: only those another session changed since this checkout last synced (fetch_published --verify's list).
Tools are checked too (playwright, pymupdf ...): a missing one sends you to CLAUDE.md "Fresh session: start here".

  python3 tools/warm_start.py [--newest NAME] [--backup-dir DIR] [--dry-run]
    --newest NAME    the newest backup set's name on Drive (questions_<YYYYMMDD-HHMM>.db.xz, from a Drive search_files on the folder):
                     equal to work/db_from.txt -> the database is kept; else the parts to download are named
    --backup-dir DIR the downloaded parts + SHA256SUMS: the database is restored from them (the old one is copied to archive/ first)
Exit 0 = warm and ready (then FLAGS.md step 3); 1 = something to fetch first (the exact calls are printed); 2 = not set up (use the
fresh-container path, CLAUDE.md "Fresh session").
"""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import paths  # repo locations (tools/paths.py)
import json, os, shutil, subprocess, sys, time
import fetch_published as fp

DRY = '--dry-run' in sys.argv
import db_backup
STALE = paths.W + 'stale_packs/'
T0 = time.time()


def opt(f): return sys.argv[sys.argv.index(f) + 1] if f in sys.argv else None


def sh(*a, check=False):
    r = subprocess.run(a, cwd=paths.P, capture_output=True, text=True)
    return r.returncode, (r.stdout + r.stderr).strip()


def setup_ok():
    miss = []
    if sh('node', '-e', "require('playwright')")[0]: miss.append('playwright (npm)')
    if sh(sys.executable, '-c', 'import pymupdf, PIL, numpy, scipy')[0]: miss.append('python packages (pymupdf pillow numpy scipy)')
    if not os.path.exists(paths.DBS): miss.append(f'the database ({paths.DBS})')
    if not fp.MAN.exists(): miss.append('state/work/published_manifest.json (not a checkout?)')
    return miss


def code():
    if DRY: print('-- code: git fetch origin main; git merge --ff-only origin/main (dry run)'); return True
    rc, out = sh('git', 'fetch', '-q', 'origin', 'main')
    if rc: print(f'-- code: fetch failed: {out[:200]}'); return False
    dirty = sh('git', 'status', '--porcelain', '--untracked-files=no')[1]
    if dirty: print('-- code: tracked files have uncommitted edits (an unfinished run?): commit and publish them, or stash, first:\n   ' + dirty[:400]); return False
    rc, out = sh('git', 'merge', '--ff-only', 'origin/main')
    if rc: print(f'-- code: this checkout has commits GitHub lacks (push them, or merge by hand): {out[:200]}'); return False
    print(f'-- code: {out.splitlines()[0] if out else "up to date"}'); return True


def database():
    have = db_backup.current()   # '' when the database changed since that backup (an unfinished run's edits): restore
    newest, bdir = opt('--newest'), opt('--backup-dir')
    if bdir:
        sums = [f for f in os.listdir(bdir) if 'SHA256SUMS' in f]
        name = sums[0].split('.SHA256SUMS')[0] if sums else '?'
        print(f'-- database: restoring {name} (this one is {have or "unknown"})')
        if DRY: return True
        import db_delta as dd
        if os.path.exists(paths.DBS): print('   old copy:', dd.backup(paths.DBS, 'warm')); os.remove(paths.DBS)
        rc, out = sh(sys.executable, 'tools/db_backup.py', 'join', bdir); print('   ' + out.splitlines()[-1] if out else '')
        return rc == 0   # db_backup.py join records the name in work/db_from.txt
    if not newest:
        print(f'-- database: this one is {have or "unknown"}; pass --newest <name of the newest questions_*.db.xz set on Drive> to compare')
        return False
    if newest == have: print(f'-- database: already the newest backup ({have}); kept'); return True
    print(f'-- database: Drive has {newest}, this one is {have or "unknown"}: download {newest}.part* and {newest}.SHA256SUMS.txt '
          f'(Google Drive download_file_content) into one folder, then run again with --backup-dir <folder>')
    return False


def packs():
    """Missing published files and ones another session replaced since this checkout synced: moved aside so --place can fill them."""
    man = fp.manifest(); mt = fp.MAN.stat().st_mtime
    stale = [k for k in man if (fp.SITE / k).exists() and k.startswith(('data/img/', 'data/svg/', 'data/cmp/', 'data/check/'))
             and (fp.SITE / k).stat().st_mtime < mt and fp.sha(fp.SITE / k) != man[k]]
    if stale and not DRY:
        for k in stale:
            os.makedirs(STALE + os.path.dirname(k), exist_ok=True); shutil.move(str(fp.SITE / k), STALE + k)
    need = sorted(set(fp.missing()) | set(stale))
    a_need = sorted(set(fp.asset_missing()) | set(fp.asset_stale()))
    rm = fp.removed_live()
    if rm and not DRY:
        (paths.ROOT / 'archive/img_cleared').mkdir(parents=True, exist_ok=True)
        for r in rm: shutil.move(str(fp.SITE / r), str(paths.ROOT / 'archive/img_cleared' / os.path.basename(r)))
    print(f'-- packs: {len(need)} published file(s) to read ({len(stale)} changed by another session), {len(a_need)} asset-store pack(s), '
          f'{len(rm)} pack(s) the live page dropped (archived)')
    if need:
        print('   Artifact read, url = the review page, paths = each batch, NO out_dir; then python3 tools/fetch_published.py --place <folder>:')
        print('   ' + json.dumps(fp.batches(need)))
    if a_need:
        print('   one Artifact read per id (path = the id, out_dir work/assets_dl), then python3 tools/fetch_published.py --place-assets work/assets_dl:')
        print('   ' + json.dumps([i for _, i in a_need]))
    return not need and not a_need


def main():
    miss = setup_ok()
    if miss:
        print('not set up: ' + '; '.join(miss) + '. Use the fresh-container path (CLAUDE.md "Fresh session: start here").'); sys.exit(2)
    ok = code()
    ok = database() and ok
    ok = packs() and ok
    if ok and not DRY:
        rc, out = sh(sys.executable, 'tools/fetch_published.py', '--verify'); print('   ' + out.splitlines()[0]); ok = rc == 0
    print(f'warm_start: {"READY" if ok else "fetch the above, then run again"} ({time.time() - T0:.1f} s)')
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
