#!/usr/bin/env python3
"""Fixed import batches, one lane per course + year level (owner 14 Nov, mockup A: "I like A's design much more"; Processes ›
Papers shows each lane as a row of squares, one square per batch of 9).

  python3 tools/batches.py            assign new ready papers, write work/batches.json, print the lanes (tools/inventory.py
                                      calls lanes() too and writes them into site/data/inventory.json as "lanes")
  python3 tools/batches.py --print    print only, write nothing
  python3 tools/batches.py --renumber standard|12 [--dry-run]
                                      renumber a lane so its imported batches run 1, 2, 3 ... without a gap (owner 1 Dec, below):
                                      writes work/batches.json (a log entry with the old -> new map) and work/renumber/map.json
  python3 tools/batches.py --renumber-pagedb <export dir> [--map work/renumber/map.json]
                                      the page-db writes the renumber needs (queue docs '<course>_<yl>_<n>', a requested queue run),
                                      as an ArtifactData batch file work/renumber/pagedb_batch.json for the session to apply

Each ready paper (inventory status ready_current / ready_old) of a lane is put in a numbered batch of 9 ONCE and keeps it:
  - Year 12 Advanced: batches 1-5 are the finished import batches b1-b5 (site/data/progress.json). Batch 6 onward start with the
    owner's import order (db importq: the planned batches b6-b20, 132 papers; the page_importq mirror if it has rows, else
    work/importq_seed.json), in that order, then every other ready paper: current syllabus first, newest year first, then old
    syllabus (newest first).
  - any other lane (once its course is set up): batch 1 onward, the same order.
  - papers a later scan finds start NEW batches after the last one; numbering never reshuffles, except by --renumber (below). A batch can end short (the last
    one of an assignment). A paper that stops being ready (imported, or a rule / owner answer moves it) simply drops out of its
    batch on the page and here (lanes() keeps it in the store; the page and tools/import_next.py skip it).
  - Swap (page, editors only) is NOT stored here: it is db collection `batches`, one doc per lane ('advanced_12'): {course, yl,
    swaps: [{id, by, at}]}, applied on top of these batches by apply_swaps() (and by the page's port, 32_papers_q.js swapsApply):
    the swapped paper leaves its batch for the end of the lane, and every later batch passes its first paper back one batch, so
    each batch keeps its size and number. tools/sync_pagedb.py mirrors the collection into page_batches.
Renumbering (owner 30 Nov, on Review's "Papers to review" going Batch 12 -> Batch 21: "why do the batch numbers not line up straight?";
owner 1 Dec, to the proposal below: "lets do fast publish now, and renumbering."): a scan appends its papers as new batches at the END of
the lane, so in Standard the 28 Nov scan's current-syllabus papers (Batches 21-29) came after the never-imported old-syllabus Batches
13-20, and imports s14-s19 took 21-26: Review jumped 12 -> 21. renumber() reorders WHOLE batches (no paper changes batch, statuses are
untouched): batches holding an imported paper first (in their order), then batches with a current-syllabus paper still to import, then any
other non-empty batch, then the old-syllabus ones; an empty batch is dropped. Numbers are positions, so that is the whole renumber; the
log entry keeps the old -> new map. batch_check blocks a lane whose imported batches are not 1..N without a gap (imported_gaps).
work/batches.json: {version, made, updated, lanes: {"advanced|12": {first, batches: [[paper ids]], log: [{at, from, to, papers,
why}]}}}. If it is missing (a new sandbox) it is rebuilt from site/data/inventory.json "lanes" (tracked in git), so the numbering
survives. --reset starts a lane over (only before any of its batches is queued: say so to the owner first).
"""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import paths  # repo locations (tools/paths.py)
import datetime, glob, json, os, sqlite3, sys

P = paths.P
STORE = paths.S + 'work/batches.json'
INV = P + 'site/data/inventory.json'
PROGRESS = P + 'site/data/progress.json'
SEED = paths.S + 'work/importq_seed.json'
SIZE = 9
READY = ('ready_current', 'ready_old')
FIRST_LANE = 'advanced|12'      # the lane the finished batches b1-b5 belong to (every import so far was Year 12 Advanced)


def label(p):
    """The page's label for a paper (32_papers_q.js label)."""
    return p.get('l') or (f"{p['y']} NESA HSC" if p.get('t') == 'HSC' else f"{p.get('y')} {p.get('s')} {p.get('t')}")


