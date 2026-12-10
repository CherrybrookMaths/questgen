#!/usr/bin/env python3
"""Portable database deltas: a lane's rows travel to whichever copy of questions.db publishes next (30 Nov).

Owner 30 Nov: "I don't want flags to block this session's publishes and vice versa. There has to be a way for them to run
concurrently: import, flags and page updates"; to the plan (a database backup inside every publish + a "publishing now" marker):
"Yeah lets implement those."
Each session (flag runs, the supervised import/page session, the night run) is its own container with its OWN questions.db, restored
from the newest Drive backup. A publish rebuilds the bank from that copy, so a copy lacking another lane's rows would drop them. So a lane
never publishes "its" database: at publish time (tools/publish_lane.py begin, under the publish lock) the session restores the newest
backup and replays its own changes onto it from a delta file (ids preserved), then backs the result up as part of the publish.

Lanes and what they own (CLAUDE.md "Publish procedure", FLAGS.md "Lanes"):
  import  the rows of the documents being imported (questions, parts, ... every table keyed to them, OWNED below), inserted with
          the same ids; plus their documents-row fields (status, labels, school_formal, task_code ...)
  flags   edits to existing rows and the few rows a fix inserts (tools/flag_edits.py: guarded before/after ops, ids >= RESERVED)
  page    code only (git)

  python3 tools/db_delta.py export <batch> <doc id> [...] [--base DB] [--db DB]
        -> state/work/import/delta/<batch>.json.gz: every row of those documents (ids preserved) and their documents rows.
        --base DB (the copy taken before the import's first write, CLAUDE.md "Copy questions.db into archive/"): also carries, as
        guarded before/after ops, every OTHER row the session changed since (copy-check marks on other documents, fingerprints,
        dupes on older questions). Without --base those are NOT carried and export says so.
  python3 tools/db_delta.py apply <delta> [--db DB] [--dry-run]
        insert the rows with the SAME ids, in one transaction: a row already there and identical is skipped; an id already there
        with other content, or rows of those papers the delta lacks, or a guarded op whose row moved on: REFUSE (exit 1, nothing
        written). A delta already recorded in the lane_applied table is a no-op. The database is copied to archive/ first.
  python3 tools/db_delta.py diff <base db> [--db DB]      what changed since base, per table (read only)
  python3 tools/db_delta.py applied [--db DB]             the lane_applied table

New ids: every import tool that inserts rows takes its id from next_id() (below RESERVED); a flag fix (QG_LANE=flags) takes one from
the reserved range, so the two lanes can never pick the same id even in different containers. Why not SQLite's own max(id)+1: one flag
row at 50,000,000 would push every later import row into the reserved range.
"""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import paths  # repo locations (tools/paths.py)
import base64, gzip, hashlib, json, os, shutil, sqlite3, sys
from datetime import datetime
from zoneinfo import ZoneInfo

# owner 30 Nov (to the lane plan): flag-fix inserts use ids in a reserved range so they never collide with import ids
RESERVED = 50_000_000
DELTA_DIR = paths.S + 'work/import/delta/'
# Tables the lanes never carry: the page-db mirror (tools/sync_pagedb.py replaces it from the live page), folder scans (night rescan,
# written inside the publish lock), and this file's own record.
def _skip(t): return t.startswith(('page_', 'sqlite_')) or t in ('folder_scans', 'lane_applied')

