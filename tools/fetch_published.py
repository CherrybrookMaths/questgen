"""What a fresh clone must read back from the published review page, and a check that it arrived (14 Nov, cloud move).

Git holds code + state (state/); questions.db comes from Drive ($QG_DB). The image packs are too big for git (about 140 MB)
and live only as published files of the review page (https://claude.ai/artifact/MSd3GSrwsAqwzmBX8wSC8f):
data/img/<doc>.json (page images + figure crops), data/svg/g0..g7.json (redraws), data/cmp/g0.json (Review overlay /
first-redraw images), data/check/<id>.json (Needs a check pages, when any). The list is every path in
state/work/published_manifest.json (what the last publish sent) that is missing locally under site/.

  python3 tools/fetch_published.py              print the missing paths as JSON batches for the Artifact tool (read, `paths`)
  python3 tools/fetch_published.py --place DIR  copy DIR/<published path> (where the Artifact tool saved them) into site/
  python3 tools/fetch_published.py --verify     every manifest path exists under site/ with the published sha256, and every
                                                asset-store pack in data/assets.json exists; exit 1 if not
  python3 tools/fetch_published.py --place-assets DIR   copy DIR/<asset id>.json to site/<path> (sha256 checked against data/assets.json)
  python3 tools/fetch_published.py --figures-from-packs   rebuild figures/<id>.png from the data/img packs (APPROXIMATE, see below)

Artifact tool call (one per batch printed): action "read", url = the review page, paths = the batch, and either
out_dir = <repo>/site (files land in place; the person is asked once) or no out_dir (files land in the artifact's scratch
folder; then run --place on that folder).

figures/: the original figure crops (60 MB, 992 PNGs; the DB's figures.png_path) are NOT published anywhere. The data/img packs
hold a processed copy of each (ink as alpha, at most 900 px wide). --figures-from-packs turns those back into black-on-white
PNGs: good enough for tikz_render.sh's side-by-side and overlay.py, NOT identical to the originals (re-cropping or
add_to_bank.py on an existing paper would pack the approximation). The originals can only be re-cropped from the source PDFs.
"""
import base64, hashlib, io, json, os, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import paths  # repo locations (tools/paths.py)
from pathlib import Path

ARTIFACT = 'https://claude.ai/artifact/MSd3GSrwsAqwzmBX8wSC8f'
MAN = paths.state('work/published_manifest.json')
SITE = paths.ROOT / 'site'
BATCH_BYTES = 60 * 2**20   # keep each read call well under the tool's per-call transfer


def manifest():
    return json.load(open(MAN))['files']


def bank_file_retired(k):
    """7 Dec (night run stopped on it; import b24 publish): a topic file bank_split.py archived because no question uses it any more
    (the b23 homes emptied data/bank/advanced/other.json) is not missing: the current index no longer lists it, an archived copy is
    in archive/bank_split_unused/<course>/, and publish_set sends null for it once."""
    parts = k.split('/')
    if len(parts) != 4 or parts[:2] != ['data', 'bank'] or not k.endswith('.json'): return False
    arch = paths.ROOT / 'archive/bank_split_unused' / parts[2]
    idx = SITE / 'data/bank' / parts[2] / 'index.gz.json'
    if not arch.is_dir() or not any(arch.glob('*_' + parts[3])) or not idx.exists(): return False
    import gzip
    listed = {f.get('f') for f in json.loads(gzip.decompress(base64.b64decode(json.load(open(idx))['gz']))).get('files', [])}
    return k not in listed


def sha(p):   # the manifest's digest: one copy, in publish_set.py
    sys.path.insert(0, str(paths.ROOT / 'tools')); import publish_set; return publish_set.sha(p)


def missing():
    return sorted(k for k in manifest() if not (SITE / k).exists())


