# Flag run 30 Nov 5:00 pm: checker's text/solution flags on the 2024 Standard papers (FLAGS.md step 2). Idempotent: each edit
# checks the old text first (rep / setv), so a second run changes nothing.
import sys, os; sys.path.insert(0, '/home/user/questgen/tools'); import paths
import sqlite3, json
db = sqlite3.connect(paths.DBS)
done = []
def meta_note(sid, note, key='edited_from_original', drop=()):
    m = json.loads(db.execute('select meta_json from solutions where id=?', (sid,)).fetchone()[0] or '{}')
    m[key] = note
    for k in drop: m.pop(k, None)
    db.execute('update solutions set meta_json=? where id=?', (json.dumps(m, ensure_ascii=False), sid)); return m
def rep(table, col, rid, old, new):
    v = db.execute(f'select {col} from {table} where id=?', (rid,)).fetchone()[0] or ''
    if new in v and old not in v: return
    assert v.count(old) == 1, (table, col, rid, old[:60])
    db.execute(f'update {table} set {col}=? where id=?', (v.replace(old, new), rid))
def setv(table, col, rid, old_start, new):
    # whole-value replace: the current value must be the new one already, or start with the expected old text
    v = db.execute(f'select {col} from {table} where id=?', (rid,)).fetchone()[0] or ''
    if v == new: return
    assert v.startswith(old_start if isinstance(old_start, tuple) else (old_start,)), (table, col, rid, v[:60])
    db.execute(f'update {table} set {col}=? where id=?', (new, rid))

# 1. 2024 Abbotsleigh AT4 Std Q24 (8647): "do what you said to add": the verifier said the exact value is 25/160 = 15.6% (about 16%)
#    and the accept range should be about 14-17% (the paper's "accept 13-15%" leaves out the exact value)
setv('solutions', 'latex', 13209, '\\exfigure{5847_q24_s1}\n\nReading from the cumulative percentage line, the percentage for weather or emergency is approximately $15\\%$',
  "\\exfigure{5847_q24_s1}\n\nFrom the bars, the frequencies are $70$, $40$, $25$, $15$ and $10$, a total of $160$.\n"
  "$$\\begin{aligned} \\text{Weather or emergency} &= \\dfrac{15 + 10}{160} \\times 100\\% \\\\ &= 15.625\\% \\\\ &\\approx 16\\% \\end{aligned}$$\n"
  "Reading from the cumulative percentage line instead: it reaches about $84\\%$ after Overslept, so weather and emergency make up about $100\\% - 84\\% = 16\\%$ (accept $14$ to $17\\%$).")
meta_note(13209, 'Checker 30 Nov ("do what you said to add"): the verifier noted that the bars are 70, 40, 25, 15, 10 (total 160), so weather + emergency = 25/160 = 15.6% (about 16%), and that the paper\'s "approximately 15% (accept 13 to 15%)" leaves out the exact value. Added the working from the bars, the answer is now about 16% and the accept range is 14 to 17%.', key='overwritten_from_source')
done.append('Abbotsleigh Q24 16%')

# 2. 2024 Abbotsleigh AT4 Std Q38 (8661): "the top J9 is actually I9": the top-right 9-day activity is I, so the critical path is AFI
rep('solutions', 'latex', 13231, '\\text{critical path} = AFJ', '\\text{critical path} = AFI')
meta_note(13231, 'Checker 30 Nov ("the top J9 is actually I9"): the paper labels both 9-day activities J (the I is hidden under the arrowhead); the stem says ten activities, so the top-right one is I. The critical path A-F-(top 9-day activity) is now written AFI (was AFJ).', key='overwritten_from_source')
done.append('Abbotsleigh Q38b AFI')

