# Flag run 30 Nov 3:50 pm: checker's text flags (FLAGS.md step 2). Idempotent-ish: each edit checks the old text first.
import sys, os; sys.path.insert(0, '/home/user/questgen/tools'); import paths
import sqlite3, json
db = sqlite3.connect(paths.DBS)
done = []
def meta_note(sid, note, key='edited_from_original'):
    m = json.loads(db.execute('select meta_json from solutions where id=?', (sid,)).fetchone()[0] or '{}')
    m[key] = note; db.execute('update solutions set meta_json=? where id=?', (json.dumps(m, ensure_ascii=False), sid)); return m
def rep(table, col, rid, old, new):
    v = db.execute(f'select {col} from {table} where id=?', (rid,)).fetchone()[0] or ''
    if new in v and old not in v: return
    assert v.count(old) == 1, (table, col, rid, old[:60])
    db.execute(f'update {table} set {col}=? where id=?', (v.replace(old, new), rid))
def sol(pid=None, qid=None):
    return db.execute('select id from solutions where ' + ('part_id=?' if pid else 'question_id=?'), (pid or qid,)).fetchall()

# 1. 2025 Hunters Hill Q8 (8388): answer B (r = -0.87 is strong negative with some scatter; C is a perfect line, r = -1)
db.execute("update mcq_options set is_correct=(label='B'), key_source='corrected' where question_id=8388")
s = sol(qid=8388)[0][0] if sol(qid=8388) else db.execute('select id from solutions where part_id=13308').fetchone()[0]
db.execute('update solutions set latex=? where id=?', (
  "A correlation coefficient from $-0.75$ to $-0.99$ is a strong negative correlation, so the points lie close to a straight line that slopes down, with some scatter.\n\n"
  "Option C has every point exactly on a line, which is a perfect negative correlation ($r=-1$). Option B shows a strong negative relationship with some scatter, which fits $r=-0.87$.\n\nThis is option B.", s))
meta_note(s, 'Checker 30 Nov ("make the answer to be b"): the paper keyed option C, whose points all lie on one straight line (r = -1); r = -0.87 is strong negative with some scatter, which is option B. Key changed to B.')
done.append('HH Q8 key B')

# 2. (REVERTED in v379: the checker approved Q13 as printed at 3:56 pm) 2025 Hunters Hill Q13 (8393): the paper asks the bearing of O from Barry (310 deg, not an option) but keys 130 deg, the bearing of Barry from O
rep('parts', 'latex', 13313, 'What is the bearing of $O$ from Barry?', 'What is the bearing of Barry from $O$?')
s = db.execute('select id from solutions where part_id=13313 or question_id=8393').fetchone()[0]
rep('solutions', 'latex', s, 'The bearing of $O$ from Barry is $130^\\circ$.', 'Triangle $OAB$ is isosceles ($OA=OB=2$ km) with $\\angle OAB=50^\\circ$ (alternate angles with the north line at $O$), so $\\angle OBA=50^\\circ$ and $\\angle AOB=80^\\circ$.\n\nThe bearing of Barry from $O$ is $50^\\circ+80^\\circ=130^\\circ$.')
meta_note(s, 'Checker 30 Nov ("make it so that the answer is correct"): the paper asked "What is the bearing of O from Barry?", which is 310 degrees (not an option), but keyed 130 degrees, the bearing of Barry from O. Reworded to "What is the bearing of Barry from O?"; answer B (130 degrees) unchanged.')
done.append('HH Q13 reworded')

# 3. Hunters Hill marks totals = sum of the parts (checker: Q21 4, Q24 5, Q35 5, Q36 3)
for qid, m in ((8401, 4), (8404, 5), (8415, 5), (8416, 3)):
    s_ = sum(r[0] or 0 for r in db.execute('select marks from parts where question_id=?', (qid,)))
    assert s_ == m, (qid, s_, m)
    rn = db.execute('select review_note from questions where id=?', (qid,)).fetchone()[0]
    db.execute('update questions set marks_total=?, review_note=? where id=?', (m, None if rn and 'MARKS_MISMATCH' in rn else rn, qid))
done.append('HH Q21/24/35/36 marks 4/5/5/3')

# 4. 2025 Killara Q14 (8433): the three "where" definitions centred (display block, as printed)
old = "where $N$ is the number of standard drinks consumed\n\n$H$ is the number of hours drinking\n\n$M$ is the person’s weight in kilograms"
new = "where\n\n$$\\begin{aligned} N &\\text{ is the number of standard drinks consumed} \\\\ H &\\text{ is the number of hours drinking} \\\\ M &\\text{ is the person’s weight in kilograms} \\end{aligned}$$"
rep('parts', 'latex', 13381, old, new)
done.append('Killara Q14 centred')

# 5. 2025 Killara Q33 (8452): stem said $12 per person but I = 10x
rep('questions', 'stem_latex', 8452, 'The centre charges \\$12 per person.', 'The centre charges \\$10 per person.')
meta_note(12881, 'Checker 30 Nov ("fix the part where it says they charge 12 dollars per person into 10 dollars per person"): the paper said "$12 per person" but gave I = 10x; now "$10 per person". Answers unchanged.')
done.append('Killara Q33 $10')