# How each table's rows belong to a set of documents (D), their questions (Q) and parts (P). Any other table with a document_id,
# question_id or part_id column makes export STOP until it is added here (the schema is checked every run).
OWNED = {
    'questions': 'document_id IN ({D})',
    'question_keys': 'question_id IN ({Q})',
    'parts': 'question_id IN ({Q})',
    'mcq_options': 'question_id IN ({Q})',
    'solutions': 'question_id IN ({Q}) OR part_id IN ({P})',
    'figures': 'question_id IN ({Q}) OR part_id IN ({P})',
    'tags': 'question_id IN ({Q}) OR part_id IN ({P})',
    'part_difficulty': 'part_id IN ({P})',
    'related_questions': 'question_id IN ({Q}) OR related_id IN ({Q})',
    'runs': 'document_id IN ({D})',
    'data_tables': "(owner_table='questions' AND owner_id IN ({Q})) OR (owner_table='parts' AND owner_id IN ({P})) OR "
                   "(owner_table='solutions' AND owner_id IN ({S})) OR (owner_table='mcq_options' AND owner_id IN ({M})) OR "
                   "(owner_table='figures' AND owner_id IN ({F}))",
}
OWNED['data_tables_retired'] = OWNED['data_tables']
# insert order: owners before what points at them (the integrity triggers check part/question and data-table owners)
ORDER = ['questions', 'question_keys', 'parts', 'mcq_options', 'solutions', 'figures', 'tags', 'part_difficulty', 'related_questions',
         'runs', 'data_tables', 'data_tables_retired']
# id-keyed tables whose new rows take next_id()
ID_TABLES = ('questions', 'parts', 'mcq_options', 'solutions', 'figures', 'tags', 'runs')
# foreign keys inside the lanes' tables (column -> table it points at), for flag_edits' renumbering of inserted rows
FK = {'question_id': 'questions', 'part_id': 'parts', 'parent_part_id': 'parts', 'related_id': 'questions'}


def now(fmt='%Y-%m-%dT%H:%M'): return datetime.now(ZoneInfo('Australia/Sydney')).strftime(fmt)


def connect(db=None):
    con = sqlite3.connect(str(db or paths.DBS), isolation_level=None)
    return con


def next_id(db, table):
    """The id for a new row. Import lane (default): the next id below RESERVED. Flag lane (environment QG_LANE=flags): the next id in
    the reserved range. Every tool that inserts into an id-keyed table uses this (owner 30 Nov, the lane plan)."""
    if os.environ.get('QG_LANE') == 'flags':
        r = db.execute(f'SELECT max(id) FROM {table} WHERE id >= ?', (RESERVED,)).fetchone()[0]
        return max(RESERVED, (r or 0) + 1)
    r = db.execute(f'SELECT max(id) FROM {table} WHERE id < ?', (RESERVED,)).fetchone()[0]
    return (r or 0) + 1


def new_id_sql(table):
    """The same rule as next_id() for the import lane, as SQL, for tools that build their INSERT strings: put it first in VALUES (and
    `id` first in the column list). SQLite's own choice (max(id)+1) would follow a flag row into the reserved range (owner 30 Nov, the
    lane plan)."""
    return f'(SELECT coalesce(max(id), 0) + 1 FROM {table} WHERE id < {RESERVED})'


# ---------- rows ----------
def _enc(v): return {'$b64': base64.b64encode(v).decode()} if isinstance(v, bytes) else v
def _dec(v): return base64.b64decode(v['$b64']) if isinstance(v, dict) and '$b64' in v else v


def tables(con, schema='main'):
    return [r[0] for r in con.execute(f"SELECT name FROM {schema}.sqlite_master WHERE type='table' ORDER BY name") if not _skip(r[0])]


def cols(con, t, schema='main'):
    return [r[1] for r in con.execute(f'PRAGMA {schema}.table_info("{t}")')]


def pk(con, t, schema='main'):
    """Primary-key columns; a table without one is keyed by every column (data_tables_retired)."""
    k = [r[1] for r in sorted(con.execute(f'PRAGMA {schema}.table_info("{t}")'), key=lambda r: r[5]) if r[5]]
    return k or cols(con, t, schema)


def check_schema(con):
    """Every table that points at documents/questions/parts must be in OWNED (or skipped), or export could leave rows behind."""
    bad = [t for t in tables(con) if t not in OWNED and t != 'documents'
           and {'document_id', 'question_id', 'part_id', 'owner_id'} & set(cols(con, t))]
    if bad: sys.exit(f'db_delta: table(s) {bad} point at papers but are not in db_delta.OWNED: add how their rows belong to a paper')