def order_key(p):
    """current syllabus first, newest year first, then old syllabus newest first; ties by school, task, id"""
    return (1 if p['st'] == 'ready_old' else 0, -(p.get('y') or 0), p.get('s') or '~', p.get('t') or '', p['id'])


def label_map(inv):
    """label -> paper id, imported papers first (progress.json names finished papers by label; a twice-filed paper's other copy
    or a paper of another course can share it)."""
    out = {}
    for imp in (True, False):
        for g in inv['groups']:
            for p in g['papers']:
                if (p['st'] == 'imported') == imp: out.setdefault(label(p), p['id'])
    return out


def finished():
    """The finished import batches in progress.json: [(number, id, [paper labels])]."""
    try: bs = json.load(open(PROGRESS)).get('batches') or []
    except (OSError, ValueError): bs = []
    out = []
    for b in bs:
        st = (b.get('stages') or {}).values()
        if str(b.get('id', ''))[1:].isdigit() and st and all(v in ('done', 'n/a') for v in st):
            out.append((int(b['id'][1:]), b['id'], b.get('papers') or [], b.get('ids')))
    return sorted(out)


def seed_order():
    """The owner's import order (doc ids): the page_importq mirror if it has rows, else the 13 Nov seed file."""
    db_path = paths.DBS
    try:
        db = sqlite3.connect('file:' + db_path + '?mode=ro', uri=True)
        if db.execute("SELECT 1 FROM sqlite_master WHERE name='page_importq'").fetchone():
            rows = db.execute('SELECT doc_id FROM page_importq ORDER BY ord, at').fetchall()
            if rows: return [r[0] for r in rows], 'page_importq mirror'
    except sqlite3.Error:
        pass
    if os.path.exists(SEED):
        s = json.load(open(SEED))
        xs = [w['data'] for ch in s.get('chunks', []) for w in ch if isinstance(w.get('data'), dict)]
        return [x['doc_id'] for x in sorted(xs, key=lambda x: x.get('order') or 0)], 'work/importq_seed.json'
    return [], 'none'


def load_store():
    if os.path.exists(STORE):
        return json.load(open(STORE))
    st = {'version': 1, 'made': None, 'lanes': {}}
    try:   # a new sandbox: the numbering lives on in the published inventory
        for L in json.load(open(INV)).get('lanes') or []:
            st['lanes'][L['course'] + '|' + L['yl']] = {'first': L['first'], 'batches': L['batches'], 'log': [{'at': None, 'why': 'restored from site/data/inventory.json'}]}
    except (OSError, ValueError):
        pass
    return st


def apply_swaps(batches, swaps, fixed=()):
    """Swap (page): each swapped paper leaves its batch for the END of the lane; every later batch passes its first paper back
    one batch, so sizes and numbers stay. A batch holding a paper in `fixed` (imported) is never touched: a swap inside it is
    ignored and the shifting passes over it. The page's swapsApply (32_papers_q.js) is the same; page_test checks both on the
    fixture. Returns new lists."""
    B = [list(b) for b in batches]
    sizes = [len(b) for b in B]
    fixed = set(fixed)
    frozen = lambda b: any(i in fixed for i in b)
    for s in swaps:
        i = s['id'] if isinstance(s, dict) else s
        k = next((n for n, b in enumerate(B) if i in b), None)
        if k is None or frozen(B[k]): continue
        idx = [j for j in range(k, len(B)) if not frozen(B[j])]
        flat = [x for j in idx for x in B[j] if x != i] + [i]
        o = 0
        for j in idx: B[j] = flat[o:o + sizes[j]]; o += sizes[j]
    return B


