#!/usr/bin/env python3
"""Grouped data packs (stage 2, 15 Nov; owner 15 Nov, via the workflow brief: "Lets do ... 4"): fewer published files.

The artifact allows 511 files per version and held 462. Redrawn-diagram packs (data/svg) and the Review overlay /
first-redraw packs (data/cmp) used to be one file per paper (57 + 15 files). They are now merged into a few GROUP files:

    data/svg/g<doc % 8>.json    {figure_key: data URI}            written by tools/build_bank.py
    data/cmp/g0.json            {"ov:<key>" | "v1:<key>": data URI}

The page picks the group from the paper id alone (page_src/js/05_figures.js, PACK_G), so no index file is needed and
a new paper lands in its group automatically. PACK_G in the page and GROUPS here MUST match (batch_check checks it).
Figure keys start with the paper id, so keys never collide inside a group (asserted on write).
The page-image packs (data/img/<doc>.json, 0.1-3 MB each) stay one per paper: Review loads them one paper at a time.

  python3 tools/packs.py            merge any per-paper files left in site/data/svg|cmp into their groups, move the
                                     per-paper originals to archive/packs_perpaper_1115/, write
                                     work/restructure/merge_map.json (old path -> new path). Idempotent.
  python3 tools/packs.py --check    exit 1 if per-paper files are left or a group is missing
  python3 tools/packs.py --test-keep-live   self-test of the 1 Dec live-copy rule (build_from_local, live_reverts) on a scratch tree
"""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import paths  # repo locations (tools/paths.py)
import json, os, re, shutil, sys

P = paths.P
# Job 3, 16 Nov (owner 14 Nov: "What if we dropped them and rerendered them in the new location?"): svg 8 -> 32 groups, so each
# group stays well under the asset store's 20 MiB per file at 538 papers (~11 MB each); crop = figure crops kept after a paper
# is cleared in Review (tools/image_lifecycle.py).
GROUPS = {'svg': 32, 'cmp': 1, 'crop': 8}   # must match PACK_G in page_src/js/05_figures.js
ARCH = P + 'archive/packs_perpaper_1115/'
MAP = paths.S + 'work/restructure/merge_map.json'
PER_PAPER = re.compile(r'^(\d+)\.json$')
GROUP_FILE = re.compile(r'^g(\d+)\.json$')


def group_of(kind, doc):
    return 'g%d' % (int(doc) % GROUPS[kind])


def rel(kind, name):
    return f'data/{kind}/{name}.json'


def write_groups(kind, by_doc):
    """by_doc = {doc: {key: value}} -> site/data/<kind>/g<n>.json (every group of `kind`, complete). Returns {group: n keys}."""
    d = P + f'site/data/{kind}/'
    os.makedirs(d, exist_ok=True)
    out = {('g%d' % i): {} for i in range(GROUPS[kind])}
    for doc, m in by_doc.items():
        g = out[group_of(kind, doc)]
        for k, v in m.items():
            assert k not in g, f'{kind}: key {k} appears in two papers'
            g[k] = v
    for g, m in out.items():
        # 16 Nov: a group whose content did not change keeps its bytes (key order differs between writers), so a rebuild
        # never makes a new version for the publish or the asset store
        f = d + g + '.json'
        if os.path.exists(f):
            try:
                if json.load(open(f)) == m: continue
            except Exception: pass
        json.dump(m, open(f, 'w'))
    return {g: len(m) for g, m in out.items()}


# owner 1 Dec: "Yeah lets do that, can u make those fixes". At the v387 lane publish, build_bank.py rebuilt 5 redraws (5872_q12_s1,
# 5872_q29_1, 5888_q23_s1, 5877_q39_s1, 5914_q24_1) from this checkout's 30 Nov tikz/ build outputs over the live copies a flag run had
# re-drawn and published (v386); caught by hand before the publish. A pack entry now keeps the LIVE copy unless this lane changed that
# redraw (build_from_local), and batch_check blocks any entry that differs from the live copy while its source did not change here.
LIVE = 'work/live_packs.json'   # (under the repo root) {pack path: {"sha256": the live file's digest, "e": {key: entry digest}}}: a cache, see live_entries