def owned_rows(con, docs, schema='main'):
    """{table: rows} for every row belonging to the documents `docs` (ints)."""
    s = schema
    D = ','.join(str(int(d)) for d in docs) or 'NULL'
    ids = lambda q: ','.join(str(r[0]) for r in con.execute(q)) or 'NULL'
    Q = ids(f'SELECT id FROM {s}.questions WHERE document_id IN ({D})')
    P = ids(f'SELECT id FROM {s}.parts WHERE question_id IN ({Q})')
    S = ids(f'SELECT id FROM {s}.solutions WHERE question_id IN ({Q}) OR part_id IN ({P})')
    M = ids(f'SELECT id FROM {s}.mcq_options WHERE question_id IN ({Q})')
    F = ids(f'SELECT id FROM {s}.figures WHERE question_id IN ({Q}) OR part_id IN ({P})')
    out = {}
    for t in ORDER:
        if t not in tables(con, s): continue
        k = pk(con, t, s)
        out[t] = con.execute(f'SELECT * FROM {s}."{t}" WHERE {OWNED[t].format(D=D, Q=Q, P=P, S=S, M=M, F=F)} ORDER BY {",".join(k)}').fetchall()
    return out


def diff(con, base_schema='base'):
    """Row changes main vs an ATTACHed base, for every carried table: [{table, key, before, after}] (before/after: dicts or None)."""
    ops = []
    for t in tables(con):
        c, k = cols(con, t), pk(con, t)
        if t not in tables(con, base_schema): sys.exit(f'db_delta: table {t} is not in the base database')
        cl = ','.join(f'"{x}"' for x in c)
        new = {tuple(r[c.index(x)] for x in k): r for r in con.execute(f'SELECT {cl} FROM main."{t}" EXCEPT SELECT {cl} FROM {base_schema}."{t}"')}
        old = {tuple(r[c.index(x)] for x in k): r for r in con.execute(f'SELECT {cl} FROM {base_schema}."{t}" EXCEPT SELECT {cl} FROM main."{t}"')}
        for key in sorted(set(new) | set(old), key=lambda x: tuple((v is None, v if not isinstance(v, bytes) else str(v)) for v in x)):
            ops.append({'table': t, 'key': dict(zip(k, key)),
                        'before': dict(zip(c, old[key])) if key in old else None, 'after': dict(zip(c, new[key])) if key in new else None})
    return ops


