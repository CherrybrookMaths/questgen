"""How full the review page's database is (9 Dec; owner: "Yes do that please." to "Make the publish checks warn when the page database
passes 60% of its limit, before Extension 1 and 2 are imported").
The page database holds at most 25,000 documents (a limit of the hosting, not ours). No tool can read the count: an ArtifactData write
prints it ("8242 of 25000 documents used"). Record it whenever a session sees it, at least once per publish (CLAUDE.md L5):
  python3 tools/pagedb_usage.py record 8242 25000   -> state/work/pagedb_usage.json
  python3 tools/pagedb_usage.py                     prints the last record
tools/batch_check.py warns at 60% and when the record is more than 14 days old."""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import paths  # repo locations (tools/paths.py)
import json, os, sys
from datetime import datetime
from zoneinfo import ZoneInfo

FILE = paths.S + 'work/pagedb_usage.json'
WARN_SHARE = 0.60
STALE_DAYS = 14


def load():
    return json.load(open(FILE)) if os.path.exists(FILE) else None


def check(rec=None, now=None):
    """[warning, ...] for batch_check: past WARN_SHARE of the limit, record older than STALE_DAYS, or no record at all."""
    rec = rec if rec is not None else load()
    if not rec: return ['page database usage never recorded (python3 tools/pagedb_usage.py record <used> <limit>, from any ArtifactData write)']
    out, share = [], rec['used'] / rec['limit']
    if share >= WARN_SHARE:
        out.append(f'page database {rec["used"]:,} of {rec["limit"]:,} documents ({share:.0%}): past {WARN_SHARE:.0%}; plan the clean-up before '
                   'more courses are imported (the limit is the hosting\'s, it cannot be raised)')
    age = ((now or datetime.now(ZoneInfo('Australia/Sydney'))) - datetime.fromisoformat(rec['at'])).days
    if age > STALE_DAYS: out.append(f'page database usage last recorded {age} days ago ({rec["at"]}): record it again')
    return out


def main():
    a = sys.argv[1:]
    if a[:1] == ['record'] and len(a) >= 2:
        used, limit = int(a[1]), int(a[2]) if len(a) > 2 else 25000
        rec = {'used': used, 'limit': limit, 'at': datetime.now(ZoneInfo('Australia/Sydney')).isoformat(timespec='minutes')}
        os.makedirs(os.path.dirname(FILE), exist_ok=True); json.dump(rec, open(FILE, 'w'), indent=1)
        print(f'recorded {used:,} of {limit:,} ({used / limit:.0%})'); return
    if a: sys.exit(__doc__)
    rec = load(); print(json.dumps(rec) if rec else 'no record'); [print('WARNING', w) for w in check(rec)]


if __name__ == '__main__':
    main()