# 6. 2025 Killara Q40 (8459): total 736.37... -> 736 cm^3 (paper wrote 736.… and then 737)
rep('solutions', 'latex', 12895, '&= 736 \\cdot \\ldots \\\\ &\\approx 737 \\text{ cm}^3', '&= 736.3737\\ldots \\\\ &\\approx 736 \\text{ cm}^3')
rep('solutions', 'latex', 12895, '- 3.2095 \\\\', '- 3.2095\\ldots \\\\')
m = meta_note(12895, 'Checker 30 Nov ("keep the unseen digits and the final answer should be 736"): the paper wrote the total as "736.…" and the answer as 737 cm^3; 215.984… + 523.598… − 3.209… = 736.373…, so the digits are shown and the answer is 736 cm^3.')
m.pop('source_flag', None); db.execute('update solutions set meta_json=? where id=12895', (json.dumps(m, ensure_ascii=False),))
done.append('Killara Q40 736')

# 7. 2025 Riverview Q11 (8470): reworded so the keyed 560 is correct
rep('parts', 'latex', 13432, 'The estimated population of seals in 2023 was $12\\%$ less than the estimated population for 2020.', 'The estimated population of seals in 2020 was $12\\%$ more than the estimated population for 2023.')
db.execute('update solutions set latex=? where id=13116', (
  "Use the capture-recapture method. The proportion tagged in the second sample equals the proportion tagged in the whole population $P_{2023}$:\n"
  "$$\\begin{aligned} \\dfrac{30}{200} &= \\dfrac{75}{P_{2023}} \\\\ P_{2023} &= \\dfrac{75\\times 200}{30} \\\\ &= 500 \\end{aligned}$$\n"
  "The 2020 population is $12\\%$ more than the 2023 population, so it is $112\\%$ of it:\n"
  "$$\\begin{aligned} P_{2020} &= 500\\times 1.12 \\\\ &= 560 \\end{aligned}$$\n"
  "$$\\therefore\\ \\text{the estimated population for 2020 was } 560$$\n\nThis is option B.",))
m = meta_note(13116, 'Checker 30 Nov ("fix so that the answer is correct"): the paper said the 2023 estimate was "12% less than" the 2020 one, which gives 500 / 0.88 = 568 (not an option), but keyed 560 = 500 x 1.12. Reworded to "the 2020 estimate was 12% more than the 2023 one"; answer B (560) unchanged.')
for k in ('generated_note', 'confidence'): m.pop(k, None)
db.execute('update solutions set meta_json=? where id=13116', (json.dumps(m, ensure_ascii=False),))
done.append('Riverview Q11 reworded')

# 8. 2025 Riverview Q33(b) (8492): marking criteria said 240 L/min; the answer is 230 L/min
rep('solutions', 'criteria_json', 12930, 'calculation for $240$ L/min', 'calculation for $230$ L/min')
rep('solutions', 'marks_breakdown', 12930, 'calculation for 240 L/min', 'calculation for 230 L/min')
m = meta_note(12930, 'Checker 30 Nov ("fix the marks in part b"): the 1-mark criterion referred to a calculation for 240 L/min; the maximum flow is 230 L/min, so it now says 230 L/min.')
m.pop('source_flag', None); db.execute('update solutions set meta_json=? where id=12930', (json.dumps(m, ensure_ascii=False),))
done.append('Riverview Q33b criteria 230')

db.commit(); print('\n'.join(done))

# 9. 2021 William Clarke AT4 D6 (7329): the four graphs become the answer choices (checker: "the whole diagram highlighted like the other
#    questions"). 3300_qD6_1 (was all four panels) is now panel A; 3300_qD6_2.._4 are B..D; 3300_qD6_s1 is panel D with its intercepts.
db = sqlite3.connect(paths.DBS)
W = [82, 142, 480, 470]; fr = {1: [0.0644, 0.0094, 0.4678, 0.4737], 2: [0.5744, 0.0094, 0.9778, 0.4737], 3: [0.0656, 0.5142, 0.4689, 0.9784], 4: [0.5767, 0.5142, 0.9800, 0.9784]}
bb = lambda f: json.dumps([round(W[0] + f[0]*(W[2]-W[0])), round(W[1] + f[1]*(W[3]-W[1])), round(W[0] + f[2]*(W[2]-W[0])), round(W[1] + f[3]*(W[3]-W[1]))])
for i, L in zip((1, 2, 3, 4), 'ABCD'):
    png = f'figures/3300_qD6_{i}.png'; cap = f'option {L}: two straight lines on a number plane'
    if db.execute('select 1 from figures where png_path=?', (png,)).fetchone():
        db.execute('update figures set bbox=?, caption=? where png_path=?', (bb(fr[i]), cap, png))
    else:
        db.execute("insert into figures(question_id,page,bbox,png_path,tikz_path,caption,redraw_status,redraw_class) values (7329,28,?,?,?,?,'ok','graph')",
                   (bb(fr[i]), png, f'tikz/tex/3300_qD6_{i}.tex', cap))
    db.execute("update mcq_options set latex='', figure_key=? where question_id=7329 and label=?", (f'3300_qD6_{i}', L))
db.execute("update figures set bbox=?, caption='solution sketch: option D with the y-intercepts 6 and -5 marked' where png_path='figures/3300_qD6_s1.png'", (bb(fr[4]),))
db.execute("update questions set options_layout='graph' where id=7329")
rep('parts', 'latex', 11644, 'Which diagram did she draw?\n\n\\exfigure{3300_qD6_1}', 'Which diagram did she draw?')
db.commit(); print('WC D6 graphs as options')