def lanes(inv, write=True, reset=()):
    """Assign new ready papers to batches (once), save the store, and return the lanes for the inventory json:
    [{course, yl, first, batches: [[ids]], done: [{n, id, ids, labels}]}] for every lane that has (or had) ready papers."""
    st = load_store()
    now = datetime.datetime.now().astimezone().isoformat(timespec='seconds')
    st['made'] = st.get('made') or now
    by = {}
    for g in inv['groups']:
        by[g['course'] + '|' + g['yl']] = g
    fin = finished()
    changed = False
    # owner 18 Nov ("yes mark it as a copy", doc 177 = 2022 Arden AT2): a paper recorded as a copy later (inventory held.copies) leaves
    # every stored batch, so it is never imported; batch_check blocks a copy in a batch (owner 16 Nov "duplicate exams will never be batched")
    cps = {c[0] for c in (inv.get('held') or {}).get('copies') or []}
    for key, L in st['lanes'].items():
        out = sorted({i for b in L.get('batches', []) for i in b} & cps)
        if out:
            L['batches'] = [[i for i in b if i not in cps] for b in L['batches']]
            L.setdefault('log', []).append({'at': now, 'removed': out, 'why': 'recorded as copies of another file (never imported)'})
            changed = True
    # owner 18 Nov: "for Batch 8,9, and future, if the pdf is too big, just move it somewhere else for later (big pdfs)": a ready paper
    # over the Drive connector's 10 MB limit (inventory "big") leaves its stored batch and is never assigned one; once a smaller copy
    # makes it fetchable, the next run puts it in a new batch at the end (Processes lists it under "Big PDFs, for later")
    big = {p['id'] for g in inv['groups'] for p in g['papers'] if p.get('big')}
    for key, L in st['lanes'].items():
        out = sorted({i for b in L.get('batches', []) for i in b} & big)
        if out:
            L['batches'] = [[i for i in b if i not in big] for b in L['batches']]
            L.setdefault('log', []).append({'at': now, 'removed': out, 'why': f"PDF over {inv.get('big_mb', 10)} MB (the Drive connector limit): moved to Big PDFs, for later"})
            changed = True
    for key, g in by.items():
        ready = [p for p in g['papers'] if p['st'] in READY and not p.get('big')]
        if key in reset: st['lanes'].pop(key, None)
        L = st['lanes'].get(key)
        if not ready and not L: continue
        have = {i for b in (L or {}).get('batches', []) for i in b}
        new = sorted([p for p in ready if p['id'] not in have], key=order_key)
        # owner 23 Nov (Standard): the pilot batch starts with the NESA HSC papers, so they become the course's difficulty references
        # (STANDARD_SPEC.md step 6); a course that already has its references (Advanced) keeps the plain order
        if key.startswith('standard|') and not L: new.sort(key=lambda p: (0 if p.get('s') == 'NESA' and p.get('t') == 'HSC' else 1, order_key(p)))
        if not new: continue
        why = 'new papers from a scan'
        if not L:
            first = max([n for n, *_ in fin], default=0) + 1 if key == FIRST_LANE else 1
            L = st['lanes'][key] = {'first': first, 'batches': [], 'log': []}
            why = 'first assignment: current syllabus first, newest year first, then old syllabus'
            if key == FIRST_LANE:
                seed, src = seed_order()
                pos = {d: n for n, d in enumerate(seed)}
                ids = {p['id']: p for p in new}
                head = [ids[d] for d in seed if d in ids]
                new = head + [p for p in new if p['id'] not in pos]
                why = f'first assignment: the owner\'s import order ({len(head)} papers, {src}), then current syllabus first, newest year first, then old syllabus'
        n0 = len(L['batches'])
        L['batches'] += [[p['id'] for p in new[i:i + SIZE]] for i in range(0, len(new), SIZE)]
        L['log'].append({'at': now, 'from': L['first'] + n0, 'to': L['first'] + len(L['batches']) - 1, 'papers': len(new), 'why': why})
        changed = True
    if changed:
        st['updated'] = now
        if write:
            os.makedirs(os.path.dirname(STORE), exist_ok=True)
            json.dump(st, open(STORE, 'w'), indent=1)
    # finished batches name their papers by label: map only to IMPORTED papers (review 14 Nov: b5's "2024 Knox Grammar School
    # AT1" was never loaded and fell back to the ready doc 1589, which then sat in done Batch 5 and in a ready batch at once)
    stat = {p['id']: p['st'] for g in inv['groups'] for p in g['papers']}
    labels = {l: i for l, i in label_map(inv).items() if stat.get(i) == 'imported'}
    out = []
    for key, L in st['lanes'].items():
        c, yl = key.split('|')
        # 17 Nov: renaming 2024 Abbotsleigh AT1 to 2025 moved Batch 3's slot onto the new paper that took the old name. A finished
        # batch's 'ids' in progress.json (pinned that day) win over its labels; labels only for a batch without them.
        done = [{'n': n, 'id': bid, 'ids': list(ids) if ids else [labels[x] for x in ps if x in labels], 'labels': ps} for n, bid, ps, ids in fin if key == FIRST_LANE and n < L['first']]
        out.append({'course': c, 'yl': yl, 'first': L['first'], 'batches': L['batches'], 'done': done})
    return out


