"""Merge TikZ redraw results of an import batch into the bank (import batches, 11 Nov 2026).
Usage: python3 apply_diagrams.py tikz/result_b1_*.json [work/b1/gen2026_out_*.json]
- appends/replaces entries in tikz/all_results.json and site/project/diagram_results.json
- regenerates site/project/tikz_sources.json whole from state/tikz (tools/tikz_sources.py; it used to patch bodies only and went stale)
- updates the figures row (adds one for a solution figure that has none); tables -> data_tables 'Tf<figure id>'
Same field rules as the 11 Nov one-off ui_v2_data.py section 3 (archive/tools_unused_1121/), but only for the given ids (never re-parses other data)."""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import paths  # repo locations (tools/paths.py)
from db_delta import new_id_sql as NEW_ID   # owner 30 Nov (lane plan): import ids stay below the flag lane's reserved range
import json, sys, os, sqlite3, re
P = paths.P
db = sqlite3.connect(paths.DBS)
allr = json.load(open(paths.S + 'tikz/all_results.json')); byid = {r['id']: i for i, r in enumerate(allr)}
dres = json.load(open(P + 'site/project/diagram_results.json')); dby = {r['id']: i for i, r in enumerate(dres)}
n = nt = miss = 0
recrop = {x['id'] for x in json.load(open(paths.S + 'work/crop_fixes.json'))} if os.path.exists(paths.S + 'work/crop_fixes.json') else set()
for f in sys.argv[1:]:
    d = json.load(open(f))
    for r in d.get('results') or d.get('figures') or []:
        k = r['id']
        # re-cropped since: only the redraw made from the new crop counts. Batch 9 (18 Nov): post_load widens crops BEFORE the diagrams
        # step, so a listed crop older than the result file was the one drawn from; 3 good Ascham redraws were silently dropped before this
        cp = P + f'figures/{k}.png'
        if k in recrop and 'fix' not in os.path.basename(f) and (not os.path.exists(cp) or os.path.getmtime(cp) > os.path.getmtime(f)):
            print('skipped (crop re-cut after this redraw):', k); continue
        rec = dict(id=k, **{x: r.get(x) for x in ('class', 'status', 'rounds', 'notes', 'table')}, version=1, overlay=r.get('overlay'))
        if k in byid: allr[byid[k]] = rec
        else: byid[k] = len(allr); allr.append(rec)
        if k in dby: dres[dby[k]] = rec
        else: dby[k] = len(dres); dres.append(rec)
        tex = paths.S + f'tikz/tex/{k}.tex'
        png = f'figures/{k}.png'
        row = db.execute('select id from figures where png_path=?', (png,)).fetchone()
        if not row:
            m = re.match(r'(\d+)_q([^_]+)_s\d+$', k)
            q = db.execute('select id from questions where document_id=? and number=?', (int(m.group(1)), m.group(2))).fetchone() if m else None
            if not q: print('no question for', k); miss += 1; continue
            row = (db.execute('insert into figures(id,question_id,page,bbox,png_path,caption) values (' + NEW_ID('figures') + ',?,?,?,?,?)', (q[0], 0, '[]', png, 'solution diagram (drawn by Claude)')).lastrowid,)
        fid = row[0]; tid = None
        if r['status'] == 'table' and r.get('table'):
            tb = r['table']; tid = 'Tf' + str(fid); nt += 1
            db.execute('insert or replace into data_tables(id, owner_table, owner_id, caption, header_rows, label_col, rows_json, source_latex, spans_json) values (?,?,?,?,?,?,?,?,?)',
                       (tid, 'figures', fid, tb.get('caption'), tb.get('header_rows', 0), tb.get('label_col', 0), json.dumps(tb['rows'], ensure_ascii=False), None, json.dumps(tb.get('spans') or [])))
        db.execute('update figures set tikz_path=?, redraw_status=?, redraw_class=?, redraw_notes=?, redraw_table_id=? where id=?',
                   (f'tikz/tex/{k}.tex' if r['status'] in ('ok', 'approx') else None, r['status'], r.get('class'), r.get('notes'), tid, fid))
        n += 1
db.commit()
json.dump(allr, open(paths.S + 'tikz/all_results.json', 'w'), indent=1)
json.dump(dres, open(P + 'site/project/diagram_results.json', 'w'), indent=1)
import subprocess; subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tikz_sources.py')], check=True)
print('applied', n, 'tables', nt, 'unmatched', miss)
