#!/usr/bin/env python3
"""The "publishing now" marker: one publish at a time across sessions (page db doc progress/publish; 30 Nov).

Owner 30 Nov: "I don't want flags to block this session's publishes and vice versa. There has to be a way for them to run
concurrently: import, flags and page updates"; to the plan (database backup inside every publish + a "publishing now" marker):
"Yeah lets implement those."
Lanes WORK in parallel; only the publish itself (restore the newest backup, replay the lane's changes, build, test, publish, back up,
push) is serialised by this marker. Tools cannot call the page database, so this prints the exact ArtifactData calls and checks a doc
the session saved; the session makes the calls.

The doc progress/publish: {holder, lane, since, step, until, took_over?, last?}. holder null = free. `until` = the last heartbeat + 45
minutes; past it the lock is STALE and may be taken over (recorded in took_over). Every write is pinned with if_version, so two
sessions can never both take it: the loser's write fails, it re-reads and waits.

  python3 tools/publish_lock.py me --lane import|flags|page|night   this session's holder id (kept in work/publish_lock_me.txt)
  python3 tools/publish_lock.py get                                 the ArtifactData call that saves the doc to work/publish_lock/
  python3 tools/publish_lock.py state                 free | mine | held | stale (exit 0 free/mine/stale, 3 held)
  python3 tools/publish_lock.py take [--step S]       the pinned write that takes it (free or stale), or WAIT (exit 3)
  python3 tools/publish_lock.py step "<step>"         heartbeat: the pinned update (new step, until + 45 min)
  python3 tools/publish_lock.py release [--result R]  the pinned write that frees it
--version N: the doc's version from the last write's result (else the saved doc's). --doc FILE: the saved doc (default work/publish_lock/progress/publish.json, where `get` saves it). Waiting: poll (get + state) every 60 s for up to 45
minutes; never fail a run only because another lane holds the lock (FLAGS.md, NIGHT.md, CLAUDE.md "Publish procedure").
"""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import paths  # repo locations (tools/paths.py)
import json, os, secrets, sys
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

URL = 'https://claude.ai/artifact/MSd3GSrwsAqwzmBX8wSC8f'
STALE_MIN = 45       # owner 30 Nov plan: stale after 45 min; waiting polls every 60 s for up to 45 min
DOC = paths.W + 'publish_lock/progress/publish.json'
ME = paths.W + 'publish_lock_me.txt'
TZ = ZoneInfo('Australia/Sydney')


def now(): return datetime.now(TZ)
def iso(t): return t.isoformat(timespec='seconds')


def me(lane=None):
    if lane:
        h = f'{lane}-{now().strftime("%Y%m%d-%H%M")}-{secrets.token_hex(2)}'
        os.makedirs(os.path.dirname(ME), exist_ok=True); open(ME, 'w').write(h); return h
    if not os.path.exists(ME): sys.exit('no holder id yet: python3 tools/publish_lock.py me --lane <lane>')
    return open(ME).read().strip()


def load(path):
    """The saved doc: the ArtifactData file ({..., version} or {data: {...}, version}); missing file = the doc does not exist."""
    if not os.path.exists(path): return {}, None
    d = json.load(open(path))
    ver = d.get('version') or d.get('_version') or (d.get('meta') or {}).get('version')
    data = d.get('data') if isinstance(d.get('data'), dict) else d
    return data, ver


def state(doc, holder, t=None):
    t = t or now()
    if not doc.get('holder'): return 'free'
    if doc['holder'] == holder: return 'mine'
    try: until = datetime.fromisoformat(doc.get('until'))
    except Exception: return 'stale'
    return 'stale' if until < t else 'held'


def call(action, data, ver):
    c = {'action': action, 'url': URL, 'collection': 'progress', 'doc_id': 'publish', 'data': data}
    if ver: c['if_version'] = ver
    return json.dumps(c, ensure_ascii=False)


def main():
    a = sys.argv[1:]
    def opt(f, d=None):
        if f in a: i = a.index(f); v = a[i + 1]; del a[i:i + 2]; return v
        return d
    lane, step, result, path, vv = opt('--lane'), opt('--step'), opt('--result'), opt('--doc', DOC), opt('--version')
    cmd = a[0] if a else ''
    if cmd == 'me': print(me(lane)); return
    if cmd == 'get':
        print(json.dumps({'action': 'get', 'url': URL, 'collection': 'progress', 'doc_id': 'publish', 'out_dir': paths.W + 'publish_lock'}))
        print('(a "not found" answer means the doc does not exist yet: the lock is free; take it without if_version)'); return
    doc, ver = load(path)
    ver = int(vv or 0) or ver   # the version a set/update result named (no re-read needed)
    holder = me()
    st = state(doc, holder)
    t = now()
    if cmd == 'state':
        extra = '' if st in ('free', 'mine') else f' by {doc.get("holder")} ({doc.get("lane")}, step "{doc.get("step")}", since {doc.get("since")}, until {doc.get("until")})'
        print(st + extra); sys.exit(3 if st == 'held' else 0)
    if cmd == 'take':
        if st == 'held':
            print(f'WAIT: held by {doc["holder"]} ({doc.get("lane")}, step "{doc.get("step")}", until {doc.get("until")}). '
                  f'Poll every 60 s (get, then state) for up to {STALE_MIN} min; it turns stale at "until".'); sys.exit(3)
        data = {'holder': holder, 'lane': holder.split('-')[0], 'since': iso(t), 'step': step or 'begin', 'until': iso(t + timedelta(minutes=STALE_MIN)),
                'last': doc.get('last')}
        if st == 'stale':
            data['took_over'] = {'from': doc.get('holder'), 'lane': doc.get('lane'), 'step': doc.get('step'), 'until': doc.get('until'), 'at': iso(t)}
        if st == 'mine': data['since'] = doc.get('since') or iso(t)
        print(('TAKE OVER a stale lock (record it in the run result): ' if st == 'stale' else 'TAKE: ') + 'ArtifactData ' + call('set', data, ver))
        print('If the write fails on the version, another session took it first: get + state again and wait.'); return
    if cmd == 'step':
        if st != 'mine': sys.exit(f'not mine ({st}): take it first')
        s = a[1] if len(a) > 1 else step
        print('ArtifactData ' + call('update', {'step': s, 'until': iso(t + timedelta(minutes=STALE_MIN))}, ver)); return
    if cmd == 'release':
        if st != 'mine': sys.exit(f'not mine ({st}): nothing to release (never free another session\'s lock)')
        print('ArtifactData ' + call('set', {'holder': None, 'lane': None, 'since': None, 'step': None, 'until': None,
                                             'last': {'holder': holder, 'lane': doc.get('lane'), 'since': doc.get('since'), 'released': iso(t), 'result': result}}, ver)); return
    sys.exit(__doc__)


if __name__ == '__main__':
    main()