# 18 Nov (owner: "go and fix it."): the 40 permanent packs (data/svg g*, data/crop g*) live in the page's asset store, not among the
# published files, so missing() never listed them. A night session without them let image_lifecycle.py write EMPTY packs (17 Nov night
# run); uploaded, the page would have lost its diagrams. They are fetched here, one Artifact read per asset id.
ASSETS = SITE / 'data/assets.json'


def assets():
    return json.load(open(ASSETS)).get('assets', {}) if ASSETS.exists() else {}


def asset_missing():
    return sorted((k, v['url'].rsplit('/', 1)[-1]) for k, v in assets().items() if not (SITE / k).exists())


# owner 19 Nov ("fix the second problem you just raised"): another session (the night run) can publish while this checkout keeps the
# OLDER copies of what it changed: re-uploaded asset-store packs, page-scan packs it archived. Published from here, they would undo its
# work. SYNC records the manifest time this checkout last published or synced to; batch_check blocks while it lags the manifest in git.
SYNC = paths.ROOT / 'work/synced_publish.txt'


def asset_stale():
    """Local asset-store packs that differ from the uploaded copy AND are older than data/assets.json: another session uploaded a newer
    one (a pack edited here after that is newer, and asset_upload_plan.py sends it)."""
    import hashlib
    t = ASSETS.stat().st_mtime if ASSETS.exists() else 0
    return sorted((k, v['url'].rsplit('/', 1)[-1]) for k, v in assets().items() if (SITE / k).exists()
                  and (SITE / k).stat().st_mtime < t and hashlib.sha256((SITE / k).read_bytes()).hexdigest() != v.get('sha256'))


def was_published(rel):
    """True when an earlier publish recorded `rel` (git history of the published manifest)."""
    import subprocess
    return bool(subprocess.run(['git', '-C', str(paths.ROOT), 'log', '-1', '--format=%H', '-S', json.dumps(rel), '--',
                                'state/work/published_manifest.json'], capture_output=True, text=True).stdout.strip())


def removed_live():
    """Page-image packs held here that the live page no longer has (archived by another session's image_lifecycle run), older than
    the manifest: the next publish would put them back.
    30 Nov: after a merge of origin/main (which refreshes the manifest's mtime) this archived the 9 NEW, never-published packs of import
    batch s16 (docs 5873 5847 5859 5877 5888 5901 5908 5914 5925) and the page test then 404'd. A pack counts as removed only if an earlier
    publish had it (git history of the manifest); never a pack of a held paper (tools/import_hold.py)."""
    if not MAN.exists(): return []
    import import_hold
    man, t, held = manifest(), MAN.stat().st_mtime, import_hold.held_docs()
    cand = [str(f.relative_to(SITE)) for d in ('data/img', 'data/check') for f in (SITE / d).glob('*.json')
            if str(f.relative_to(SITE)) not in man and f.stat().st_mtime < t]
    return sorted(r for r in cand if not (Path(r).stem.isdigit() and int(Path(r).stem) in held) and was_published(r))


def mark_synced():
    SYNC.parent.mkdir(parents=True, exist_ok=True)
    SYNC.write_text(json.load(open(MAN))['at'] if MAN.exists() else '')
    note_live()


def note_live():
    """owner 1 Dec: "Yeah lets do that, can u make those fixes": note the live svg/cmp pack entries while the local packs ARE the live
    copies (tools/packs.py live_entries, work/live_packs.json), so build_bank.py keeps them and batch_check can tell a revert."""
    import packs; packs.live_entries()


def batches(ks, sizes=None):
    out, cur, n = [], [], 0
    for k in ks:
        s = (sizes or {}).get(k, 3 * 2**20)
        if cur and (n + s > BATCH_BYTES or len(cur) >= 25): out.append(cur); cur, n = [], 0
        cur.append(k); n += s
    if cur: out.append(cur)
    return out


