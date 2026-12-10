#!/usr/bin/env python3
"""Flag fixes as replayable edit scripts, so a flag run's database changes reach every later publish (30 Nov).

Owner 30 Nov: "I don't want flags to block this session's publishes and vice versa. There has to be a way for them to run
concurrently: import, flags and page updates"; to the plan: "Yeah lets implement those."
A flag run edits ITS OWN copy of questions.db (each session is its own container). Its publish must not rebuild the bank from that
copy alone (it may lack another lane's newer rows), and another lane's publish must not lose the fix. So after fixing, the run RECORDS
what it changed as guarded ops (row before -> row after) in state/work/flag_edits/<YYYYMMDD-HHMM>_<run>.json (git), and every publish
(tools/publish_lane.py begin) replays all scripts not yet in the database it publishes from. Replaying is idempotent: a row already
equal to its "after" is skipped; a row still equal to its "before" is changed; a row that moved on since is a CONFLICT and nothing is
written (exit 1): the fix is redone by hand on the newer row, never forced.

  python3 tools/flag_edits.py record <run> --base <archive copy> [--db DB]
        diff the database against the copy taken before the fixes (FLAGS.md step 2: "copy questions.db into archive/ first") and write
        the script. Rows the fix INSERTED into an id-keyed table get ids in the reserved range (>= db_delta.RESERVED = 50,000,000, owner
        30 Nov) so they never collide with an import's ids: a row inserted with a lower id (a tool run without QG_LANE=flags, or a hand
        INSERT) is renumbered here, in the script and in this database, with its references.
  python3 tools/flag_edits.py apply [--db DB] [--dry-run]     replay every script not yet applied (table lane_applied), one transaction
  python3 tools/flag_edits.py status [--db DB]                 the scripts and whether this database has them
  python3 tools/flag_edits.py new-id <table> [--db DB]         the next free reserved id (for a hand-written INSERT)
  --dir DIR  scripts in DIR instead of state/work/flag_edits/ (tests)
Tools that insert rows take their ids from db_delta.next_id(); run them with QG_LANE=flags in a flag run.
"""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import paths  # repo locations (tools/paths.py)
import glob, json, os, sys
import db_delta as dd

DIR = paths.S + 'work/flag_edits/'


def scripts():
    return sorted(glob.glob(DIR + '*.json'))


def _reserved_used(con, table):
    """Highest reserved id of `table` in this database and in every script on disk (an unapplied script's inserts count too)."""
    hi = con.execute(f'SELECT max(id) FROM {table} WHERE id >= ?', (dd.RESERVED,)).fetchone()[0] or 0
    for f in scripts():
        for o in json.load(open(f))['ops']:
            if o['table'] == table and o['before'] is None and (o['key'].get('id') or 0) >= dd.RESERVED: hi = max(hi, o['key']['id'])
    return hi


def unrecorded_reserved(con):
    """{table: [ids]}: rows of the id-keyed tables in the reserved range that no flag script on disk inserted. Such a row came from an
    import tool that did not take its id from db_delta (SQLite's max(id)+1 followed a flag row up), or from a flag fix not yet recorded;
    either way no lane can replay it (owner 30 Nov (lane plan): import ids stay below the flag lane's reserved range). batch_check blocks."""
    known = {}
    for f in scripts():
        for o in dd.read(f)[0]['ops']:
            if o['before'] is None and o['table'] in dd.ID_TABLES: known.setdefault(o['table'], set()).add(o['key'].get('id'))
    out = {}
    for t in dd.ID_TABLES:
        bad = [i for (i,) in con.execute(f'SELECT id FROM {t} WHERE id >= ? ORDER BY id', (dd.RESERVED,)) if i not in known.get(t, ())]
        if bad: out[t] = bad
    return out


def new_id(con, table):
    return max(dd.RESERVED, _reserved_used(con, table) + 1)


def _renumber(con, ops):
    """Give every inserted row of an id-keyed table below the reserved range a reserved id, in the ops and in the database."""
    moves = {}   # (table, old) -> new
    for o in ops:
        if o['before'] is None and o['table'] in dd.ID_TABLES and o['key'].get('id') is not None and o['key']['id'] < dd.RESERVED:
            t = o['table']
            n = max(new_id(con, t), max([v for (tt, _), v in moves.items() if tt == t], default=0) + 1)
            moves[(t, o['key']['id'])] = n
    if not moves: return {}
    for o in ops:   # the ops: keys, and references inside the rows
        for side in ('before', 'after', 'key'):
            r = o[side]
            if not r: continue
            if 'id' in r and (o['table'], r['id']) in moves: r['id'] = moves[(o['table'], r['id'])]
            for c, t in dd.FK.items():
                if c in r and (t, r[c]) in moves: r[c] = moves[(t, r[c])]
            if r.get('owner_table') and (r['owner_table'], r.get('owner_id')) in moves: r['owner_id'] = moves[(r['owner_table'], r['owner_id'])]
    con.execute('BEGIN IMMEDIATE')   # the database: the row, then what points at it
    for (t, old), new in moves.items():
        con.execute(f'UPDATE {t} SET id=? WHERE id=?', (new, old))
        for tt in dd.tables(con):
            cs = dd.cols(con, tt)
            for c, target in dd.FK.items():
                if target == t and c in cs: con.execute(f'UPDATE "{tt}" SET "{c}"=? WHERE "{c}"=?', (new, old))
            if 'owner_table' in cs: con.execute(f'UPDATE "{tt}" SET owner_id=? WHERE owner_table=? AND owner_id=?', (new, t, old))
    con.execute('COMMIT')
    return moves