# 3. 2024 Abbotsleigh AT4 Std Q39(c) (8662): "make sure hte answer is correct": she switches after month 2 with $149 533.81 owing, so the
#    new loan runs 142 months (table row 142, factor 101.497); the paper used $150 000 over 144 months and ignored the first two months
setv('solutions', 'latex', 13235, 'The monthly rate is\n$$r = \\dfrac{6\\%}{12} = 0.5\\%$$\nThe number of repayments is\n$$n = 12 \\times 12 = 144$$',
  "After two months she owes $A_2 = \\$149\\,533.81$ (part (a)). Her first two repayments of $\\$1000$ included interest of\n"
  "$$767.50 + 766.31 = \\$1533.81$$\n"
  "The new loan is repaid over the rest of the 12 years at $6\\%$ per annum:\n"
  "$$r = \\dfrac{6\\%}{12} = 0.5\\%, \\qquad n = 12 \\times 12 - 2 = 142$$\n"
  "From the table (period $142$, rate $0.5\\%$) the factor is $101.497$, so the monthly repayment is\n"
  "$$x = \\dfrac{149\\,533.81}{101.497} = \\$1473.28 \\text{ (to the nearest cent)}$$\n"
  "$$\\begin{aligned} \\text{Total repaid to the new bank} &= 142 \\times 1473.28 \\\\ &= \\$209\\,205.76 \\\\ \\text{Interest to the new bank} &= 209\\,205.76 - 149\\,533.81 \\\\ &= \\$59\\,671.95 \\end{aligned}$$\n"
  "$$\\begin{aligned} \\text{Total interest} &= 1533.81 + 59\\,671.95 \\\\ &= \\$61\\,205.76 \\end{aligned}$$\n"
  "$$\\therefore\\ \\text{Elena pays } \\$61\\,205.76 \\text{ in interest}$$")
setv('solutions', 'criteria_json', 13235, '[[3, "Correct answer"]',
  json.dumps([[3, "Correct answer"], [2, "Finds the new monthly repayment from the balance $\\$149\\,533.81$ and the factor for $n = 142$, or equivalent merit"],
              [1, "Uses $r = 0.5\\%$ and $n = 142$, or equivalent merit"]], ensure_ascii=False))
meta_note(13235, 'Checker 30 Nov ("make sure hte answer is correct"): the paper\'s answer ($60 782.88) used the full $150 000 over 144 months, ignoring that she switches after two months. She owes $149 533.81 after month 2, so the new loan runs 142 months (the table\'s 142 row, factor 101.497): repayment $1473.28, interest to the new bank $59 671.95, plus $1533.81 interest already paid = $61 205.76. Rubric rows changed to match.', key='overwritten_from_source')
done.append('Abbotsleigh Q39c $61 205.76')

# 4. 2024 Ascham AT4 Std Q33 (8695): the paper says "weights" but the graph is BOYS - HEIGHT FOR AGE, in cm
rep('questions', 'stem_latex', 8695, 'information about the weights of boys', 'information about the heights of boys')
meta_note(13289, 'Checker 30 Nov ("change the question so it refers to heights rather than weight"): the paper said "the weights of boys", but the graph is "Boys - height for age" in cm; the stem now says "the heights of boys". Answers unchanged.', drop=('source_flag',))
done.append('Ascham Q33 heights')

# 5. 2024 Caringbah AT4 Std Q28 (8768): "the credit card statement is not redering": the statement was a raw \begin{array} with no $$
#    around it, so the page showed it as plain text. Now a data table (as the 2024 Blacktown Boys Q32 statement), with the statement
#    period as its caption.
old5 = ("\\begin{framed}\n\nStatement period: 1 October to 31 October\n\n\\begin{array}{lll}\n\n\\textbf{Date} & \\textbf{Details} & \\textbf{Amount (\\$)} \\\\\n\n"
        "\\text{1 October} & \\text{Opening balance} & \\$245.62 \\\\\n\n\\text{21 October} & \\text{Monitor} & \\$699.00 \\\\\n\n"
        "\\text{31 October} & \\text{Interest charged} & *** \\\\\n\n\\text{31 October} & \\text{Closing balance} & ***\n\n\\end{array}\n\n\\end{framed}")
