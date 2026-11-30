#!/usr/bin/env python3
"""Is each flag fix LIVE before it is handed back? (owner 30 Nov)

Owner 30 Nov: "ALSO the solutions aren't changed, look at what claude changedand the answer" and "how can it show as fixed but the bank
not be republishes". The 1:35 flag run's database held its text fixes (solution 12186, 2026 Blacktown Boys AT4 Q32(d)), but the bank it
published (v375) had been built before the edit, and every item was handed back as fixed. So before FLAGS.md step 4 (hand-back), this
checks the PUBLISHED state, not the database:
  text fixes   every row a flag_edits script changed in questions (stem), parts (latex, marks), mcq_options (latex, key) and solutions
               (latex, criteria; a deleted solution must be gone) must read the same in site/data/bank.json AT THE PUBLISH COMMIT
               (git show <rev>:site/data/bank.json); other tables (tags, difficulty ...) are listed as "not shown in the bank text".
  diagrams     each redrawn id: its pack must have been re-uploaded in that publish (the pack's sha256 in data/assets.json, or the
               published manifest, differs from the previous publish's; v375 published 21 redraws whose svg packs were never uploaded), and
               where tikz/svg/<id>.svg is rendered here, the pack must hold that drawing and be the one recorded.

  python3 tools/handback_check.py [--commit REV] [--edits FILE ...] [--diagrams ID,ID] [--json OUT]
REV defaults to the newest "publish v" commit. Exit 0 = everything is live; 1 = something is not: hand those back as
"Claude <time>: fixed in the database, not live yet" (never "Approve if right") and report them in the run's result.
"""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import paths  # repo locations (tools/paths.py)
import base64, hashlib, json, os, subprocess, sys
import db_delta as dd

P = paths.P


def git(*a): return subprocess.run(['git', '-C', P, *a], capture_output=True, text=True).stdout


def at_commit(rev, path):
    out = subprocess.run(['git', '-C', P, 'show', f'{rev}:{path}'], capture_output=True).stdout
    return json.loads(out) if out else None


def J(v):
    try: return json.loads(v) if isinstance(v, str) else v
    except Exception: return v


def text_fixes(bank, ops):
    qs = {q['id']: q for q in bank['questions']}
    parts = {p['id']: (q, p) for q in bank['questions'] for p in q.get('parts', [])}
    out = []
    for o in ops:
        t, a, b = o['table'], o['after'], o['before']
        row = a or b
        def item(live, why, qid=None):
            q = qs.get(qid)
            out.append({'table': t, 'key': o['key'], 'question_id': qid, 'qkey': q and q.get('key'), 'live': live, 'why': why})
        if t == 'questions':
            q = qs.get(row['id'])
            if a is None: item(q is None, 'question deleted' if q is None else 'question still in the published bank', row['id'])
            elif q is None: item(False, 'question not in the published bank', row['id'])
            else: item(q.get('stem') == a.get('stem_latex'), 'stem as fixed' if q.get('stem') == a.get('stem_latex') else 'published stem is the old text', row['id'])
        elif t == 'parts':
            qp = parts.get(row['id'])
            if a is None: item(qp is None, 'part deleted' if qp is None else 'part still published', row.get('question_id'))
            elif not qp: item(False, 'part not in the published bank', row.get('question_id'))
            else:
                ok = qp[1].get('latex') == a.get('latex') and qp[1].get('marks') == a.get('marks')
                item(ok, 'part as fixed' if ok else 'published part is the old text or marks', qp[0]['id'])
        elif t == 'mcq_options':
            q = qs.get(row['question_id'])
            opt = q and next((x for x in q.get('options', []) if x.get('label') == row['label']), None)
            if a is None: item(opt is None, 'option deleted' if opt is None else 'option still published', row['question_id'])
            elif not opt: item(False, 'option not in the published bank', row['question_id'])
            else:
                ok = opt.get('latex') == a.get('latex') and opt.get('is_correct') == a.get('is_correct')
                item(ok, 'option as fixed' if ok else 'published option is the old text or key', row['question_id'])
        elif t == 'solutions':
            qid = row.get('question_id') or (parts.get(row.get('part_id')) or ({},))[0].get('id')
            q = qs.get(qid)
            s = q and next((x for x in q.get('solutions', []) if x.get('id') == row['id']), None)
            if a is None: item(s is None, 'solution deleted' if s is None else 'deleted solution still published', qid)
            elif not s: item(False, 'solution not in the published bank', qid)
            else:
                ok = s.get('latex') == a.get('latex') and s.get('criteria') == (J(a.get('criteria_json')) or [])
                item(ok, 'solution as fixed' if ok else 'published solution is the old text or criteria', qid)
        else:
            out.append({'table': t, 'key': o['key'], 'live': None, 'why': 'not shown in the bank text (not checked here)'})
    return out


