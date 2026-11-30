#!/usr/bin/env python3
"""The database backup on Drive, in parts (owner 23 Nov: "Lets split the db backup as well").

The xz of questions.db reached 2.93 MB on 23 Nov, against the Drive connector's ~3.1 MB upload limit. The backup is now
questions_<YYYYMMDD-HHMM>.db.xz.part00, .part01, ... (1.5 MB each) plus questions_<YYYYMMDD>.db.xz.SHA256SUMS.txt, in the Drive folder
"HSC Advanced Question Bank" (CLAUDE.md "Where everything lives"). The newest set without "superseded" in its names is the backup.

  python3 tools/db_backup.py split            compress the database (xz -9e) into work/dbparts/: the parts + SHA256SUMS.txt;
                                              prints each part's upload reference (sha256:<hash>:<absolute path>)
  python3 tools/db_backup.py join DIR [DEST]  check the parts in DIR against SHA256SUMS.txt, join and decompress them to DEST
                                              (default: the DB path of tools/paths.py); refuses an existing DEST
Upload: Google Drive create_file per file, base64Content = the printed reference, contentMimeType application/octet-stream
(text/plain for the sums), disableConversionToGoogleType true. Then rename the previous set (and any older questions.db.xz / .zip)
"... (superseded <date>, safe to delete)" (never trash).
"""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import paths  # repo locations (tools/paths.py)
import glob, hashlib, lzma, os, subprocess, sys, time

PART = 1_500_000
OUT = paths.P + 'work/dbparts/'
# owner 30 Nov (lanes; "add them in, we need to cut publish time down a lot safely"): which backup set the database IS, written on join and on
# split, so tools/warm_start.py and tools/publish_lane.py skip the download when Drive has nothing newer
DB_FROM = paths.W + 'db_from.txt'


def _record(name):
    os.makedirs(os.path.dirname(DB_FROM), exist_ok=True)
    open(DB_FROM, 'w').write(f'{name} {sha(open(paths.DBS, "rb").read())}')


# owner 30 Nov ("how can it show as fixed but the bank not be republishes"): the 1:35 flag run built the bank before its database edit
# landed and published the old text. build_bank.py records the sha256 of the database it read; batch_check compares (a blocker in a lane
# publish, tools/publish_lane.py)
BUILT = paths.W + 'bank_built_from.txt'


def db_sha():
    return sha(open(paths.DBS, 'rb').read()) if os.path.exists(paths.DBS) else ''


def record_built():
    os.makedirs(os.path.dirname(BUILT), exist_ok=True); open(BUILT, 'w').write(db_sha())


def bank_matches_db():
    """True when site/data/bank.json was built from the database as it is now (None: no record, a bank built before 30 Nov)."""
    if not os.path.exists(BUILT): return None
    return open(BUILT).read().strip() == db_sha()


def current():
    """The backup set this database is, or '' when unknown or when the database changed since (an unfinished run's edits)."""
    try: name, h = open(DB_FROM).read().split()
    except Exception: return ''
    return name if os.path.exists(paths.DBS) and sha(open(paths.DBS, 'rb').read()) == h else ''


def sha(b): return hashlib.sha256(b).hexdigest()


def split():
    os.makedirs(OUT, exist_ok=True)
    for f in glob.glob(OUT + '*'): os.remove(f)
    # Sydney date and time whatever the container's TZ (25 Nov: a UTC container named a 9:20 am split 20261124), and the time so a
    # second backup the same day does not share its names with the first
    from datetime import datetime; from zoneinfo import ZoneInfo
    stamp = datetime.now(ZoneInfo('Australia/Sydney')).strftime('%Y%m%d-%H%M')
    data = subprocess.run(['xz', '-9e', '-c', paths.DBS], check=True, capture_output=True).stdout
    name = f'questions_{stamp}.db.xz'
    lines = []
    for i in range(0, len(data), PART):
        p = f'{name}.part{i // PART:02d}'
        open(OUT + p, 'wb').write(data[i:i + PART]); lines.append(f'{sha(data[i:i + PART])}  {p}')
    lines.append(f'{sha(data)}  {name} (the parts joined, in order)')
    open(OUT + f'{name}.SHA256SUMS.txt', 'w').write('\n'.join(lines) + '\n')
    print(f'{len(data) / 1e6:.2f} MB in {len(lines) - 1} parts -> {OUT}')
    for f in sorted(os.listdir(OUT)):
        print(f'  {f}  sha256:{sha(open(OUT + f, "rb").read())}:{os.path.abspath(OUT + f)}')
    _record(name)


def join(d, dest=None):
    dest = dest or paths.DBS
    if os.path.exists(dest): sys.exit(f'{dest} exists: move it away first')
    sums = glob.glob(os.path.join(d, '*SHA256SUMS*'))
    if len(sums) != 1: sys.exit(f'want one SHA256SUMS file in {d}, found {len(sums)}')
    rows = [l.split(None, 1) for l in open(sums[0]) if l.strip()]
    parts, whole = [r for r in rows if '.part' in r[1]], [r for r in rows if '.part' not in r[1]]
    data = b''
    for h, n in sorted(parts, key=lambda r: r[1]):
        b = open(os.path.join(d, n.strip()), 'rb').read()
        if sha(b) != h: sys.exit(f'{n.strip()}: checksum differs')
        data += b
    if whole and sha(data) != whole[0][0]: sys.exit('joined file: checksum differs')
    open(dest, 'wb').write(lzma.decompress(data))
    if os.path.abspath(dest) == os.path.abspath(paths.DBS): _record(os.path.basename(sums[0]).split('.SHA256SUMS')[0])
    print(f'{len(parts)} parts checked and joined -> {dest} ({os.path.getsize(dest) / 1e6:.1f} MB)')


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['split']: split()
    elif a[:1] == ['join'] and len(a) >= 2: join(a[1], a[2] if len(a) > 2 else None)
    else: sys.exit(__doc__)