rep('parts', 'latex', 13898, old5, '\\extable{5888_q28_t1}')
rows5 = [["\\text{Date}", "\\text{Details}", "\\text{Amount (\\$)}"],
         ["\\text{1 October}", "\\text{Opening balance}", "\\$245.62"],
         ["\\text{21 October}", "\\text{Monitor}", "\\$699.00"],
         ["\\text{31 October}", "\\text{Interest charged}", "\\text{***}"],
         ["\\text{31 October}", "\\text{Closing balance}", "\\text{***}"]]
db.execute("insert or replace into data_tables(id,owner_table,owner_id,caption,header_rows,label_col,rows_json,source_latex,spans_json) values (?,?,?,?,?,?,?,?,?)",
           ('5888_q28_t1', 'parts', 13898, '\\textbf{Statement period:} 1 October to 31 October', 1, 0, json.dumps(rows5, ensure_ascii=False), None, '[]'))
done.append('Caringbah Q28 statement table')

# 6. 2024 Caringbah AT4 Std Q38(b) (8778): "mention the second case": sin(CXB) = 265/266 gives 85 deg or 95 deg, so 195 deg or 205 deg
setv('solutions', 'latex', 13413, 'Using the area formula $A = \\dfrac{1}{2}ab\\sin C$ in triangle $XCB$:',
  "Using the area formula $A = \\dfrac{1}{2}ab\\sin C$ in triangle $XCB$:\n"
  "$$265 = \\dfrac{1}{2} \\times 19 \\times 28 \\times \\sin\\angle CXB$$\n"
  "$$\\sin\\angle CXB = \\dfrac{265}{\\frac{1}{2} \\times 19 \\times 28}$$\n"
  "$$\\angle CXB \\approx 85^\\circ$$\n"
  "An angle and its supplement have the same sine, so $\\angle CXB$ could also be obtuse:\n"
  "$$\\angle CXB \\approx 180^\\circ - 85^\\circ = 95^\\circ$$\n"
  "Bearing of $C$ from $X$:\n"
  "$$85^\\circ + 110^\\circ = 195^\\circ \\quad \\text{or} \\quad 95^\\circ + 110^\\circ = 205^\\circ$$\n"
  "$$\\therefore\\ \\text{the true bearing of } C \\text{ from } X \\text{ is } 195^\\circ \\text{ or } 205^\\circ$$")
meta_note(13413, 'Checker 30 Nov ("mention the second case"): the paper gave only the acute angle (85 deg, bearing 195 deg). sin(CXB) = 265/266 also gives the obtuse angle 180 - 85 = 95 deg, bearing 205 deg; both cases are now shown.', key='overwritten_from_source')
done.append('Caringbah Q38b both cases')

# 7. 2024 Gosford AT4 Std Q34 (8813): "fix the questions": the paper's typos "at the rate of rate of" and "the solar panel's"
rep('parts', 'latex', 13976, 'uses fuel at the rate of rate of 8.8 L/100 km', 'uses fuel at the rate of 8.8 L/100 km')
rep('parts', 'latex', 13977, "advantage of the solar panel's that she has", 'advantage of the solar panels that she has')
meta_note(13474, 'Checker 30 Nov ("fix the questions"): the paper printed "at the rate of rate of 8.8 L/100 km"; now "at the rate of 8.8 L/100 km".')
meta_note(13475, 'Checker 30 Nov ("fix the questions"): the paper printed "the solar panel\'s that she has"; now "the solar panels that she has".')
done.append('Gosford Q34 typos')