def diagrams(rev, ids):
    """A redraw is live when the pack holding it was re-uploaded/published WITH it. 30 Nov (v375): 21 redraws were published while their svg
    asset packs were never re-uploaded (only crop g3/g7 were), so none went live. Checked from git alone: the redraw's source changed since
    the previous publish, so the pack's sha256 in data/assets.json (or the published manifest) must have changed too; and, where this
    checkout rendered it (tikz/svg/<id>.svg), the pack built here must hold that drawing and be the one recorded at the publish."""
    import packs
    prev = git('log', '-1', '--format=%H', '--grep=^publish v', f'{rev}^').strip()
    rec = lambda r: {**(at_commit(r, 'state/work/published_manifest.json') or {}).get('files', {}),
                     **{k: v.get('sha256') for k, v in (at_commit(r, 'site/data/assets.json') or {}).get('assets', {}).items()}} if r else {}
    now, before = rec(rev), rec(prev)
    out = []
    for k in ids:
        doc = k.split('_')[0]
        rel = packs.rel("svg", packs.group_of("svg", doc))
        why = []
        changed = prev and git('diff', '--name-only', prev, rev, '--', f'state/tikz/tex/{k}.tex').strip()
        if changed and now.get(rel) == before.get(rel):
            why.append(f'its source changed in this publish but {rel} was not re-uploaded (same sha256 as at the previous publish): run '
                       'asset_upload_plan.py, upload, asset_manifest.py, publish again')
        f, svg = P + 'site/' + rel, P + f'tikz/svg/{k}.svg'
        if os.path.exists(f) and os.path.exists(svg):
            pack = json.load(open(f))
            if k not in pack: why.append(f'{k} is not in {rel}')
            elif os.path.getsize(svg) <= 3_000_000 and pack[k] != 'data:image/svg+xml;base64,' + base64.b64encode(open(svg, 'rb').read()).decode():
                why.append(f'{rel} holds an older drawing of {k} than tikz/svg/{k}.svg')
            elif hashlib.sha256(open(f, 'rb').read()).hexdigest() != now.get(rel):
                why.append(f'{rel} as built here is not the one recorded at {rev[:8]}')
        elif not changed:
            why.append(f'cannot tell: {k}\'s source did not change in this publish and tikz/svg/{k}.svg is not rendered here')
        out.append({'diagram': k, 'live': not why, 'why': '; '.join(why) or f'{rel} re-uploaded with it'})
    return out


def main():
    a = sys.argv[1:]
    def opts(f): return [a[i + 1] for i, x in enumerate(a) if x == f]
    rev = (opts('--commit') or [git('log', '-1', '--format=%H', '--grep=^publish v').strip()])[0]
    if not rev: sys.exit('no publish commit found')
    res = []
    edits = opts('--edits')
    if edits:
        bank = at_commit(rev, 'site/data/bank.json')
        if not bank: sys.exit(f'no site/data/bank.json at {rev}')
        for f in edits: res += text_fixes(bank, [{**o, 'before': o['before'] and {k: dd._dec(v) for k, v in o['before'].items()},
                                                  'after': o['after'] and {k: dd._dec(v) for k, v in o['after'].items()}} for o in dd.read(f)[0]['ops']])
    for d in opts('--diagrams'): res += diagrams(rev, [x for x in d.split(',') if x])
    bad = [r for r in res if r['live'] is False]
    for r in res:
        print(f'{"LIVE    " if r["live"] else "NOT LIVE" if r["live"] is False else "-       "} {r.get("qkey") or r.get("diagram") or r["table"]} {r.get("key", "")}: {r["why"]}')
    print(f'handback_check at {rev[:8]}: {len(res) - len(bad)} of {len(res)} live or not shown; {len(bad)} NOT live'
          + (' -> hand those back as "Claude <time>: fixed in the database, not live yet"' if bad else ''))
    if opts('--json'): json.dump({'commit': rev, 'items': res}, open(opts('--json')[0], 'w'), indent=1, default=str)
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