def entry_sha(v):
    import hashlib; return hashlib.sha256(v.encode()).hexdigest()[:16]


def live_entries(kinds=('svg', 'cmp'), root=None):
    """{pack path: {key: entry digest} | None} of the LIVE copy of every group pack of `kinds`. The live file digest is the one already
    recorded: data/assets.json (asset-store packs) or state/work/published_manifest.json (published files). The entry digests are read
    from the local file whenever its bytes ARE that live copy (after fetch_published.py --place-assets / --place, or a publish from here)
    and cached in work/live_packs.json under that digest, so they survive a rebuild that rewrites the local pack. None = the live copy
    was never held here since its last upload: re-place it (fetch_published.py)."""
    import asset_manifest
    root = root or P
    site, live = root + 'site/', root + LIVE
    try: want = {k: v['sha256'] for k, v in json.load(open(site + 'data/assets.json'))['assets'].items()}
    except (OSError, ValueError, KeyError): want = {}
    try: man = json.load(open(root + 'state/work/published_manifest.json'))['files']
    except (OSError, ValueError, KeyError): man = {}
    try: cache = json.load(open(live))
    except (OSError, ValueError): cache = {}
    out, dirty = {}, False
    for kind in kinds:
        for i in range(GROUPS[kind]):
            p = rel(kind, 'g%d' % i)
            w = want.get(p) or man.get(p)
            if not w: out[p] = {}; continue   # never published: nothing live to keep
            if (cache.get(p) or {}).get('sha256') != w:
                f = site + p
                if not os.path.exists(f) or asset_manifest.sha256(f) != w: out[p] = None; continue
                cache[p] = {'sha256': w, 'e': {k: entry_sha(v) for k, v in json.load(open(f)).items()}}; dirty = True
            out[p] = cache[p]['e']
    if dirty:
        os.makedirs(os.path.dirname(live), exist_ok=True); json.dump(cache, open(live, 'w'))
    return out


def lane_redraws():
    """Redraw ids whose source (state/tikz/tex/<id>.tex) this lane changed since the last publish (publish_set.changed_since_publish).
    A changed style file (examstyle.tex, tree_style.tex) changes every redraw."""
    import publish_set
    ch = publish_set.changed_since_publish('state/tikz/tex', 'state/tikz/examstyle.tex', 'state/tikz/tree_style.tex')
    ids = {os.path.basename(f)[:-4] for f in ch if f.startswith('state/tikz/tex/') and f.endswith('.tex')}
    if any(f.startswith('state/tikz/') and not f.startswith('state/tikz/tex/') for f in ch):
        ids |= {f[:-4] for f in os.listdir(P + 'state/tikz/tex') if f.endswith('.tex')}
    return ids


def build_from_local(k, live_keys, lane, out_file, src_file):
    """True when redraw `k`'s pack entry may be (re)built from this checkout's compiled output `out_file` (tikz/svg/<k>.svg): (a) the
    live pack has no entry for it (a new redraw), or (b) this lane changed its source `src_file` (lane_redraws) AND the output is newer
    than that source. Otherwise the live entry stays (owner 1 Dec: "Yeah lets do that, can u make those fixes")."""
    if not os.path.exists(out_file): return False
    if k not in live_keys: return True
    return k in lane and os.path.getmtime(out_file) >= os.path.getmtime(src_file)


def live_reverts(local, live, lane):
    """[(pack path, key)] of entries that differ from the live copy while this lane did not change that redraw's source (batch_check
    blocks them), plus [(pack path, None)] for packs differing from the live copy, whose live copy is unknown here. `local` = {pack path:
    {key: value}}, `live` = live_entries(), `lane` = lane_redraws(). New and dropped entries are not reverts."""
    out = []
    for p, m in sorted(local.items()):
        lv = live.get(p)
        if lv is None:
            if p in live: out.append((p, None))
            continue
        for k, v in m.items():
            if k in lv and lv[k] != entry_sha(v) and re.sub(r'^(?:ov|v1):', '', k) not in lane: out.append((p, k))
    return out