def imported_gaps(lanes_json, stat):
    """Lane numbers missing from the run of imported batches, per lane: {lane key: [missing numbers]} (empty dict = every lane's imported
    batches are 1..N). lanes_json: inventory "lanes" (with 'done', the finished batches before 'first'); stat: paper id -> status.
    owner 1 Dec ("lets do fast publish now, and renumbering"): imported batches run on without a gap (tools/batch_check.py blocks)."""
    out = {}
    for L in lanes_json:
        nums = {d['n'] for d in L.get('done') or []}
        nums |= {L['first'] + k for k, b in enumerate(L['batches']) if any(stat.get(i) == 'imported' for i in b)}
        miss = sorted(set(range(1, max(nums) + 1)) - nums) if nums else []
        if miss: out[L['course'] + '|' + L['yl']] = miss
    return out


def renumber_plan(batches, first, stat):
    """(new batches, {old number: new number}, [dropped empty old numbers]): whole batches reordered, imported first (module docstring)."""
    def rank(b):
        sts = {stat.get(i) for i in b}
        return 0 if 'imported' in sts else 1 if 'ready_current' in sts else 3 if sts <= {'ready_old'} else 2
    keep = [(first + k, b) for k, b in enumerate(batches) if b]
    order = sorted(keep, key=lambda x: (rank(x[1]), x[0]))   # stable: each group keeps its old order
    return [b for _, b in order], {o: first + k for k, (o, _) in enumerate(order)}, [first + k for k, b in enumerate(batches) if not b]


RENUMBER_DIR = P + 'work/renumber/'


def renumber(key, dry=False):
    """owner 1 Dec: "lets do fast publish now, and renumbering." (module docstring). Idempotent: a lane already in order is left alone."""
    import inventory
    inv = inventory.build(sqlite3.connect('file:' + inventory.DB + '?mode=ro', uri=True))
    stat = {p['id']: p['st'] for g in inv['groups'] for p in g['papers']}
    st = load_store()
    L = st['lanes'].get(key)
    if not L: sys.exit(f'no lane {key} in {os.path.relpath(STORE, P)}')
    new, m, dropped = renumber_plan(L['batches'], L['first'], stat)
    moved = {o: n for o, n in m.items() if o != n}
    before = sorted(i for b in L['batches'] for i in b)
    assert before == sorted(i for b in new for i in b) and len(before) == len(set(before)), 'a paper would change or repeat'
    print(f'{key}: {len(L["batches"])} batches -> {len(new)}; {len(moved)} renumbered; empty dropped: {dropped or "none"}')
    for o, n in sorted(m.items(), key=lambda x: x[1]):
        sts = sorted({stat.get(i) or '?' for i in L['batches'][o - L['first']]})
        print(f'  Batch {o:>3} -> {n:>3}  ({len(L["batches"][o - L["first"]])} papers: {", ".join(sts)})')
    if not moved and not dropped: print('already in order: nothing to do'); return m
    if dry: print('(dry run: nothing written)'); return m
    now = datetime.datetime.now().astimezone().isoformat(timespec='seconds')
    L['batches'] = new
    L.setdefault('log', []).append({'at': now, 'why': 'owner 1 Dec: "lets do fast publish now, and renumbering." (30 Nov: "why do the batch '
                                    'numbers not line up straight?"): imported batches first without a gap, then current syllabus, then old '
                                    'syllabus; whole batches move, no paper changes batch', 'renumbered': {str(o): n for o, n in m.items()},
                                    'dropped_empty': dropped})
    st['updated'] = now
    json.dump(st, open(STORE, 'w'), indent=1)
    os.makedirs(RENUMBER_DIR, exist_ok=True)
    json.dump({'lane': key, 'at': now, 'map': {str(o): n for o, n in sorted(m.items())}, 'dropped_empty': dropped},
              open(RENUMBER_DIR + 'map.json', 'w'), indent=1)
    print(f'-> {os.path.relpath(STORE, P)}, work/renumber/map.json; then python3 tools/inventory.py (the page reads the lanes there)')
    return m