# ---------- files ----------
def write(path, obj):
    """Deterministic gzip JSON (mtime 0) so the same delta has the same bytes and sha256."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    raw = json.dumps(obj, sort_keys=True, separators=(',', ':'), default=str).encode()
    with open(path, 'wb') as f: f.write(gzip.compress(raw, mtime=0) if path.endswith('.gz') else raw)
    return hashlib.sha256(open(path, 'rb').read()).hexdigest()


def read(path):
    b = open(path, 'rb').read()
    return json.loads(gzip.decompress(b) if path.endswith('.gz') else b), hashlib.sha256(b).hexdigest()


def enc_op(o): return {**o, 'before': {k: _enc(v) for k, v in o['before'].items()} if o['before'] else None,
                       'after': {k: _enc(v) for k, v in o['after'].items()} if o['after'] else None}


# ---------- applying ----------
def ensure_applied_table(con):
    con.execute('CREATE TABLE IF NOT EXISTS lane_applied(kind TEXT NOT NULL, name TEXT NOT NULL, sha256 TEXT NOT NULL, applied_at TEXT, '
                'rows INTEGER, PRIMARY KEY(kind, name, sha256))')


def is_applied(con, kind, name, sha):
    if not con.execute("SELECT 1 FROM sqlite_master WHERE name='lane_applied'").fetchone(): return False
    return bool(con.execute('SELECT 1 FROM lane_applied WHERE kind=? AND name=? AND sha256=?', (kind, name, sha)).fetchone())


def backup(db_path, label):
    """CLAUDE.md: copy questions.db into archive/ (beside a $QG_DB copy in tests) before a tool writes to it."""
    bdir = paths.P + 'archive/' if 'QG_DB' not in os.environ and os.path.abspath(db_path) == os.path.abspath(paths.DBS) \
        else os.path.dirname(os.path.abspath(db_path)) + '/'
    os.makedirs(bdir, exist_ok=True)
    stem = os.path.basename(str(db_path)).rsplit('.', 1)[0]   # two copies backed up in the same second must not share a name
    dst = f'{bdir}{stem}_{now("%Y%m%d-%H%M%S")}_pre_{label}.db'
    src = sqlite3.connect(str(db_path)); out = sqlite3.connect(dst); src.backup(out); out.close(); src.close()
    return dst


def _get(con, t, key):
    w = ' AND '.join(f'"{k}" IS ?' for k in key)
    c = cols(con, t)
    r = con.execute(f'SELECT * FROM "{t}" WHERE {w}', list(key.values())).fetchone()
    return dict(zip(c, r)) if r else None


def _same(a, b): return a == b or (a is not None and b is not None and all(a.get(k) == b.get(k) for k in set(a) | set(b)))


def _put(con, t, row):
    ks = list(row)
    con.execute(f'INSERT INTO "{t}"({",".join(chr(34) + k + chr(34) for k in ks)}) VALUES ({",".join("?" * len(ks))})', [row[k] for k in ks])


def ordered(ops):
    """Ops in a replay-safe order (10 Dec, flag run flags_1796862776688: a question split moved parts AND their figures; diff() lists
    tables by name, so the figures update ran before the parts update and the integrity trigger refused it): inserts/updates owners
    first (ORDER), then deletes in reverse ORDER (children before the rows they point at). Stable within a table."""
    rank = {t: i for i, t in enumerate(ORDER)}
    r = lambda o: rank.get(o['table'], len(ORDER))
    keep = sorted((o for o in ops if o['after'] is not None), key=r)
    dels = sorted((o for o in ops if o['after'] is None), key=r, reverse=True)
    return keep + dels


def apply_ops(con, ops, conflicts, counts):
    """Guarded ops: a row equal to `after` is skipped; equal to `before` is changed; anything else is a conflict."""
    for o in ordered(ops):
        t, key = o['table'], o['key']
        b = {k: _dec(v) for k, v in o['before'].items()} if o['before'] else None
        a = {k: _dec(v) for k, v in o['after'].items()} if o['after'] else None
        cur = _get(con, t, key)
        if _same(cur, a): counts['same'] += 1; continue
        if not _same(cur, b):
            cols_ = sorted(k for k in set(cur or {}) | set(b or {}) if (cur or {}).get(k) != (b or {}).get(k)) if cur and b else []
            conflicts.append(f'{t} {key}: the row moved on since the base ' + (f'(columns {cols_} differ from what this change expects)' if cols_
                             else f'(now {_short(cur)}; this change expects {_short(b)})')); continue
        if a is None:
            con.execute(f'DELETE FROM "{t}" WHERE {" AND ".join(chr(34) + k + chr(34) + " IS ?" for k in key)}', list(key.values()))
        elif cur is None: _put(con, t, a)
        else:
            sets = [k for k in a if a[k] != cur.get(k)]
            con.execute(f'UPDATE "{t}" SET {",".join(chr(34) + k + chr(34) + "=?" for k in sets)} WHERE {" AND ".join(chr(34) + k + chr(34) + " IS ?" for k in key)}',
                        [a[k] for k in sets] + list(key.values()))
        counts['changed'] += 1


def _short(r): return 'missing' if r is None else json.dumps({k: (v[:40] + '...' if isinstance(v, str) and len(v) > 40 else v) for k, v in list(r.items())[:4]}, default=str)


def apply_delta(path, db=None, dry=False, quiet=False):
    """Apply one import delta. Returns (ok, message). Nothing is written unless every row fits."""
    d, sha = read(path)
    name = d['name']
    con = connect(db); con.execute('PRAGMA busy_timeout=30000')
    if is_applied(con, 'import', name, sha): return True, f'{name}: already applied (lane_applied)'
    conflicts, counts = [], {'inserted': 0, 'same': 0, 'changed': 0}
    con.execute('BEGIN IMMEDIATE')
    try:
        have = owned_rows(con, d['docs'])
        for t in ORDER:
            if t not in d['tables']: continue
            c, k = d['tables'][t]['cols'], d['tables'][t]['pk']
            if t not in tables(con): conflicts.append(f'table {t} missing in the target'); continue
            if set(c) != set(cols(con, t)): conflicts.append(f'{t}: columns differ (delta {c}, target {cols(con, t)})'); continue
            mine = set()
            rows = d['tables'][t]['rows']
            if t == 'part_difficulty': rows = sorted(rows, key=lambda r: -(r[c.index('is_anchor')] or 0))   # anchors first (qg_anchor_insert)
            for r in rows:
                row = dict(zip(c, (_dec(v) for v in r)))
                key = {x: row[x] for x in k}; mine.add(tuple(key.values()))
                cur = _get(con, t, key)
                if cur is None: _put(con, t, row); counts['inserted'] += 1
                elif _same(cur, row): counts['same'] += 1
                else: conflicts.append(f'{t} {key}: already in the target with other content (now {_short(cur)}; delta {_short(row)})')
            tc = cols(con, t)
            extra = [r for r in have.get(t, []) if tuple(r[tc.index(x)] for x in k) not in mine]
            if extra: conflicts.append(f'{t}: the target holds {len(extra)} row(s) of these papers that the delta lacks (e.g. {dict(zip(tc, extra[0]))!s:.120})')
        # documents rows of the batch: guarded when the delta was made with --base, else written as exported
        for r in d.get('documents', {}).get('rows', []):
            dc = d['documents']['cols']; row = dict(zip(dc, (_dec(v) for v in r)))
            cur = _get(con, 'documents', {'id': row['id']})
            if cur is None: conflicts.append(f'documents {row["id"]}: not in the target'); continue
            if not _same(cur, row):
                sets = [k for k in row if row[k] != cur.get(k)]
                con.execute(f'UPDATE documents SET {",".join(k + "=?" for k in sets)} WHERE id=?', [row[k] for k in sets] + [row['id']])
                counts['changed'] += 1
        apply_ops(con, d.get('ops', []), conflicts, counts)
        if conflicts:
            con.execute('ROLLBACK')
            return False, f'{name}: REFUSED, nothing written. {len(conflicts)} conflict(s):\n  ' + '\n  '.join(conflicts[:20])
        if dry:
            con.execute('ROLLBACK'); return True, f'{name}: would insert {counts["inserted"]}, change {counts["changed"]}, {counts["same"]} already there (dry run)'
        ensure_applied_table(con)
        con.execute('INSERT OR REPLACE INTO lane_applied VALUES (?,?,?,?,?)', ('import', name, sha, now(), counts['inserted'] + counts['changed']))
        con.execute('COMMIT')
    except Exception:
        if con.in_transaction: con.execute('ROLLBACK')
        raise
    return True, f'{name}: inserted {counts["inserted"]}, changed {counts["changed"]}, {counts["same"]} already there'


def export(batch, docs, db=None, base=None, out=None):
    con = connect(db)
    check_schema(con)
    rows = owned_rows(con, docs)
    high = {t: sum(1 for r in v if isinstance(r[0], int) and r[0] >= RESERVED) for t, v in rows.items() if t in ID_TABLES}
    high = {t: n for t, n in high.items() if n}
    if high: sys.exit(f'db_delta: {high} row(s) of these papers have ids in the flag lane\'s reserved range (>= {RESERVED}): an insert did not '
                      f'use db_delta.next_id(). Fix the tool before exporting.')
    obj = {'v': 1, 'kind': 'import', 'name': batch, 'docs': sorted(int(x) for x in docs), 'made': now(),
           'tables': {t: {'cols': cols(con, t), 'pk': pk(con, t), 'rows': [[_enc(v) for v in r] for r in v]} for t, v in rows.items()}}
    dc = cols(con, 'documents')
    obj['documents'] = {'cols': dc, 'rows': [[_enc(v) for v in r] for r in con.execute(
        f'SELECT * FROM documents WHERE id IN ({",".join(str(int(x)) for x in docs)}) ORDER BY id')]}
    note = ''
    if base:
        con.execute('ATTACH DATABASE ? AS base', (str(base),))
        own = {t: {tuple(r[cols(con, t).index(x)] for x in pk(con, t)) for r in v} for t, v in rows.items()}
        ops = [o for o in diff(con) if not (o['table'] in own and tuple(o['key'].values()) in own[o['table']])]
        # the batch's own documents rows become guarded ops too (before = the base), so a night cover check is never overwritten
        obj['documents'] = {'cols': dc, 'rows': []}
        obj['ops'] = [enc_op(o) for o in ops]
        byt = {}
        for o in ops: byt[o['table']] = byt.get(o['table'], 0) + 1
        note = f'; {len(ops)} other change(s) since the base, carried as guarded ops: {byt}' if ops else '; nothing else changed since the base'
    else:
        note = ('; NO --base: changes to OTHER rows (copy-check marks on other documents, fingerprints, dupes on older questions) are '
                'not carried: pass --base <the archive copy taken before the import>')
    path = out or f'{DELTA_DIR}{batch}.json.gz'
    sha = write(path, obj)
    n = {t: len(v) for t, v in rows.items() if v}
    print(f'db_delta export {batch}: {len(docs)} papers, {sum(n.values())} rows {n} -> {os.path.relpath(path, paths.P)} (sha256 {sha[:12]}){note}')
    return path


def main():
    a = sys.argv[1:]
    def opt(f):
        if f in a: i = a.index(f); v = a[i + 1]; del a[i:i + 2]; return v
    db, base, out = opt('--db'), opt('--base'), opt('--out')
    dry = '--dry-run' in a; a = [x for x in a if x != '--dry-run']
    if a[:1] == ['export'] and len(a) >= 3:
        export(a[1], [int(x) for x in a[2:]], db, base, out)
    elif a[:1] == ['apply'] and len(a) >= 2:
        target = db or paths.DBS
        for p in a[1:]:
            d, sha = read(p)
            c = connect(target)
            if not dry and not is_applied(c, 'import', d['name'], sha): print('  database copied to', backup(target, d['name']))
            c.close()
            ok, msg = apply_delta(p, target, dry)
            print(msg)
            if not ok: sys.exit(1)
    elif a[:1] == ['diff'] and len(a) == 2:
        con = connect(db); con.execute('ATTACH DATABASE ? AS base', (a[1],))
        byt = {}
        for o in diff(con):
            kind = 'insert' if o['before'] is None else 'delete' if o['after'] is None else 'update'
            byt.setdefault(o['table'], {}).setdefault(kind, 0); byt[o['table']][kind] += 1
        print(json.dumps(byt, indent=1) if byt else 'no changes')
    elif a[:1] == ['applied']:
        con = connect(db)
        if not con.execute("SELECT 1 FROM sqlite_master WHERE name='lane_applied'").fetchone(): print('nothing applied yet'); return
        for r in con.execute('SELECT * FROM lane_applied ORDER BY applied_at'): print(*r)
    else:
        sys.exit(__doc__)


if __name__ == '__main__':
    main()
