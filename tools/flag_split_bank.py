#!/usr/bin/env python3
"""Split a bank skeleton entry (state/site/data/bank_v1.json) into one entry per part, after the database split (flag run 10 Dec).

Checker 10 Dec on 2024 Baulkham Hills Y11 AT3 Q11 ("Can you make each of these parts a different question"), 2024 Girraween Y11 AT3
Q7(b) ("split this into seperate questions for each part") and 2024 Hornsby Girls Y11 AT1 Q14 ("make these separate question").
The database side (new questions rows, parts moved onto them, the old question deleted) is in the flag run's flag_edits script; this
mirrors it in the skeleton build_bank.py reads. Idempotent: an entry whose question id no longer exists in the database is replaced by
one entry per moved part (looked up in the database), in the same place in the list.
  python3 tools/flag_split_bank.py <old question id> [...]
"""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import paths  # repo locations (tools/paths.py)
import json, sqlite3, sys

def main(ids):
    db = sqlite3.connect(paths.DBS); db.row_factory = sqlite3.Row
    f = paths.S + 'site/data/bank_v1.json'; B = json.load(open(f))
    out, n = [], 0
    for q in B['questions']:
        if q['id'] not in ids or db.execute('select 1 from questions where id=?', (q['id'],)).fetchone():
            out.append(q); continue
        for p in q['parts']:
            r = db.execute('select question_id, latex, marks from parts where id=?', (p['id'],)).fetchone()
            if not r: continue   # a lead-in part the split deleted
            nq = db.execute('select * from questions where id=?', (r['question_id'],)).fetchone()
            e = dict(q); e.update(id=nq['id'], number=nq['number'], stem=None, marks=r['marks'],
                                  parts=[dict(p, label=None, parent=None, latex=r['latex'])],
                                  figures=[x for x in q.get('figures') or [] if x.get('part') == p['id']],
                                  solutions=[], related=[], queues=[])
            out.append(e); n += 1
        print(f'split {q["id"]} ({q["number"]})')
    B['questions'] = out
    json.dump(B, open(f, 'w'))
    print(f'{n} entries written')

if __name__ == '__main__':
    main({int(a) for a in sys.argv[1:]})