def renumber_pagedb(export, mapfile):
    """The page-db side of a renumber: queue docs are named and numbered by batch ('<course>_<yl>_<n>' {course, yl, batch, order, ...},
    34_papers_run.js), and a queue run still 'requested' lists its batches by number. Reads an ArtifactData export folder (queue/, runs/;
    one JSON per doc) and writes an ArtifactData batch file (set the new doc, delete the old one; runs updated in place). Writes nothing
    to the page itself."""
    mp = json.load(open(mapfile))
    c, yl = mp['lane'].split('|')
    m = {int(k): v for k, v in mp['map'].items()}
    def docs(col):
        out = []
        for f in sorted(glob.glob(os.path.join(export, col, '*.json'))):
            d = json.load(open(f))
            data = d.get('data') if isinstance(d.get('data'), dict) else d
            out.append((d.get('doc_id') or d.get('id') or os.path.basename(f)[:-5], data, d.get('version') or d.get('_version')))
        return out
    ops, notes = [], []
    for did, d, ver in docs('queue'):
        if d.get('course') != c or str(d.get('yl')) != yl or not str(d.get('batch', '')).isdigit(): continue
        o = int(d['batch']); n = m.get(o)
        if n is None: notes.append(f'queue/{did}: Batch {o} no longer exists (an empty batch dropped): delete it'); ops.append({'op': 'delete', 'collection': 'queue', 'doc_id': did}); continue
        if n == o: continue
        nid = f'{c}_{yl}_{n}'
        ops.append({'op': 'set', 'collection': 'queue', 'doc_id': nid, 'data': {**d, 'batch': n, 'renumbered_from': o}})
        ops.append({'op': 'delete', 'collection': 'queue', 'doc_id': did, **({'if_version': ver} if ver else {})})
    for did, d, ver in docs('runs'):
        if d.get('kind') != 'queue' or d.get('status') not in ('requested', 'running'): continue
        q = [{**x, 'batch': m.get(int(x['batch']), x['batch'])} if x.get('course') == c and str(x.get('yl')) == yl and str(x.get('batch', '')).isdigit() else x for x in d.get('queue') or []]
        if q != d.get('queue'): ops.append({'op': 'update', 'collection': 'runs', 'doc_id': did, 'data': {'queue': q}, **({'if_version': ver} if ver else {})})
    # deletes first: a new name can be another doc's old name (old 27 -> 19 while old 19 -> 28)
    ops = [o for o in ops if o['op'] == 'delete'] + [o for o in ops if o['op'] != 'delete']
    os.makedirs(RENUMBER_DIR, exist_ok=True)
    json.dump({'url': 'https://claude.ai/artifact/MSd3GSrwsAqwzmBX8wSC8f', 'writes': ops, 'notes': notes}, open(RENUMBER_DIR + 'pagedb_batch.json', 'w'), indent=1)
    print(f'{len(ops)} page-db writes -> work/renumber/pagedb_batch.json' + ''.join('\n  ' + n for n in notes))


def main():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    if '--renumber' in sys.argv: renumber(sys.argv[sys.argv.index('--renumber') + 1], dry='--dry-run' in sys.argv); return
    if '--renumber-pagedb' in sys.argv:
        mf = sys.argv[sys.argv.index('--map') + 1] if '--map' in sys.argv else RENUMBER_DIR + 'map.json'
        renumber_pagedb(sys.argv[sys.argv.index('--renumber-pagedb') + 1], mf); return
    import inventory
    db = sqlite3.connect('file:' + inventory.DB + '?mode=ro', uri=True)
    inv = inventory.build(db)
    reset = [a for a in sys.argv[sys.argv.index('--reset') + 1:sys.argv.index('--reset') + 2]] if '--reset' in sys.argv else []
    st = {p['id']: p['st'] for g in inv['groups'] for p in g['papers']}
    for L in lanes(inv, write='--print' not in sys.argv, reset=reset):
        bs = L['batches']
        ready = sum(1 for b in bs for i in b if st.get(i) in READY)
        print(f'{L["course"]} Year {L["yl"]}: finished {", ".join(d["id"] for d in L["done"]) or "none"}; batches {L["first"]}-{L["first"] + len(bs) - 1}, '
              f'{sum(map(len, bs))} papers assigned, {ready} still ready')
        for n, b in enumerate(bs[:3]):
            print(f'  Batch {L["first"] + n}: {b}')
    if '--print' not in sys.argv: print(f'-> {os.path.relpath(STORE, P)}')


if __name__ == '__main__':
    main()