def record(run, base, db=None):
    con = dd.connect(db)
    con.execute('ATTACH DATABASE ? AS base', (base,))
    ops = dd.ordered(dd.diff(con))   # owners first, deletes last (10 Dec: a question split)
    con.execute('DETACH DATABASE base')
    if not ops: print('flag_edits: no database changes since the base: nothing to record'); return None
    moves = _renumber(con, ops)
    stamp = dd.now('%Y%m%d-%H%M')
    path = f'{DIR}{stamp}_{run}.json'
    sha = dd.write(path, {'v': 1, 'kind': 'flags', 'run': run, 'made': dd.now(), 'ops': [dd.enc_op(o) for o in ops]})
    dd.ensure_applied_table(con)   # this database already holds the edits
    con.execute('INSERT OR REPLACE INTO lane_applied VALUES (?,?,?,?,?)', ('flags', os.path.basename(path)[:-5], sha, dd.now(), len(ops)))
    byt = {}
    for o in ops: byt[o['table']] = byt.get(o['table'], 0) + 1
    print(f'flag_edits: {len(ops)} row change(s) {byt} -> {os.path.relpath(path, paths.P)}'
          + (f'; renumbered into the reserved range: {", ".join(f"{t} {a}->{b}" for (t, a), b in moves.items())}' if moves else ''))
    return path


def apply(db=None, dry=False):
    con = dd.connect(db); con.execute('PRAGMA busy_timeout=30000')
    todo = []
    for f in scripts():
        name = os.path.basename(f)[:-5]; d, sha = dd.read(f)
        if not dd.is_applied(con, 'flags', name, sha): todo.append((name, d, sha))
    if not todo: print('flag_edits: every script is already in this database'); return True
    if not dry:
        con.close(); print('  database copied to', dd.backup(db or paths.DBS, 'flag_edits')); con = dd.connect(db)
    conflicts, counts = [], {'inserted': 0, 'same': 0, 'changed': 0}
    con.execute('BEGIN IMMEDIATE')
    try:
        for name, d, sha in todo:
            n0 = len(conflicts)
            dd.apply_ops(con, d['ops'], conflicts, counts)
            conflicts[n0:] = [f'{name}: {c}' for c in conflicts[n0:]]
        if conflicts or dry:
            con.execute('ROLLBACK')
            if conflicts:
                print(f'flag_edits: REFUSED, nothing written. {len(conflicts)} conflict(s):\n  ' + '\n  '.join(conflicts[:20])); return False
            print(f'flag_edits: {len(todo)} script(s) would change {counts["changed"]} row(s), {counts["same"]} already so (dry run)'); return True
        dd.ensure_applied_table(con)
        for name, d, sha in todo: con.execute('INSERT OR REPLACE INTO lane_applied VALUES (?,?,?,?,?)', ('flags', name, sha, dd.now(), len(d['ops'])))
        con.execute('COMMIT')
    except Exception:
        if con.in_transaction: con.execute('ROLLBACK')
        raise
    print(f'flag_edits: applied {len(todo)} script(s) ({", ".join(n for n, _, _ in todo)}): {counts["changed"]} row(s) changed, {counts["same"]} already so')
    return True


def status(db=None):
    con = dd.connect(db)
    for f in scripts():
        d, sha = dd.read(f); name = os.path.basename(f)[:-5]
        print(f'{"in db " if dd.is_applied(con, "flags", name, sha) else "NOT in"}  {name}  ({len(d["ops"])} ops)')
    if not scripts(): print('no flag edit scripts')


def main():
    a = sys.argv[1:]
    def opt(f):
        if f in a: i = a.index(f); v = a[i + 1]; del a[i:i + 2]; return v
    global DIR
    db, base = opt('--db'), opt('--base')
    DIR = (opt('--dir') or DIR).rstrip('/') + '/'   # --dir: tests keep their scripts out of state/
    dry = '--dry-run' in a; a = [x for x in a if x != '--dry-run']
    if a[:1] == ['record'] and len(a) == 2 and base: record(a[1], base, db)
    elif a[:1] == ['apply']: sys.exit(0 if apply(db, dry) else 1)
    elif a[:1] == ['status']: status(db)
    elif a[:1] == ['new-id'] and len(a) == 2: print(new_id(dd.connect(db), a[1]))
    else: sys.exit(__doc__)


if __name__ == '__main__':
    main()