# 8. 2024 Hornsby Girls AT4 Std Q25 (8838): "Fxi the solutions so the answer is correct": AC is the height of triangle DEA on base DE,
#    so its area is 1/2 x 15 x 120 = 900 cm^2 (one third of the flag, 33.3%). The printed 105 deg does not fit AC = 120, EC = 15
#    (angle DEA = 97.1 deg); the paper's 876 cm^2 and 32.4% came from 105 deg. The stem is left as printed.
setv('solutions', 'latex', 13503, 'Use the area formula with $DE=15$, $AE=120.93\\ldots$ and included angle',
  "$AC$ is perpendicular to $BC$, so with base $DE = 15$ cm the height of $\\triangle DEA$ is $AC = 120$ cm.\n"
  "$$\\begin{aligned} A &= \\dfrac{1}{2} \\times 15 \\times 120 \\\\ &= 900 \\text{ cm}^2 \\end{aligned}$$\n"
  "The printed angle does not fit the other measurements. In right-angled $\\triangle AEC$,\n"
  "$$\\tan\\angle AEC = \\dfrac{120}{15}, \\qquad \\angle AEC = 82.87\\ldots^\\circ$$\n"
  "so $\\angle DEA = 180^\\circ - 82.87\\ldots^\\circ = 97.12\\ldots^\\circ$, not $105^\\circ$. With this angle the area formula gives the same answer:\n"
  "$$A = \\dfrac{1}{2} \\times 15 \\times 120.93\\ldots \\times \\sin 97.12\\ldots^\\circ = 900 \\text{ cm}^2$$\n"
  "Using the printed $105^\\circ$ gives $\\dfrac{1}{2} \\times 15 \\times 120.93\\ldots \\times \\sin 105^\\circ \\approx 876 \\text{ cm}^2$.\n"
  "$$\\therefore\\ \\text{Area of } \\triangle DEA = 900 \\text{ cm}^2$$")
setv('solutions', 'criteria_json', 13503, '[[2, "Correct answer"]',
  json.dumps([[2, "Correct answer ($900$ cm$^2$; $876$ cm$^2$ from the printed $105^\\circ$ also accepted)"],
              [1, "Uses base $DE = 15$ with height $AC = 120$, or substitutes correctly into $A=\\dfrac{1}{2}ab\\sin C$, or equivalent merit"]], ensure_ascii=False))
meta_note(13503, 'Checker 30 Nov ("Fxi the solutions so the answer is correct"): the paper used the printed angle DEA = 105 deg and got 876 cm^2, but with AC = 120 and EC = 15 the angle is really 97.1 deg. The true area is 1/2 x 15 x 120 = 900 cm^2. 876 is still accepted in the rubric because the question prints 105 deg; the stem is unchanged.', key='overwritten_from_source')
setv('solutions', 'latex', 13504, 'The area of the banner is the area of the right-angled $\\triangle ABC$.',
  "The area of the banner is the area of the right-angled $\\triangle ABC$.\n"
  "$$\\begin{aligned} \\text{Percentage} &= \\dfrac{900}{\\frac{1}{2}\\times 120\\times 45}\\times 100 \\\\ &= \\dfrac{900}{2700}\\times 100 \\\\ &= 33.3\\% \\text{ (1 d.p.)} \\end{aligned}$$\n"
  "(The three sections have equal bases of $15$ cm and the same height $AC$, so each is one third of the flag.)\n"
  "$$\\therefore\\ \\text{Percentage} = 33.3\\%$$")
setv('solutions', 'criteria_json', 13504, '[[1, "Correct answer', json.dumps([[1, "Correct answer ($33.3\\%$; $32.4\\%$ from the printed $105^\\circ$ also accepted)"]], ensure_ascii=False))
meta_note(13504, 'Checker 30 Nov ("Fxi the solutions so the answer is correct"): the paper\'s 32.4% came from the 876 cm^2 found with the printed 105 deg; with the true area 900 cm^2 the answer is 900/2700 = 33.3%. 32.4% is still accepted in the rubric.', key='overwritten_from_source')
done.append('Hornsby Q25 900 cm^2, 33.3%')

