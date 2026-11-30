"""Usage: python3 merge_tags_v2.py [tag/out_<batch>_*.json]  (no files: the 12 Nov full re-tag in work/tag_full/)
Merge the tag-v2.2 re-tag (tagger A = sonnet, checker B = stronger model) into questions.db (owner 12 Nov).
Agreed or small differences -> B's answer. Real disagreements (topic differs, gate differs by 2+ skills, or removed vs not)
-> B's answer provisionally + both answers in work/tag_full/disagreements.json for the owner's Tags review step.
Writes, per part: scheme '2024' rows (is_primary 1 = primary, 0 = also assessed; coverage 'removed' when no dot point),
scheme 'skill' rows (dot_point = skill name, coverage 'required' | 'can_use'), scheme 'note' (removed_reason),
replacing the old '2024', 'free', 'note' rows. 2017 rows are kept."""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import paths  # repo locations (tools/paths.py)
from db_delta import new_id_sql as NEW_ID   # owner 30 Nov (lane plan): import ids stay below the flag lane's reserved range
import json, sqlite3, glob, sys
P = paths.P; W = P + 'work/tag_full/'
db = sqlite3.connect(paths.DBS)
import course_dots   # 23 Nov (Standard): one lookup for every course's dot points (Advanced Y11-/Y12-, Standard S11-/S2-12-)
DP = course_dots.dotpoints()
PRE = {x['skill']: x['requires'] for x in json.load(open(paths.S + 'work/skills/skill_prereqs.json'))}
def clos(sk):
    out = set(sk); st = list(sk)
    while st:
        for r in PRE.get(st.pop(), []):
            if r not in out: out.add(r); st.append(r)
    return out
A, B = {}, {}
FILES = [a for a in sys.argv[1:] if a.endswith('.json')]
if FILES:   # an import batch (16 Nov): one tagger (opus, IMPORT_PLAYBOOK "Models per step"), files = lists of tag-v2.2 outputs
    for f in FILES:
        for x in json.load(open(f)): B[x['part_id']] = x
    A = B
else:       # the 12 Nov full re-tag: tagger A + checker B
    for g in range(1, 13):
        for x in json.load(open(W + f'A_{g}.json')): A[x['part_id']] = x
        for x in json.load(open(W + f'B_{g}.json')): B[x['part_id']] = x
prim = lambda x: next((d['id'] for d in x.get('dot_points') or [] if d.get('role') == 'primary'), None)
rs = lambda x: set(x.get('required_skills') or [])
dis = {}; n = 0
for pid, b in B.items():
    a = A.get(pid, b)
    big = DP.get(prim(a), {}).get('focus_area') != DP.get(prim(b), {}).get('focus_area') or len(clos(rs(a)) ^ clos(rs(b))) >= 2 or bool(a.get('dot_points')) != bool(b.get('dot_points'))
    if big: dis[pid] = dict(A=a, B=b)
    db.execute("delete from tags where part_id=? and scheme in ('2024','free','note','skill')", (pid,))
    ins = lambda *v: db.execute("insert into tags(id,part_id,scheme,focus_area,dot_point,code,year_level,coverage,is_primary,confidence,tag_source,mapping_version,prompt_version) values (" + NEW_ID('tags') + ",?,?,?,?,?,?,?,?,?,?,?,?)", v)
    src = 'checker' if big else ('agreed' if a is b or (prim(a) == prim(b) and clos(rs(a)) == clos(rs(b))) else 'checker')
    for d in b.get('dot_points') or []:
        x = DP.get(d['id'])
        if not x: continue
        yl = x['year_level']; ins(pid, '2024', x['focus_area'], x['text'], d['id'], yl, course_dots.coverage(d['id']), 1 if d.get('role') == 'primary' else 0, b.get('confidence'), src, 'v2', 'tag-v2.2')
    if not b.get('dot_points') and not b.get('lead_in'):
        if b.get('removed_reason') or b.get('topic_2017'):
            ins(pid, '2024', None, None, None, None, 'removed', 1, b.get('confidence'), src, 'v2', 'tag-v2.2')
            ins(pid, 'note', None, (b.get('removed_reason') or '')[:300], b.get('topic_2017') or None, None, None, 0, None, src, None, 'tag-v2.2')
    for s in b.get('required_skills') or []: ins(pid, 'skill', None, s, None, None, 'required', 1, None, src, None, 'tag-v2.2')
    for s in b.get('can_use_skills') or []: ins(pid, 'skill', None, s, None, None, 'can_use', 0, None, src, None, 'tag-v2.2')
    n += 1
db.commit()
if not FILES: json.dump(dis, open(paths.S + W[len(P):] + 'disagreements.json', 'w'), ensure_ascii=False)
print('merged', n, 'parts;', len(dis), 'disagreements for the owner')