def figures_from_packs():
    import numpy as np
    from PIL import Image
    dst = paths.ROOT / 'figures'; dst.mkdir(exist_ok=True); n = 0
    for f in sorted((SITE / 'data/img').glob('*.json')):
        for k, v in json.load(open(f)).items():
            if not k.startswith('figures/') or (dst / os.path.basename(k)).exists(): continue
            im = Image.open(io.BytesIO(base64.b64decode(v.split(',', 1)[1])))
            a = np.asarray(im.convert('LA'), dtype=np.float32)[..., 1]
            g = np.clip(255 - a / 1.08, 0, 255).astype(np.uint8)   # inverse of add_to_bank.png(): alpha = (255 - grey) * 1.08
            Image.fromarray(g, 'L').save(dst / os.path.basename(k)); n += 1
    print(f'figures/: wrote {n} approximate crops from the data/img packs (not the originals; see this file\'s docstring)')


def test_removed():
    """--test-removed (30 Nov): a never-published pack (an import batch's new paper), a held paper's pack and a pack an earlier publish had
    are put under site/ with an mtime older than the manifest; only the last may count as removed. The files are deleted again."""
    import subprocess, time, import_hold
    man = manifest()
    old = None
    for c in subprocess.run(['git', '-C', str(paths.ROOT), 'log', '--format=%H', '-40', '--', 'state/work/published_manifest.json'],
                            capture_output=True, text=True).stdout.split()[5::5]:
        o = json.loads(subprocess.run(['git', '-C', str(paths.ROOT), 'show', f'{c}:state/work/published_manifest.json'], capture_output=True, text=True).stdout or '{}').get('files', {})
        gone = [k for k in o if k.startswith('data/img/') and k not in man and not (SITE / k).exists()]
        if gone: old = gone[0]; break
    held = sorted(import_hold.held_docs())
    new = next(f'data/img/{d}.json' for d in range(990000, 999999) if not (SITE / f'data/img/{d}.json').exists() and not was_published(f'data/img/{d}.json'))
    cases = [(new, False, 'never published (a new import)')] + ([(old, True, 'published earlier, gone from the live page')] if old else []) \
        + ([(f'data/img/{held[0]}.json', False, 'held mid-import')] if held and not (SITE / f'data/img/{held[0]}.json').exists() else [])
    made, bad = [], []
    try:
        for r, _, _ in cases:
            (SITE / r).write_text('{}'); os.utime(SITE / r, (MAN.stat().st_mtime - 3600,) * 2); made.append(r)
        got = set(removed_live())
        for r, want, why in cases:
            print(f'{"ok  " if (r in got) == want else "FAIL"} {r} ({why}): {"removed" if r in got else "kept"}')
            if (r in got) != want: bad.append(r)
    finally:
        for r in made: (SITE / r).unlink()
    if not old: print('note: no earlier-published pack found in the last 40 manifests to test the positive case')
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    if '--test-removed' in sys.argv: test_removed()
    if '--place' in sys.argv:
        src = sys.argv[sys.argv.index('--place') + 1]; n = 0
        for k in manifest():
            a = os.path.join(src, k)
            if os.path.exists(a) and not (SITE / k).exists():
                (SITE / k).parent.mkdir(parents=True, exist_ok=True); shutil.copy2(a, SITE / k); n += 1
        note_live()
        print(f'placed {n} files under site/'); sys.exit(0)
    if '--place-assets' in sys.argv:   # DIR holds <asset id>.json files saved by the Artifact read calls
        src = sys.argv[sys.argv.index('--place-assets') + 1]; n = 0; bad = []
        for k, v in assets().items():
            a = os.path.join(src, v['url'].rsplit('/', 1)[-1] + '.json')
            import hashlib
            # 19 Nov: a local pack that differs from the live one (another session, e.g. the night run, re-uploaded it) is replaced too;
            # before, any existing file was skipped, so a stale pack stayed and the next publish would have sent it back
            if not os.path.exists(a) or ((SITE / k).exists() and hashlib.sha256((SITE / k).read_bytes()).hexdigest() == v.get('sha256')): continue
            if hashlib.sha256(open(a, 'rb').read()).hexdigest() != v.get('sha256'): bad.append(k); continue
            (SITE / k).parent.mkdir(parents=True, exist_ok=True); shutil.copy2(a, SITE / k); n += 1
        left = asset_missing()
        note_live()
        print(f'placed {n} asset-store packs under site/' + (f'; sha256 differs from data/assets.json, not placed: {bad}' if bad else '')
              + (f'; still missing: {[k for k, _ in left]}' if left else ''))
        sys.exit(1 if bad or left else 0)
    if '--verify' in sys.argv:
        # Missing = error. A different sha256 is only a note: --mark-published records the LOCAL bytes of every publishable file,
        # including packs it did not resend, so the artifact can hold an older byte order of the same content (14 Nov: all 8
        # svg groups were JSON-equal to the local ones with a different key order). The next publish then resends them.
        man = manifest(); bad, diff = [], []
        for k, h in man.items():
            p = SITE / k
            if not p.exists():
                # 2 Dec (flag run, v398): publish_lane begin runs image_lifecycle.py BEFORE this check; a paper cleared since the last
                # publish has its scan pack moved to archive/img_cleared/ on purpose (publish_set then drops it from the page): not missing
                if not (k.startswith('data/img/') and (paths.ROOT / 'archive/img_cleared' / Path(k).name).exists()) \
                        and not bank_file_retired(k): bad.append(f'{k} missing')
            elif k.startswith(('data/img/', 'data/svg/', 'data/cmp/', 'data/check/')) and sha(p) != h:
                # 19 Nov: older than the manifest = another session published a newer copy (the night run's v266 dropped 109 overlays from
                # data/cmp/g0.json; this checkout still held them and a publish was refused). Only a copy fetched after it is a byte-order note
                if p.stat().st_mtime < MAN.stat().st_mtime: bad.append(f'{k} is an older copy than the live one: re-read it (Artifact read, `path` = {k}) and --place')
                else: diff.append(k)
        am = asset_missing(); bad += [f'{k} (asset store) missing' for k, _ in am]
        st = asset_stale(); bad += [f'{k} (asset store) is an older copy: re-read id {i}, then --place-assets' for k, i in st]
        rm = removed_live()
        if rm and '--archive-removed' in sys.argv:   # move them where image_lifecycle.py keeps archived packs
            (paths.ROOT / 'archive/img_cleared').mkdir(parents=True, exist_ok=True)
            for r in rm: shutil.move(str(SITE / r), str(paths.ROOT / 'archive/img_cleared' / Path(r).name))
            print(f'  archived {len(rm)} pack(s) the live page no longer has: ' + ', '.join(rm[:10])); rm = []
        bad += [f'{r} is no longer on the live page (run again with --archive-removed)' for r in rm]
        print(f'fetch_published --verify: {len(man) - len(bad) + len(am)} of {len(man)} published files present, '
              f'{len(assets()) - len(am)} of {len(assets())} asset-store packs present' + ('' if not bad else f'; {len(bad)} missing: ' + '; '.join(bad[:10])))
        if diff: print(f'  note: {len(diff)} pack(s) differ in bytes from the manifest\'s sha256 (expected when the artifact holds an older byte order; batch_check will list them as changed and the next publish resends them): ' + ', '.join(diff[:10]))
        if not bad: mark_synced(); print(f'  synced to the publish of {SYNC.read_text()} (work/synced_publish.txt)')
        sys.exit(1 if bad else 0)
    if '--figures-from-packs' in sys.argv:
        figures_from_packs(); sys.exit(0)
    ks = missing()
    print(f'{len(ks)} published file(s) missing locally (artifact {ARTIFACT}); one Artifact read call per batch:')
    print(json.dumps(batches(ks), indent=1))
    am = asset_missing()
    print(f'{len(am)} asset-store pack(s) missing locally: one Artifact read call PER ID (action "read", url = the page, path = the id, '
          f'out_dir = work/assets_dl; a `paths` list of ids is refused), then python3 tools/fetch_published.py --place-assets work/assets_dl:')
    print(json.dumps([i for _, i in am]))