# 9. 2024 Hornsby Girls AT4 Std Q27 (8840): "Fix hte answer so that it is correct": NOT CHANGED. 90 deg, sqrt(149) = 12.2 km and 330 deg
#    all check out under the paper's method; the only fault is that the data do not fit "Brian's house is due east of Ali's"
#    (AS:BS would have to be 1:sqrt 3). Which answer to change needs the checker / owner to say.

# 10. 2024 Hunters Hill AT4 Std Q33 (8882): "Fix the solutions": (a) and (b) had no working; (c) gave only AD, but extending CE by 10
#     also raises the maximum flow to 60 (checked by a max-flow computation of every corridor)
setv('solutions', 'latex', 13558, '$$70$$',
  "The dashed cut crosses $BF$, $EH$, $EG$ and $DG$, which all flow from the source side to the sink side. It also crosses $FE$, which flows from the sink side back to the source side, so $FE$ is not counted.\n"
  "$$\\begin{aligned} \\text{Capacity} &= 10 + 20 + 20 + 20 \\\\ &= 70 \\end{aligned}$$")
setv('solutions', 'latex', 13559, 'The minimum cut is equal to the maximum flow, which is $50$.',
  "The minimum cut passes through $AB$, $CE$ and $AD$:\n"
  "$$\\begin{aligned} \\text{Capacity} &= 20 + 20 + 10 \\\\ &= 50 \\end{aligned}$$\n"
  "The maximum flow of a network equals the capacity of its minimum cut, so the maximum flow is $50$.")
setv('solutions', 'latex', 13560, ('Extend corridor $AD$.', 'Either of two corridors works.'),
  "Either of two corridors works. Each is in the minimum cut, and increasing it by $10$ raises the maximum flow from $50$ to $60$:\n\n"
  "\\begin{itemize}\n\\item Extend $AD$ from $10$ to $20$: then $A$ sends $20$, $20$, $20$ along $AB$, $AC$, $AD$, and $D$ sends $10$ along $DE$ and $10$ along $DG$.\n"
  "\\item Extend $CE$ from $20$ to $30$: then $A$ sends $20$, $30$, $10$ along $AB$, $AC$, $AD$, and $C$ sends $30$ along $CE$.\n\\end{itemize}\n\n"
  "In both cases $B$ sends $10$ along $BF$ and $10$ along $BE$, $E$ sends $20$ along $EH$ and $20$ along $EG$, $G$ sends $30$ along $GH$, and $F$ sends $10$ along $FH$, so $60$ reaches $T$. "
  "A larger increase does not help, because $SA$ and $HT$ carry at most $60$.\n\n"
  "$$\\therefore\\ \\text{extend } AD \\text{ or } CE \\text{, by } 10$$")
setv('solutions', 'criteria_json', 13560, '[[2, "Correct edge and change in flow"]',
  json.dumps([[2, "Correct edge ($AD$ or $CE$) and change in flow"], [1, "One of the above, or equivalent merit"]], ensure_ascii=False))
meta_note(13558, 'Checker 30 Nov ("Fix the solutions"): the paper gave only "70"; the edges the cut crosses are now listed and added.', key='overwritten_from_source')
meta_note(13559, 'Checker 30 Nov ("Fix the solutions"): the capacity of the minimum cut (20 + 20 + 10 = 50) is now shown with the max-flow min-cut reason.', key='overwritten_from_source')
meta_note(13560, 'Checker 30 Nov ("Fix the solutions"): the paper gave only "AD, by 10". Extending CE by 10 also raises the maximum flow from 50 to 60 (checked by computing the maximum flow with each corridor increased), so both are given, each with a flow that reaches 60. Rubric accepts either.', key='overwritten_from_source')
done.append('Hunters Hill Q33 working + CE')

db.commit(); print('\n'.join(done))