def test_keep_live():
    """python3 tools/packs.py --test-keep-live: the 1 Dec rule on a scratch tree (nothing in the repo is touched)."""
    import tempfile, time, hashlib
    bad = []
    def ok(c, what): print(('ok   ' if c else 'FAIL ') + what); c or bad.append(what)
    with tempfile.TemporaryDirectory() as t:
        r = t + '/'
        for d in ('site/data/svg', 'site/data/cmp', 'state/work', 'tikz/svg', 'state/tikz/tex', 'work'): os.makedirs(r + d)
        live = {'5872_q12_s1': 'data:LIVE-X', '5872_q29_1': 'data:LIVE-Y'}
        g = r + 'site/data/svg/' + group_of('svg', 5872) + '.json'
        json.dump(live, open(g, 'w'))
        h = hashlib.sha256(open(g, 'rb').read()).hexdigest()
        json.dump({'assets': {rel('svg', group_of('svg', 5872)): {'sha256': h}}}, open(r + 'site/data/assets.json', 'w'))
        json.dump({'files': {}}, open(r + 'state/work/published_manifest.json', 'w'))
        le = live_entries(('svg',), root=r)
        ok(sorted(le[rel('svg', group_of('svg', 5872))]) == sorted(live), 'live entries read while the local pack is the live copy')
        json.dump({'5872_q12_s1': 'data:STALE'}, open(g, 'w'))   # a rebuild rewrote the local pack: the cache still knows the live copy
        le = live_entries(('svg',), root=r)
        lk = {k for m in le.values() if m for k in m}
        ok('5872_q29_1' in lk, 'live entries survive a rewrite of the local pack (cache keyed by the live digest)')
        for i in ('5872_q12_s1', '5872_q29_1', '5999_q1_1'):
            open(r + f'state/tikz/tex/{i}.tex', 'w').write('x')
        time.sleep(0.05)
        for i in ('5872_q12_s1', '5872_q29_1', '5999_q1_1'):
            open(r + f'tikz/svg/{i}.svg', 'w').write('<svg/>')
        sv = lambda i: r + f'tikz/svg/{i}.svg'
        tx = lambda i: r + f'state/tikz/tex/{i}.tex'
        ok(not build_from_local('5872_q12_s1', lk, set(), sv('5872_q12_s1'), tx('5872_q12_s1')),
           'source unchanged in this lane, live entry exists -> live kept (the v387 case)')
        ok(build_from_local('5872_q29_1', lk, {'5872_q29_1'}, sv('5872_q29_1'), tx('5872_q29_1')),
           'source changed in this lane, output newer -> rebuilt')
        os.utime(sv('5872_q29_1'), (1, 1))
        ok(not build_from_local('5872_q29_1', lk, {'5872_q29_1'}, sv('5872_q29_1'), tx('5872_q29_1')),
           'source changed in this lane, output OLDER than the source -> live kept')
        ok(build_from_local('5999_q1_1', lk, set(), sv('5999_q1_1'), tx('5999_q1_1')), 'new redraw (not in the live pack) -> added')
        loc = {rel('svg', group_of('svg', 5872)): {'5872_q12_s1': 'data:STALE', '5872_q29_1': 'data:NEW', '5872_q9_1': 'data:N'}}
        rv = live_reverts(loc, le, {'5872_q29_1'})
        ok(rv == [(rel('svg', group_of('svg', 5872)), '5872_q12_s1')], f'batch_check: only the unexplained difference blocks ({rv})')
        rv = live_reverts(loc, {rel('svg', group_of('svg', 5872)): None}, set())
        ok(rv == [(rel('svg', group_of('svg', 5872)), None)], 'batch_check: a pack whose live copy is unknown blocks')
    print('packs --test-keep-live:', 'OK' if not bad else f'{len(bad)} FAILED'); sys.exit(1 if bad else 0)


def leftovers(kind):
    d = P + f'site/data/{kind}/'
    return sorted(f for f in os.listdir(d) if PER_PAPER.match(f)) if os.path.isdir(d) else []


def merge(kind):
    """Fold per-paper files of `kind` into the existing groups, archive the originals. Returns {old rel: new rel}."""
    d = P + f'site/data/{kind}/'
    per = leftovers(kind)
    if not per: return {}
    by_doc = {}
    for i in range(GROUPS[kind]):   # start from what the groups already hold, split back by paper
        f = d + 'g%d.json' % i
        if os.path.exists(f):
            for k, v in json.load(open(f)).items():
                by_doc.setdefault(re.match(r'(?:ov:|v1:)?(\d+)_', k).group(1), {})[k] = v
    mapping = {}
    for f in per:
        doc = PER_PAPER.match(f).group(1)
        by_doc[doc] = json.load(open(d + f))   # the per-paper file is the newer copy of that paper
        mapping[rel(kind, doc)] = rel(kind, group_of(kind, doc))
    write_groups(kind, by_doc)
    # verify before moving anything: every per-paper key/value is in its group, byte for byte
    groups = {g: json.load(open(d + g + '.json')) for g in {group_of(kind, PER_PAPER.match(f).group(1)) for f in per}}
    for f in per:
        doc = PER_PAPER.match(f).group(1)
        m, g = json.load(open(d + f)), groups[group_of(kind, doc)]
        assert all(g.get(k) == v for k, v in m.items()), f'{kind}/{f}: not all keys made it into {group_of(kind, doc)}'
    os.makedirs(ARCH + kind, exist_ok=True)
    for f in per:
        shutil.move(d + f, ARCH + kind + '/' + f)
    return mapping


def check():
    bad = []
    for kind, n in GROUPS.items():
        if leftovers(kind): bad.append(f'{len(leftovers(kind))} per-paper files left in site/data/{kind}/ (run tools/packs.py)')
        for i in range(n):
            if not os.path.exists(P + f'site/data/{kind}/g{i}.json'): bad.append(f'missing site/data/{kind}/g{i}.json')
        if not os.path.isdir(P + f'site/data/{kind}/'): continue
        extra = [f for f in os.listdir(P + f'site/data/{kind}/') if GROUP_FILE.match(f) and int(GROUP_FILE.match(f).group(1)) >= n]
        if extra: bad.append(f'site/data/{kind}/ has group files beyond g{n - 1}: {extra} (GROUPS changed? archive them)')
    js = open(P + 'page_src/js/05_figures.js').read()
    m = re.search(r'const PACK_G=\{([^}]*)\}', js)
    pg = {k: int(v) for k, v in re.findall(r'(\w+):(\d+)', m.group(1))} if m else None
    if pg != GROUPS:
        bad.append(f'PACK_G in page_src/js/05_figures.js does not match tools/packs.py GROUPS {GROUPS}')
    return bad


if __name__ == '__main__':
    if '--test-keep-live' in sys.argv: test_keep_live()
    if '--check' in sys.argv:
        b = check(); [print('  ' + x) for x in b]; print('packs:', 'OK' if not b else 'PROBLEM'); sys.exit(1 if b else 0)
    mapping = {}
    for kind in GROUPS: mapping.update(merge(kind))
    if mapping:
        os.makedirs(os.path.dirname(MAP), exist_ok=True)
        old = json.load(open(MAP)) if os.path.exists(MAP) else {}
        old.update(mapping); json.dump(dict(sorted(old.items())), open(MAP, 'w'), indent=1)
    print(f'packs: merged {len(mapping)} per-paper files; groups', {k: sorted(f for f in os.listdir(P + f'site/data/{k}/')) for k in GROUPS})
