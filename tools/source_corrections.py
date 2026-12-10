"""Owner decision 11 Nov: errors in source marking guidelines are corrected, with a note.
Each correction: (solution id, [(old, new) in latex], [(old,new) in criteria text], note). Original kept in meta.source_original.
Duplicate copies with identical source text get the same correction."""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import paths  # repo locations (tools/paths.py)
from db_delta import new_id_sql as NEW_ID   # owner 30 Nov (lane plan): import ids stay below the flag lane's reserved range
import sqlite3, json, re, sys
db = sqlite3.connect(paths.DBS)
C = [
 (25, [(r'\dfrac{1+\cos}{\sin x}', r'\dfrac{1+\cos x}{\sin x}')], [], r'integrand was missing the $x$ after $\cos$'),
 (49, [(r'\int_e^{e^2}\dfrac{1-x}{x\ln x}', r'\int_e^{e^2}\dfrac{1-\ln x}{x\ln x}')], [], r'integrand in the evaluation line read $\dfrac{1-x}{x\ln x}$'),
 (60, [], [('$E(X)=2.8$', '$E(X)=2.08$')], 'the 2-mark criterion said $E(X)=2.8$'),
 (61, [], [('size 5 and size 8', 'size 5 and size 10')], 'the 1-mark criterion said sizes 5 and 8'),
 (67, [(r'2\times 91.181\times 68.335\times\cos', r'2\times 91.181\times 95.800\times\cos')], [], r'the cosine-rule line used $68.335$ in place of $95.800$'),
 (77, [(r'S'"'"r'(2) &= |-10010\ln 3\times 3^{-0.182\times 2}| \\ &= -7372.3576\ldots \\ &\approx 7372', r'S'"'"r'(2) &= -10010\ln 3\times 3^{-0.182\times 2} \\ &= -7372.3576\ldots \\ \text{speed} &= |S'"'"r'(2)| \approx 7372')], [], 'an absolute value was set equal to a negative number'),
 (80, [(r'first term $a=H$ and common ratio', r'first term $a=\dfrac{qH}{100}$ (the first rebound) and common ratio'),
       (r'h_2 &= H\times\left(\dfrac{q}{100}\right)^2', r'h_2 &= \dfrac{qH}{100}\times\dfrac{q}{100}')], [], r'the first term was given as $H$, which would make $h_2=\dfrac{qH}{100}$'),
 (84, [], [('surface area of tent', 'area of the cross-section of the tent')], 'the 1-mark criterion said "surface area"; the working finds the cross-sectional area'),
 (88, [(r'\,dx=\ln x+c', r'\,dx=\ln|f(x)|+c')], [], r'the standard result was written $\ln x+c$'),
 (94, [(r'r &= 5.6\ldots \quad', r'r &= 5.686\ldots \quad'), (r'$$P=6\times5.6\ldots=34.11$$', r'$$P=6\times5.686\ldots=34.11\ldots\approx 34\text{ cm}$$')], [], r'$r$ was shown as $5.6\ldots$ and the final rounding to the nearest centimetre was missing'),
 (102, [(r'&= 0.9772-0.843 \\', r'&= 0.9772-0.8413 \\'), (r'$$\therefore\ (0.1587-0.0228)\times26\times10^6$$', r'$$\therefore\ (0.1587-0.0228)\times26\times10^6\approx3.53\times10^6$$')], [], r'$0.8413$ was written $0.843$, and Method 3 had no final value'),
 (104, [('0.615,\\ 2.5262', '0.615,\\ 2.526')], [], 'the second solution was given to 4 decimal places ($2.5262$)'),
 (122, [(r'= -(e+1)^3x+(e+1)^2 \\', r'= -(e+1)^3x+(e+1)^3 \\')], [], r'one line ended $+(e+1)^2$ instead of $+(e+1)^3$'),
 (127, [(r'\displaystyle\lim_{x\to\infty}\int_0^x e^{-\frac12x}\,dx', r'\displaystyle\int_0^x e^{-\frac12t}\,dt'), (r'-2\left(1-e^{-\frac12x}\right), & 0', r'2\left(1-e^{-\frac12x}\right), & 0')], [], r'the middle piece of $F(x)$ had a wrong minus sign, and a spurious limit stood in front of the integral'),
 (128, [(r'-2\left(1-e^{-\frac{x}{2}}\right) &= \dfrac12', r'2\left(1-e^{-\frac{x}{2}}\right) &= \dfrac12')], [], 'the sign error from part (b) was carried into this line'),
 (145, [(r'These are $20^{\text{th}}$ Feb and $4^{\text{th}}$ Oct.', r'These are $20^{\text{th}}$ Feb and $5^{\text{th}}$ Oct.')], [], r'$t=10.1474$ was called 4th Oct but the answer used 5th Oct'),
 (350, [(r'\dfrac{50^2 + 58^2 - 97^2}{2(50)(58)}\ldots$$', r'\dfrac{50^2 + 58^2 - 97^2}{2(50)(58)}=-0.611\ldots$$' + '\n' + r'$$\angle MTC \approx 127.7^\circ,\qquad 247^\circ - 127.7^\circ \approx 119^\circ\text{T}$$')], [], 'Method 2 stopped part-way in the source; completed'),
 (392, [(r'\dfrac{1000}{9990}', r'\dfrac{1000}{999}'), (r'\dfrac{109}{33300}', r'\dfrac{109}{3330}')], [], r'two intermediate steps read $\dfrac{1000}{9990}$ and $\dfrac{109}{33300}$'),
 (395, [('$$12, 9, 6.75, 5.0625, \\ldots$$', '$$12, 9.6, 7.68, 6.144, \\ldots$$')], [], r'the listed terms used ratio $\dfrac34$ instead of $\dfrac45$'),
]
A = re.compile(r'(?<![A-Za-z\\])a(?![A-Za-z])')
def apply(sid, lat, crit, note, extra=None):
    l0, c0, m0 = db.execute('select latex, criteria_json, meta_json from solutions where id=?', (sid,)).fetchone()
    l, c = l0, json.loads(c0 or '[]')
    # re-runs (10 Dec): a solution corrected in an earlier block and edited since (a flag fix rewrote meta without "corrected", e.g. 15424)
    # no longer holds the old text; skip it rather than stop every later block. A first-time fix still asserts below.
    if 'source_original' in json.loads(m0 or '{}') and any(o not in l for o, n in lat):
        print('  skip', sid, '(already corrected and edited since)'); return
    for o, n in lat:
        assert o in l, (sid, o); l = l.replace(o, n)
    for o, n in crit:
        hit = False
        for row in c:
            if o in row[1]: row[1] = row[1].replace(o, n); hit = True
        assert hit, (sid, o)
    if extra: l, c = extra(l, c)
    m = json.loads(m0 or '{}'); m.setdefault('source_original', {'latex': l0, 'criteria': json.loads(c0 or '[]')})
    m.pop('source_flag', None); m['corrected'] = 'Corrected from source: ' + note + '.'
    db.execute('update solutions set latex=?, criteria_json=?, meta_json=? where id=?', (l, json.dumps(c, ensure_ascii=False), json.dumps(m, ensure_ascii=False), sid))
    # identical copies (duplicate papers)
    for sid2, in db.execute('select id from solutions where latex=? and id!=?', (l0, sid)).fetchall():
        print('  also duplicate solution', sid2); db.execute('update solutions set latex=?, criteria_json=?, meta_json=? where id=?', (l, json.dumps(c, ensure_ascii=False), json.dumps(m, ensure_ascii=False), sid2))
# Batch 8 (17 Nov, found by the API verifier, VERIFY_SPEC): working lines that contradict the source's own final answer
C += [
 (3503, [(r'D_{\text{Moon}} &= \dfrac{2}{1-0.95}-2', r'D_{\text{Moon}} &= \dfrac{2\times2}{1-0.95}-2'), (r'D_{\text{Earth}} &= \dfrac{2}{1-0.5}-2', r'D_{\text{Earth}} &= \dfrac{2\times2}{1-0.5}-2')], [],
  r'each limiting-sum line was missing the factor 2 (up and down): $\dfrac{2}{1-0.95}-2=38$, not $78$; the final answer $72$ m was right'),
 (3627, [(r'\ln\left(1-e^{2x}\right)+C', r'\ln\left|1-e^{2x}\right|+C')], [], r'the primitive needs an absolute value: $1-e^{2x}<0$ for $x>0$'),
 (3628, [(r'From the graph, the line passes through $(0,0)$ and has gradient', r'From the graph, the line passes through $(4,0)$ and $(0,-2)$, so it has gradient')], [],
  r'the working said the line passes through $(0,0)$; the graph shows $(4,0)$ and $(0,-2)$'),
]
TWINS = {60: 407, 61: 408, 67: 414, 77: 424, 84: 431, 88: 435}  # same question in a second copy of the paper
for sid, lat, crit, note in list(C) + [(TWINS[x[0]],) + tuple(x[1:]) for x in C if x[0] in TWINS]:
    if db.execute("select 1 from solutions where id=? and meta_json like '%\"corrected\"%'", (sid,)).fetchone(): continue
    apply(sid, lat, crit, note)
# 133: stem names the radius r, part (a) and the solution use R -> stem corrected to R
if db.execute("select 1 from questions where id=99 and stem_latex like '%radius $r$%'").fetchone():
    db.execute("update questions set stem_latex=replace(stem_latex,'radius $r$','radius $R$') where id=99")
    apply(133, [], [], 'the question named the radius $r$ but part (a) and this working use $R$; the question now says $R$')
# 372: question defines OA = d, source solution used a throughout
if db.execute("select 1 from solutions where id=372 and meta_json not like '%\"corrected\"%'").fetchone():
    apply(372, [], [], 'the question calls the distance $OA$ $d$, but the source solution used $a$; changed to $d$ throughout',
          extra=lambda l, c: (A.sub('d', l), [[m, A.sub('d', t)] for m, t in c]))
# 394: no criteria in the source
if db.execute("select 1 from solutions where id=394 and meta_json not like '%\"corrected\"%'").fetchone():
    l0, c0, m0 = db.execute('select latex, criteria_json, meta_json from solutions where id=394').fetchone()
    m = json.loads(m0 or '{}'); m.pop('source_flag', None); m['corrected'] = 'The source had no marking criteria; these were written by Claude.'
    crit = [[2, 'Correct answer'], [1, r'Uses $|r|<1$ with $r=\dfrac{x-2}{2}$, or equivalent merit']]
    db.execute('update solutions set criteria_json=?, meta_json=? where id=394', (json.dumps(crit), json.dumps(m)))
# 312(b): 'minut' is cut off in the source too
db.execute("update parts set latex=replace(latex,'cubic metres/minut\n','cubic metres/minute.\n') where id=488")
# Batch 8 (17 Nov), 2023 Knox AT4 Q14(d) (QID 2522): the answer 2 holds only for x >= 1 and the paper gives no domain (API verifier).
# Smallest edit so the question has one answer (owner 12 Nov on flawed questions: "fix it"); goes to Check as edited_from_original.
if db.execute("select 1 from parts where id=4105 and latex not like '%x \\ge 1%'").fetchone():
    db.execute(r"update parts set latex=replace(latex, 'Simplify $\sqrt{x^2+2x+1}-\sqrt{x^2-2x+1}$.', 'Simplify $\sqrt{x^2+2x+1}-\sqrt{x^2-2x+1}$ for $x \ge 1$.') where id=4105")
    m = json.loads(db.execute('select meta_json from solutions where id=3499').fetchone()[0] or '{}')
    m['edited_from_original'] = r'The paper printed "Simplify $\sqrt{x^2+2x+1}-\sqrt{x^2-2x+1}$." with no domain; the answer $2$ needs $x\ge1$ (it is $2x$ for $-1\le x\le1$ and $-2$ for $x\le-1$), so "for $x \ge 1$" was added.'
    db.execute('update solutions set meta_json=? where id=3499', (json.dumps(m, ensure_ascii=False),))
# Batch 8 (17 Nov): formatter flags on slips in the source that the stored solution already fixes, with the independent checker
# agreeing on the answer, are not owner calls (owner 12 Nov: "if you are certain the source is wrong and your maths is right, just
# overwrite it"): the flag becomes overwritten_from_source. Notes that only say the source is consistent go to format_note (SOLUTION_SPEC).
B8_OVERWRITTEN = {3439: None, 3459: None, 3506: None, 3550: None, 3470: None, 3571: None, 3503: 'corrected', 3627: 'corrected', 3628: 'corrected'}
B8_NOTE_ONLY = (3488, 3572)
for sid in list(B8_OVERWRITTEN) + list(B8_NOTE_ONLY):
    r = db.execute('select meta_json from solutions where id=?', (sid,)).fetchone()
    if not r: continue
    m = json.loads(r[0] or '{}')
    if m.get('overwritten_from_source') or m.get('b8_flag_settled'): continue
    if sid in B8_OVERWRITTEN:
        m['overwritten_from_source'] = (m.get(B8_OVERWRITTEN[sid]) if B8_OVERWRITTEN[sid] else m.pop('source_flag', None)) or ''
    else:
        m['format_note'] = ((m.get('format_note') or '') + ' Source check: ' + (m.pop('source_flag', None) or '')).strip()
    m['b8_flag_settled'] = True
    db.execute('update solutions set meta_json=? where id=?', (json.dumps(m, ensure_ascii=False), sid))
# Batch 9 (18 Nov, API verifier, VERIFY_SPEC): mistakes copied from the schools' solutions; owner 12 Nov: "if you are certain the source
# is wrong and your maths is right, just overwrite it". Mark mismatches between a paper and its guideline (2637(b), 2765(b), 2766(b) and
# 570 Q23) are left for the checker: they are a call on the paper, not maths.
C9 = [
 (3716, [(r'&=12.004384\ldots', r'&=12.004834\ldots')], [], r'the intermediate value read $12.004384\ldots$; the bracket sum is $12.004834\ldots$ (the answer $12.0$ was right)'),
 (3676, [(r'The monthly amount $M$ must satisfy $65.6316M=17\,176$.', r'The monthly amount $M$ must satisfy $65.6316M=17\,176.18$.'),
         (r'M&=\dfrac{17\,176}{65.6316} \\ &\approx 261.70320394 \\ &\approx \$261.71', r'M&=\dfrac{17\,176.18}{65.6316} \\ &\approx 261.70595 \\ &\approx \$261.71')], [],
  r'the working divided $17\,176$ (giving $261.7032\ldots$, which rounds to $\$261.70$); Julia\'s full amount $17\,176.18$ gives $261.706\ldots\approx\$261.71$'),
 (3888, [(r'\sin x &= \dfrac{-1 \pm \sqrt{5}}{2} \end{aligned}$$' + '\nHence', r'\sin x &= \dfrac{-1 \pm \sqrt{5}}{2} \end{aligned}$$' + '\n' + r'$\dfrac{-1-\sqrt{5}}{2}<-1$ has no solution, so $\sin x=\dfrac{\sqrt{5}-1}{2}$.' + '\n\nHence'),
         (r'points of inflexion at about $(0.7, 1.9)$ and $(2.5, 1.8)$.', r'points of inflexion at about $(0.7, 1.9)$ and $(2.5, 1.9)$ (both have $y=e^{\sin x}=e^{0.618\ldots}\approx1.86$).')], [],
  r'the second point read $(2.5, 1.8)$; both points have $y=e^{0.618\ldots}\approx1.86$, and the root $\dfrac{-1-\sqrt5}{2}$ is now rejected'),
 (3905, [(r'so they would be advertising to the smallest share of the profit.' + '\n\nOne of these two reasons is sufficient.',
          r'so they would be advertising to the smallest share of the profit.' + '\n\nOr: fish and birds are the smallest percentages of customers, so the store may be trying to grow those parts of the business.' + '\n\nOne of these two reasons is sufficient.')], [],
  r'the solution said "one of these two reasons" but gave only one; the guideline\'s second reason is added'),
 (3648, [(r'So $x+\pi$ becomes $\dfrac{x+\pi}{3}$.', r'Then $x$ is replaced by $\dfrac{x}{3}$ in $\ln(x+\pi)$, so $x+\pi$ becomes $\dfrac{x}{3}+\pi$.'),
         (r'$$y=\ln\left(\dfrac{x+\pi}{3}\right)$$' + '\nThis is option D.', r'$$y=\ln\left(\dfrac{x}{3}+\pi\right)$$' + '\n' + r'This is option A. (Option D, $\ln\left(\dfrac{x+\pi}{3}\right)$, is the result of dilating first and then translating.)')], [],
  r'the key was D; translating left by $\pi$ then dilating horizontally by 3 gives $\ln\left(\dfrac{x}{3}+\pi\right)$, option A'),
]
for sid, lat, crit, note in C9:
    if db.execute("select 1 from solutions where id=? and meta_json like '%\"corrected\"%'", (sid,)).fetchone(): continue
    apply(sid, lat, crit, note)
    m = json.loads(db.execute('select meta_json from solutions where id=?', (sid,)).fetchone()[0])
    if 'corrected' not in m: continue   # skipped by apply (re-run)
    m['overwritten_from_source'] = m['corrected']
    db.execute('update solutions set meta_json=? where id=?', (json.dumps(m, ensure_ascii=False), sid))
if db.execute("select is_correct from mcq_options where question_id=2610 and label='D'").fetchone()[0]:
    db.execute("update mcq_options set is_correct=(label='A') where question_id=2610")
# Batch 9: typos printed in 2022 Baulkham Hills AT2 (doc 570), fixed (PARSE_SPEC "Mistakes in the paper are fixed")
for pid, o, n in [
    (4466, 'For what values of $x$ the function', 'For what values of $x$ is the function'),
    (4470, 'express you answer', 'expressing your answer'),
    (4471, 'GiventThe shaded area', 'Given the shaded area'),
    (4479, 'On the axes givenbelow,', 'On the axes given below,'),
    (4490, 'thevpoint of inflexion', 'the point of inflexion'),
    (4493, '$y = cox(2x)$ .', '$y = \\cos(2x)$.'),
    (4497, 'Sketch thegiven axex, draw the graph of $y = e^{\\sin x}$ , showing all the information obtained .in parts a) to c).',
           'On the given axes, draw the graph of $y = e^{\\sin x}$, showing all the information obtained in parts (a) to (c).')]:
    db.execute('update parts set latex=replace(latex, ?, ?) where id=?', (o, n, pid))
# 570 Q24: the third part is printed (f) after (a), (b); the solutions call it (c)
db.execute("update parts set label='c' where id=4490 and label='f'")
# Checker flags, 18 Nov (Batch 9; FLAGS.md): owner 17 Nov "just fix it and put it back in the review list"
# 2022 Ascham AT4 Q32(i) (QID 2735), "add the tree diagram to part (i)": the branch list becomes a drawn tree (1320_q32_s1)
_l = db.execute('select latex from solutions where id=3837').fetchone()[0]
_old = r"""Let $S$ be the event that Sam plays. The tree has these branches:
$$\begin{aligned} S\ (80\%):&\quad W\ 73\%,\ L\ 7\%,\ D\ 20\% \\ \bar S\ (20\%):&\quad W\ 55\%,\ L\ 20\%,\ D\ 25\% \end{aligned}$$"""
if '1320_q32_s1' not in _l and _old in _l:
    db.execute('update solutions set latex=? where id=3837', (_l.replace(_old, "Let $S$ be the event that Sam plays, and $W$, $L$, $D$ a win, loss or draw.\n\n\\exfigure{1320_q32_s1}"),))
# 2022 Baulkham Hills AT2 Q23 (QID 2763), "Make the total marks to 6": the parts are 1 + 2 + 3
db.execute("update questions set marks_total=6 where id=2763 and marks_total=5")
# 2022 Baulkham Hills AT2 Q25 (QID 2765), "Make part b a 2mark question and edit the total marks": (b) 1 -> 2, total 6 -> 7
db.execute("update parts set marks=2 where id=4492 and marks=1")
db.execute("update questions set marks_total=7 where id=2765 and marks_total=6")
# Checker flags, 23 Nov (owner: "run open flags too pls"; FLAGS.md)
# 2022 Normanhurst Boys AT4 Q9 (QID 3350), "Change the solution: add the equation of the addition of the probabilities equal 1":
# the sum of the table's probabilities written out and solved (the old working had no table values)
_l = db.execute('select latex, meta_json from solutions where id=5166').fetchone()
if _l and '0.54' not in _l[0]:
    _m = json.loads(_l[1] or '{}'); _m.pop('generated_note', None); _m.pop('self_check', None)
    _m['edited_from_original'] = 'Claude 23 Nov (checker flag): the sum of the probabilities written out with the table values'
    db.execute('update solutions set latex=?, meta_json=? where id=5166', ("""The probabilities of a discrete probability distribution sum to $1$:
$$0.12+\\dfrac{a}{2}+a+0.35+0.07+a=1$$
$$0.54+\\dfrac{5a}{2}=1$$
$$\\dfrac{5a}{2}=0.46$$
$$a=0.184$$
Hence the correct option is C.""", json.dumps(_m, ensure_ascii=False)))
# 2022 Sydney Boys AT4 Q29 (QID 3622), "Change so that the total marks is 6 rather than 5": the paper's heading says 5 marks but its
# parts are 3 + 3 (PARSE_SPEC "Mistakes in the paper are fixed")
db.execute("update questions set marks_total=6 where id=3622 and marks_total=5")
# 2023 Western Mathematics AT4 Q31(b) (QID 2637), "Add a third criterion to part b": the part is worth 3, the guideline marked out of 2
_c = json.loads(db.execute('select criteria_json from solutions where id=3695').fetchone()[0] or '[]')
if _c and _c[0][0] == 2:
    db.execute('update solutions set criteria_json=? where id=3695', (json.dumps([
        [3, 'Correct answer'],
        [2, r'Obtains $M_n=A(1.003)^n-9\,000\left[1+1.003+\cdots+1.003^{n-1}\right]$, or equivalent merit'],
        [1, r'Writes $M_1=A(1.003)-9\,000$ and $M_2$ correctly, or equivalent merit']], ensure_ascii=False),))
# Batch 10 (18 Nov, API verifier, VERIFY_SPEC): slips copied from the schools' solutions; owner 12 Nov "if you are certain the source is
# wrong and your maths is right, just overwrite it". 2022 Baulkham Hills AT4 Q22 (QID 2803, tan^2 x integrated across its asymptote) is a
# flawed question with no knowable intended limits: left for the owner, not guessed.
C10 = [
 (4330, [(r'&\approx 66.43\end{aligned}$$', r'&\approx 66.44\end{aligned}$$'), (r'\text{More years}&=66.43-20\\ &=40.43', r'\text{More years}&=66.44-20\\ &=46.44'),
         (r'\text{about } 40.43 \text{ more years}', r'\text{about } 46.44 \text{ more years}')], [],
  r'the subtraction read $66.43-20=40.43$; $t=\dfrac{20\ln10}{\ln2}\approx66.44$, so about $46.44$ more years (the school solution had the same slip)'),
 (4291, [(r'&= 330\dfrac{11}{27} \text{ cm}^3 \end{aligned}', r'&= \dfrac{8192}{27} = 303\dfrac{11}{27} \text{ cm}^3 \end{aligned}'),
         (r'\text{maximum volume } 330\dfrac{11}{27}\text{ cm}^3', r'\text{maximum volume } 303\dfrac{11}{27}\text{ cm}^3')], [],
  r'the volume read $330\dfrac{11}{27}$ (digits swapped in the school answer); $V\left(\dfrac83\right)=\dfrac{8192}{27}=303\dfrac{11}{27}$ cm$^3$'),
 (4149, [(r'$$2.03\times 365 \approx 740 \text{ days}$$', r'$$2.0279\ldots\times 365 \approx 740 \text{ days}$$')], [],
  r'the conversion used the rounded $2.03$ ($2.03\times365=740.95$); the unrounded $t=2.0279\ldots$ gives $740$ days'),
 (4203, [(r'The inequality reverses when dividing by $-0.1186$. Rounding to the nearest minute as asked:',
          r'The inequality reverses when dividing by $-0.1186$. Rounding $24.37$ to the nearest minute gives $24$, but $N(24)\approx105>100$, so round up to the next whole minute:')], [],
  r'the working said the answer came from rounding to the nearest minute; $24.37$ rounds to $24$, which is too early ($N(24)\approx105$), so it must be rounded up to $25$'),
]
for sid, lat, crit, note in C10:
    if db.execute("select 1 from solutions where id=? and meta_json like '%\"corrected\"%'", (sid,)).fetchone(): continue
    apply(sid, lat, crit, note)
    m = json.loads(db.execute('select meta_json from solutions where id=?', (sid,)).fetchone()[0])
    if 'corrected' not in m: continue   # skipped by apply (re-run)
    m['overwritten_from_source'] = m['corrected']
    db.execute('update solutions set meta_json=? where id=?', (json.dumps(m, ensure_ascii=False), sid))
# 2022 Gosford AT4 Q15(ii) sign table: f'(-1) = 8(-1)^3 - 5(-1)^4 = -13, not -12 (the sign, and so the conclusion, was right)
_r = db.execute("select rows_json from data_tables where id='Ts4321_1'").fetchone()
if _r and '"-12"' in _r[0]: db.execute("update data_tables set rows_json=? where id='Ts4321_1'", (_r[0].replace('"-12"', '"-13"'),))
# Batch 10: a formatter flag that only says the source working is consistent is a note, not an owner call (as B8_NOTE_ONLY)
for sid in (4083,):
    m = json.loads(db.execute('select meta_json from solutions where id=?', (sid,)).fetchone()[0] or '{}')
    if m.get('source_flag'):
        m['format_note'] = ((m.get('format_note') or '') + ' Source check: ' + m.pop('source_flag')).strip()
        db.execute('update solutions set meta_json=? where id=?', (json.dumps(m, ensure_ascii=False), sid))
# Batch 11 (18 Nov, API verifier, VERIFY_SPEC): slips copied from the schools' solutions and parse mix-ups; owner 12 Nov "if you are certain
# the source is wrong and your maths is right, just overwrite it". Left for the owner / checker, not guessed: 2022 Knox AT4 Q7 (QID 3284,
# the paper's probability table sums to 1.2), the duplicated "D." inside 2022 Hornsby AT4 Q10's option crop (3070), and the extra
# ticks on 2022 James Ruse AT4 Q3's redrawn options (3200).
_ANS_4655 = db.execute('select latex from solutions where id=4655').fetchone()[0]
def _swap_coin(l, c):   # 2022 Knox AT1 Q4: part 4(c)(i)'s coin-game working was stored under 4(b)(i); 4(c)(i) held a broken fragment
    return _ANS_4655, [[2, 'Correct answer'], [1, r'$P(LLW)=\dfrac{9}{64}$, or equivalent merit']]
def _defective(l, c):
    return (r"Each item is defective with probability $0.05$, independently, so" + "\n" +
            r"$$P(\text{all three defective})=0.05^3=\dfrac{1}{8000}=0.000125$$"), [[1, 'Correct answer']]
def _crit5(l, c):       # 5-mark question, the guideline stopped at 3
    return l, [[5, 'Correct answer'],
               [4, 'Finds the stationary points, their nature, the point of inflexion and the global minimum, with a sketch that has one error, or equivalent merit'],
               [3, 'Finds the stationary points and their nature, and the point of inflexion, or equivalent merit'],
               [2, 'Finds the stationary points and their nature, or equivalent merit'],
               [1, r'Finds $x=-2$ and $x=1$, or equivalent merit']]
C11 = [
 (4450 + 1, [(r'The $x$-intercept (other than $x=0$) is at $x = 4$.', r'The $x$-intercept (other than $x=0$) is at $x = 2$, since $f(x) = 2x^2(2-x)$.')], [],
  r'the working said the other $x$-intercept is $x=4$; $f(x)=2x^2(2-x)$ gives $x=2$, as the sketch shows', None),
 (4462, [(r'For $595$ mL, $z = -1$, so $P(595 < X < 600) = 0.34$.', r'For $595$ mL, $z = -1$. From the table, $P(z < 1) = 0.841$, so by symmetry $P(595 < X < 600) = P(0 < z < 1) = 0.841 - 0.5 = 0.341$.'),
         (r'&= 0.34 + 0.155 \\ &= 0.495', r'&= 0.341 + 0.155 \\ &= 0.496'), (r'\text{about } 49.5\% \text{ of bottles}', r'\text{about } 49.6\% \text{ of bottles}')], [],
  r'the working used $0.34$ from the empirical rule; the given table gives $0.841-0.5=0.341$, so $49.6\%$', None),
 (4474, [(r'The bars of a Pareto chart show the percentage for each reason, and the cumulative line adds them.', r'The bars of a Pareto chart show the number of students for each reason (left axis); the cumulative line shows the running percentage (right axis).')], [],
  r'the working said the bars show percentages; they show counts, and only the cumulative line is in percent', None),
 (4494, [(r'&= \dfrac{1}{26}\left[(x-1)^3 - 1\right] \end{aligned}$$', r'&= \dfrac{1}{26}\left[(x-1)^3 - 1\right] \end{aligned}$$' + '\n' + r'$$F(x) = \begin{cases} 0 & x < 2 \\ \dfrac{1}{26}\left[(x-1)^3 - 1\right] & 2 \le x \le 4 \\ 1 & x > 4 \end{cases}$$')], [],
  r'the cumulative distribution function was given only for $2\le x\le4$', None),
 (4495, [(r'x &= 3.736851\ldots \end{aligned}$$', r'x &= 3.736851\ldots \\ &\approx 3.737 \end{aligned}$$' + '\n' + r'(The paper printed $3.748$, a misprint: $F(3.748)\approx0.760$, not $0.75$.)')], [],
  r'the paper asks to show the upper quartile is about $3.748$; it is $3.737$ ($F(3.748)\approx0.760$), and the working stopped without saying so. The part now reads $3.737$', None),
 (4508, [(r'A strong positive correlation ($r=0.9$) means that profit will increase as the money spent on advertising increases.', r'There is a strong positive linear association ($r=0.9$): profit tends to be higher when more is spent on advertising. Correlation alone does not show that the advertising causes the higher profit.')], [],
  r'the answer said profit "will increase" with advertising, which claims certainty and causation', None),
 (4566, [(r'\therefore\ \text{the required year is } 2026', r'\text{Year } n \text{ is the calendar year } 1999+n \text{ (year 1 is 2000), so } n=26 \text{ is } 2025.$$' + '\n' + r'$$\therefore\ \text{the required year is } 2025')], [],
  r'the answer was 2026; $P_0$ is the start of 2000, so year $n$ is $1999+n$ and $n=26$ is 2025 (the school answer had the same slip)', None),
 (4580, [(r'The same number of added scores lie above and below $25$ (three at most... see below), so the median stays the same.', r'Three of the added scores lie below $25$ ($16, 16, 21$) and three lie above it ($26, 30, 30$), so the median stays $25$.')], [],
  r'the first line was garbled', None),
 (4654, [(r'From the Venn diagram, $P(A)=\dfrac27$ and $P(A\mid B)=\dfrac{x+2}{x+12}$, so', r'From the Venn diagram, $P(A)=\dfrac{x+2}{x+12}$ and $P(A\mid B)=\dfrac27$, so')], [],
  r'the two probabilities were swapped in the first line', None),
 (4655, [], [], r'part (a) held the coin-game working of the next question; it is $0.05^3=\dfrac{1}{8000}$', _defective),
 (4657, [], [], r'part (a) held a broken fragment; the coin-game working (answer $\dfrac{25}{64}$) had been stored under the previous question', _swap_coin),
 (4659, [(r'The shaded region lies below the $x$-axis on $[b,0]$ (where $f(x)<0$) and above... the area is the integral of the upper curve minus the lower curve in each part, so',
          r'On $[b,0]$ the shaded region lies above the $x$-axis ($f(x)>0$), and on $[0,a]$ it lies below it ($f(x)<0$), so the integral over $[0,a]$ is negative and is subtracted:')], [],
  r'the first line had the regions the wrong way round and was cut off', None),
 (4726, [(r't \approx 4.433,\ 5.851,\ 12.43,\ 15.57', r't \approx 4.433,\ 7.567,\ 12.43,\ 15.57')], [],
  r'the second solution read $5.851$; $\dfrac{4}{\pi}(2\pi-0.3398)\approx7.567$', None),
 (4745, [(r'&\approx 9.86 \end{aligned}$$', r'&= 9.8657\ldots \\ &\approx 9.87 \end{aligned}$$'), (r'the longest possible length is } 9.86 \text{ metres', r'the longest possible length is } 9.87 \text{ metres')], [],
  r'the answer $9.86$ was truncated; $L=9.8657\ldots\approx9.87$ m', None),
 (4402, [], [], r'the marking criteria stopped at 3 marks for a 5-mark question', _crit5),
]
for sid, lat, crit, note, extra in C11:
    if db.execute("select 1 from solutions where id=? and meta_json like '%\"corrected\"%'", (sid,)).fetchone(): continue
    apply(sid, lat, crit, note, extra)
    m = json.loads(db.execute('select meta_json from solutions where id=?', (sid,)).fetchone()[0])
    if 'corrected' not in m: continue   # skipped by apply (re-run)
    m['overwritten_from_source'] = m['corrected']
    db.execute('update solutions set meta_json=? where id=?', (json.dumps(m, ensure_ascii=False), sid))
# 2022 Hurlstone AT4 Q13(c) (part 5118): the paper's "approximately 3.748" is a misprint for 3.737 (PARSE_SPEC "Mistakes in the paper are fixed")
db.execute("update parts set latex=replace(latex, 'approximately 3.748', 'approximately 3.737') where id=5118 and latex like '%3.748%'")
db.commit(); print('done')

# Batch 12 (23 Nov; owner: "I NEED you to run 2 advanced batches in the background for our checker"): the verifier's findings on 2022
# NEAP/Normanhurst/North Sydney Boys and Girls/Manly/Oakhill/PEM/Penrith/St George Girls. Two owner calls (North Sydney Girls Q35(c),
# Penrith Q30(b)) went to Your calls (site/project/open_decisions.json), not here.
def _add_line(text):
    return lambda l, c: (l + '\n\n' + text, c)
C12 = [
 (4870, [(r'$$\angle LBY=360^\circ-332^\circ+(300^\circ-300^\circ)=32^\circ$$', r'$$\angle LBY=332^\circ-300^\circ=32^\circ$$')], [],
  r'the line for $\angle LBY$ read $360^\circ-332^\circ+(300^\circ-300^\circ)$, which is $28^\circ$; it is $332^\circ-300^\circ=32^\circ$', None),
 (4914, [(r'&=21.806\text{ cm}^2', r'&=21.769\text{ cm}^2'), (r'&=37.672-21.806\\', r'&=37.672-21.769\\')], [],
  r'the triangle was $21.806$ (from the unrounded $OA$) while the sector used $OA=13.7$; with $13.7$ throughout it is $21.769$, and $37.672-21.769=15.903$', None),
 (5089, [(r'P_0&=4\\ P_1&=4+7=11\\ P_2&=11+7=18', r'P_1&=4\\ P_2&=4+7=11\\ P_3&=11+7=18')], [],
  r'the terms were numbered $P_0,P_1,P_2$; $P_n$ is the total after the $n$th weekend, so $P_1=4$, $P_2=11$, $P_3=18$', None),
 (5102, [(r'&\approx 371.5976 \end{aligned}$$' + '\n' + r'$$D\approx 19.28\text{ km (2 d.p.)}$$', r'&\approx 376.923 \end{aligned}$$' + '\n' + r'$$D\approx 19.41\text{ km (2 d.p.)}$$')], [],
  r'the working gave $D^2\approx371.60$ and $D\approx19.28$; at $t=\dfrac{10}{13}$, $D^2=400-\dfrac{3600}{156}\approx376.92$ and $D\approx19.41$ (the answer, about $19$ km, is unchanged)', None),
 (5134, [(r'$$f(-2)=0,\quad f(1)=3\times27\div 3\ \text{, that is } f(1)=1\times27=27$$', r'$$f(-2)=0,\quad f(1)=(2-1)(1+2)^3=27$$')], [],
  r'the line for $f(1)$ was garbled', None),
 (4782, [(r'&\approx 5137.5 \text{ m}^2 \end{aligned}$$', r'&= 5137.5 \\ &\approx 5138 \text{ m}^2 \end{aligned}$$')], [],
  r'the answer was left as $5137.5$ m$^2$; the question asks for the nearest whole number, $5138$ m$^2$', None),
 (4784, [(r'$\triangle XPQ$ is right-angled at $X$, since $PX \perp QX$ (the paths run NW and NE).', r'$\triangle XPQ$ is right-angled at $P$, since $PX \perp PQ$ (the paths run NW and NE), so $XQ$ is the hypotenuse.')], [],
  r'the right angle was placed at $X$; $PX$ runs NW and $PQ$ NE, so it is at $P$ and $XQ$ is the hypotenuse', None),
 (4804, [(r'&\approx 9.86 \end{aligned}$$', r'&= 9.8657\ldots \\ &\approx 9.87 \end{aligned}$$'), (r'whiteboard is } 9.86 \text{ metres', r'whiteboard is } 9.87 \text{ metres')], [],
  r'the answer $9.86$ was truncated; $L=9.8657\ldots\approx9.87$ m', None),
 (4968, [], [], r'the sketch did not state the $y$-intercept the question asks for; the intercepts and the inflexion are now listed under it',
  _add_line(r'Intercepts: $x$-intercept $(-1,0)$, $y$-intercept $(0,3)$. Point of inflexion $\left(-\dfrac{1}{3},\dfrac{56}{27}\right)$.')),
]
for sid, lat, crit, note, extra in C12:
    if db.execute("select 1 from solutions where id=? and meta_json like '%\"corrected\"%'", (sid,)).fetchone(): continue
    apply(sid, lat, crit, note, extra)
    m = json.loads(db.execute('select meta_json from solutions where id=?', (sid,)).fetchone()[0])
    if 'corrected' not in m: continue   # skipped by apply (re-run)
    m['overwritten_from_source'] = m['corrected']
    db.execute('update solutions set meta_json=? where id=?', (json.dumps(m, ensure_ascii=False), sid))
# 2022 Manly AT4 Q32(c) sign-test table (solution 4987): dA/dtheta at 50 degrees is 4cos100 + 4cos50 = 1.877, not 0.719
db.execute("""update data_tables set rows_json=replace(rows_json, '"0.719"', '"1.877"') where id='Ts4987_1' and rows_json like '%"0.719"%'""")
# 2022 NEAP AT4 Q26 (question 3336): the paper printed "as x -> -inf = y -> inf"; y = 2x/e^x -> -inf (PARSE_SPEC "Mistakes in the paper are fixed")
db.execute(r"""update questions set stem_latex=replace(stem_latex, 'and as $x \to -\infty = y \to \infty$', 'and as $x \to -\infty$, $y \to -\infty$') where id=3336""")
db.commit(); print('done C12')

# Batch 13 (23 Nov; owner: "I NEED you to run 2 advanced batches in the background for our checker", then "for batch 13 can we
# multithread it so its faster?"): the verifier's findings on 2022 Sydney Boys/Girls/Grammar/Tech, King's AT2/AT4, Western Mathematics
# and 2021 ACE. 2022 Western Mathematics Q19 (the triangle named LPS) is left for the checker.
def _sol3733(l, c):   # 2022 Sydney Tech AT4 Q29: the stored solution stopped after one line and had no criteria
    return (r"""The curves meet where $\sqrt{x+9}=\dfrac{x}{3}+3=\dfrac{x+9}{3}$, so $x+9=\dfrac{(x+9)^2}{9}$, giving $x=-9$ or $x=0$: $A(-9,0)$ and $B(0,3)$.

Between them the curve is above the line (at $x=-5$: $\sqrt{4}=2>\dfrac{4}{3}$).
$$\begin{aligned} A &= \int_{-9}^{0}\left(\sqrt{x+9}-\dfrac{x}{3}-3\right)dx \\ &= \Big[\dfrac{2}{3}(x+9)^{\frac{3}{2}}\Big]_{-9}^{0}-\Big[\dfrac{x^2}{6}+3x\Big]_{-9}^{0} \\ &= \dfrac{2}{3}\times 27-\big(0-(13.5-27)\big) \\ &= 18-13.5 \\ &= 4.5 \text{ units}^2 \end{aligned}$$""",
            [[4, 'Correct answer'], [3, 'Correct integral with correct limits, evaluated with one error, or equivalent merit'],
             [2, 'Correct integral of the difference with correct limits, or equivalent merit'], [1, 'Finds the points of intersection, or equivalent merit']])
C13 = [
 (5409, [(r'The worked solution printed the final line as' + '\n' + r'$$g'"'"r'(x)=\dfrac{-e^{x}}{e^{-x}-1}$$', r'$$\therefore\ g'"'"r'(x)=\dfrac{-e^{-x}}{e^{-x}-1}=\dfrac{1}{e^{x}-1}$$')], [],
  r'the last line repeated the guideline'"'"'s typo $g'"'"r'(x)=\dfrac{-e^{x}}{e^{-x}-1}$; the answer is $\dfrac{-e^{-x}}{e^{-x}-1}=\dfrac{1}{e^x-1}$', None),
 (5494, [(r'The required year is 2026.', r'Year $n$ is the calendar year $1999+n$ ($P_0$ is the start of 2000), so $n=26$ is 2025.' + '\n\n' + r'The required year is 2025.')], [],
  r'the answer was 2026; $P_0$ is the start of 2000, so year $n$ is $1999+n$ and $n=26$ is 2025 (as in 2022 Hurlstone AT4)', None),
 (5575, [(r'so the distance is the difference in displacement.', r'so the distance is the size of the change in displacement.'),
         (r'\text{Distance} &= \left(\dfrac{20\pi}{3}-8\sqrt{3}-16\right)-\left(\dfrac{4\pi}{3}+8\sqrt{3}-16\right) \\ &= \dfrac{16\pi}{3}-16\sqrt{3} \end{aligned}$$',
          r'\text{Distance} &= \left|\left(\dfrac{20\pi}{3}-8\sqrt{3}-16\right)-\left(\dfrac{4\pi}{3}+8\sqrt{3}-16\right)\right| \\ &= \left|\dfrac{16\pi}{3}-16\sqrt{3}\right| \\ &= 16\sqrt{3}-\dfrac{16\pi}{3} \ (\approx 10.96) \end{aligned}$$')], [],
  r'the distance was given as $\dfrac{16\pi}{3}-16\sqrt3\approx-10.96$, a negative number; it is $16\sqrt3-\dfrac{16\pi}{3}$', None),
 (5588, [(r'the line segment from $(-4,0)$ to $(0,2)$', r'the line segment from $(-4,0)$ to $(0,-2)$')], [],
  r'the line segment was said to end at $(0,2)$; the graph has it at $(0,-2)$', None),
 (5592, [(r'The source reads $3.25$ at $5\%$ and 4 years but then uses $4.3746$ in the working.' + '\n\n', ''),
         (r'&\approx 21\,030 \end{aligned}$$', r'\end{aligned}$$' + '\n' + r'To reach at least $\$92\,000$ the contribution is rounded up: $\$21\,031$.'),
         (r'\$21\,030 \text{ is invested e', r'\$21\,031 \text{ is invested e')], [],
  r'an editing note was left in the working, and $\$21\,030$ gives $\$91\,997.84$, short of "at least $\$92\,000$"; it is $\$21\,031$', None),
 (5230, [(r'P(\text{Minor, survival}) &= 0.7 \\ P(\text{Major, combat}) &= 0.6 \\ P(\text{Major, survival}) &= 0.4',
          r'P(\text{survival}\mid\text{minor}) &= 0.7 \\ P(\text{combat}\mid\text{major}) &= 0.6 \\ P(\text{survival}\mid\text{major}) &= 0.4')], [],
  r'the branch values were written as joint probabilities; they are conditional ($P(\text{survival}\mid\text{minor})=0.7$, ...)', None),
 (5270, [(r'z=\dfrac{300-308}{3}\approx-2.6$$', r'z=\dfrac{300-308}{3}\approx-2.67$$'),
         (r'P(Z<-2.6)&=1-P(Z<2.6) \\ &=1-0.99534 \\ &\approx 0.004 \ (0.4\%)', r'P(Z<-2.67)&=1-P(Z<2.67) \\ &=1-0.99621 \\ &\approx 0.0038 \ (0.38\%)'),
         (r'=0.004\times4000=16<20', r'=0.0038\times4000\approx15.2<20')], [],
  r'$z$ was rounded to $-2.6$ and $1-0.99534$ to $0.004$; $z=-2.67$ gives $P\approx0.0038$ and about $15.2$ packets (still under 20)', None),
 (5273, [(r'&=0.5099\ldots \\ &\approx0.51', r'&=0.50497\ldots \\ &\approx0.50')], [],
  r'$\sqrt{0.255}$ was given as $0.5099\ldots$ (that is $\sqrt{0.26}$); it is $0.50497\ldots\approx0.50$', None),
 (5356, [(r'&\approx \$3047.10 \end{aligned}$$', r'&\approx \$3047 \text{ (nearest dollar)} \end{aligned}$$')], [],
  r'the answer was $\$3047.10$; the question asks for the nearest dollar', None),
 (5357, [(r'\tan\dfrac{7\pi}{6}&=-\tan\dfrac{\pi}{6} \\ &=-\dfrac{1}{\sqrt{3}}', r'\tan\dfrac{7\pi}{6}&=\tan\dfrac{\pi}{6} \quad (\text{third quadrant: } \tan>0) \\ &=\dfrac{1}{\sqrt{3}}')], [],
  r'the school solution gave $-\dfrac{1}{\sqrt3}$; $\dfrac{7\pi}{6}$ is in the third quadrant, where $\tan$ is positive, so it is $\dfrac{1}{\sqrt3}$', None),
 (5396, [(r'A probability cannot be negative, so $k>0$.' + '\n' + r'$$\therefore\ k=\dfrac{1}{4}$$', r'Both values give non-negative probabilities ($2k^2$ and $6k^2$).' + '\n' + r'$$\therefore\ k=\pm\dfrac{1}{4}$$')], [],
  r'$k=-\dfrac14$ was rejected as "a negative probability", but the probabilities are $2k^2$ and $6k^2$; $k=\pm\dfrac14$', None),
 (5541, [(r'$$\therefore\ x\le-1.9 \text{ or } x\ge1.1$$' + '\n' + r'(also accept $x\le-2.0$ or $x\ge1.1$)', r'$$\therefore\ x\le-2.0 \text{ or } x\ge1.1$$' + '\n' + r'(the roots are $x\approx-1.952$ and $x\approx1.087$)')], [],
  r'the answer was $x\le-1.9$; the left root is $-1.952$, which is $-2.0$ to the nearest tenth', None),
 (5513, [(r'namely $0\le x\le e-2$ (as given by the source).', r'namely $0\le x\le e-2$.')], [],
  r'the paper asked for $P(f(x)<e-2)$ and meant $P(X<e-2)$; the question now reads $P(X<e-2)$', None),
 (5336, [(r'&= -\dfrac{\sqrt{2+\sqrt2}}{2}-\dfrac{(\sqrt2-1)\sqrt{2+\sqrt2}}{2} \\', r'&= -\dfrac{(\sqrt2-1)\sqrt{2+\sqrt2}}{2}-\dfrac{\sqrt{2+\sqrt2}}{2} \\')], [],
  r'the paper swapped the values of $\sin\dfrac{\pi}{8}$ and $\cos\dfrac{\pi}{8}$; the question and this line now use the right ones', None),
 (5388, [], [], r'the solution stopped after its first line (and said the line is above the curve); written in full: $4.5$ units$^2$', _sol3733),
]
for sid, lat, crit, note, extra in C13:
    if db.execute("select 1 from solutions where id=? and meta_json like '%\"corrected\"%'", (sid,)).fetchone(): continue
    apply(sid, lat, crit, note, extra)
    m = json.loads(db.execute('select meta_json from solutions where id=?', (sid,)).fetchone()[0])
    if 'corrected' not in m: continue   # skipped by apply (re-run)
    m['overwritten_from_source'] = m['corrected']
    db.execute('update solutions set meta_json=? where id=?', (json.dumps(m, ensure_ascii=False), sid))
# 2022 Western Mathematics AT4 Q7 (part 6153): the paper asked for P(f(x) < e-2) and means P(X < e-2) (PARSE_SPEC "Mistakes in the paper are fixed")
db.execute("update parts set latex=replace(latex, 'Find the probability that $f(x)<e-2$.', 'Find the probability that $X<e-2$.') where id=6153")
# 2022 Sydney Grammar AT4 Q29 (part 5961): the paper swapped the exact values of sin(pi/8) and cos(pi/8)
db.execute(r"""update parts set latex=replace(latex, '$\sin\dfrac{\pi}{8}=\dfrac{\sqrt{2+\sqrt{2}}}{2}$ and $\cos\dfrac{\pi}{8}=\dfrac{\left(\sqrt{2}-1\right)\sqrt{2+\sqrt{2}}}{2}$', '$\sin\dfrac{\pi}{8}=\dfrac{\left(\sqrt{2}-1\right)\sqrt{2+\sqrt{2}}}{2}$ and $\cos\dfrac{\pi}{8}=\dfrac{\sqrt{2+\sqrt{2}}}{2}$') where id=5961""")
# Batch 14 (23 Nov; owner: "run another two batches in the background"): the verifier's findings on 2021 Abbotsleigh AT2/AT3/AT4,
# Baulkham Hills AT1/AT2, Caringbah AT4, Cherrybrook AT1/AT3. 2021 Abbotsleigh AT2 Q9(c)(i) (school answer before the $5 fee) is a Your call.
C14 = [
 (5760, [(r'Between these times the cosine is above $\dfrac12$, so $h<13.5$ is not the case; checking the middle, at $t=6$, $h=18>13.5$, so the ship can sail for $2\le t\le10$.',
          r'Between these times $\dfrac{\pi t}{6}$ lies between $\dfrac{\pi}{3}$ and $\dfrac{5\pi}{3}$, so the cosine is below $\dfrac12$ and $h>13.5$ (check: at $t=6$, $h=18$), so the ship can sail for $2\le t\le10$.'),
         (r'$$\therefore\ \text{the ship can sail between 9 am and 5 pm}$$', r'$$\therefore\ \text{the ship can sail between 9 am and 5 pm}$$' + '\n\n' + r'(The next window opens at 9 pm, $t=14$, as the cycle repeats.)')], [],
  r'the working said the cosine is above $\dfrac12$ between $t=2$ and $t=10$; it is below $\dfrac12$ there, so $h>13.5$. The answer is unchanged; a note gives the 9 pm window', None),
]
for sid, lat, crit, note, extra in C14:
    if db.execute("select 1 from solutions where id=? and meta_json like '%\"corrected\"%'", (sid,)).fetchone(): continue
    apply(sid, lat, crit, note, extra)
    m = json.loads(db.execute('select meta_json from solutions where id=?', (sid,)).fetchone()[0])
    if 'corrected' not in m: continue   # skipped by apply (re-run)
    m['overwritten_from_source'] = m['corrected']
    db.execute('update solutions set meta_json=? where id=?', (json.dumps(m, ensure_ascii=False), sid))
# Batch 15 (23 Nov; owner: "run another two batches in the background", then "budget is now 600 monthly"): the verifier's findings on 2021
# Fort Street, Hornsby Girls, Hurlstone, Killara, Knox AT1-AT4 and NEAP, each checked by hand. 2021 Knox AT4 Q8 (options B and D both
# correct) is a Your call.
def _sol6101(l, c):   # 2021 Killara AT4 Q8: the working only estimated with triangles (13 3/8) and never reached the key's 13 1/6
    return (r"""The curve $y=x(x-3)$ is below the $x$-axis for $0<x<3$ and above it for $3<x<5$, so the two areas are found separately.
$$\begin{aligned} A_1&=\left|\int_0^3\left(x^2-3x\right)dx\right| =\left|\left[\dfrac{x^3}{3}-\dfrac{3x^2}{2}\right]_0^3\right| =\left|9-\dfrac{27}{2}\right| =\dfrac{9}{2}\\ A_2&=\int_3^5\left(x^2-3x\right)dx =\left[\dfrac{x^3}{3}-\dfrac{3x^2}{2}\right]_3^5 =\left(\dfrac{125}{3}-\dfrac{75}{2}\right)-\left(-\dfrac{9}{2}\right) =\dfrac{26}{3}\end{aligned}$$
$$\text{Total area}=\dfrac{9}{2}+\dfrac{26}{3}=\dfrac{79}{6}=13\dfrac16$$
This is option D.""", c)
def _sol6130(l, c):   # 2021 Killara AT4 Q23: 1200e^{-0.299x3} is 489.349, not 489.898; use the exact k
    return (l.replace(r"""So $N=1200e^{-0.299t}$.""", r"""So $N=1200e^{-kt}$ with $k=\dfrac{\ln 6}{6}$ (keep $k$ exact: the rounded $0.299$ gives $489.3$).""")
             .replace(r"""$$\begin{aligned} N &= 1200e^{-0.299\times 3} \\ &= 489.898 \text{ (3 d.p.)} \end{aligned}$$""",
                      r"""$$\begin{aligned} N &= 1200e^{-\frac{\ln 6}{6}\times 3} = 1200e^{-\frac12\ln 6} = \dfrac{1200}{\sqrt6} \\ &= 489.898\ldots \approx 490 \text{ bacteria} \end{aligned}$$"""), c)
C15 = [
 (5957, [(r'In 2010 there were 625 children aged 12-18, and this represented half of the population.',
          r'In 2010 the children aged 12-18 are those from the upper quartile to the maximum: a quarter of the 2500 children, which is 625.'),
         (r'In 2000 there is the same number of children aged 12-18, and this represents half of the data.',
          r'In 2000 the median is 12, so the 625 children aged 12-18 are half of the data.')], [],
  r'the working said the 625 children aged 12-18 were half of the 2010 population; in 2010 they are a quarter (upper quartile to maximum), and half only in 2000. The answer 1250 is unchanged', None),
 (5960, [(r'Reading the ogive at a cumulative frequency of $50\%$, the median mark is $75$.',
          r'The ogive joins the upper class boundaries. Half of the 50 students is a cumulative frequency of 25, which lies on the segment from $(70,24)$ to $(80,44)$:' + '\n' + r'$$\text{median}\approx70+\dfrac{25-24}{44-24}\times10=70.5$$' + '\n' + r'$$\therefore\ \text{median}\approx70.5$$')], [],
  r'the school answer was $75$, the centre of the median class; read from the ogive (as part (b) is) the median is about $70.5$', None),
 (5962, [(r'The 6th and 7th deciles are the $60\%$ and $70\%$ points, so a mark in the 70s is possible.', r'The 6th and 7th deciles are at cumulative frequencies 30 and 35, which the ogive gives as about $73$ and $75.5$.'),
         (r'Anything in the 70s is acceptable.', r'Any mark from about $73$ to $75.5$ is acceptable.')], [],
  r'the guideline said "anything in the 70s"; the 6th and 7th deciles read from the ogive are about $73$ and $75.5$', None),
 (5981, [(r'\approx 1.8757>0', r'\approx 1.8745>0')], [], r'$PQ^{\prime\prime}$ was given as $1.8757$; it is $1.8745\ldots$ (still positive, so the conclusion stands)', None),
 (5990, [(r'\dfrac{1}{2}\pi\times 4^2-\dfrac{1}{2}(4+2)\times 1 \\ &=8\pi-3', r'\dfrac{1}{2}\pi\times 2^2-\dfrac{1}{2}(4+2)\times 1 \\ &=2\pi-3')], [],
  r'the working used radius $4$ and reached $8\pi-3$, contradicting the key; the semicircle has radius $2$, giving $2\pi-3$ (option A)', None),
 (6032, [(r'\text{Var}(X)&=E\left(X^2\right)-5.24^2', r'\text{Var}(X)&=E\left(X^2\right)-\left(\dfrac{6797}{1296}\right)^2'),
         (r'+\dfrac{24156}{1296}-5.24^2\\&\approx 0.96\text{ (2 dp)}', r'+\dfrac{24156}{1296}-\left(\dfrac{6797}{1296}\right)^2\\&=\dfrac{36827}{1296}-\left(\dfrac{6797}{1296}\right)^2\\&\approx 0.91\text{ (2 dp)}')], [],
  r'the school used $E(X)$ rounded to $5.24$ before squaring and got $0.96$; with the exact $E(X)=\dfrac{6797}{1296}$ the variance is $0.91$ (2 dp)', None),
 (6101, [], [], r'the working only estimated the area with triangles ($13\dfrac38$) and never showed the key; integrated exactly it is $\dfrac{79}{6}=13\dfrac16$ (option D)', _sol6101),
 (6130, [], [], r'the line $1200e^{-0.299\times3}=489.898$ is false ($489.349$ with the rounded $k$); with the exact $k=\dfrac{\ln6}{6}$, $N=\dfrac{1200}{\sqrt6}\approx490$', _sol6130),
]
for sid, lat, crit, note, extra in C15:
    if db.execute("select 1 from solutions where id=? and meta_json like '%\"corrected\"%'", (sid,)).fetchone(): continue
    apply(sid, lat, crit, note, extra)
    m = json.loads(db.execute('select meta_json from solutions where id=?', (sid,)).fetchone()[0])
    if 'corrected' not in m: continue   # skipped by apply (re-run)
    m['overwritten_from_source'] = m['corrected']
    db.execute('update solutions set meta_json=? where id=?', (json.dumps(m, ensure_ascii=False), sid))
# Batch 16 (23 Nov night; owner: "Can u please import 5 batches of advanced I won't be able to give any permissions until tomorrow morning"):
# the verifier's 16 findings on 2021 Northern Beaches, North Sydney Boys, PEM, Sydney Girls, Sydney Tech and Oakhill AT1, checked by hand.
# Your calls (site/project/open_decisions.json), not here: Oakhill AT1 Q4 and PEM Q10 (two correct options), North Sydney Boys Q13(b)
# (the result cannot be shown as written), Sydney Girls Q13(a)(ii) (maximum displacement: t=0 and 8, or t=4) and Q13(d) (the integral
# crosses the asymptote at pi/2), Sydney Tech Q18(a) ("either vaccine": both, 1/5, or at least one, 19/25).
_NOTE16 = r'(Over the whole day the cycle repeats every 12 hours, so the channel is also deep enough from midnight to 6am and from 10pm to midnight; the answer above is the window inside the first cycle.)'
C16 = [
 (7000, [(r'&= \dfrac{2}{7} \end{aligned}$$', r'&= \dfrac{2}{7} \end{aligned}$$' + '\n\n' + r'$P(B)=0.55$, so $P(B\mid A)=\dfrac27\approx0.286\ne P(B)$ (equivalently $P(A\cap B)=0.1\ne P(A)P(B)=0.1925$).' + '\n' + r'$$\therefore\ A \text{ and } B \text{ are not independent}$$')], [],
  r'the guideline found $P(B\mid A)$ but never answered whether $A$ and $B$ are independent; they are not', None),
 (7310, [(r'$$\therefore\ \text{the ship can sail between 10am and 6pm.}$$', r'$$\therefore\ \text{the ship can sail between 10am and 6pm.}$$' + '\n\n' + _NOTE16)], [],
  r'the working looked only at the first cycle; a note gives the other Tuesday windows (midnight to 6am, 10pm to midnight)', None),
 (7061, [(r'$$\therefore\ \text{between 10am and 6pm}$$', r'$$\therefore\ \text{between 10am and 6pm}$$' + '\n\n' + r'(The next window opens at 10pm, $t=14$, as the cycle repeats.)')], [],
  r'the guideline gave only the 10am to 6pm window; a note gives the 10pm window later the same day', None),
 (7030, [(r'$$9+15+9+6=39\text{ m}$$' + '\n' + r'Cost:' + '\n' + r'$$\begin{aligned}39\times\$75&=\$2925\end{aligned}$$' + '\n' + r'$$\therefore\ \text{the cost is } \$2925$$',
          r'$$9+15+9+6.316\ldots=39.316\ldots\text{ m}$$' + '\n' + r'Fencing is sold in whole metres, so John must buy $40$ m ($39$ m would leave the fence about $0.3$ m short).' + '\n' + r'Cost:' + '\n' + r'$$\begin{aligned}40\times\$75&=\$3000\end{aligned}$$' + '\n' + r'$$\therefore\ \text{the cost is } \$3000$$')], [],
  r'the guideline used $CD$ rounded down to $6$ m and bought $39$ m ($\$2925$), which leaves the fence short; $39.32$ m needs $40$ m, $\$3000$', None),
 (7064, [(r'So the payments last 60 quarters.' + '\n\n' + r'$$\therefore\ 60 \text{ quarters}=15 \text{ years}$$',
          r'So there are $59$ full quarterly payments, and about $\$990$ is left for a smaller 60th payment.' + '\n\n' + r'$$\therefore\ 60 \text{ quarters}=15 \text{ years (the last payment is partial; } 59 \text{ full payments is about } 14.75 \text{ years)}$$')], [],
  r'the working rounded $n=59.06$ up to 60 quarters without saying the 60th payment is only partial', None),
 (7070, [(r'$$\therefore\ \text{the triangle } XYZ \text{ is isosceles when the area is a maximum}$$',
          r'$$\begin{aligned}A^2&=-33(7)^2+462(7)-1089=528\\ A&=\sqrt{528}=4\sqrt{33}\approx22.98\text{ units}^2\end{aligned}$$' + '\n' + r'$$\therefore\ \text{the maximum area is } 4\sqrt{33}\text{ units}^2\text{, when triangle } XYZ \text{ is isosceles}$$')], [],
  r'the guideline stopped at $x=7$ and never gave the maximum area, $4\sqrt{33}\approx22.98$', None),
 (7134, [(r'&= \left|-\dfrac{25}{12}\right| \\', r'&= \left|0-\left(-\dfrac{25}{12}\right)\right| \\')], [],
  r'the line $\left|0-\left(\dfrac14+\dfrac23-3\right)\right|$ was written $\left|-\dfrac{25}{12}\right|$; the value is unchanged', None),
 (7271, [(r'&= 0.483\ldots \end{aligned}$$', r'&= 0.4343\ldots \end{aligned}$$'), (r'=63.994\ldots^\circ \approx 64^\circ', r'=64.257\ldots^\circ \approx 64^\circ')], [],
  r'the cosine-rule line gave $0.483\ldots$ and $63.994^\circ$ (the school used 2200 in the denominator); it is $0.4343\ldots$, $64.26^\circ$. The bearing $244^\circ$T is unchanged', None),
]
for sid, lat, crit, note, extra in C16:
    if db.execute("select 1 from solutions where id=? and meta_json like '%\"corrected\"%'", (sid,)).fetchone(): continue
    apply(sid, lat, crit, note, extra)
    m = json.loads(db.execute('select meta_json from solutions where id=?', (sid,)).fetchone()[0])
    if 'corrected' not in m: continue   # skipped by apply (re-run)
    m['overwritten_from_source'] = m['corrected']
    db.execute('update solutions set meta_json=? where id=?', (json.dumps(m, ensure_ascii=False), sid))
# Two parts the guideline left without working (2021 Northern Beaches AT4 Q23(b), Q34(b)): written here, marked generated.
_GEN16 = [
 (7505, r"""The claim is not supported. The data only show that fires with more firefighters had more damage: the two variables are strongly correlated ($r\approx0.998$), but correlation does not imply causation.
The more likely explanation is the reverse, or a third factor: larger fires do more damage and also need more firefighters to be sent, so the size of the fire drives both variables.""",
  [[1, "Rejects the claim, explaining that the size of the fire (or the reverse direction) accounts for the correlation"]]),
 (7529, r"""Using $F(x)=\displaystyle\int_0^x\dfrac{\pi}{2}\cos\left(\dfrac{\pi t}{2}\right)dt=\sin\left(\dfrac{\pi x}{2}\right)$ for $0\le x\le1$:
$$\begin{aligned} P\left(X<\tfrac12 \,\middle|\, X<\tfrac23\right) &= \dfrac{P\left(X<\frac12\right)}{P\left(X<\frac23\right)} \\ &= \dfrac{\sin\frac{\pi}{4}}{\sin\frac{\pi}{3}} \\ &= \dfrac{\frac{\sqrt2}{2}}{\frac{\sqrt3}{2}} \\ &= \dfrac{\sqrt6}{3}\ (\approx0.816) \end{aligned}$$""",
  [[3, "Correct answer"], [2, "Finds $P\\left(X<\\frac12\\right)$ and $P\\left(X<\\frac23\\right)$, or equivalent merit"], [1, "Uses the conditional probability formula, or equivalent merit"]]),
]
for pid, lat, crit in _GEN16:
    if db.execute('select 1 from solutions where part_id=?', (pid,)).fetchone(): continue
    db.execute('insert into solutions (id,part_id, source, latex, model, prompt_version, criteria_json, meta_json) values (' + NEW_ID('solutions') + ',?,?,?,?,?,?,?)',
               (pid, 'generated', lat, 'claude (session)', 'b16-fix', json.dumps(crit), json.dumps({'generated_note': 'The guideline has no working for this part; written while checking the verifier findings (23 Nov).'})))
# 2021 Hornsby Girls AT4 Q27(c) sign table (Ts6035_1): dr/dk at k=2 is (4-8)/13^{3/2} = -0.085..., not -0.85...
db.execute(r"""update data_tables set rows_json=replace(rows_json, '"-0.85\\ldots"', '"-0.085\\ldots"') where id='Ts6035_1'""")
# Batch 16 tables: words outside \text{} render italic (batch_check)
db.execute(r"""update data_tables set rows_json=replace(rows_json, '"Mt \\cdot Isa"', '"\\text{Mt Isa}"') where id='1318_q25_t1'""")
db.execute(r"""update data_tables set rows_json=replace(rows_json, '["IQR",', '["\\text{IQR}",') where id='Ts7014_1'""")
# Batch 17 (24 Nov, same night): the verifier's 14 findings on 2021 King's AT2-AT4, 2020 Blacktown Boys, Caringbah and CSSA, checked by
# hand. 2021 King's AT4 is the PEM 2021 trial (its copies are hidden as duplicates of PEM's). Your calls: 2020 CSSA Q11 (struck through
# on the paper) and 2021 King's AT3 Q16 (the stem's 1.29 m at midnight does not fit its own model).
def _sol7408(l, c):   # 2021 King's AT3 Q16(d): the guideline stopped mid-sentence and gave no value
    return (r"""High tide is a maximum of $h=A\sin[n(t+\varepsilon)]+C$, which happens when $n(t+\varepsilon)=\dfrac{\pi}{2}$.
High tide is at 2:54 am, $t=2.9$, and $n=\dfrac{60\pi}{409}$:
$$\begin{aligned} \dfrac{60\pi}{409}(2.9+\varepsilon)&=\dfrac{\pi}{2} \\ 2.9+\varepsilon&=\dfrac{409}{120} \\ \varepsilon&=\dfrac{409}{120}-2.9=\dfrac{61}{120}\approx0.508 \end{aligned}$$""", c)
def _sol7409(l, c):   # 2021 King's AT3 Q16(e): used the guideline's wrong epsilon (-3.916)
    return (r"""With $h=0.615\sin\left[\dfrac{60\pi}{409}(t+0.508)\right]+1.075$, set $h=1.25$:
$$\begin{aligned} \sin\left[\dfrac{60\pi}{409}(t+0.508)\right]&=\dfrac{1.25-1.075}{0.615}\approx0.28455 \\ \dfrac{60\pi}{409}(t+0.508)&=\sin^{-1}(0.28455)\approx0.28860 \\ t+0.508&\approx0.6262 \\ t&\approx0.118\text{ h}\approx7\text{ min} \end{aligned}$$
This is the first time after midnight, on the rising tide before the 2:54 am high.
$$\therefore\ \text{the tide is first at }1.25\text{ m at about 12:07 am}$$
(The model gives $h(0)\approx1.22$ m, not the $1.29$ m the question states at midnight; the guideline's $\varepsilon=-3.91\dot6$ and answer 4:33 am do not fit the high tide at 2:54 am.)""", c)
def _sol5135(l, c):   # 2020 Caringbah AT4 Q37(a): only dV/dt was given, no loss
    return (l + "\n" + r"""The third year runs from $t=2$ to $t=3$, so the loss is $V(2)-V(3)$:
$$\begin{aligned} V(2)-V(3)&=25\,000e^{-1}-25\,000e^{-1.5} \\ &=25\,000\left(e^{-1}-e^{-1.5}\right) \\ &\approx\$3618.73 \end{aligned}$$
$$\therefore\ \text{the car loses about }\$3618.73\text{ in the third year}$$""", c)
def _sol5041(l, c):   # 2020 Blacktown Boys AT4 Q13(a): used b=-5 before finding it; a=-2, b=5 is the same graph
    return (r"""The $y$-intercept is $5$:
$$|0\cdot a+b|=5 \quad\Rightarrow\quad b=\pm5$$
The $x$-intercept is $2.5$, so $2.5a+b=0$:
$$\begin{aligned} b=-5:&\quad 2.5a=5,\ a=2 \\ b=5:&\quad 2.5a=-5,\ a=-2 \end{aligned}$$
Both give the same graph, since $|-2x+5|=|2x-5|$ (check the point $(2,1)$: $|2\times2-5|=1$).
$$\therefore\ a=2,\ b=-5\ \ (\text{or } a=-2,\ b=5)$$""", c)
def _sol7749(l, c):   # 2021 King's AT3 Q5: the school's answer sheet keys A
    return (l + "\n\n" + r"(The school's answer sheet gives A; the transformations in the order given lead to C.)", c)
C17 = [
 (7361, [(r'The gradient at $x = 1$ is a steeper negative number than $f(1)$ is, so', r'The gradient at $x = 1$ is a small negative number, closer to zero than $f(1)$ (about $-0.4$ against about $-1.1$), so')], [],
  r'the line said the gradient is a steeper negative number than $f(1)$, which contradicts $f(1)<f^{\prime}(1)$', None),
 (7749, [], [], r'the school keyed A, $f\left(\dfrac{x+2}{3}\right)-4$; translating left 2 and then dilating horizontally by 3 gives $f\left(\dfrac{x}{3}+2\right)-4$, option C', _sol7749),
 (7396, [(r'x_1&=0.8 \\ x_2&=2.7 \\ x_3&=3.6', r'x_1&\approx0.9 \\ x_2&\approx2.8 \\ x_3&\approx5.8')], [],
  r'the guideline gave $0.8$, $2.7$ and $3.6$; the solutions are $0.89$, $2.85$ and $5.81$ ($\sin 3.6<0$, so $3.6$ cannot be one)', None),
 (7408, [], [], r'the guideline stopped mid-sentence with no value of $\varepsilon$; from the high tide at 2:54 am, $\varepsilon=\dfrac{61}{120}\approx0.508$', _sol7408),
 (7409, [], [], r'the guideline used $\varepsilon=-3.91\dot6$, which does not put the high tide at 2:54 am; with $\varepsilon\approx0.508$ the tide is first at $1.25$ m at about 12:07 am, not 4:33 am', _sol7409),
 (7429, [(r'$\angle CBD=24^\circ$ and $\angle CDB$ is $75^\circ$ as given in the diagram.', r'$\angle CBD=24^\circ$ and $\angle BCD=75^\circ$ as given in the diagram (so $\angle CDB=81^\circ$).')], [],
  r'the working called the $75^\circ$ angle $\angle CDB$; it is $\angle BCD$', None),
 (7430, [(r'\text{Total length} &= 9+15+9+6 \\ &= 39 \text{ m}', r'\text{Total length} &= 9+15+9+6.316\ldots \\ &= 39.316\ldots \text{ m}'),
         (r'\text{Cost} &= 39\times\$75 \\ &= \$2925', r'\text{Cost} &= 40\times\$75 \\ &= \$3000'),
         (r'\text{the fencing costs } \$2925', r'\text{the fencing costs } \$3000 \text{ (40 m: fencing is sold in whole metres, and 39 m would be short)}')], [],
  r'the guideline used $CD$ rounded down to $6$ m and bought $39$ m ($\$2925$); $39.32$ m needs $40$ m, $\$3000$ (the marker also gave the marks to $\$3000$)', None),
 (7443, [(r'So the funds last 60 quarters.', r'So there are $59$ full quarterly payments, and about $\$990$ is left for a smaller 60th payment: the funds last 60 quarters, the last one partial ($59$ full payments is about $14.75$ years).')], [],
  r'the working rounded $n=59.06$ up to 60 quarters without saying the 60th payment is only partial', None),
 (7575, [], [], r'the working used $b=-5$ before finding it, and missed that $a=-2$, $b=5$ gives the same graph', _sol5041),
 (7595, [('\nOr, using a line through two points of the scatterplot:\n' + r'$$m=\dfrac{5.5-4}{2-1}=1.5$$' + '\n' + r'$$\begin{aligned} y-4&=1.5(x-1)\\ y&=1.5x+2.5\end{aligned}$$', '')], [],
  r'the guideline also offered $y=1.5x+2.5$, a line through two points, which is not the least-squares line the question asks for', None),
 (7596, [('\nOr, using the second line:\n' + r'$$\begin{aligned} y&=1.5\times2.2+2.5\\ &=5.8\text{ kg}\end{aligned}$$', '')], [],
  r'the second prediction ($5.8$ kg) used the two-point line, not the least-squares line', None),
 (7714, [], [], r'the guideline gave only $\dfrac{dV}{dt}$ and never found the loss in the third year, $V(2)-V(3)\approx\$3618.73$', _sol5135),
 (7721, [(r'$$\therefore\ k=\ln\left(e\pm\sqrt{e^2-1}\right)$$', r'Since $k>0$, $e^k>1$, and $e-\sqrt{e^2-1}\approx0.19<1$ is rejected.' + '\n' + r'$$\therefore\ k=\ln\left(e+\sqrt{e^2-1}\right)\ (\approx1.657)$$')], [],
  r'the answer kept both roots; $k>0$ needs $e^k>1$, so only $e+\sqrt{e^2-1}$ is valid', None),
 (7637, [(r'&\approx 8771.14\text{ m}', r'&\approx 8771.41\text{ m}'), (r'8771.14^2-2\times 24000\times 8771.14', r'8771.41^2-2\times 24000\times 8771.41')], [],
  r'$b$ was written $8771.14$ (digits swapped); it is $8771.41$. The answer $30\,390$ m is unchanged', None),
 (7647, [(r"At $x=3$, $y''=12>0$, so a local minimum.", r"At $x=3$, $y''=12>0$, so a local minimum." + '\n\n' + r'$y(-1)=0$ and $y(3)=4^2\times(-2)=-32$.' + '\n' + r'$$\therefore\ \text{local maximum at } (-1,0),\ \text{local minimum at } (3,-32)$$')], [],
  r'the guideline gave only $x=-1$ and $x=3$, not the stationary points $(-1,0)$ and $(3,-32)$', None),
]
for sid, lat, crit, note, extra in C17:
    if db.execute("select 1 from solutions where id=? and meta_json like '%\"corrected\"%'", (sid,)).fetchone(): continue
    apply(sid, lat, crit, note, extra)
    m = json.loads(db.execute('select meta_json from solutions where id=?', (sid,)).fetchone()[0])
    if 'corrected' not in m: continue   # skipped by apply (re-run)
    m['overwritten_from_source'] = m['corrected']
    db.execute('update solutions set meta_json=? where id=?', (json.dumps(m, ensure_ascii=False), sid))
if db.execute("select is_correct from mcq_options where question_id=4916 and label='A'").fetchone()[0]:   # 2021 King's AT3 Q5: key A -> C
    db.execute("update mcq_options set is_correct=(label='C') where question_id=4916")
# Batch 18 (24 Nov, same night): the verifier's 34 findings on 2020 Fort Street, Girraween, Gosford, Grafton, Hunters Hill, Hurlstone,
# James Ruse, Killara and Cherrybrook AT3, checked by hand. Your calls: Gosford Q30 ($60 or $50), Grafton Q10 (monthly deposits, no option
# fits), Hurlstone Q27 (f is not a density: it integrates to 3.75).
# Fort Street AT4: the school's multiple-choice workings for Q1-10 were stored on the written-response questions Q1-10 (the parse merged
# the two numberings); the multiple-choice questions already have their own worked solutions, so the misplaced copies are removed.
def _sol8054(l, c):   # 2020 Hunters Hill AT4 Q14: asks for the SAMPLE standard deviation; the working gave the population one
    return (r"""Total number of points $= 14$.

\extable{Ts8054_1}

Mean:
$$\begin{aligned} \bar{x} &= \dfrac{0\times3+1\times2+2\times4+3\times2+4\times2+5\times1}{14} \\ &= \dfrac{29}{14}=2\dfrac{1}{14} \\ &\approx 2.1 \end{aligned}$$
Sample standard deviation (calculator, $s_x$):
$$\begin{aligned} s &= \sqrt{\dfrac{\sum x^2-n\bar{x}^2}{n-1}} = \sqrt{\dfrac{93-14\left(\frac{29}{14}\right)^2}{13}} \\ &\approx 1.59 \\ &\approx 1.6 \end{aligned}$$
(The population standard deviation, $\sigma\approx1.5$, is not what the question asks for.)""", c)
C18 = [
 (7865, [(r'The graph has endpoints $(1,20)$ and $(12,20)$', r'The graph has endpoints $(1,19.3)$ and $(12,20)$ (from $T(1)=7\sin\left(\frac{\pi}{6}+1.5\right)+13\approx19.3$ and $T(12)\approx20.0$)')], [],
  r'the left endpoint was given as $(1,20)$; $T(1)\approx19.3$', None),
 (7918, [(r'The shaded region is triangle $ACD$ less the area under the curve from $0$ to $2$.',
          r'The shaded region is triangle $ACD$ less the area under the curve from $5$ to $7$. The parabola is symmetric about $x=\dfrac72$, so that area equals the area from $0$ to $2$, found in part (c).')], [],
  r'the working said the area subtracted is the area under the curve from 0 to 2; it is the area from 5 to 7, equal to it by symmetry about $x=\dfrac72$', None),
 (7979, [(r'\dfrac{dV}{dr}=13.46>0', r'\dfrac{dV}{dr}\approx64.1>0')], [], r'$\dfrac{dV}{dr}$ at $r=\sqrt{\dfrac{240}{\pi}}$ was given as $13.46$; it is about $64.1$ (still positive)', None),
 (8022, [(r'e^{0.3t} &\approx 24.9001 \\ 0.3t &= \ln 24.9001 \\ t &\approx 10.7162', r'4000e^{0.3t} &= 100\,000+399.435 \\ e^{0.3t} &\approx 25.0999 \\ 0.3t &= \ln 25.0999 \\ t &\approx 10.7429')], [],
  r'$C$ is negative, so $e^{0.3t}=\dfrac{100\,000+399.435}{4000}\approx25.0999$, $t\approx10.743$; the working had $24.9001$ and $10.7162$. The answer, 11 months, is unchanged', None),
 (8230, [(r'25.0998\ldots &= e^{0.3t}', r'25.0999\ldots &= e^{0.3t}'), (r'\ln(25.0998\ldots) &= 0.3t', r'\ln(25.0999\ldots) &= 0.3t'), (r't &= \dfrac{\ln(25.0998\ldots)}{0.3} \\ &= 10.7482\ldots', r't &= \dfrac{\ln(25.0999\ldots)}{0.3} \\ &= 10.7429\ldots')], [],
  r'$\dfrac{\ln 25.0999}{0.3}$ was given as $10.7482$; it is $10.7429$. The answer, 11 months, is unchanged', None),
 (8045, [(r'The guideline circles A.', r'This is the open interval $\left(-\dfrac32,\infty\right)$, option C. (The guideline circles A, which wrongly includes $x=-\dfrac32$.)')], [],
  r'the guideline keyed A, $\left[-\dfrac32,\infty\right)$, but $\ln(2x+3)$ is undefined at $x=-\dfrac32$; the answer is C', None),
 (8052, [(r'Equation of the normal through $(2, 0)$:' + '\n' + r'$$\begin{aligned} y - 0 &= -1(x - 2) \\ y &= -x + 2 \end{aligned}$$',
          r'At $x=2$, $f(2)=\ln 1+2=2$, so the point on the curve is $(2,2)$ (the paper printed $(2,0)$).' + '\n' + r'Equation of the normal through $(2, 2)$:' + '\n' + r'$$\begin{aligned} y - 2 &= -1(x - 2) \\ y &= -x + 4 \end{aligned}$$')], [],
  r'the paper gave the point as $(2,0)$, which is not on the curve; $f(2)=2$, so the normal is $y=-x+4$, not $y=-x+2$', None),
 (8054, [], [], r'the question asks for the sample standard deviation, $s\approx1.6$; the working gave the population value $1.5$ (from the rounded mean), and wrote the mean as $2\dfrac{3}{14}$ instead of $2\dfrac{1}{14}$', _sol8054),
 (8078, [(r'\dfrac{\sin\angle BCA}{14} = \dfrac{\sin 106^\circ}{18}', r'\dfrac{\sin\angle BCA}{14} = \dfrac{\sin 106^\circ}{18.27}'),
         (r'The north line at $C$ makes an angle of $136^\circ - 90^\circ = 46^\circ$ with the line $CB$ direction.', r'The bearing of $B$ from $C$ is $136^\circ+180^\circ=316^\circ$, which is $46^\circ$ north of west.')], [],
  r'the sine rule needs the unrounded $AC=18.27$ to give $47.437^\circ$ (with $18$ it gives $48.4^\circ$), and the $46^\circ$ is measured from the west line, not the north line. The bearing $269^\circ$ is unchanged', None),
 (8083, [(r'$\therefore$ the life expectancy is about 74 years.', r'$\therefore$ the life expectancy is about 73 years (readings from the graph of 72 to 74 are accepted).')], [],
  r'the working found $73.1$ but concluded "about 74 years"', None),
 (8086, [(r'$$\dfrac{d^2A}{dx^2} = -\dfrac{1}{5}e^{-\frac{x}{5}} - \dfrac{1}{5}e^{-\frac{x}{5}} - \dfrac{x}{25}e^{-\frac{x}{5}}$$' + '\n' + r'At $x = 5$ every term is negative, so $\dfrac{d^2A}{dx^2} < 0$ and this is a maximum.',
          r'$$\dfrac{d^2A}{dx^2} = -\dfrac{1}{5}e^{-\frac{x}{5}} - \dfrac{1}{5}e^{-\frac{x}{5}} + \dfrac{x}{25}e^{-\frac{x}{5}} = e^{-\frac{x}{5}}\left(\dfrac{x}{25}-\dfrac{2}{5}\right)$$' + '\n' + r'At $x = 5$, $\dfrac{d^2A}{dx^2} = e^{-1}\left(\dfrac15-\dfrac25\right) = -\dfrac{1}{5e} < 0$, so this is a maximum.')], [],
  r'the second derivative had $-\dfrac{x}{25}e^{-\frac{x}{5}}$ instead of $+\dfrac{x}{25}e^{-\frac{x}{5}}$, so "every term is negative" was false; $A^{\prime\prime}(5)=-\dfrac{1}{5e}<0$ still gives a maximum', None),
 (8089, [(r'&\approx 2449.49 \end{aligned}$$' + '\n' + r'$$\therefore\ P \approx 2450 \text{ white-ants}$$', r'&= 1000\times1.5^2 \\ &= 2250 \end{aligned}$$' + '\n' + r'$$\therefore\ P = 2250 \text{ white-ants}$$')], [],
  r'$1000e^{2\ln1.5}=1000\times1.5^2=2250$; the guideline gave $2449.49$', None),
 (8123, [(r'\cos\angle CBP&=\dfrac{BC}{PB}=\dfrac{7.4}{7.76}\\ \angle CBP&\approx 0.2967', r'\cos\angle CBP&=\dfrac{BC}{PB}=\dfrac{7.422}{7.76}\\ \angle CBP&\approx 0.296')], [],
  r'the working used the rounded $BC=7.4$ but gave $0.2967$ ($\cos^{-1}\dfrac{7.4}{7.76}=0.306$); with $BC=7.422$ it is $0.296$. The answer $0.3$ is unchanged', None),
 (8254, [(r'common ratio $r=\dfrac{-1}{2}\div 1\cdot$ so $r=-\dfrac{1}{2}$', r'common ratio $r=\dfrac{T_2}{T_1}=\dfrac{-1}{2}=-\dfrac{1}{2}$')], [], r'the ratio line was garbled', None),
 (8177, [(r'-1.87^2 \\ &=5.267-3.497 \\ &=1.77', r'-\left(\dfrac{28}{15}\right)^2 \\ &=5.2667-3.4844 \\ &\approx1.78')], [],
  r'the variance subtracted the rounded mean squared ($1.87^2$) and gave $1.77$; with $E(X)=\dfrac{28}{15}$ it is $1.78$', None),
 (8241, [(r'x=6:\ \dfrac{dA}{dx} &= -41.5\ldots<0', r'x=6:\ \dfrac{dA}{dx} &= -4<0')], [], r'$\dfrac{dA}{dx}$ at $x=6$ was given as $-41.5$; it is $\dfrac{100-60-72}{8}=-4$', None),
 (7787, [(r'a median of approximately $73$ km/h (about $72.5$ km/h).', r'a median of approximately $73.6$ km/h ($72.5+5\times\dfrac{20}{90}$; readings of $73$ to $74$ km/h are accepted).')], [],
  r'the parenthesis "about 72.5 km/h" read the boundary where the cumulative frequency is 130, not 150', None),
 (7794, [(r'This is not a valid estimate, as there are numerous outliers in the top right of the graph representing students who are high achievers in both subjects.',
          r'A Maths score of 90 lies inside the range of the data, so this is interpolation, but the estimate is not very reliable: the correlation is only moderate ($r=-0.5$) and the points are widely scattered.')], [],
  r'the reason given (outliers in the top right) does not make an estimate inside the data range invalid; the real limit is the moderate correlation and wide scatter', None),
 (7795, [(r'Students tend to do more poorly in English when they excel in Mathematics, and vice versa.' + '\n\n' + r'This suggests that most students split their time and effort between these subjects, and investing more in one subject means investing less in the other.',
          r'Students with higher Mathematics scores tend to have lower English scores: on average, English is $0.2$ marks lower for each extra Mathematics mark. The correlation is only moderate, and it does not show that one score causes the other.')], [],
  r'the answer read the correlation as causal and never interpreted the gradient ($-0.2$ English marks per Mathematics mark)', None),
]
for sid, lat, crit, note, extra in C18:
    if db.execute("select 1 from solutions where id=? and meta_json like '%\"corrected\"%'", (sid,)).fetchone(): continue
    apply(sid, lat, crit, note, extra)
    m = json.loads(db.execute('select meta_json from solutions where id=?', (sid,)).fetchone()[0])
    if 'corrected' not in m: continue   # skipped by apply (re-run)
    m['overwritten_from_source'] = m['corrected']
    db.execute('update solutions set meta_json=? where id=?', (json.dumps(m, ensure_ascii=False), sid))
db.execute("update data_tables set rows_json=replace(rows_json, '\"-6\", \"0\", \"12\"]', '\"-6\", \"0\", \"6\"]') where id='Ts7880_1'")   # 2020 Girraween Q14: f''(2)=6
db.execute(r"""update parts set latex=replace(latex, 'at the point $(2, 0)$', 'at the point $(2, 2)$') where id=8529""")   # 2020 Hunters Hill Q12: (2,0) is not on the curve
if db.execute("select is_correct from mcq_options where question_id=5325 and label='A'").fetchone()[0]:   # 2020 Hunters Hill Q5: key A -> C
    db.execute("update mcq_options set is_correct=(label='C') where question_id=5325")
db.execute('delete from solutions where id between 7811 and 7820 and question_id between 5193 and 5202 and part_id is null')   # Fort Street MCQ workings on the wrong questions
_GEN18 = [
 (8548, r"""A horizontal point of inflection needs $y'=0$ as well as a change of concavity.
$$\begin{aligned} y'\left(-\dfrac{\pi}{4}\right)&=\cos\left(-\dfrac{\pi}{4}\right)-\sin\left(-\dfrac{\pi}{4}\right)=\dfrac{1}{\sqrt2}+\dfrac{1}{\sqrt2}=\sqrt2\ne0 \\ y'\left(\dfrac{3\pi}{4}\right)&=-\dfrac{1}{\sqrt2}-\dfrac{1}{\sqrt2}=-\sqrt2\ne0 \end{aligned}$$
The gradient is not zero at either point, so they are not horizontal points of inflection.""",
  [[1, "Shows $y'\\ne0$ at both points of inflection"]]),
 (8657, r"""Standardise both values with $\mu=100$, $\sigma=10$:
$$z_1=\dfrac{90-100}{10}=-1,\qquad z_2=\dfrac{120-100}{10}=2$$
$$\begin{aligned} P(90<X<120)&=P(-1<Z<2) \\ &=P(Z<2)-P(Z<-1) \\ &=0.9772-0.1587 \\ &=0.8185 \end{aligned}$$""",
  [[1, "Correct answer"]]),
]
for pid, lat, crit in _GEN18:
    if db.execute('select 1 from solutions where part_id=?', (pid,)).fetchone(): continue
    db.execute('insert into solutions (id,part_id, source, latex, model, prompt_version, criteria_json, meta_json) values (' + NEW_ID('solutions') + ',?,?,?,?,?,?,?)',
               (pid, 'generated', lat, 'claude (session)', 'b18-fix', json.dumps(crit), json.dumps({'generated_note': 'The guideline has no working for this part; written while checking the verifier findings (24 Nov).'})))
# Batch 19 (24 Nov, same night): the verifier's 7 findings on 2020 Knox AT2, Northern Beaches, Moorebank and Oakhill AT1, checked by hand.
# 2020 Knox AT2: the parse left the multiple-choice option texts empty; filled from the paper (Q3(a)'s options are sketches).
def _sol8553(l, c):   # 2020 Northern Beaches AT4 Q17: the working contradicted itself and carried parse debris
    return (r"""By the empirical rule, about $68\%$ of times lie within one standard deviation of the mean, so $16\%$ lie above $65$ minutes and $16\%$ below $55$ minutes.
To finish ahead of $84\%$ of competitors, Ozzie's time must be faster (lower) than $84\%$ of the times, so only $16\%$ are faster than him. That is one standard deviation below the mean:
$$60-5=55\text{ minutes}$$
$$\therefore\ \text{Ozzie's completion time is } 55 \text{ minutes}$$""", c)
def _sol8615(l, c):   # 2020 Oakhill AT1 Q12(iv): the working broke off with "(wait)" and never answered
    return (r"""Set $T = 26$:
$$\begin{aligned} 25 + 2\cos\left(\dfrac{\pi}{8}t\right) &= 26 \\ \cos\left(\dfrac{\pi}{8}t\right) &= \dfrac{1}{2} \end{aligned}$$
The first solution after midnight is in the first quadrant:
$$\begin{aligned} \dfrac{\pi}{8}t &= \dfrac{\pi}{3} \\ t &= \dfrac{8}{3} = 2\text{ h }40\text{ min} \end{aligned}$$
$$\therefore\ \text{the temperature is first } 26^\circ\text{C at 2:40 am}$$""", c)
C19 = [
 (8553, [], [], r'the working said finishing ahead of $84\%$ puts Ozzie one standard deviation above the mean and carried parse debris; he is one standard deviation below, $55$ minutes', _sol8553),
 (8386, [(r'&=0.9162097319\ldots', r'&=0.9162907318\ldots')], [], r'$-\ln 0.4$ was written $0.9162097319$ (digits swapped, as in the guideline); it is $0.9162907318\ldots$', None),
 (8615, [], [], r'the working broke off with "(wait)" and never gave the time; it is $t=\dfrac83$, 2:40 am', _sol8615),
]
for sid, lat, crit, note, extra in C19:
    if db.execute("select 1 from solutions where id=? and meta_json like '%\"corrected\"%'", (sid,)).fetchone(): continue
    apply(sid, lat, crit, note, extra)
    m = json.loads(db.execute('select meta_json from solutions where id=?', (sid,)).fetchone()[0])
    if 'corrected' not in m: continue   # skipped by apply (re-run)
    m['overwritten_from_source'] = m['corrected']
    db.execute('update solutions set meta_json=? where id=?', (json.dumps(m, ensure_ascii=False), sid))
for qid, opts in [(5471, ['$0$', '$1$', '$2$', '$3$']), (5476, ['$3x^2$', r'$\dfrac{x^4}{4}$', r'$\dfrac{t^4}{4}$', '$x^3$']),
                  (5483, ['$y=f(x-3)$ and $y-2=f(x)$', '$y-3=f(x)$ and $y=f(x-2)$', '$y=f(x-3)$ and $y+2=f(x)$', '$y+3=f(x)$ and $y=f(x-2)$']),
                  (5487, ['$y=x^2-6x+15$', '$y=3+6x-x^2$', '$y=6+6x-x^2$', '$y=x^2+6x+9$'])]:
    for lab, t in zip('ABCD', opts):
        db.execute("update mcq_options set latex=? where question_id=? and label=? and trim(coalesce(latex,''))=''", (t, qid, lab))
for lab, n in zip('ABCD', range(1, 5)):   # 2020 Knox AT2 Q3(a): the options are the four sketches (figures 1591_q3a_1..4)
    db.execute("update mcq_options set latex=? where question_id=5481 and label=? and trim(coalesce(latex,''))=''", (r'\exfigure{1591_q3a_%d}' % n, lab))
# Batch 20 (24 Nov, morning): the verifier's 13 findings on 2020 Sydney Boys, Sydney Girls, Sydney Grammar, and the 2026 Baulkham Hills and
# Blacktown Boys AT4, checked by hand. Your calls: 2020 Sydney Girls Q30 (f is not a density) and 2026 Baulkham Hills Q5 (two options fail).
# The two 2026 papers had no school name or task in documents; set to Baulkham Hills High School AT4 and Blacktown Boys High School AT4.
# Their 65 question keys had been assigned as 2026-<school>-TRIAL-Q..; never published or used by the page, so they were removed and
# re-assigned by tools/qkeys.py --assign as 2026-<school>-AT4-Q.. (24 Nov, before the batch's first publish).
db.execute("update documents set school_formal='Baulkham Hills High School', task_code='AT4' where id=1763 and school_formal is null")
db.execute("update documents set school_formal='Blacktown Boys High School', task_code='AT4' where id=1772 and school_formal is null")
def _crit8744(l, c): return (l, [[2, "Correct answer"], [1, "Finds $e^{4k}=\\dfrac32$, or equivalent merit"]])
def _crit8745(l, c): return (l, [[3, "Correct answer"], [2, "Finds $t\\approx6.84$, or equivalent merit"], [1, "Sets up $600=300e^{kt}$, or equivalent merit"]])
def _sol8993(l, c):   # 2026 Baulkham Hills AT4 Q26(e): wrong concavity and no conclusion
    return (r"""$f''(x)=\dfrac{2(1-x^2)}{(x^2+1)^2}<0$ for $|x|>1$, so on $1<x<3$ the curve is concave down (it is concave up only for $-1<x<1$).
The chords used by the Trapezoidal Rule therefore lie below the curve, so the approximation is less than the exact value ($T\approx3.1335<3.1419\ldots$).
$$\therefore\ \text{the approximation is less than the exact value}$$""", c)
def _crit8991(l, c): return (l, [[2, "Correct answer"], [1, "Shows the curve concave up for $-1<x<1$ and concave down for $|x|>1$, or equivalent merit"]])
def _sol9020(l, c):   # 2026 Blacktown Boys AT4 Q16: the guideline worked at x=0; the question asks at x=1
    return (r"""Using the quotient rule, $\dfrac{d}{dx}\left(\dfrac{u}{v}\right)=\dfrac{u'v-uv'}{v^2}$, with
$$\begin{aligned} u&=5e^{2x} & v&=5-x^2\\ u'&=10e^{2x} & v'&=-2x\end{aligned}$$
$$\begin{aligned} \dfrac{dy}{dx}&=\dfrac{(5-x^2)\times 10e^{2x}-5e^{2x}(-2x)}{(5-x^2)^2} \\ &=\dfrac{10e^{2x}(5-x^2+x)}{(5-x^2)^2} \end{aligned}$$
At $x=1$: $y=\dfrac{5e^2}{4}$, so the point is $\left(1,\dfrac{5e^2}{4}\right)$.
$$m_T=\dfrac{10e^2(5-1+1)}{16}=\dfrac{25e^2}{8},\qquad m_N=-\dfrac{8}{25e^2}$$
The normal is
$$y-\dfrac{5e^2}{4}=-\dfrac{8}{25e^2}(x-1)$$
(The school's working found the normal at $x=0$, $x+2y-2=0$, not at the $x=1$ the question asks for.)""", c)
C20 = [
 (8744, [], [], r'the 2-mark part had a single 1-mark criterion (the guideline mislabelled the marks)', _crit8744),
 (8745, [], [], r'the 3-mark part had a single 2-mark criterion (the guideline mislabelled the marks)', _crit8745),
 (8759, [(r'\approx 40.106 \text{ (thousands)}$$' + '\n\n' + r'The source then rounds this to $40.12$ thousand.', r'\approx 40.107 \text{ thousand}$$' + '\n\n' + r'$$\therefore\ \text{about } 40.11 \text{ thousand (2 d.p.)}$$')], [],
  r'the working gave $40.106$ and then $40.12$; $P\left(\dfrac56\right)=40.107\ldots\approx40.11$ thousand', None),
 (8762, [(r'\approx\dfrac{48.78-40.12}{\frac{19}{6}}\\ &\approx2.73', r'\approx\dfrac{48.780-40.107}{\frac{19}{6}}\\ &\approx2.74')], [],
  r'the average rate used the wrong $40.12$ and gave $2.73$; it is $2.74$ thousand per year', None),
 (8797, [(r'\tan\theta &= 2 \\ \theta &\approx 63^\circ', r'\tan\theta &= 2 \\ \theta &\approx 63.43^\circ'),
         (r'AB &= \dfrac{8}{\sin 63^\circ}+\dfrac{1}{\cos 63^\circ} \\ &\approx 11.18 \text{ m}', r'AB &= \dfrac{8}{\frac{2}{\sqrt5}}+\dfrac{1}{\frac{1}{\sqrt5}} = 4\sqrt5+\sqrt5=5\sqrt5 \\ &\approx 11.18 \text{ m}')], [],
  r'the sign-test values were wrong ($-1.6$, $0$ at $63^\circ$, $0.93$); they are $-1.87$ at $60^\circ$, $0$ at $63.43^\circ$ and $0.96$ at $65^\circ$. The minimum $5\sqrt5\approx11.18$ m is unchanged', None),
 (8819, [(r'Jocelyn needs to pay } \$877 \text{ more', r'Jocelyn needs to pay } \$887 \text{ more')], [], r'$5887-5000$ was given as $\$877$; it is $\$887$', None),
 (8946, [(r'is $8.28567$.' + '\n' + r'$$\begin{aligned} FV&=2500\times 8.28567\\ &=\$20\,714.18\end{aligned}$$' + '\n' + r'This is closest to option C.',
          r'is $8.2857$.' + '\n' + r'$$\begin{aligned} FV&=2500\times 8.2857\\ &=\$20\,714.25\end{aligned}$$' + '\n' + r'This is option C.')], [],
  r'the table factor was quoted as $8.28567$ (giving $\$20\,714.18$); the table gives $8.2857$, so $\$20\,714.25$, exactly option C', None),
 (8948, [(r'Using $\cot(270^\circ+x)=-\tan(x)\cdot(-1)$ is not needed; follow the source reduction:', r'Using $\cot(270^\circ+x)=-\cot(90^\circ-x)=-\tan x$ and $\cos(-x)=\cos x$:')], [],
  r'the first line quoted a false identity and leftover notes', None),
 (8991, [], [], r'the criterion said "concave down between $-1<x<1$"; the curve is concave up there and concave down for $|x|>1$', _crit8991),
 (8993, [], [], r'the working said the curve is concave down only for $-1<x<1$ and never concluded; it is concave down on $1<x<3$, so the estimate $3.1335$ is less than the exact $3.1419$', _sol8993),
 (9005, [(r'$$90-80=13\%$$', r'$$93\%-80\%=13\%$$')], [], r'the working read $90-80=13\%$; it is $93\%-80\%=13\%$', None),
 (9020, [], [], r'the guideline found the normal at $x=0$; the question asks at $x=1$: $y-\dfrac{5e^2}{4}=-\dfrac{8}{25e^2}(x-1)$', _sol9020),
 (9046, [(r'\sin S&=\dfrac{LB\sin 46^\circ}{LS} \\ &=0.9964 \\ S&\approx 85^\circ', r'\sin S&=\dfrac{LB\sin 46^\circ}{LS} \\ &=0.9964'),
         (r'The bearing of Liam from Sophie is' + '\n' + r'$$118^\circ+85^\circ=203^\circ$$', r'$LB$ is the longest side and $LB^2\approx30.69\times10^6>LS^2+SB^2\approx28.46\times10^6$, so $S$ is obtuse (the ambiguous case): $S\approx180^\circ-85.5^\circ=94.5^\circ$.' + '\n' + r'The bearing of Liam from Sophie is' + '\n' + r'$$118^\circ+94.5^\circ\approx213^\circ$$'),
         (r'the bearing of Liam from Sophie is } 203^\circ', r'the bearing of Liam from Sophie is } 213^\circ')], [],
  r'the sine rule gave $S\approx85^\circ$, but $S$ is obtuse (ambiguous case): $S\approx94.5^\circ$, so the bearing is $213^\circ$, not $203^\circ$', None),
]
for sid, lat, crit, note, extra in C20:
    if db.execute("select 1 from solutions where id=? and meta_json like '%\"corrected\"%'", (sid,)).fetchone(): continue
    apply(sid, lat, crit, note, extra)
    m = json.loads(db.execute('select meta_json from solutions where id=?', (sid,)).fetchone()[0])
    if 'corrected' not in m: continue   # skipped by apply (re-run)
    m['overwritten_from_source'] = m['corrected']
    db.execute('update solutions set meta_json=? where id=?', (json.dumps(m, ensure_ascii=False), sid))
db.execute("""update data_tables set rows_json=? where id='Ts8797_1'""", (json.dumps([["\\theta", "60^\\circ", "63.43^\\circ", "65^\\circ"], ["\\dfrac{d\\,AB}{d\\theta}", "-1.87", "0", "0.96"]]),))
db.execute("""update data_tables set rows_json=? where id='Ts9001_1'""", (json.dumps([["a", "0.5", "\\dfrac{2}{\\sqrt{15}}", "0.6"], ["\\dfrac{dT}{da}", "-0.0019", "0", "0.0093"], ["\\text{slope}", "\\backslash", "\\_", "/"]]),))
# Standard batch 2 (run s2, 24 Nov; owner: "go on one"): the verifier's 2 findings on the 2019, 2025 and 2026 NESA HSC Standard 2 papers,
# checked by hand. 2019 Q22: NESA's working names no triangle; our formatted copy named them the wrong way round. 2025 Q35: NESA's
# guideline rounds theta to 60 degrees before the second sine rule and gives 35.29 m; unrounded it is 35.03 m (the cosine rule agrees).
# Owner 12 Nov: "if you are certain the source is wrong and your maths is right, just overwrite it".
def _sol9145(l, c):   # 2025 NESA HSC Standard 2 Q35: no rounding before the second sine rule
    return (l.replace(r'$$\theta = 59.81\ldots^\circ \approx 60^\circ$$', r'$$\theta = 59.813\ldots^\circ$$')
             .replace(r'$$\angle PTA = 180^\circ - 60^\circ = 120^\circ$$', r'$$\angle PTA = 180^\circ - 59.813\ldots^\circ = 120.186\ldots^\circ$$')
             .replace(r'&= 180^\circ - 120^\circ - 36^\circ \\ &= 24^\circ', r'&= 180^\circ - 120.186\ldots^\circ - 36^\circ \\ &= 23.813\ldots^\circ')
             .replace(r'\dfrac{TA}{\sin 24^\circ}', r'\dfrac{TA}{\sin 23.813\ldots^\circ}')
             .replace(r'\times \sin 24^\circ \\ &\approx 35.29 \text{ m}', r'\times \sin 23.813\ldots^\circ \\ &= 35.032\ldots \\ &\approx 35.03 \text{ m}'), c)
C21 = [
 (9083, [(r'In right-angled triangle $ABC$, by Pythagoras', r'In right-angled triangle $ADC$, by Pythagoras'), ('In triangle $ADC$,\n', 'In right-angled triangle $ABC$,\n')], [],
  r'the working found $AC$ "in triangle $ABC$" and $\theta$ "in triangle $ADC$"; it is the other way round ($AC$ from triangle $ADC$, $\cos\theta=\dfrac{4.9}{6.5}$ in triangle $ABC$)', None),
 (9145, [], [], r'the guideline rounded $\theta=59.81^\circ$ to $60^\circ$ before the second sine rule and gave $TA\approx35.29$ m; unrounded, $\angle TPA=23.81^\circ$ and $TA\approx35.03$ m (the cosine rule agrees)', _sol9145),
]
for sid, lat, crit, note, extra in C21:
    if db.execute("select 1 from solutions where id=? and meta_json like '%\"corrected\"%'", (sid,)).fetchone(): continue
    apply(sid, lat, crit, note, extra)
    m = json.loads(db.execute('select meta_json from solutions where id=?', (sid,)).fetchone()[0])
    if 'corrected' not in m: continue   # skipped by apply (re-run)
    m['overwritten_from_source'] = m['corrected']
    db.execute('update solutions set meta_json=? where id=?', (json.dumps(m, ensure_ascii=False), sid))
# Checker flags 24 Nov late morning (Steve: "yes do that"), fixed in Steve's session:
# 2020 Blacktown Boys AT4 Q29: "ake it os that the total marks is 4" (parts are 1 + 3)
db.execute("update questions set marks_total=4 where id=5057 and marks_total=3")
# 2021 King's AT2 Q2: "Make the table into not a table but a series of equations"
_eq = "$$\\begin{aligned} g'(3)&=0\\\\ g''(3)&=0\\\\ g''(2.99)&=0.02\\\\ g''(3.01)&=0.11 \\end{aligned}$$"
_l = db.execute("select latex from parts where id=7831").fetchone()[0]
if "\\extable{Tp7831_1}" in _l: db.execute("update parts set latex=? where id=7831", (_l.replace("\\extable{Tp7831_1}", _eq),))
# 2021 King's AT3 Q1: "Make the table the actual choices": the options are the table's rows
_l = db.execute("select latex from parts where id=7855").fetchone()[0]
if "\\extable{1035_q1_t1}" in _l: db.execute("update parts set latex=? where id=7855", (_l.replace("\n\n\\extable{1035_q1_t1}", "").replace("\\extable{1035_q1_t1}", ""),))
db.execute("update questions set options_layout='table', options_table_json=? where id=4912", (json.dumps({"headers": ["Horizontal translation of 2 units", "Vertical translation of 5 units"],
           "rows": {"A": ["Left", "Up"], "B": ["Right", "Up"], "C": ["Left", "Down"], "D": ["Right", "Down"]}}),))
# 2021 Ryde AT4 Q12(a) solution: "make the table in the solution for a look like the one that is given to the student except filled in"
db.execute("update data_tables set header_rows=1, label_col=1, rows_json=? where id='Ts7457_1'", (json.dumps(
    [["\\diag{\\text{Jacob}}{\\text{Noel}}", "1", "2", "3", "4", "5", "6"]] + [[str(j)] + [f"{j},{n}" for n in range(1, 7)] for j in range(1, 7)]),))
# 2020 Gosford AT4 Q30(a): owner 24 Nov "Trust his call on the gosford paper" (checker flag "Make the answer50 for part a"): $50 to the
# nearest $10 (the Your call 5283 is closed)
_l = db.execute("select latex from solutions where id=7973").fetchone()[0]
_old = "The source guideline gives the withdrawal as $\\$60$.\n$$\\therefore\\ \\text{withdrawal}=\\$60$$"
if _old in _l:
    db.execute("update solutions set latex=? where id=7973", (_l.replace(_old, "To the nearest $\\$10$, $52.79\\approx50$.\n$$\\therefore\\ \\text{withdrawal}=\\$50$$\n(The school's guideline gave $\\$60$.)"),))
# Standard batch 3 (run s3, 24 Nov evening; owner: "Just go and run 8 batches, its fine."): the verifier's 13 findings on 2024 William
# Clarke AT3, 2024 Oakhill AT1/AT2, 2024 CTHS AT1/AT3 and 2023 Knox AT1/AT2, checked by hand. Owner 12 Nov: "if you are certain the
# source is wrong and your maths is right, just overwrite it". Redraws fixed in state/tikz/tex: 494_q9_s1 (the school's network drew
# the 310 edge A-D; the table has A-E) and 719_q12_s1 (edge B-E had no 4500). Your call: 2023 Knox AT1 Q3(a) (17 or 47 days).
def _sol9367(l, c):   # 2024 CTHS AT3 Q23(a): the school's working answered another version (area of ABO only)
    return (r"""\exfigure{719_q23_s1}
The angles at $O$ between neighbouring rays are the differences of the bearings:
$$\begin{aligned} \angle AOB &= 360^\circ-316^\circ+58^\circ = 102^\circ \\ \angle BOC &= 125^\circ-58^\circ = 67^\circ \\ \angle COD &= 238^\circ-125^\circ = 113^\circ \\ \angle DOA &= 316^\circ-238^\circ = 78^\circ \end{aligned}$$
Using $A=\dfrac12ab\sin C$ for each triangle:
$$\begin{aligned} A &= \tfrac12(84)(57)\sin102^\circ+\tfrac12(57)(62)\sin67^\circ+\tfrac12(62)(77)\sin113^\circ+\tfrac12(77)(84)\sin78^\circ \\ &= 2341.68\ldots+1626.53\ldots+2197.24\ldots+3163.32\ldots \\ &= 9328.79\ldots \\ &\approx 9329 \text{ m}^2 \end{aligned}$$""", c)
def _sol9368(l, c):   # 2024 CTHS AT3 Q23(b): follows from the whole area
    return (r"""The council takes $10\%$, leaving $90\%$ of the land.
$$0.90 \times 9329 = 8396.1 \text{ m}^2$$
$$\dfrac{8396.1}{550} = 15.26\ldots$$
Only whole sections of at least $550 \text{ m}^2$ count, so round down.
$$\therefore\ 15 \text{ sections}$$""", c)
def _sol9312(l, c):   # 2024 Oakhill AT2 Q31: 13 April (included) to 30 April is 18 days
    return (l.replace(r'This balance accrues interest for $11$ days.', r'This balance accrues interest from 13 April to 30 April, $18$ days (both included).')
             .replace(r'A &= 349.91\left(1 + \dfrac{0.185}{365}\right)^{11} \\ &= \$351.87', r'A &= 349.91\left(1 + \dfrac{0.185}{365}\right)^{18} \\ &= \$353.12'), c)
def _sol9376(l, c):   # 2023 Knox AT1 Q3(a): the 30 interest-free days are 15 Oct to 13 Nov
    return (r"""The interest-free period is the first 30 days, 15 October to 13 November. Interest is then charged from 14 November to 30 November, which is 17 days (both dates counted).
$$\begin{aligned} FV &= 1405.95\left(1 + \dfrac{0.128}{365}\right)^{17} \\ &= \$1414.36 \end{aligned}$$
This matches option B.""", c)
C22 = [
 (9391, [(r'$$m = \dfrac{27000}{9} = 3000$$', r'$$m = -\dfrac{27\,000}{9} = -3000$$')], [], r'the gradient was given as $3000$; the line falls, so it is $-3000$ (a fall of $\$3000$ per year)', None),
 (9252, [(r'E &= 19-7-6 = 3', r'E &= 19-7-6 = 6')], [], r'$19-7-6$ was written as $3$; it is $6$ (the answer $F$ is unchanged)', None),
 (9266, [(r'\text{Cost} &= 0.295\times 1.8\times 4 \\ &= \$2.12', r'\text{Cost} &= 0.295\times 1.8\times 4\times 30 \\ &= \$63.72')], [], r'the working costed one day ($\$2.12$), as the school did; for the 30 days of June it is $\$63.72$', None),
 (9294, [(r'673.08 \times 52 &\approx \$35\,000', r'673.08 \times 52 &= \$35\,000.16'), (r'\text{Refund} &= 35\,000 - 31\,075.23', r'\text{Refund} &= 35\,000.16 - 31\,075.23')], [], r'PAYG was rounded to $\$35\,000$, which gives $\$3924.77$; it is $\$35\,000.16$, so the refund is $\$3924.93$', None),
 (9317, [(r'S &= 34\,000 - 2600 \times 6 \\ &= \$18\,400', r'S &= 34\,600 - 2600 \times 6 \\ &= \$19\,000')], [], r'the working used $\$34\,000$; the car cost $\$34\,600$, so it is worth $\$19\,000$', None),
 (9318, [(r'29\,810 &= 34\,000(1 - r)^4 \\ \dfrac{29\,810}{34\,000} &= (1 - r)^4 \\ r &= 1 - \sqrt[4]{\dfrac{29\,810}{34\,000}} \\ &\approx 0.032', r'29\,810 &= 34\,600(1 - r)^4 \\ \dfrac{29\,810}{34\,600} &= (1 - r)^4 \\ r &= 1 - \sqrt[4]{\dfrac{29\,810}{34\,600}} \\ &\approx 0.0366'), (r'r = 3.2\%', r'r = 3.7\%')], [], r'the working used $\$34\,000$; with $\$34\,600$ the rate is $3.7\%$, not $3.2\%$', None),
 (9312, [], [], r'the $\$349.91$ balance was charged for $11$ days; 13 to 30 April (both included) is $18$ days, so the closing balance is $\$353.12$', _sol9312),
 (9376, [], [], r'the working charged interest for 15 to 31 October inside the interest-free period; the 17 days are 14 to 30 November (key B unchanged)', _sol9376),
 (9367, [], [], r'the school worked another version of the question (area of triangle $AOB$ only, $2342$ m$^2$); the subdivision is all four triangles, $9329$ m$^2$', _sol9367),
 (9368, [], [], r'follows from the whole area: $0.9\times9329\div550=15.26$, so $15$ sections, not $3$', _sol9368),
]
for sid, lat, crit, note, extra in C22:
    if db.execute("select 1 from solutions where id=? and meta_json like '%\"corrected\"%'", (sid,)).fetchone(): continue
    apply(sid, lat, crit, note, extra)
    m = json.loads(db.execute('select meta_json from solutions where id=?', (sid,)).fetchone()[0])
    if 'corrected' not in m: continue   # skipped by apply (re-run)
    m['overwritten_from_source'] = m['corrected']
    db.execute('update solutions set meta_json=? where id=?', (json.dumps(m, ensure_ascii=False), sid))
if db.execute("select is_correct from mcq_options where question_id=6093 and label='C'").fetchone()[0]:   # 2024 Oakhill AT2 Q1: key C -> D
    db.execute("update mcq_options set is_correct=(label='D') where question_id=6093")   # 0.002073 to 2 s.f. is 2.1 x 10^-3 (the school circled C)
# Standard batch 4 (run s4, 24 Nov evening): the verifier's 11 findings on 2023 William Clarke AT1/AT3 and 2023 Oakhill AT2/AT3, checked
# by hand. Your calls: William Clarke 2023 AT3 Q3 (types of walks, key D) and Oakhill 2023 AT2 Q24 (scale-drawing sides). Left as the
# school has them: Oakhill AT2 Q31(b) 'moderate negative' (read off a scatterplot; the checker sees it in Review).
def _sol9506(l, c):   # 2023 Oakhill AT2 Q9: the 48 degrees is measured from due south at A
    return (r"""The $48^\circ$ at $A$ is measured from due south ($AC$), so the bearing of $B$ from $A$ is
$$180^\circ - 48^\circ = 132^\circ$$
The bearing of $A$ from $B$ is the reverse direction.
$$\begin{aligned} \text{Bearing of } A \text{ from } B &= 132^\circ + 180^\circ \\ &= 312^\circ \end{aligned}$$
So the correct option is D.""", c)
def _sol9476(l, c):   # 2023 William Clarke AT3 Q9(a): the table starts from A_0 = 0
    return (r"""Convert the annual rate to a quarterly rate.
$$\begin{aligned} r &= \dfrac{3.2\%}{4} \\ &= 0.8\% \end{aligned}$$
Each quarter the balance earns $0.8\%$ interest, so it is multiplied by $1.008$, and then the $\$2450$ payment is added at the end of the quarter. Starting from $A_0 = 0$:
$$\begin{aligned} A_1 &= 0(1.008) + 2450 = 2450 \\ A_2 &= 2450(1.008) + 2450 = 4919.60 \end{aligned}$$
$$\therefore\ A_{n+1} = A_n(1.008) + 2450$$""", c)
def _sol9522(l, c):   # 2023 Oakhill AT2 Q19(d): 16 degrees is outside the data
    return (l.replace(r'This is a reasonable prediction considering the colder weather and $D$ not being a negative value.',
                      r'The recorded temperatures run from $21^\circ$ to $39^\circ$, so $16^\circ$ is outside the data: this is extrapolation, and the linear trend may not hold that far out. The prediction may therefore not be reliable.'), c)
C23 = [
 (9506, [], [], r'the working said the bearing of $B$ from $A$ is $48^\circ$; the $48^\circ$ is measured from due south, so it is $132^\circ$ (key D, $312^\circ$, unchanged)', _sol9506),
 (9476, [], [], r'the working started from $A_0=2450$; the table starts from $A_0=0$', _sol9476),
 (9478, [('\nOr\n' + r'$$\begin{aligned} I &= \$12447.57 - \$9800 \\ &= \$2647.58 \end{aligned}$$', '')], [], r'a second answer, $\$12447.57-\$9800=\$2647.58$, used the balance after 5 payments; the interest over the year is $\$118.23$', None),
 (9479, [(r'$\$9918.23$ or $\$12447.58$' + '\n\n' + r'Or $\$7408.96$ if interest was calculated correctly in part (c).', r'After 3 quarters, $A_3 = 4919.60\times1.008+2450$:' + '\n' + r'$$\therefore\ \$7408.96$$')], [], r'the answer was "$\$9918.23$ or $\$12447.58$"; after 3 quarters the balance is $A_3=\$7408.96$', None),
 (9443, [(r'$$480\,000 \text{ m}^2 - 540\,000 \text{ m}^2$$', r'$$400\,000 \text{ m}^2 - 540\,000 \text{ m}^2$$')], [], r'the range did not match part (a): $40$ to $54$ ha is $400\,000$ to $540\,000$ m$^2$', None),
 (9522, [], [], r'the answer called it a reasonable prediction; $16^\circ$ is outside the data ($21^\circ$ to $39^\circ$), so it is extrapolation and may be unreliable', _sol9522),
 (9528, [(r'7 \text{ hours}', r'7 \text{ pupils}')], [], r'the answer was given in hours; the question asks how many pupils', None),
 (9552, [('Alternatively, using the cosine rule:\n' + r'$$\begin{aligned} \cos\theta &= \dfrac{16^2 + 40^2 - 26^2}{2(16)(40)} \\ \theta &= \cos^{-1}\left(\dfrac{59}{64}\right) \\ &= 22.7982\ldots \end{aligned}$$' + '\n' + r'$$\begin{aligned} \text{bearing from } M \text{ to } L &= 105 - 23 \\ &= 082^\circ \end{aligned}$$', ''),
         (r'\dfrac{\sin\theta}{26} &= \dfrac{\sin 140^\circ}{40} \\ \theta &= \sin^{-1}\left(\dfrac{26\sin 140^\circ}{40}\right) \\ &= 24.6965\ldots', r'\dfrac{\sin\theta}{26} &= \dfrac{\sin 140^\circ}{39.615\ldots} \\ \theta &= \sin^{-1}\left(\dfrac{26\sin 140^\circ}{39.615\ldots}\right) \\ &= 24.95\ldots')], [],
  r'a second answer, $082^\circ$, came from the cosine rule with $ML$ rounded to $40$; with $ML=39.615\ldots$ both rules give $\angle CML=24.95^\circ$ and the bearing $080^\circ$', None),
 (9562, [(r'&\approx 542.389 \text{ cm}^3', r'&= 36\pi + 108\pi = 144\pi \\ &\approx 452.389 \text{ cm}^3'), (r'\dfrac{1}{3}\times 542.389', r'\dfrac{1}{3}\times 452.389')], [], r'the capsule volume was written $542.389$; it is $144\pi\approx452.389$ cm$^3$ (the answer $150.80$ cm$^3$ is unchanged)', None),
]
for sid, lat, crit, note, extra in C23:
    if db.execute("select 1 from solutions where id=? and meta_json like '%\"corrected\"%'", (sid,)).fetchone(): continue
    apply(sid, lat, crit, note, extra)
    m = json.loads(db.execute('select meta_json from solutions where id=?', (sid,)).fetchone()[0])
    if 'corrected' not in m: continue   # skipped by apply (re-run)
    m['overwritten_from_source'] = m['corrected']
    db.execute('update solutions set meta_json=? where id=?', (json.dumps(m, ensure_ascii=False), sid))
# 2023 Oakhill AT3 Q14(c) (part 10059) had no solution: the school's key answers another version (EST 6, LST 8)
if not db.execute('select 1 from solutions where part_id=10059').fetchone():
    db.execute("insert into solutions(id,part_id, question_id, source, latex, model, prompt_version, criteria_json, meta_json) values (" + NEW_ID('solutions') + ",10059, 6283, 'generated', ?, 'claude-opus-5-5', 'by-hand-s4', ?, ?)",
               (r"""$X$ can start once $C$ and $D$ are both finished: the earliest start time there is $8$ hours ($B$ then $D$: $2+6$).
It must finish by the latest start time of $H$, which is $13-2=11$ hours, so its latest start time is $11-2=9$ hours.
$$\therefore\ X \text{ runs from the node where } C \text{ and } D \text{ end to the node where } F \text{ ends (the start of } H\text{), parallel to } F$$""",
                json.dumps([[1, "Correct edge drawn"]]), json.dumps({'generated_note': "Written by hand on 24 Nov: the school's key answered a version of the question with EST 6 and LST 8."})))
# Standard batch 5 (run s5, 24 Nov late evening): the verifier's 14 findings on 2023 King's AT2/AT3/AT4, CTHS AT1/AT3, Western Maths
# and MathsBank AT4, checked by hand. Your call: King's 2023 AT3 Q31 (the two conditions give m = -20, c = 200, off the printed grid).
# Left as the schools have them: CTHS AT1 Q10 (stamp duty rounding: the table gives no "or part thereof") and Q12(d) (bar labels).
def _sol9702(l, c):   # 2023 King's AT3 Q28(b): h comes from the area formula
    return (r"""Set $A=8$ in $A=0.5h^2+3h$:
$$\begin{aligned} 0.5h^2+3h &= 8 \\ h^2+6h-16 &= 0 \\ (h+8)(h-2) &= 0 \end{aligned}$$
so $h=2$ (a height is positive). Then $A=\dfrac12bh$ gives $8=\dfrac12 b(2)$, so $b=8$.

Each equal side $x$ is the hypotenuse of a right-angled triangle with sides $2$ and $4$ (half the base):
$$x^2=2^2+4^2$$
so $x=\sqrt{20}$.
$$\begin{aligned} P &= \sqrt{20}+\sqrt{20}+8 \\ &= 16.9 \text{ cm} \end{aligned}$$""", c)
def _sol9798(l, c):   # 2023 MathsBank AT4 Q35(b): B->Exit +5 leaves the cut around Entry, C, E at 29
    return (r"""Two cuts are below $30$ (with $x=3$):
$$\begin{aligned} A\to D,\ B\to D,\ B\to\text{Exit},\ E\to\text{Exit}: &\quad 7+3+8+5=23 \\ \text{Entry}\to A,\ \text{Entry}\to B,\ E\to B,\ E\to\text{Exit}: &\quad 11+10+3+5=29 \end{aligned}$$
$E\to\text{Exit}$ is on both, so increase it by $5$: the cuts become $28$ and $34$.
Then increase $A\to D$ by $2$ (or $B\to D$, or $B\to\text{Exit}$, by $2$): the first cut becomes $30$, and every other cut is at least $30$.
$$\therefore\ E\to\text{Exit}\ +5 \text{ and } A\to D\ +2$$
(Increasing $B\to\text{Exit}$ by $5$ instead, as the school's key does, leaves the second cut at $29$; $B\to\text{Exit}\ +5$ with $E\to\text{Exit}\ +2$ also works.)""", c)
C24 = [
 (9630, [(r'$$\therefore\ n = 5 \text{ years}$$', r'Solving $200(1.2)^t=500$ gives $t=\dfrac{\ln 2.5}{\ln 1.2}\approx5.03$.' + '\n' + r'$$\therefore\ \text{just over } 5 \text{ years (the population passes } 500 \text{ early in the 6th year)}$$')], [], r'the working showed $P(5)=497.7<500$ and then answered $5$ years; it passes $500$ at $t\approx5.03$, just over $5$ years', None),
 (9682, [(r'A &= \dfrac{1}{2}\times 11\times 23\times\sin 95^\circ \\ &= 126 \text{ cm}^2', r'A &= \dfrac{1}{2}\times 11\times 22.54\ldots\times\sin 95^\circ \\ &= 123.5\ldots \\ &\approx 124 \text{ cm}^2')], [], r'the area used the rounded $x=23$ and gave $126$ cm$^2$; with $x=22.54\ldots$ it is $124$ cm$^2$', None),
 (9684, [(r"so the bacteria reach 20 million on day 5 (the guideline marks it on the graph and labels it 'Day 4').", r"$2^x=20$ at $x\approx4.3$: the bacteria reach 20 million about $4.3$ days in, during day 5, after 4 full days (the guideline labels the point 'Day 4').")], [], r'the text said day 5 while the guideline drawing says Day 4; $x\approx4.3$ (during day 5, after 4 full days) is now stated', None),
 (9694, [(r'$$8+4+9+4=25$$', r'$$LS + KA + GK + LK + KE = 4+4+5+6+6 = 25$$')], [], r'the working $8+4+9+4$ had only 4 edges for 6 towns; the tree is $LS, KA, GK, LK, KE$, total $25$', None),
 (9702, [], [], r'the working said solving $0.5h^2+3h=8$ was not needed and took $h=2$ from $b=8$; $h=2$ comes from $h^2+6h-16=0$', _sol9702),
 (9851, [(r'&= \$5809.47', r'&= \$5809.46')], [], r'$6167.78\div1.005^{12}=5809.4649$, so $\$5809.46$', None),
 (9909, [('The table only has rates per month, so the rate per period is', 'The question says compounding annually, but the table (and the answer key) work per month, so this takes $0.30\\%$ per month:')], [], r'the working did not say it treats $3.6\%$ p.a. as $0.3\%$ per month, against the question\'s "compounding annually"', None),
 (9651, [('\n\n' + r'Alternatively, $x = \dfrac{16}{\sin 39^\circ} \approx 25.4$ using the rounded angle.', '')], [], r'a second answer $25.4$ (from the rounded angle) was given beside $25.6$', None),
 (9600, [(r'$$26 \text{ passengers}$$', r'At $26$ passengers the profit is $\$0$, so at least $27$ are needed.' + '\n' + r'$$27 \text{ passengers}$$')], [], r'the answer said $26$; at $26$ passengers revenue equals cost, so the minimum for a profit is $27$', None),
 (9798, [], [], r'the key said $B\to$Exit must go up by $5$; that leaves the cut around Entry, $C$, $E$ at $29$; $E\to$Exit $+5$ with $A\to D$ $+2$ reaches $30$', _sol9798),
]
for sid, lat, crit, note, extra in C24:
    if db.execute("select 1 from solutions where id=? and meta_json like '%\"corrected\"%'", (sid,)).fetchone(): continue
    apply(sid, lat, crit, note, extra)
    m = json.loads(db.execute('select meta_json from solutions where id=?', (sid,)).fetchone()[0])
    if 'corrected' not in m: continue   # skipped by apply (re-run)
    m['overwritten_from_source'] = m['corrected']
    db.execute('update solutions set meta_json=? where id=?', (json.dumps(m, ensure_ascii=False), sid))
# 2023 King's AT3 Q29(a): the paper printed A = 40x - 20x^2; the working (and the graph) give 40x - 2x^2
db.execute("update parts set latex=replace(latex, 'A = 40x - 20x^2', 'A = 40x - 2x^2') where id=10189 and latex like '%A = 40x - 20x^2%'")
# Standard batch 6 (run s6, 24 Nov late evening): the verifier's 9 findings on the 2022 Standard 2 trials (Blacktown Boys, Hunters Hill,
# Hurlstone, Killara) and 2022 Knox AT1, checked by hand. Redraw fixed: 827_q40_s1 (activity C is 3 days, the school wrote 5).
# Left as the schools have them: Killara Q23 (7:21 or 7:22 am), Blacktown Boys Q18 criteria (2 marks over 4 one-word parts),
# Knox AT1 Q6(a) working (key C right).
C25 = [
 (9996, [(r'The cost is the hire fee plus $\$2.10$ per person, so $C = 210 + 2.10N$.', r'The total cost is the hire fee plus $\$2.10$ per person, so $C = 210 + 2.10N$ (the question calls $C$ the cost per person, but $C$ here is the total the centre pays).')], [], r'the working used $C$ as the total cost while the question defines it as the cost per person; now said', None),
 (10113, [(r'The $y$-intercept is $16\,747.20$ (or $18\,900$ from the table).', r'The $y$-intercept is $16\,747.20$.')], [], r'an alternative "$18\,900$ from the table" (a data point, not the intercept) was given', None),
 (10118, [(r'AC &= 97.6553\ldots \\ &\approx 97.7 \text{ m}', r'&= 9597.25\ldots \\ AC &= 97.9655\ldots \\ &\approx 98.0 \text{ m}'), (r'\text{the length of } AC \text{ is } 97.7 \text{ m}', r'\text{the length of } AC \text{ is } 98.0 \text{ m}')], [], r'$AC$ was given as $97.6553$ (a digit dropped), $97.7$ m; it is $97.9655\ldots\approx98.0$ m', None),
 (10224, [(r'\text{Area} &= \dfrac{1}{2}(10.44)(8.7)\sin 40^\circ \\ &= 29.19\ldots \text{ km}^2 \\ &= 29\,191\,556 \text{ m}^2', r'\text{Area} &= \dfrac{1}{2}(10.4366\ldots)(8.7)\sin 40^\circ \\ &= 29.182\,073\ldots \text{ km}^2 \\ &= 29\,182\,073 \text{ m}^2'), (r'\text{area} \approx 29\,191\,556 \text{ m}^2', r'\text{area} \approx 29\,182\,073 \text{ m}^2')], [], r'the area used $BC$ rounded to $10.44$ and gave $29\,191\,556$ m$^2$; to the nearest m$^2$ (unrounded $BC$) it is $29\,182\,073$ m$^2$', None),
 (10225, [(r'&= \$1112.54 \\ \text{Total} &= 1112.54 \times 24', r'&= \$1112.544\ldots \\ \text{Total} &= 1112.544\ldots \times 24'), (r'&= \$772.27 \\ \text{Total} &= 772.27 \times 36', r'&= \$772.268\ldots \\ \text{Total} &= 772.268\ldots \times 36')], [], r'$1112.54\times24$ and $772.27\times36$ do not give the totals shown; the totals use the unrounded instalments $1112.544\ldots$ and $772.268\ldots$', None),
]
for sid, lat, crit, note, extra in C25:
    if db.execute("select 1 from solutions where id=? and meta_json like '%\"corrected\"%'", (sid,)).fetchone(): continue
    apply(sid, lat, crit, note, extra)
    m = json.loads(db.execute('select meta_json from solutions where id=?', (sid,)).fetchone()[0])
    if 'corrected' not in m: continue   # skipped by apply (re-run)
    m['overwritten_from_source'] = m['corrected']
    db.execute('update solutions set meta_json=? where id=?', (json.dumps(m, ensure_ascii=False), sid))
# Standard batch 7 (run s7, 25 Nov just after midnight): the verifier's 29 findings on 2022 Knox AT2/AT3, NEAP AT4, William Clarke AT1,
# Oakhill AT1 and Manly Campus AT4, checked by hand. Your calls: Knox 2022 AT3 Q5(b) and Q7, NEAP 2022 Q27 and Q33 (see open_decisions).
# Left as the schools have them: Knox AT3 Q1(c) (porch measured off the plan), NEAP Q20 (limits of accuracy; old syllabus), NEAP Q32(c)
# (rounding up for a target), Knox AT3 Q7(b) explanation.
# 2022 William Clarke AT1 has a Part A (finance) and a Part B (trigonometry) with the same question numbers: the load put Part A's school
# solutions (10488-10498) on Part B's questions and Part B's bearing/triangle drawings on Part A's; Part A had Claude-written solutions.
for k, (sa, qa) in enumerate(zip(range(10488, 10499), range(6897, 6908))):
    if db.execute('select question_id from solutions where id=?', (sa,)).fetchone() == (6908 + k,):
        db.execute('delete from solutions where question_id=? and source=? and id between 10661 and 10671', (qa, 'generated'))
        db.execute('update solutions set question_id=?, part_id=null where id=?', (qa, sa))
for fid, q in ((4106, 6913), (4107, 6914), (4108, 6915), (4109, 6918)):
    db.execute('update figures set question_id=?, part_id=null where id=?', (q, fid))
def _sol10485(l, c):   # 2022 Manly AT4 Q41(c) working
    return (l.split(r'Let $Q$ be the point due north of $S$.')[0] + r"""Let $Q$ be the point due south of $S$. Alternate angles on the parallel north-south lines give $\angle QSR = 53^\circ$.
$$\begin{aligned} \angle QST &= \angle QSR-\angle RST \\ &= 53^\circ - 33^\circ20' \\ &= 19^\circ40' \end{aligned}$$
$$\begin{aligned} \text{bearing of } T \text{ from } S &= 180^\circ + 19^\circ40' \\ &= 199^\circ40'\text{T} \end{aligned}$$
$$\therefore\ \text{the bearing of } T \text{ from } S \text{ is } 199^\circ40'\text{T}$$""", c)
C26 = [
 (10647, [(r'The bearing of $B$ from $S$ is $120^\circ$ and $M$ lies a further $65.19^\circ$ clockwise from $SB$, so the bearing of $M$ from $S$ is' + '\n' + r'$$120^\circ + 65.19^\circ \approx 185.19^\circ \approx 185^\circ$$' + '\n' + r'$$\therefore\ \text{the yacht should sail on a bearing of } 185^\circ$$',
           r'The bearing of $B$ from $S$ is $120^\circ$ and $M$ lies a further $65.19^\circ$ clockwise from $SB$, so the bearing of $M$ from $S$ is' + '\n' + r'$$120^\circ + 65.19^\circ = 185.19^\circ$$' + '\n' + r'The final leg is from $M$ back to $S$, the reverse direction:' + '\n' + r'$$185.19^\circ - 180^\circ = 5.19^\circ$$' + '\n' + r'$$\therefore\ \text{the yacht should sail on a bearing of } 005^\circ$$')], [], r'the answer $185^\circ$ is the bearing of $M$ from $S$; the final leg $MS$ is the reverse, $005^\circ$', None),
 (10439, [('which is ambiguous; the key is option A.\n\nHence the answer is option A.', 'which is ambiguous, so the school accepts option A or option C.\n\nHence the answer is option A or C.')], [], r'the working said the key is A only; both A and C are keyed (the school accepts either)', None),
 (10457, [(r'&= 31', r'&= 36')], [], r'$7+8+5+7+9$ was given as $31$ (as in the guideline); it is $36$', None),
 (10485, [], [], r'the working put $Q$ due north of $S$ and wrote $\angle QSR=233^\circ$; $Q$ is due south, $\angle QSR=53^\circ$, $\angle QST=19^\circ40^\prime$, bearing $199^\circ40^\prime$ (unchanged)', _sol10485),
 (10634, [('is a cycle.', 'is a Hamiltonian cycle.')], [], r'the answer said "cycle"; a closed route through every vertex once is a Hamiltonian cycle', None),
 (10637, [(r'&\approx 65.4 \\ &\approx 65 \text{ m}^3', r'&= 65.49\ldots \\ &\approx 65 \text{ m}^3')], [], r'the middle line read $65.4$; $\pi\times11.75^2\times0.151=65.49\ldots$', None),
]
for sid, lat, crit, note, extra in C26:
    if db.execute("select 1 from solutions where id=? and meta_json like '%\"corrected\"%'", (sid,)).fetchone(): continue
    apply(sid, lat, crit, note, extra)
    m = json.loads(db.execute('select meta_json from solutions where id=?', (sid,)).fetchone()[0])
    if 'corrected' not in m: continue   # skipped by apply (re-run)
    m['overwritten_from_source'] = m['corrected']
    db.execute('update solutions set meta_json=? where id=?', (json.dumps(m, ensure_ascii=False), sid))
# Standard batch 8 (run s8, 25 Nov early morning): the verifier's 18 findings on 2022 King's AT2/AT3/AT4, Oakhill AT2/AT3, CTHS AT1/AT3/
# AT4 and 2021 Knox AT1, checked by hand. Your call: Oakhill 2022 AT3 Q14(c) (simple or compound appreciation). Left for the checker:
# the redraws 495_q24_s1 (Business Park-Hospital edge, 14 min, missing) and 715_q11_1 (blank grid lines off the integer ticks),
# CTHS AT3 Q20(f) (the school accepts "Yes"), Oakhill AT2 Q18 wording.
def _sol10714(l, c):   # 2022 Oakhill AT2 Q26(b): daily compounding
    return (r"""Interest is charged from the purchase date to 30 November inclusive, compounding daily at $0.06\%$.

12 November to 30 November is 19 days; 25 November to 30 November is 6 days.
$$\begin{aligned} \text{Interest on } \$325 &= 325\left(1.0006^{19}-1\right) \\ &\approx \$3.73 \end{aligned}$$
$$\begin{aligned} \text{Interest on } \$95 &= 95\left(1.0006^{6}-1\right) \\ &\approx \$0.34 \end{aligned}$$
$$\begin{aligned} \text{Total interest} &= \$4.07 \\ \text{Closing balance} &= \$424.07 \end{aligned}$$
$$\begin{aligned} 0.05 \times 424.07 &\approx \$21.20 \end{aligned}$$
This is greater than $\$20$.
$$\therefore\ \text{minimum payment} = \$21.20$$""", c)
def _sol10715(l, c):   # 2022 Oakhill AT2 Q27(a): placeholder text from the parse
    return (r"""Measure the plan against the scale bar (one bar length is $1800$ mm). The two shorter sides are each about $56 \div 13 \approx 4.3$ bar lengths and the two longer sides about $6$ bar lengths each.
$$\begin{aligned} 4.3 + 4.3 + 6 + 6 &= 20.6 \text{ bar lengths} \end{aligned}$$
$$\begin{aligned} 20.6 \times 1800 &= 37\,080 \text{ mm} \\ &\approx 37 \text{ m} \end{aligned}$$
$$\therefore\ \text{perimeter} \approx 37 \text{ m}$$""", c)
C27 = [
 (10778, [(r'The shortest path is $ACGFE$.', r'The shortest path is $ACDGFE$.')], [], r'the path was written $ACGFE$ (as in the school key); the sum $22+10+4+5+3$ is for $ACDGFE$', None),
 (10842, [(r'&\approx 105 \text{ m}', r'&= 105.8\ldots \\ &\approx 106 \text{ m}')], [], r'$k=\dfrac{127\sin19^\circ}{\sin23^\circ}=105.8$, so $106$ m, not $105$ m', None),
 (10848, [(r'20797 + 0.37x - 33000 &= 24935', r'20797 + 0.37x - 33300 &= 24935')], [], r'$0.37\times90\,000$ was written $33\,000$; it is $33\,300$ (the answer is unchanged)', None),
 (10965, [(r'r &\approx 1.4 \times 10^8 \text{ m}', r'r &= 1.414\ldots \times 10^8 \text{ m}'), (r'\text{Distance} &= 1.4 \times 10^8 - 6.4 \times 10^6 \\ &\approx 1.34 \times 10^8 \text{ m}', r'\text{Distance} &= 1.414\ldots \times 10^8 - 6.4 \times 10^6 \\ &= 1.350\ldots \times 10^8 \\ &\approx 1.4 \times 10^8 \text{ m}')], [], r'$r$ was rounded to $1.4\times10^8$ before subtracting, giving $1.34\times10^8$; it is $1.35\times10^8\approx1.4\times10^8$ m (1 d.p.)', None),
 (10705, [(r'\text{range} &= 144 - 80 = 68', r'\text{range} &= 144 - 80 = 64')], [], r'$144-80$ was given as $68$; it is $64$', None),
 (10706, [(r"$$\therefore\ \theta \approx 60^\circ 6'$$", r"$\theta$ is obtuse, so" + '\n' + r"$$\theta = 180^\circ - 60^\circ 6' = 119^\circ 54'$$" + '\n' + r"$$\therefore\ \theta \approx 119^\circ 54'$$")], [], r'the answer gave the acute angle $60^\circ6^\prime$; the question says $\theta$ is obtuse, so $119^\circ54^\prime$', None),
 (10714, [], [], r'the working used simple interest ($\$4.06$); the interest compounds daily, $\$4.07$ (closing balance $\$424.07$; the minimum payment $\$21.20$ is unchanged)', _sol10714),
 (10715, [], [], r'the working carried notes from the parse ("as in source", "The source writes this as mm"); rewritten in bar lengths', _sol10715),
 (10722, [(r'With the extra payment, the loan is repaid after 13 months... as read from the graph: 53 normal repayments, 7 months early.', r'From the graph, with the extra payment the loan is repaid at month $53$: $53$ normal repayments, $7$ months early.')], [], r'the first line said the loan is repaid after 13 months; it is month 53', None),
 (10899, [(r'Time cannot be negative, so the model only applies for $t \ge 0$.', r'Time cannot be negative, so the model only applies for $t \ge 0$; and the height cannot be negative, so it stops at $t = 2+\sqrt{10} \approx 5.16$ s, when $H = 0$ and the water reaches the ground.')], [], r'the answer explained only the left end; the section also ends where $H=0$', None),
 (10903, [(r'\sin 46^\circ', r'\sin 45.859^\circ')], [], r'the area line used $46^\circ$ (which gives $84.6$); with $45.859^\circ$ it is $84.511$', None),
 (10920, [(r'A &= \dfrac{267}{360} \times \pi \times 12^2 \\ &= 335.52 \text{ cm}^2', r'A &= \dfrac{1}{2} \times 12 \times 56 \\ &= 336.00 \text{ cm}^2')], [], r'$\theta$ was rounded to $267^\circ$ first, giving $335.52$; exactly, $A=\dfrac12 r\ell=336.00$ cm$^2$', None),
]
for sid, lat, crit, note, extra in C27:
    if db.execute("select 1 from solutions where id=? and meta_json like '%\"corrected\"%'", (sid,)).fetchone(): continue
    apply(sid, lat, crit, note, extra)
    m = json.loads(db.execute('select meta_json from solutions where id=?', (sid,)).fetchone()[0])
    if 'corrected' not in m: continue   # skipped by apply (re-run)
    m['overwritten_from_source'] = m['corrected']
    db.execute('update solutions set meta_json=? where id=?', (json.dumps(m, ensure_ascii=False), sid))
# 2022 Oakhill AT2 Q28(b) (part 11196) had no solution
if not db.execute('select 1 from solutions where part_id=11196').fetchone():
    db.execute("insert into solutions(id,part_id, question_id, source, latex, model, prompt_version, criteria_json, meta_json) values (" + NEW_ID('solutions') + ",11196, 7029, 'generated', ?, 'claude-opus-5-5', 'by-hand-s8', ?, ?)",
               (r"""Substitute each $F$ into $C = 10 + 1.2F$:
$$\begin{array}{c|c|c|c|c|c} F & 0 & 20 & 40 & 60 & 80 \\ \hline C & 10 & 34 & 58 & 82 & 106 \end{array}$$""",
                json.dumps([[1, "Correct table"]]), json.dumps({'generated_note': 'Written by hand on 25 Nov: the part had no solution after the import.'})))
# Standard batch 9 (run s9, 25 Nov early morning): the verifier's 17 findings on 2021 Knox AT2/AT3, William Clarke AT1/AT3/AT4,
# Norwest Christian College, NEAP and Western Maths trials, checked by hand. Redraw fixed: 235_q14_1 said "DIAGRAM TO SCALE" (the paper:
# NOT TO SCALE). Your calls: NEAP 2021 Q20(c), Knox 2021 AT3 Q2(c), William Clarke 2021 AT1 Q4 and AT3 Q12. Drawings for the checker:
# 3300_qC3_s1 (marks 6.5 as the female mean; it is 5.4) and 3300_qD10_s1 (weight sums labelled as degrees).
def _sol11337(l, c):   # 2021 Western Maths Q23(b): the stay is two weeks (the shared stem of Q23)
    return (r"""She stays for two weeks, $14$ nights.

Resort A: $10\%$ discount on $\$250$ per night.
$$\begin{aligned} \text{Cost} &= 14\times 250\times 0.9 \\ &= \$3150 \end{aligned}$$
Resort B: every seventh night is free, so she pays for $12$ of the $14$ nights.
$$\begin{aligned} \text{Cost} &= 12\times 260 \\ &= \$3120 \end{aligned}$$
$$\therefore\ \text{she should choose Resort B, since } \$3120<\$3150$$""", c)
C28 = [
 (11267, [(r'after $A$ is $22-12=22$ for the event at the foot of $C$ and $10$ for the event after $A$, start is $0$.', r'after $A$ is $\min(36-3,\ 22-12)=10$, start is $0$.')], [], r'the line for the event after $A$ read "$22-12=22$" and mixed two events; it is $\min(36-3, 22-12)=10$', None),
 (11307, [('\n' + r'$$\begin{aligned} A &: 51 - (25+12) = 14? \end{aligned}$$', '')], [], r'a stray line gave $A$ a float of $14$; its float is $5$, as the working says later', None),
 (11328, [(r'\bar I=\dfrac{991}{10}=99.2', r'\bar I=\dfrac{992}{10}=99.2')], [], r'the IQ total was written $991$; it is $992$', None),
 (11337, [], [], r'the working assumed a 7-night stay because this part lost the shared stem; the stay is two weeks: A $\$3150$, B $\$3120$ (Resort B unchanged)', _sol11337),
 (11034, [(r'&= 1588.845\ldots \end{aligned}$$', r'&= 1558.845\ldots \end{aligned}$$'), (r'A &= 6\times 1588.845\ldots', r'A &= 6\times 1558.845\ldots')], [], r'the triangle area was written $1588.845$; it is $1558.845$ ($6\times1558.845=9353.07$)', None),
 (11054, [(r'&= 0.012 \times 100', r'&= 0.01238\ldots \times 100')], [], r'the line read $0.012\times100=1.24\%$; it is $0.01238\ldots\times100$', None),
 (11056, [(r'0.8^7 &= 0.209 \\ 0.8^8 &= 0.262', r'0.8^6 &= 0.262 \\ 0.8^7 &= 0.209')], [], r'$0.8^8$ was given as $0.262$; $0.262$ is $0.8^6$ and $0.8^7=0.209$ is the first below $0.25$', None),
 (11119, [(r'Females: $50\%$ lie above the mean, $6.5$ (as marked).', r'Females: from the table the mean is $5.4$ and the standard deviation $1.6$, so $8.6 = 5.4 + 2\times1.6$ is two standard deviations above the mean: $2.5\%$ lie above it.')], [], r'the working took the female mean as $6.5$; the table gives $5.4$ (SD $1.6$), so $8.6$ is 2 SD above', None),
 (11131, [(r'and the original equation $\dfrac{6x-2}{5}=36$ written beside it', r'beside it; the original equation is $\sqrt{\dfrac{6x-2}{5}}=36$, so squaring both sides gives $\dfrac{6x-2}{5}=36^2=1296$, not $6$')], [], r'the explanation called $\dfrac{6x-2}{5}=36$ the original equation; the original has a square root, so squaring gives $1296$', None),
 (11138, [(r'The annotated working beside the circled vertices gives A: $35$, B: $25$, C: $20$, D: $44$.', r'The annotated working beside the circled vertices gives A: $35$, B: $25$, C: $20$, D: $44$; these are the sums of the edge weights at each vertex, not the degrees (the degrees are A $4$, B $3$, C $2$, D $5$).')], [], r'the numbers $35, 25, 20, 44$ were called degrees; they are the sums of edge weights', None),
 (11073, [(r'&\approx \$112\,622.90', r'&= \$112\,662.90')], [], r'$21000\times5.3649$ was given as $\$112\,622.90$ (as in option B on the paper); it is $\$112\,662.90$', None),
]
for sid, lat, crit, note, extra in C28:
    if db.execute("select 1 from solutions where id=? and meta_json like '%\"corrected\"%'", (sid,)).fetchone(): continue
    apply(sid, lat, crit, note, extra)
    m = json.loads(db.execute('select meta_json from solutions where id=?', (sid,)).fetchone()[0])
    if 'corrected' not in m: continue   # skipped by apply (re-run)
    m['overwritten_from_source'] = m['corrected']
    db.execute('update solutions set meta_json=? where id=?', (json.dumps(m, ensure_ascii=False), sid))
db.execute("update questions set stem_latex='She will fly from Sydney to Broome and stay for two weeks at a resort.' where id=7450 and coalesce(stem_latex,'')=''")
if db.execute("select is_correct from mcq_options where question_id=7262 and label='B'").fetchone()[0]:   # 2021 Knox AT3 Q4(a): 6 vertices -> 5 edges
    db.execute("update mcq_options set is_correct=(label='C') where question_id=7262")
# batch_check table rules (s9): no \begin{array} words or [1.2ex] spacing inside table cells
_r = db.execute("select rows_json from data_tables where id='Tf4333'").fetchone()
if _r and '\\begin{array}' in _r[0]:
    _rows = json.loads(_r[0])
    _rows[0][0] = r"\text{Opening Balance } \$0.00 + \text{New charges } \mathbf{B} - \text{Payment/refunds } \mathbf{C} = \text{Closing balance } \mathbf{D}"
    db.execute("update data_tables set rows_json=? where id='Tf4333'", (json.dumps(_rows, ensure_ascii=False),))
_r = db.execute("select rows_json from data_tables where id='Tp11641_1'").fetchone()
if _r and '[1.2ex] ' in _r[0]:
    db.execute("update data_tables set rows_json=? where id='Tp11641_1'", (_r[0].replace('[1.2ex] ', ''),))
# Standard batch 10 (run s10, 25 Nov early morning): the verifier's 15 findings on 2021 King's AT4, Oakhill AT1/AT2, CTHS AT1/AT3/AT4,
# checked by hand. Your calls: King's 2021 AT4 Q14 (earliest or latest start) and Q31(b) (A's float is 5, not 14; drawing too).
# For the checker: drawing 491_q8_s1 (its second "OR" tree costs 155, not minimal; from the school key), CTHS AT4 Q31 (Q1 read off the
# polygon, outlier call), CTHS AT4 Q24(b) (hours rounded up), CTHS AT1 Q3 explanation, King's AT4 Q21(b) (equal-area condition).
def _sol11429(l, c):   # 2021 CTHS AT3 Q18(d): revenue 180, cost 300 at 30 pies
    return (r"""Read the revenue and cost at 30 pies from the graph: revenue $\$180$, cost $\$300$.
$$\begin{aligned} \text{Profit} &= \$180 - \$300 \\ &= -\$120 \end{aligned}$$
$$\therefore\ \text{no profit is made: selling 30 pies is a loss of } \$120$$""", c)
C29 = [
 (11516, [(r'&= 417.74\ldots \\ &\approx 418^\circ\text{C} \text{ (to the nearest degree)}', r'&= 417.742\ldots \\ &\approx 417.74^\circ\text{C} \text{ (2 d.p.)}'), (r'$$\therefore\ T \approx 418^\circ\text{C}$$', r'$$\therefore\ T \approx 417.74^\circ\text{C}$$')], [], r'the answer was rounded to $418^\circ$C; the question asks for 2 decimal places, $417.74^\circ$C', None),
 (11520, [(r'AC &= 103.28\ldots', r'AC &= 103.31\ldots')], [], r'$\sqrt{80.3^2+65^2}$ was written $103.28$; it is $103.31$ (answer $103.3$ m unchanged)', None),
 (11392, [('The source working uses \\$3.12 (26 lots of \\$100).', 'The stamp duty is $27\\times\\$0.12=\\$3.24$ (27 lots of \\$100; the school\'s working used 26 lots, \\$3.12).'), (r'&= 2625 - 25 - 3.12 \\ &= \$2596.88', r'&= 2625 - 25 - 3.24 \\ &= \$2596.76'), ('The keyed option is A, \\$2596.76, which is the closest available option.', 'This is option A, \\$2596.76.')], [], r'the working used $\$3.12$ stamp duty and called A the closest option; it is $27\times\$0.12=\$3.24$, exactly A', None),
 (11406, [(r'470.64 \times 12 \times 15 \approx \$84\,600 \\ \text{Interest} &= 84\,600 - 50\,000 = \$34\,600', r'470.64 \times 12 \times 15 = \$84\,715.20 \\ \text{Interest} &= 84\,715.20 - 50\,000 = \$34\,715.20'), (r'$$34\,600 - 28\,000 = \$6600$$', r'$$34\,715.20 - 28\,000 = \$6715.20$$'), (r'Gary saves } \$6600.', r'Gary saves } \$6715.20.')], [], r'$470.64\times180$ was given as about $\$84\,600$; it is $\$84\,715.20$, so the saving is $\$6715.20$ (Option 1 still better)', None),
 (11429, [], [], r'the working wrote profit $=\$300-\$180=\$120$ and kept a note from the parse; at 30 pies revenue is $\$180$ and cost $\$300$, a loss of $\$120$', _sol11429),
 (11437, [(r'&= 44\,157.119\ldots \\ AC &= \sqrt{44\,157.119\ldots}', r'&= 44\,151.119\ldots \\ AC &= \sqrt{44\,151.119\ldots}')], [], r'$AC^2$ was written $44\,157.119$; it is $44\,151.119$ ($AC=210.121$ unchanged)', None),
 (11465, [(r'$$25\%\text{ of food energy}=1.125\times3600=4050\text{ kJ}$$', r'$$25\%\text{ of food energy}=4050\text{ kJ (from part (a))}$$')], [], r'the line used an unexplained $1.125\times3600$ (from the school\'s wrong kW working); it uses the $4050$ kJ of part (a)', None),
 (11490, [('Activity G has a float of 15 mins, hmm; the delay', 'Activity G has a float of 15 mins; the delay')], [], r'a stray "hmm" was left in the working', None),
 (11506, [(r'&= 3907.9896\ldots', r'&= 3907.9396\ldots')], [], r'$\tfrac12\times95^2\sin60^\circ$ was written $3907.9896$; it is $3907.9396$ ($3908$ unchanged)', None),
]
for sid, lat, crit, note, extra in C29:
    if db.execute("select 1 from solutions where id=? and meta_json like '%\"corrected\"%'", (sid,)).fetchone(): continue
    apply(sid, lat, crit, note, extra)
    m = json.loads(db.execute('select meta_json from solutions where id=?', (sid,)).fetchone()[0])
    if 'corrected' not in m: continue   # skipped by apply (re-run)
    m['overwritten_from_source'] = m['corrected']
    db.execute('update solutions set meta_json=? where id=?', (json.dumps(m, ensure_ascii=False), sid))
db.commit(); print('done C13, C14, C15, C16, C17, C18, C19, C20, C21, C22, C23, C24, C25, C26, C27, C28, C29')

# Standard batch s12 (26 Nov, found by the API verifier, VERIFY_SPEC): working slips in the source or the formatter's lines
C30 = [
 (11669, [(r'$$65-19=\$43$$', r'$$65-28=\$37 \text{ more per week, and } 37-19=\$18$$')], [], r'the working wrote $65-19=\$43$; medical rises by $65-28=\$37$ a week and $A=\$19$, so $\$18$ a week must come from elsewhere', None),
 (11714, [(r'&= 68.9\times 30 \\ &= 2067 \text{ m}^2', r'&= 68.943\ldots\times 30 \\ &= 2068.319\ldots \text{ m}^2'),
          (r'\text{Total} &= 4594.579 + 2067 + 997.117 \\ &= 7658.7\ldots \\ &\approx 7659 \text{ m}^2', r'\text{Total} &= 4594.579 + 2068.319 + 997.117 \\ &= 7660.01\ldots \\ &\approx 7660 \text{ m}^2')], [],
  r'the rectangle used $AB$ rounded to $68.9$, giving $7659$; with $AB=68.943\ldots$ the total is $7660.01\ldots\approx7660$ m$^2$', None),
 (11728, [(r'$$d \approx \$34$$', r'$$d = \$35$$')], [], r'the reading from the graph was given as $\$34$; the line $d=3a+8$ passes through $(9,35)$', None),
 (11731, [(r'$$R = 134^\circ \text{ (nearest degree)}$$', r'$$\cos R = -0.69725,\qquad R = 134.206\ldots^\circ$$'),
          (r'\times\sin 134^\circ \\ &= 2877.359\ldots \\ &\approx 2877 \text{ m}^2', r'\times\sin 134.206\ldots^\circ \\ &= 2867.312\ldots \\ &\approx 2867 \text{ m}^2')],
  [('Finds $R=134^\\circ$', 'Finds $R\\approx134.2^\\circ$')],
  r'$R$ was rounded to $134^\circ$ before the area, giving $2877$; unrounded ($R=134.206\ldots^\circ$, or Heron\'s formula) the area is $2867.31\ldots\approx2867$ m$^2$', None),
 (11767, [(r'By trial and error, $n > 6$, so $n = 7$.', r'By trial and error, $0.8^5=0.328>0.3$ and $0.8^6=0.262<0.3$, so $n=6$ (value $\$1310.72$).')], [],
  r'the working said $n>6$, so $n=7$, then used $2019+6$; $0.8^6=0.262<0.3$, so $n=6$', None),
 (11918, [('Option A has a cycle (a triangle), so it is not a tree.', 'Option A has a cycle (four vertices joined in a loop), so it is not a tree.')], [], r'the working called the cycle in option A a triangle; it is a 4-cycle', None),
 (11863, [(r'$$\therefore\ \angle TVU \approx 113^\circ$$', r'$$\therefore\ \angle TVU \approx 114^\circ \text{ (nearest degree)}$$')], [], r'$113^\circ38\'$ was rounded down to $113^\circ$; to the nearest degree it is $114^\circ$', None),
 (11908, [(r'Substituting $t = 1.3$ and $s = 60$, as in the source:' + '\n' + r'$$1.3 = \dfrac{k}{60}$$', r'Substituting $t = \dfrac{4}{3}$ and $s = 60$:' + '\n' + r'$$\dfrac{4}{3} = \dfrac{k}{60}$$')], [],
  r'the working substituted $t=1.3$, which gives $k=78$; $1$ h $20$ min is $\dfrac43$ h, so $k=80$', None),
]
for sid, lat, crit, note, extra in C30:
    if db.execute("select 1 from solutions where id=? and meta_json like '%\"corrected\"%'", (sid,)).fetchone(): continue
    apply(sid, lat, crit, note, extra)
    m = json.loads(db.execute('select meta_json from solutions where id=?', (sid,)).fetchone()[0])
    if 'corrected' not in m: continue   # skipped by apply (re-run)
    m['overwritten_from_source'] = m['corrected']
    db.execute('update solutions set meta_json=? where id=?', (json.dumps(m, ensure_ascii=False), sid))
db.commit(); print('done C30 (s12)')

# Standard batch s13 (26 Nov, found by the API verifier)
C31 = [
 (11992, [(r'+ \dfrac{160^2}{170} \\ &\approx 161 \text{ m}', r'+ \dfrac{160^2}{170} \\ &= 8.888\ldots + 150.588\ldots \\ &\approx 159 \text{ m}'),
          ('the distance is actually about $161$ m', 'the distance is actually about $159$ m')], [],
  r'the stopping distance at $160$ km/h was given as about $161$ m; $8.89+150.59=159.48\ldots\approx159$ m (the conclusion is unchanged)', None),
 (11944, [(r'V &= 35\,760\times 0.030 \\ &= 1072.8 \text{ m}^3', r'V &= 35\,640\times 0.030 \\ &= 1069.2 \text{ m}^3'),
          (r'V &= 1072.8 \text{ kL} \\ &= 1.0728 \text{ ML}', r'V &= 1069.2 \text{ kL} \\ &= 1.0692 \text{ ML}'),
          (r'$$\therefore\ V = 1.0728 \text{ ML}$$', r'$$\therefore\ V \approx 1.07 \text{ ML}$$')], [],
  r'part (iii) used an area of $35\,760$ m$^2$; part (i) gives $35\,640$ m$^2$, so $1069.2$ m$^3\approx1.07$ ML', None),
 (11962, [(r'&= 42.7449\ldots \\', r'&= 42.7949\ldots \\')], [], r'$\sin^{-1}\left(\dfrac{51\sin46^\circ}{54}\right)$ was written $42.7449$; it is $42.7949$ ($43^\circ$ unchanged)', None),
 (12019, [(r'y &= 53\tan 29^\circ 15' + "'" + r' = 29.68', r'y &= 53\tan 29^\circ 15' + "'" + r' = 29.6814\ldots'),
          (r'z &= 53\tan 16^\circ 50' + "'" + r' = 16.04', r'z &= 53\tan 16^\circ 50' + "'" + r' = 16.0353\ldots'),
          (r'h &= 29.68 - 16.04 \\ &= 13.64 \text{ m (2 d.p.)}', r'h &= 29.6814\ldots - 16.0353\ldots \\ &= 13.646\ldots \\ &\approx 13.65 \text{ m (2 d.p.)}')], [],
  r'the alternative method rounded $y$ and $z$ early and ended at $13.64$ m; unrounded it gives $13.646\ldots\approx13.65$ m, as the main method', None),
]
for sid, lat, crit, note, extra in C31:
    if db.execute("select 1 from solutions where id=? and meta_json like '%\"corrected\"%'", (sid,)).fetchone(): continue
    apply(sid, lat, crit, note, extra)
    m = json.loads(db.execute('select meta_json from solutions where id=?', (sid,)).fetchone()[0])
    if 'corrected' not in m: continue   # skipped by apply (re-run)
    m['overwritten_from_source'] = m['corrected']
    db.execute('update solutions set meta_json=? where id=?', (json.dumps(m, ensure_ascii=False), sid))
db.commit(); print('done C31 (s13)')

# Standard batch s14 (30 Nov): papers from the 28 Nov folder scan arrive with no school_formal / task_code, so exam_name.py could not
# label them; set from each paper's parsed cover (state/out/<doc>.json cover: school_formal, task_code; all in the NSW school list).
for _d, _s in ((5879, 'Blacktown Boys High School'), (5902, 'Gosford High School'), (5910, 'Hornsby Girls High School'),
               (5916, 'Hunters Hill High School'), (5944, 'Killara High School'), (6047, 'Sydney Grammar School'),
               (5848, 'Abbotsleigh'), (5860, 'Ascham School')):
    db.execute("update documents set school_formal=?, task_code='AT4' where id=? and school_formal is null", (_s, _d))
db.commit(); print('done s14 naming')

# Standard batch s14 (30 Nov, found by the API verifier; 2026 Blacktown Boys, Gosford, Hornsby Girls, Hunters Hill, Killara, Sydney
# Grammar AT4, 2025 Abbotsleigh and Ascham AT4), checked by hand. Left for review (triage shows them): 2025 Abbotsleigh Q24(b) (the table's
# repayment pays the loan off in 9 years, not 13), Blacktown Boys Q4 (key B, the working gives 3 = C: loop degree), Q25 (each year vs
# half-yearly payments), Q32(d) (accepted 1.6-1.8; algebra gives 1.5), Gosford Q21 (two odd vertices called Eulerian), Q22 (ogive
# quartiles), Q42(b) (cut edges), Hornsby Girls Q32 (redrawn arrow direction), Hunters Hill Q4 (figure cannot exist; 330.92 is 331 to
# 3 s.f.), Q7, Q21 (box plot range and median), Q35 (the paper's table typo), Q38 (network: F after D and E), Killara Q24 (dimension
# 24.2 mm missing from the redraw), Q31, Q36(b) (old syllabus), Sydney Grammar Q38(c) (crashing: E must also be cut).
def _mcq(text):
    return lambda l, c: (text, c)
C32 = [
 # Gosford 2026 Q1-Q7: the generated MCQ working stopped after one sentence
 (12592, [], [], r'the generated working stopped after its first sentence; completed', _mcq(r"""Four weeks of pay is $4\times\$550=\$2200$.
$$\begin{aligned} \text{Leave loading} &= 17.5\%\times 2200 \\ &= \$385 \\ \text{Total pay} &= 2200+385 \\ &= \$2585 \end{aligned}$$
$$\therefore\ \$2585 \text{ (option B)}$$""")),
 (12593, [], [], r'the generated working stopped after its first sentence; completed', _mcq(r"""Sydney is $10-(-5)=15$ hours ahead of New York.
$$12{:}30\text{ pm Friday} + 15 \text{ h} = 3{:}30\text{ am Saturday}$$
$$\therefore\ 3{:}30\text{ am Saturday (option C)}$$""")),
 (12594, [], [], r'the generated working stopped after its first sentence; completed', _mcq(r"""The range is the largest minus the smallest value.
$$\begin{aligned} 25-5 &= 2x-4 \\ 2x &= 24 \\ x &= 12 \end{aligned}$$
The data are $5, 7, 10, 12, 12, 19, 25$, so the median is $12$. $Q_1=7$ and $Q_3=19$, so the interquartile range is $19-7=12$.
$$\therefore\ \text{the median is } 12 \text{ and the IQR is } 12 \text{ (option B)}$$""")),
 (12595, [], [], r'the generated working stopped after its first sentence; completed', _mcq(r"""The ratio $1:4$ has $1+4=5$ parts.
$$\begin{aligned} \text{Blue} &= \dfrac{1}{5}\times150=30, & \text{Green} &= \dfrac{4}{5}\times150=120 \end{aligned}$$
After Timothy eats 5 of each: $25:115$, and dividing by $5$ gives $5:23$.
$$\therefore\ 5:23 \text{ (option C)}$$""")),
 (12596, [], [], r'the generated working stopped after its first sentence (which on its own pointed to option A); completed', _mcq(r"""The capacity of any cut is an upper bound on the flow from $A$ to $B$, and the maximum flow equals the capacity of the minimum cut.
The cut shown has capacity $30$, but it need not be the minimum cut, so the maximum flow cannot exceed $30$.
$$\therefore\ \text{the maximum flow is } 30 \text{ or less (option C)}$$""")),
 (12597, [], [], r'the generated working stopped after its first sentence; completed', _mcq(r"""Weight is a measurement, so it is numerical.
It can take any value in a range (it is measured, not counted), so it is continuous.
$$\therefore\ \text{continuous numerical (option A)}$$""")),
 (12598, [], [], r'the generated working stopped after its first sentence; completed', _mcq(r"""Substitute $a=-3.5$ and $b=-4$.
$$\begin{aligned} a^2-b &= (-3.5)^2-(-4) \\ &= 12.25+4 \\ &= 16.25 \end{aligned}$$
$$\therefore\ 16.25 \text{ (option D)}$$""")),
 # Blacktown Boys 2026 Q29(b): interest earned is the balance increase plus the withdrawals
 (12178, [(r'$$\begin{aligned} 965.77 - (3\times 100) &= \$665.77 \end{aligned}$$', r'$$\begin{aligned} \text{Interest} &= 965.77 + 3\times 100 \\ &= \$1265.77 \end{aligned}$$' + '\n' + r'(Check: $420+421.92+423.85=\$1265.77$.)'),
          (r'$$\begin{aligned} I &= 70965.77 - 70000 \\ &= \$965.77 \end{aligned}$$', r'The balance rose by' + '\n' + r'$$\begin{aligned} 70965.77 - 70000 &= \$965.77 \end{aligned}$$' + '\n' + r'and $\$300$ was withdrawn as well, so the interest earned is')], [],
  r'the working subtracted the three \$100 withdrawals ($\$665.77$); interest is the balance increase plus the withdrawals, $965.77+300=\$1265.77$', None),
 # Blacktown Boys 2026 Q31(a): the lengths were swapped in the text (the product is the same)
 (12181, [('with $OB = 80$ and $OC = 60$', 'with $OC = 80$ and $OB = 60$')], [], r'the working said $OB=80$, $OC=60$; the diagram has $OC=80$ m and $OB=60$ m (result unchanged)', None),
 # Blacktown Boys 2026 Q35(b): JM is 2.19 km, not 4.96 km
 (12190, [], [], r'the working used $JM=4.96$ km; with $\angle JLM=120^\circ$ the cosine rule gives $JM=2.193\ldots$ km, so $\theta=20.82^\circ$ and the bearing is $246^\circ$T, not $234^\circ$T', _mcq(r"""At $L$ the back bearing to $J$ is $285^\circ$ and the bearing to $M$ is $045^\circ$; they differ by $240^\circ$ one way round, so $\angle JLM=360^\circ-240^\circ=120^\circ$.
$$\begin{aligned} JM^2 &= 0.9^2+1.6^2-2(0.9)(1.6)\cos120^\circ \\ &= 4.81 \\ JM &= 2.193\ldots \text{ km} \end{aligned}$$
Using the sine rule in triangle $JLM$, with $\theta=\angle JML$:
$$\begin{aligned} \dfrac{\sin\theta}{0.9} &= \dfrac{\sin 120^\circ}{2.193\ldots} \\ \theta &= 20.82\ldots^\circ \end{aligned}$$
The bearing of $L$ from $M$ is $045^\circ+180^\circ=225^\circ$, and $J$ is a further $\theta$ clockwise from $ML$:
$$\text{Bearing} = 225^\circ + 20.82^\circ \approx 246^\circ\text{T}$$""")),
 # Hunters Hill 2026
 (12333, [('The flow capacity is the sum of the flows out of the source.', 'The flow capacity is the sum of the flows into the sink $E$ (along $DE$ and $CE$).')], [], r'the working said "the sum of the flows out of the source"; $100+150$ is the flow into the sink $E$', None),
 (12336, [(r'&\approx 24.47 \text{ cm}', r'&= 24.456\ldots \\ &\approx 24.46 \text{ cm}')], [], r'$\dfrac{30\sin50^\circ}{\sin70^\circ}=24.456\ldots$ was rounded to $24.47$; it is $24.46$ cm', None),
 (12340, [(r'The bearing of $P$ is $40^\circ$, so', r'The bearing of $P$ is $320^\circ$, so $OP$ is $40^\circ$ west of north and')], [], r'the working said "the bearing of $P$ is $40^\circ$"; $P$ is on a bearing of $320^\circ$ ($40^\circ$ west of north)', None),
 (12343, [(r'Since $1000 \text{ cm}^3=1$ L, the volume is $205.25$ L.', r'Since $1000 \text{ cm}^3=1$ L, the volume is $205.25\ldots$ L.' + '\n' + r'$$\therefore\ V \approx 205 \text{ L (nearest litre)}$$')], [], r'the answer was left as $205.25$ L; the question asks for the nearest litre, $205$ L', None),
 (12349, [('It is at $(27,1190)$.', 'It is at $(26,1170)$:' + '\n' + r'$$\begin{aligned} 45x &= 650+20x \\ 25x &= 650 \\ x &= 26 \end{aligned}$$'),
          (r'$$\begin{aligned} C &= 650+27(20) \\ &= 1190 \end{aligned}$$', r'$$\begin{aligned} C &= 650+26(20) \\ &= 1170 = 45\times26 \end{aligned}$$'),
          ('more than 27 tickets.', 'more than 26 tickets.')], [], r'the break-even point was given as $(27,1190)$; $45x=650+20x$ gives $x=26$, $(26,1170)$', None),
 # Killara 2026 Q33: (c) reliability comment missing; (d) the new point is above the line
 (12392, [(r'$$\therefore\ \text{Shoe size} = 15$$', r'$$\therefore\ \text{Shoe size} = 15$$' + '\n' + r'This is not reliable: shoe size $15$ is far outside the data (shoe sizes about $1$ to $4.5$), so it is extrapolation.')], [], r'the reliability comment the question asks for was missing (extrapolation far outside the data)', None),
 (12393, [('The extra student has a small shoe size and a vocabulary below the line, so it pulls the line down at the left end.', r'The extra student has a small shoe size and a vocabulary well above the line (the line gives about $73$ words at shoe size $1$), so it pulls the line up at the left end.')], [], r'the working said the new point is below the line; $(1, 4000)$ is well above it (conclusions unchanged)', None),
 # Sydney Grammar 2026 Q23: a parse note left in the working
 (12427, [('Lamp (on for 12 hours, standby for the other 12 hours is not counted in the source; the standby term is kept as written):', 'Lamp (on for 12 hours a day, on standby for the other 12 hours):')], [], r'a note from the parse ("not counted in the source") contradicted the standby term the working includes', None),
 # Ascham 2025 Q41(b): theta is the angle at R (opposite CW)
 (12524, [(r'Let $\theta = \angle RCW$.', r'Let $\theta = \angle CRW$ (opposite $CW=14$).')], [], r'the working called $\theta$ $\angle RCW$; the angle opposite $CW=14$ is $\angle CRW$ (bearing $037^\circ$ unchanged)', None),
]
for sid, lat, crit, note, extra in C32:
    if db.execute("select 1 from solutions where id=? and meta_json like '%\"corrected\"%'", (sid,)).fetchone(): continue
    apply(sid, lat, crit, note, extra)
    m = json.loads(db.execute('select meta_json from solutions where id=?', (sid,)).fetchone()[0])
    if 'corrected' not in m: continue   # skipped by apply (re-run)
    m['overwritten_from_source'] = m['corrected']
    db.execute('update solutions set meta_json=? where id=?', (json.dumps(m, ensure_ascii=False), sid))
# Blacktown Boys 2026 Q35(a): no solution after the import (the guideline left it blank)
if not db.execute('select 1 from solutions where part_id=12690').fetchone():
    db.execute("insert into solutions(id,part_id, question_id, source, latex, model, prompt_version, criteria_json, meta_json) values (" + NEW_ID('solutions') + ",12690, 7982, 'generated', ?, 'claude-opus-5-5', 'by-hand-s14', ?, ?)",
               (r"""At $L$ the back bearing to $J$ is $285^\circ$ and the bearing to $M$ is $045^\circ$, so $\angle JLM=360^\circ-240^\circ=120^\circ$.
$$\begin{aligned} JM^2 &= 0.9^2+1.6^2-2(0.9)(1.6)\cos120^\circ \\ &= 4.81 \\ JM &= 2.193\ldots \text{ km} \end{aligned}$$
$$\begin{aligned} \text{Total distance} &= 0.9+1.6+2.193\ldots \\ &= 4.693\ldots \\ &\approx 4.69 \text{ km} \end{aligned}$$""",
                json.dumps([[1, "Finds JM using the cosine rule"], [1, "Correct total distance"]]), json.dumps({'generated_note': 'Written by hand on 30 Nov: the part had no solution after the import.'})))
db.commit(); print('done C32 (s14)')

# s14 (30 Nov, batch_check blockers before the s14 publish, main session):
# Tf4969 (2025 Abbotsleigh? fig 4969, QID 7977) cell nested \textit in \text; written as two parts (renders the same)
_r = db.execute("select rows_json from data_tables where id='Tf4969'").fetchone()
if _r:
    _rows = json.loads(_r[0]); _old = r'\text{\textit{Term of loan} (years)}'
    _rows = [[(r'\textit{Term of loan}\text{ (years)}' if c == _old else c) for c in row] for row in _rows]
    db.execute("update data_tables set rows_json=? where id='Tf4969'", (json.dumps(_rows, ensure_ascii=False),))
# 2026 Sydney Grammar AT4 Q33 solution 12446 referenced \extable{6047_q33_s1_t}, which the parse never made (its format_note says so):
# the source gives t = 0, 1, 2 and P = 500, 650, 845
if not db.execute("select 1 from data_tables where id='6047_q33_s1_t'").fetchone():
    db.execute("insert into data_tables(id, owner_table, owner_id, caption, header_rows, label_col, rows_json, source_latex, spans_json) values (?,?,?,?,?,?,?,?,?)",
               ('6047_q33_s1_t', 'solutions', 12446, None, 0, 1, json.dumps([['t', '0', '1', '2'], ['P', '500', '650', '845']]),
                r'$$\begin{array}{|c|c|c|c|}\hline t & 0 & 1 & 2\\ \hline P & 500 & 650 & 845\\ \hline\end{array}$$', '[]'))
db.commit(); print('done s14 table fixes')

# Standard batch s15 (30 Nov): the 2025 papers from the 28 Nov folder scan have no school_formal / task_code, so exam_name.py could not
# label them; set from each paper's parsed cover (state/out/<doc>.json cover: school_formal, task_code; all in the NSW school list).
# 6012 is filed under "Riverview": its cover says Saint Ignatius' College (the list's name for Riverview).
for _d, _s in ((5878, 'Blacktown Boys High School'), (5889, 'Caringbah High School'), (5909, 'Hornsby Girls High School'),
               (5915, 'Hunters Hill High School'), (5943, 'Killara High School'), (6012, "Saint Ignatius' College"),
               (6037, 'St George Girls High School'), (6046, 'Sydney Grammar School')):
    db.execute("update documents set school_formal=?, task_code='AT4' where id=? and school_formal is null", (_s, _d))
db.commit(); print('done s15 naming')

# Standard batch s15 (30 Nov, found by the API verifier; 2025 Blacktown Boys, Caringbah, Hornsby Girls, Hunters Hill, Killara, Riverview,
# St George Girls, Sydney Grammar AT4), checked by hand. Left for review (triage shows them): Blacktown Boys Q21(c) ("not heavily delayed
# on either day": 0.99 or 0.81), Q34(b) (interest during the 2 months with no repayments: $735 or $746); Hunters Hill Q8 (key C is r = -1,
# B fits r = -0.87), Q11 (max flow 275, no option), Q13 (bearing of O from Barry is 310, no option); Killara Q33 (the paper says $12 per
# person but I = 10x), Q40 (cap formula with r = 2.5 as the guideline, 736, or the sphere's radius 5, 733; stored 737); Riverview Q11
# (500/0.88 = 568 is no option; key 560); St George Girls Q25 (PQ must be measured on the printed map).
C33 = [
 # Blacktown Boys 2025 Q17: the compound line did not equal its own inputs
 (12630, [], [], r'the line $2150(1+0.0005616)^{23}=2188.976$ is wrong: it is $2177.95$, so the interest is $\$27.95$, not $\$38.98$', _mcq(r"""Daily interest rate:
$$\dfrac{20.5\%}{365} = 0.000561643\ldots$$
Days, counting both 14 April and 6 May: $17 + 6 = 23$.
$$\begin{aligned} A &= 2150\left(1 + \dfrac{0.205}{365}\right)^{23} \\ &= 2177.945\ldots \end{aligned}$$
$$\begin{aligned} I &= 2177.945\ldots - 2150 \\ &= 27.945\ldots \\ &\approx \$27.95 \end{aligned}$$
$$\therefore\ \text{interest paid is } \$27.95$$""")),
 # Blacktown Boys 2025 Q25(b): summing rounded monthly interest gave 659.73
 (12645, [], [], r'the monthly interests were rounded before adding ($659.73$, and $I_3$ written $225.64$ against the rounded balances); the balance less the deposits is $659.738\ldots\approx\$659.74$', _mcq(r"""Interest each month is the new balance minus the balance before interest (after the \$600 deposit), with unrounded balances:
$$\begin{aligned} I_1 &= 30814.20 - (30000 + 600) = 214.20 \\ I_2 &= 31634.0994 - (30814.20 + 600) = 219.8994 \\ I_3 &= 32459.7381\ldots - (31634.0994 + 600) = 225.6387\ldots \end{aligned}$$
Total interest in the first three months (the balance less everything deposited):
$$\begin{aligned} I &= 32459.7381\ldots - (30000 + 3\times600) \\ &= 659.738\ldots \\ &\approx \$659.74 \end{aligned}$$""")),
 # Blacktown Boys 2025 Q34(c): 735 x 46 is 33810; 33804.07 is the unrounded repayment times 46
 (12669, [(r'735 \times 46 &= \$33804.07201', r'734.871\ldots \times 46 &= \$33804.07201')], [], r'the line read $735\times46=33804.07$; $735\times46=33810$, and $33804.07$ is the unrounded repayment $734.871\ldots\times46$ (answer unchanged)', None),
 # Blacktown Boys 2025 Q36: the slant height was rounded before the area
 (12671, [(r'l &= \sqrt{3^2 + 5^2} \\ &\approx 5.83 \end{aligned}', r'l &= \sqrt{3^2 + 5^2} \\ &= \sqrt{34} = 5.830\ldots \end{aligned}'),
          (r'\pi rl &= \pi \times 3 \times 5.83 \\ &= 17.49\pi \end{aligned}', r'\pi rl &= \pi \times 3 \times \sqrt{34} \\ &= 3\sqrt{34}\,\pi \end{aligned}'),
          (r'A &= 17.49\pi + 48\pi + 18\pi \\ &\approx 262.29 \text{ cm}^2', r'A &= 3\sqrt{34}\,\pi + 48\pi + 18\pi \\ &= 262.300\ldots \\ &\approx 262.30 \text{ cm}^2')], [],
  r'the slant height was rounded to $5.83$ before the area, giving $262.29$; with $l=\sqrt{34}$ the area is $262.300\ldots\approx262.30$ cm$^2$', None),
 (12672, [(r'\dfrac{262.29}{20000} \\ &= 0.0131145 \text{ L} \\ &= 13.11 \text{ mL}', r'\dfrac{262.30}{20000} \\ &= 0.013115 \text{ L} \\ &= 13.115 \text{ mL}')], [], r'carried part (a)\'s $262.29$; with $262.30$ it is $13.115$ mL ($13$ mL unchanged)', None),
 # Blacktown Boys 2025 Q37(b): the fastest deliveries are the shortest times (lower tail)
 (12674, [], [], r'the working used $z=+1.1$, which gives the slowest $13.6\%$ ($54.6$ h); the fastest deliveries are the shortest times, $z=-1.1$, $41.4$ h', _mcq(r"""The fastest deliveries are the shortest times, in the lower tail. From the table, $P(Z<1.1)=0.8643$, so by symmetry
$$\begin{aligned} P(Z<-1.1) &= 1 - 0.8643 \\ &= 0.1357 \\ &= 13.57\% \end{aligned}$$
which is within the fastest $15\%$. Using the $z$-score of $-1.1$:
$$\begin{aligned} -1.1 &= \dfrac{x - 48}{6} \\ x &= 48 - 6.6 \\ &= 41.4 \end{aligned}$$
$$\therefore\ \text{a delivery time of about } 41.4 \text{ hours (or less)}$$
(With $z=-1.0$, $15.87\%$, the boundary is about $42$ hours.)""")),
 # Caringbah 2025 Q18(b): (8 - 15.38)/(-0.79) is 9.34
 (12690, [(r'x &> 9.38', r'x &> 9.34')], [], r'$\dfrac{8-15.38}{-0.79}$ was written $9.38$; it is $9.34$ ($10$ weeks unchanged)', None),
 # Caringbah 2025 Q38(e): the table gives profit in thousands of dollars
 (12724, [(r'&= \$1250 \end{aligned}$$', r'&= 1250 \text{ thousand dollars} \\ &= \$1\,250\,000 \end{aligned}$$')], [], r'the answer was $\$1250$, but $P$ is in thousands of dollars (the table: Profit (thousand \$)), so the maximum profit is $\$1\,250\,000$ (the guideline has the same slip)', None),
 # Hornsby Girls 2025 Q21(c)
 (12751, [(r'&= 10.19814926\ldots', r'&= 10.19811926\ldots')], [], r'$\dfrac{4.7717}{0.4679}$ was written $10.19814926$; it is $10.19811926$ ($10.20$ unchanged)', None),
 # Hornsby Girls 2025 Q35: compared with 7/16 instead of (7/16)^2
 (12777, [(r'= \dfrac{7}{16}\times\dfrac{7}{16}$$', r'= \dfrac{7}{16}\times\dfrac{7}{16} = \dfrac{49}{256}$$'),
          (r'Since $\dfrac{63}{128} > \dfrac{7}{16}$', r'Since $\dfrac{63}{128} \approx 0.492 > \dfrac{49}{256} \approx 0.191$')], [], r'the comparison used $\dfrac{7}{16}$; both darts shaded is $\left(\dfrac{7}{16}\right)^2=\dfrac{49}{256}$ (conclusion unchanged)', None),
 # Hornsby Girls 2025 Q36(b): used the area rounded to 3.9 ha
 (12779, [(r'V &= 3.9 \times 45 \\ &= 175.5 \text{ L}', r'V &= 3.93455 \times 45 \\ &= 177.054\ldots \\ &\approx 177.1 \text{ L}')], [], r'the working used the area rounded to $3.9$ ha ($175.5$ L); with $3.93455$ ha it is $177.1$ L', None),
 # Hunters Hill 2025 Q38(a): AB is 14 m
 (12850, [(r'\text{Rectangle} &= 15 \times 50', r'\text{Rectangle} &= 14 \times 50')], [], r'the rectangle was written $15\times50=700$; $AB=14$ m, so $14\times50=700$ (answers unchanged)', None),
 # Killara 2025 Q33(b): a note about the guideline in place of the working
 (12881, [(r'Break-even is where $I = C$, which the guideline gives as $(500, 5000)$.', r'Break-even is where $I = C$:' + '\n' + r'$$\begin{aligned} 10x &= 2000 + 6x \\ 4x &= 2000 \\ x &= 500, \quad I = 10(500) = 5000 \end{aligned}$$')], [], r'the working said "which the guideline gives as $(500, 5000)$" instead of solving $10x=2000+6x$', None),
 # Riverview 2025 Q43(c): a draft note left in the working
 (12952, [('The perimeter excludes the wall (side $y$ is along the wall? no: the fence is two widths and one length).', 'The fence is two widths and one length (the wall is the fourth side).')], [], r'a draft note ("side $y$ is along the wall? no: ...") was left in the working', None),
 # St George Girls 2025 Q23: the histogram's marks are 3, 6, ..., 21, not 3, 4, ..., 9
 (12980, [], [], r'the working read the marks as $3,4,\ldots,9$; the histogram\'s bars are at $3,6,\ldots,21$, so the mean is $12$, not $6$', _mcq(r"""Read the frequency of each mark from the histogram.

$$\begin{array}{c|ccccccc} x & 3 & 6 & 9 & 12 & 15 & 18 & 21 \\ \hline f & 3 & 6 & 11 & 18 & 16 & 5 & 2 \end{array}$$
The total frequency is $61$ and $\sum fx = 732$.
$$\begin{aligned} \bar{x} &= \dfrac{732}{61} \\ &= 12 \end{aligned}$$""")),
 (12981, [], [], r'the marks are $3,6,\ldots,21$, so the median is $12$, not $6$', _mcq(r"""There are $61$ scores, so the median is the $31$st score.

The cumulative frequencies are $3, 9, 20, 38, \dots$, so the $31$st score is $12$.
$$\therefore\ \text{Median} = 12$$""")),
 (12982, [], [], r'the marks are $3,6,\ldots,21$, so the mode is $12$, not $6$', _mcq(r"""The mode is the mark with the highest frequency ($18$).
$$\therefore\ \text{Mode} = 12$$""")),
 (12983, [], [], r'the marks are $3,6,\ldots,21$, so $Q_1=9$ and $Q_3=15$, not $5$ and $7$', _mcq(r"""With $61$ scores, $Q_1$ is the $16$th score and $Q_3$ is the $46$th score.

The cumulative frequencies are $3, 9, 20, 38, 54, \dots$, so the $16$th score is $9$ and the $46$th score is $15$.
$$\therefore\ Q_1 = 9 \text{ and } Q_3 = 15$$""")),
 # Sydney Grammar 2025 Q37(b): the question asks for 1 decimal place
 (13076, [(r'x &= 100 \div 10.6 \\ &\approx 9.43 \text{ m}', r'x &= 100 \div 10.6028\ldots \\ &= 9.431\ldots \\ &\approx 9.4 \text{ m}')], [], r'the answer was given as $9.43$ m; the question asks for 1 decimal place: $9.4$ m', None),
]
for sid, lat, crit, note, extra in C33:
    if db.execute("select 1 from solutions where id=? and meta_json like '%\"corrected\"%'", (sid,)).fetchone(): continue
    apply(sid, lat, crit, note, extra)
    m = json.loads(db.execute('select meta_json from solutions where id=?', (sid,)).fetchone()[0])
    if 'corrected' not in m: continue   # skipped by apply (re-run)
    m['overwritten_from_source'] = m['corrected']
    db.execute('update solutions set meta_json=? where id=?', (json.dumps(m, ensure_ascii=False), sid))
db.commit(); print('done C33 (s15)')

# Standard batch s16 (30 Nov): the 2024/2025 papers from the 28 Nov folder scan have no school_formal / task_code, so exam_name.py could
# not label them; set from each paper's parsed cover (state/out/<doc>.json cover: school_formal, task_code; all in the NSW school list).
# Set before the held build this time, so the question keys come out as <year>-<School>-AT4-STD-Q* (s14/s15 had to re-key "-TRIAL-").
for _d, _s in ((5873, 'Barker College'), (5847, 'Abbotsleigh'), (5859, 'Ascham School'), (5877, 'Blacktown Boys High School'),
               (5888, 'Caringbah High School'), (5901, 'Gosford High School'), (5908, 'Hornsby Girls High School'),
               (5914, 'Hunters Hill High School'), (5925, 'Hurlstone Agricultural High School')):
    db.execute("update documents set school_formal=?, task_code='AT4' where id=? and school_formal is null", (_s, _d))
# 5873 came with no short name (documents.school); the other Barker papers in the inventory use "Barker", so its keys read 2025-Barker-AT4-STD-Q*.
db.execute("update documents set school='Barker' where id=5873 and (school is null or school='')")
db.commit(); print('done s16 naming')

# Standard batch s16 (30 Nov, found by the API verifier; 2025 Barker, 2024 Abbotsleigh, Ascham, Blacktown Boys, Caringbah, Gosford, Hornsby
# Girls, Hunters Hill, Hurlstone AT4), checked by hand. Left for review (triage shows them): Abbotsleigh Q16 (calories vs kilocalories:
# 4.02 kJ as worded, 4016.64 kJ as meant), Q24 (accept range 13-15% leaves out 15.6%), Q32(b) and Caringbah Q38(b) (ambiguous sine: 195 or
# 205 degrees, the diagram draws the angle obtuse), Q35 (the table is per period in months: 3% per month and $23 156.31, the guideline says
# 3% p.a. and uses 0.03/12), Q38 (two activities labelled J; critical path AFJ or AFI), Q39(c) (the switch after month 2 is ignored:
# $60 782.88 vs about $61 206); Blacktown Boys Q37(b) (586.2/293.2 from rounded values vs 586.3/293.1); Gosford Q30 (the graph labels the
# intercept -20, the model gives -10; solutions now follow the model), Q34(c) (the guideline counts the fuel saving as a daily solar benefit:
# $167.83 vs $11.05); Hornsby Girls Q25 (105 degrees does not fit EC = 15, AC = 120), Q27 (AS:BS = 10:7 does not fit the bearings); Hunters
# Hill Q33(c) (CE +10 also gives a maximum flow of 60).
C34 = [
 # Abbotsleigh 2024 Q23: Kruskal takes AB = 350, not AF = 380 (redraw 5847_q23_s2 changed to match)
 (13207, [(r'AF &= 380', r'AB &= 350')], [], r'the tree used $AF=380$; after $DE, BF, EF, CE$ the shortest edge joining $A$ is $AB=350$ (the guideline drew $AF$)', None),
 (13208, [(r'110 + 120 + 180 + 200 + 380 \\ &= 990', r'110 + 120 + 180 + 200 + 350 \\ &= 960')], [], r'with $AB=350$ in the tree (not $AF=380$) the total is $960$ m, not $990$ m', None),
 # Abbotsleigh 2024 Q25: 9 am + 18 h is 3 am
 (13210, [('9 am Monday $+ 18$ hours.', r'9 am Monday $+ 18$ hours is 3 am Tuesday.'), ('join at 2 am Tuesday', 'join at 3 am Tuesday')], [], r'9 am Monday $+18$ h was given as 2 am Tuesday; it is 3 am Tuesday', None),
 # Abbotsleigh 2024 Q31: 64 min is z = 2 for Town A; z = 1 for Town B
 (13217, [], [], r'the working treated $z=2$ as one standard deviation ($16\%$); above $z=2$ is $2.5\%$', _mcq(r"""Lucy's trip is $64 - 54 = 10$ minutes above the mean, which is $\dfrac{10}{5} = 2$ standard deviations ($z = 2$).

By the 68-95-99.7 rule, $95\%$ of trips are within $2$ standard deviations of the mean, so $5\%$ are outside, half of them above.
$$\begin{aligned} \text{Percentage longer} &= \dfrac{100\% - 95\%}{2} \\ &= 2.5\% \end{aligned}$$""")),
 (13218, [], [], r'with $z=1$, $50\%+34\%=84\%$ of trips are under $64$ minutes ($840$), not $66\%$ ($660$)', _mcq(r"""Lucy's time of $64$ minutes on the Town $B$ trips has
$$z = \dfrac{64 - 56}{8} = 1$$
By the 68-95-99.7 rule, $50\% + 34\% = 84\%$ of trips are less than $1$ standard deviation above the mean.
$$\begin{aligned} \text{Expected number} &= 1000 \times 84\% \\ &= 840 \text{ trips} \end{aligned}$$""")),
 (13219, [(r'x \approx 50 \text{ minutes (or 51 minutes)}', r'x \approx 51 \text{ minutes}')], [], r'$50.66\ldots$ was rounded to $50$; it is $51$ minutes', None),
 # Abbotsleigh 2024 Q36: -1.5 to 0 is the same area as 0 to 1.5
 (13227, [(r'\text{so } -1.5 \text{ to } 0 &= 0.216595', r'\text{so } -1.5 \text{ to } 0 &= 0.43319 \text{ (by symmetry)}'),
          (r'P &= 0.216595 + 0.09871 \\ &= 0.315305', r'P &= 0.43319 + 0.09871 \\ &= 0.5319')], [], r'the area from $z=-1.5$ to $0$ was halved ($0.216595$); by symmetry it equals the area from $0$ to $1.5$, $0.43319$, so $P=0.5319$', None),
 # Ascham 2024 Q23(b)
 (13263, [(r'&= 5046.53\ldots', r'&= 5045.53\ldots')], [], r'$\dfrac12\times130\times80\times\sin76^\circ$ was written $5046.53$; it is $5045.53\ldots$ ($5050$ m$^2$ unchanged)', None),
 # Ascham 2024 Q35: alpha is the bearing of B from C
 (13294, [(r'The angle $\alpha$ at $B$ in triangle $ABC$ is found from the bearing, using alternate angles on parallel lines:', r'The angle $\alpha$ is the bearing of $B$ from $C$, the back bearing of $290^\circ$ (alternate angles on parallel lines):')], [],
  r'the working called $\alpha$ the angle at $B$; it is the bearing of $B$ from $C$, which is what makes bearing $=\alpha+\theta$ ($133^\circ$ unchanged)', None),
 # Barker 2025 Q33: a 2-mark question had criteria out of 3
 (13162, [], [], r'the criteria were out of $3$ for a $2$-mark question', lambda l, c: (l, [[2, 'Correct answer'], [1, 'Finds the other path lengths and sets up the condition, or equivalent merit']])),
 # Blacktown Boys 2024 Q32: digits transposed
 (13348, [('146.174015', '146.174105'), ('66.174015', '66.174105')], [], r'$146.174105$ was written $146.174015$ (and $66.174015$); $\$66.46$ unchanged', None),
 # Blacktown Boys 2024 Q34(b): the break-even point was never stated
 (13351, [(r'\exfigure{5877_q34_s1}', r'\exfigure{5877_q34_s1}' + '\n\n' + r'The lines meet where $4x = 2x + 100$, so $x = 50$ and $C = R = 200$.' + '\n' + r'$$\therefore\ \text{break-even point } (50,\ 200)\text{: } 50 \text{ toys, } \$200$$')], [], r'the break-even point the question asks for was not stated: $(50, 200)$', None),
 # Blacktown Boys 2024 Q39(b): a 2-mark part had criteria out of 3
 (13362, [], [], r'the criteria were out of $3$ for a $2$-mark part', lambda l, c: (l, [[2, 'Correct answer'], [1, 'Two triangles correctly substituted, or equivalent merit']])),
 # Caringbah 2024 Q39(c): the question asks for the interest paid to Commonwealth Bank only
 (13416, [], [], r'the question asks for the interest paid to Commonwealth Bank; $\$61\,206.19$ also counted the $\$1533.81$ paid to Westpac, so it is $\$59\,671.95$', _mcq(r"""Number of remaining months: $142$. Monthly rate: $\dfrac{0.06}{12} = 0.5\%$.

From the table, the present value of an annuity of $\$1$ for $142$ periods at $0.5\%$ is $101.497$.

The present value is the balance $PV = 149\,533.81$.
$$\text{repayment} = \dfrac{149\,533.81}{101.497} = \$1473.28$$
Interest paid to Commonwealth Bank is everything repaid to it less the balance it took over:
$$\begin{aligned} \text{Interest} &= 1473.28 \times 142 - 149\,533.81 \\ &= \$59\,671.95 \end{aligned}$$
(Over both banks: $59\,671.95 + 1533.81 = \$61\,205.76$, the paid interest including Westpac's two months.)""")),
 # Gosford 2024 Q20: the angle is AOC
 (13442, [(r'\angle COB=57^\circ', r'\angle AOC=57^\circ')], [], r'the angle was labelled $\angle COB$; it is $\angle AOC$ (area unchanged)', None),
 # Gosford 2024 Q25(c): rounded volume before the height
 (13452, [(r'31&=\pi\times 1.8^2\times h\\ h&=\dfrac{31}{\pi\times 1.8^2}\\ &=3.0455\ldots\text{ m}\\ &\approx 305\text{ cm}', r'30.9375&=\pi\times 1.8^2\times h\\ h&=\dfrac{30.9375}{\pi\times 1.8^2}\\ &=3.0394\ldots\text{ m}\\ &\approx 304\text{ cm}')], [],
  r'the volume was rounded to $31$ m$^3$ first ($305$ cm); with $30.9375$ m$^3$ the height is $304$ cm', None),
 # Gosford 2024 Q29: 36.588 rounds to 37
 (13462, [(r'36 \text{ (or } 37\text{) students', r'37 \text{ students')], [], r'$36.588$ was given as "36 (or 37)"; the expected number is about $37$', None),
 # Gosford 2024 Q30(a)-(c): the model's intercepts are -10 and 40 (the graph's label -20 is wrong)
 (13463, [], [], r'the working used the graph\'s intercept $-20$ ($x=10$, $\$20$); the model $I=-2x^2+60x+800=-2(x+10)(x-40)$ has intercepts $-10$ and $40$, so $x=15$ and the price is $\$25$', _mcq(r"""The model factorises as $I = -2x^2 + 60x + 800 = -2(x + 10)(x - 40)$, so its $x$-intercepts are $-10$ and $40$ (the graph labels the left one $-20$).

A quadratic has its maximum halfway between the $x$-intercepts.
$$x_{\max} = \dfrac{40 + (-10)}{2} = 15$$
$$\therefore\ \text{Hannah should charge } 10 + 15 = \$25 \text{ to maximise } I.$$
Check: $I = -2(15)^2 + 60(15) + 800 = 1250$, more than at any other value of $x$.""")),
 (13464, [], [], r'follows from $x=15$: $80-30=50$ hats, not $60$', _mcq(r"""Each dollar increase sells $2$ fewer hats, so a $\$15$ increase sells $15\times 2=30$ fewer hats.
$$80-30=50$$
$$\therefore\ \text{Hannah sells } 50 \text{ hats.}$$""")),
 (13465, [], [], r'follows from $x=15$: income $\$1250$, cost $\$750$, profit $\$500$, not $\$400$', _mcq(r"""Cost is $\$500$ plus $\$5$ per hat for $50$ hats; income is found from the model at $x=15$.
$$\begin{aligned}\text{Cost}&=500+5\times 50=\$750\\ \text{Income}&=-2(15)^2+60(15)+800=\$1250\\ \text{Profit}&=1250-750=\$500\end{aligned}$$""")),
 # Hornsby Girls 2024 Q14: the 1.6A bar is the 4th artist's
 (13485, [(r"The 5th artist's bar is the one whose share is read from the chart; its height is $1.6A$ and it represents $8\%$ of the downloads.", r"The 4th artist's bar has height $1.6A$ and it represents $8\%$ of the downloads (the cumulative line rises by $8\%$ there).")], [],
  r'the working called the $1.6A$ ($8\%$) bar the 5th artist\'s; it is the 4th (key B unchanged)', None),
 # Hornsby Girls 2024 Q36: 2.74 x 2550 is 6987; 6974.51 is the unrounded cost
 (13531, [(r'&= \$2.74 \end{aligned}', r'&= \$2.7351 \end{aligned}'), (r'2.74\times 2550', r'2.7351\times 2550')], [], r'the line read $2.74\times2550=6974.51$; $2.74\times2550=6987$, and $6974.51$ is $2.7351\times2550$ ($\$6975$ unchanged)', None),
 # Hunters Hill 2024 Q30(b): the guideline also accepts 3.61 m
 (13552, [(r'$$\therefore\ \text{width} \approx 1.48\text{ m}$$', r'$$\therefore\ \text{width} \approx 1.48\text{ m}$$' + '\n' + r'(The plan\'s dimension lines give $9.05 - 2.62 - 2.82 = 3.61$ m; the school\'s guideline also accepts $3.61$ m.)')], [],
  r'the school\'s guideline also accepts $3.61$ m (from the plan\'s dimension lines), which the working left out', None),
 # Hunters Hill 2024 Q38(d): the area from z = 0 to 3 is 49.85%
 (13572, [('49.83', '49.85')], [], r'the area from $z=0$ to $3$ was written $49.83\%$; it is $49.85\%$ ($\tfrac12\times99.7\%$), so $49.85-34=15.85\%$', None),
 # Hunters Hill 2024 Q41: sqrt(21) rounded too early
 (13577, [(r'&\approx 4.582 \end{aligned}', r'&= \sqrt{21} = 4.5825\ldots \end{aligned}'), (r'4.582 \times 8 \\', r'4.5825\ldots \times 8 \\'), ('+ 36.6 \\\\', r'+ 36.66\ldots \\'),
          (r'&\approx 125.92 \text{ cm}^2', r'&= 125.98\ldots \\ &\approx 126.0 \text{ cm}^2'), (r'SA \approx 125.9 \text{', r'SA \approx 126.0 \text{')], [],
  r'$\sqrt{21}$ was rounded to $4.582$ and $4.582\times8$ to $36.6$, giving $125.9$; unrounded the surface area is $125.98\ldots\approx126.0$ cm$^2$', None),
]
for sid, lat, crit, note, extra in C34:
    if db.execute("select 1 from solutions where id=? and meta_json like '%\"corrected\"%'", (sid,)).fetchone(): continue
    apply(sid, lat, crit, note, extra)
    m = json.loads(db.execute('select meta_json from solutions where id=?', (sid,)).fetchone()[0])
    if 'corrected' not in m: continue   # skipped by apply (re-run)
    m['overwritten_from_source'] = m['corrected']
    db.execute('update solutions set meta_json=? where id=?', (json.dumps(m, ensure_ascii=False), sid))
# Hurlstone 2024 Q38(b): the working table's D6 read $21,557.08 (from the guideline); 21 414.29 + 142.76 = 21 557.05 (= E6 + 800)
_r = db.execute("select rows_json from data_tables where id='Ts13635_1'").fetchone()
if _r and '557.08' in _r[0]:
    db.execute("update data_tables set rows_json=? where id='Ts13635_1'", (_r[0].replace('21{,}557.08', '21{,}557.05'),))
db.commit(); print('done C34 (s16)')

# s16 (30 Nov, batch_check blockers before the s16 publish): Ascham 2024 Q39 points to "the standardised z-scores table on page 37"
# (marked in state/work/ztable.json; IMPORT_PLAYBOOK "Z-score table": the page number is wrong in any exam built from the bank)
db.execute("update parts set latex=replace(latex, 'standardised z-scores table on page 37', 'standardised z-scores table at the back of this exam') where id=13800")
# 2025 Barker AT4 Q28 table 5873_q28_t1: the corner cell's words were outside \text{} (render italic)
db.execute(r"update data_tables set rows_json=replace(rows_json, '\\diag{Period}{Rate}', '\\diag{\\text{Period}}{\\text{Rate}}') where id='5873_q28_t1'")
db.commit(); print('done s16 blocker fixes')

# 30 Nov (main session; found by the new data page test): 2025 Abbotsleigh AT4 Q15 (QID 8195, Batch s14) solution 12540 showed a maths
# error "Unknown environment 'center'": an empty \begin{center}\end{center} left by the import. Removed.
_r = db.execute("select latex from solutions where id=12540").fetchone()
if _r and '\\begin{center}\\end{center}' in _r[0]:
    db.execute("update solutions set latex=? where id=12540", (_r[0].replace('\\begin{center}\\end{center}\n', '').replace('\\begin{center}\\end{center}', ''),))
db.commit(); print('done QID 8195 center')

# Standard batch s17 (30 Nov): the 2024 papers from the 28 Nov folder scan have no school_formal / task_code, so exam_name.py could not
# label them; set from each paper's parsed cover (state/out/<doc>.json cover: school_formal, task_code), with the formal names the bank
# already uses for these schools (Manly = Northern Beaches Secondary College Manly Campus; Riverview = Saint Ignatius' College). Set before
# the held build, so the question keys come out as <year>-<School>-AT4-STD-Q*.
for _d, _s in ((5942, 'Killara High School'), (5952, 'Knox Grammar School'), (5956, 'Northern Beaches Secondary College Manly Campus'),
               (6011, "Saint Ignatius' College"), (6036, 'St George Girls High School'), (6045, 'Sydney Grammar School'),
               (5872, 'Barker College'), (5961, 'Merewether High School'), (5999, "Pymble Ladies' College")):
    db.execute("update documents set school_formal=?, task_code='AT4' where id=? and school_formal is null", (_s, _d))
# 5872, 5961, 5999 came with no short name (documents.school); the other papers of these schools in the inventory use "Barker",
# "Merewether" and "Pymble", so their keys read 2024-Barker-AT4-STD-Q*, 2024-Merewether-AT4-STD-Q*, 2024-Pymble-AT4-STD-Q*.
for _d, _s in ((5872, 'Barker'), (5961, 'Merewether'), (5999, 'Pymble')):
    db.execute("update documents set school=? where id=? and (school is null or school='')", (_s, _d))
db.commit(); print('done s17 naming')

# Standard batch s17 (30 Nov, found by the API verifier; 2024 Killara, Knox, Manly, Riverview, St George Girls, Sydney Grammar, Barker,
# Merewether, Pymble AT4), checked by hand. Left for review (triage shows them): Barker Q34(b) (ambiguous sine: 195 or 205 degrees, the
# diagram draws the angle obtuse); Knox Q6 (the paper's triangle sides and angles do not fit together; key D by the intended method),
# Q27(b) (profit with or without the $1500 dividend: $157 or $1657); Manly Q25(b) (P(gym | runs) = 5/13 against the guideline's
# P(runs and gym) = 5/24) and Q25(c) (2 marks, 1-mark criterion in the guideline); Merewether Q35(c) (the paper's 4.4 km2 label cannot
# fit OA = 1.4, OD = 1.5, 60 degrees: 8.5 from the labels, about 5.0 from the lengths), Q36(a) (4 June or 3 June by the counting
# convention); Pymble Q27(a) (the stored tree has every branch blank; the paper's partly completed tree shows 40% and 60%).
C35 = [
 # Barker 2024 Q26: AC comes from right triangle ADC (AD 3.5, DC 8); theta is in right triangle ABC (AB 5.7)
 (13963, [(r"In right-angled triangle $ABC$, Pythagoras' theorem gives $AC$.", r"In right-angled triangle $ADC$, Pythagoras' theorem gives $AC$."),
          (r'In right-angled triangle $ADC$, using the cosine ratio:', r'In right-angled triangle $ABC$, using the cosine ratio:')], [],
  r'the working named the triangles the wrong way round: $AC^2=3.5^2+8^2$ is in triangle $ADC$ and $\cos\theta=\dfrac{5.7}{AC}$ in triangle $ABC$ (answer unchanged)', None),
 # Barker 2024 Q37(b): the rounded 11.4 L/100 km was used
 (13984, [(r'Petrol used for 325 km at $11.4$ L/100 km, then cost at \$1.795 per litre:', r'Petrol used for 325 km at the unrounded rate $\dfrac{24}{210}$ L/km, then cost at \$1.795 per litre:'),
          (r'\text{Cost} &= 11.4\times\dfrac{325}{100}\times 1.795 \\ &\approx \$66.50', r'\text{Petrol} &= \dfrac{24}{210}\times 325 = 37.142\ldots\text{ L} \\ \text{Cost} &= 37.142\ldots\times 1.795 \\ &= 66.671\ldots \\ &\approx \$66.67'),
          (r'$$\therefore\ \text{cost} \approx \$66.50$$', r'$$\therefore\ \text{cost} \approx \$66.67$$' + '\n' + r'(With the rounded $11.4$ L/100 km from part (a): $\$66.50$.)')], [],
  r'the working used the rounded $11.4$ L/100 km ($\$66.50$); unrounded, $37.142\ldots$ L cost $\$66.67$', None),
 # Killara 2024 Q29: the paper's row is $45 001 - $135 000
 (13674, [(r'using the row for $\$45\,000$ to $\$120\,000$:', r'using the row for $\$45\,001$ to $\$135\,000$:')], [], r'the working named the row "$\$45\,000$ to $\$120\,000$"; the paper\'s row is $\$45\,001$ to $\$135\,000$ (answer unchanged)', None),
 # Killara 2024 Q36(c): 20 is E's latest finish time
 (13685, [('The float time of $E$ is the latest start minus the earliest start minus the duration.', 'The float time of $E$ is the latest finish time minus the earliest start time minus the duration.')], [],
  r'the working called $20$ the latest start; it is $E$\'s latest finish time (its latest start is $15$), so float $=$ LFT $-$ EST $-$ duration (answer unchanged)', None),
 # Killara 2024 Q42(b): the new point (7, 2.4) is the mean point of the plotted data
 (13694, [], [], r'the working gave "gets closer to $-1$" first; the plotted data have mean point $(7,\ 2.4)$, so the new point is the mean point and $r$ stays exactly the same (the school accepted both)', _mcq(r"""The plotted data have
$$\bar{x} = \dfrac{70}{10} = 7, \qquad \bar{y} = \dfrac{24}{10} = 2.4$$
so the new person's point $(7,\ 2.4)$ is the mean point of the data (it lies on the regression line, which always passes through $(\bar{x},\bar{y})$).

Adding a point at the mean adds nothing to the sums of squared deviations or of products of deviations, so
$$\therefore\ \text{the correlation coefficient stays the same } (r \text{ is unchanged}).$$
(The school's guideline also accepted "gets closer to $-1$".)""")),
 # Killara 2024 Q44: the last line said the opposite of the line before it
 (13696, [(r'$$\therefore\ \text{no, at least 90\% will not fit the packaging requirement}$$', r'$$\therefore\ \text{no: fewer than 90\% of the bars will fit (about 88.5\%)}$$')], [],
  r'the conclusion read "at least 90\% will not fit", which contradicts $z=1.2<1.28$; fewer than $90\%$ will fit', None),
 # Merewether 2024 Q24(b): 18.5 cos 74 17' is 5.0113; the unrounded angle gives 5.0089
 (14020, [(r'$$\cos 74^\circ 17' + "'" + r' = \dfrac{CW}{18.5}$$', r'$$\cos 74.2909\ldots^\circ = \dfrac{CW}{18.5}$$'),
          (r'CW &= 5.0092\text{ km}', r'CW &= 18.5\cos 74.2909\ldots^\circ \\ &= 5.0089\ldots\text{ km}')], [('$CW = 5.0092$ km', '$CW = 5.0089$ km')],
  r'the line $\cos 74^\circ17\'=\dfrac{CW}{18.5}$, $CW=5.0092$ km did not hold ($5.0113$ with $74^\circ17\'$); with the unrounded angle $CW=5.0089$ km ($5009$ m unchanged)', None),
 # Merewether 2024 Q27(a): 15 646.375 rounds to 15 646.38
 (14027, [(r'15\,646.37 + 1549.50 \\ &= \$17\,195.87', r'15\,646.375 + 1549.50 \\ &= 17\,195.875 \\ &\approx \$17\,195.88'), (r'\text{Total tax payable} = \$17\,195.87$$', r'\text{Total tax payable} = \$17\,195.88$$')], [],
  r'the tax $\$15\,646.375$ was cut to $\$15\,646.37$; the total is $\$17\,195.875\approx\$17\,195.88$', None),
 (14028, [(r'(17\,195.87 + 780) \div 52', r'(17\,195.88 + 780) \div 52')], [], r'carried part (a)\'s $\$17\,195.87$; with $\$17\,195.88$ it is still $\$345.69$', None),
 # Merewether 2024 Q31(c): digits transposed
 (14035, [('-0.959936', '-0.959365')], [], r'$r$ was written $-0.959936\ldots$; it is $-0.959365\ldots$ ($-0.96$ unchanged)', None),
 # Merewether 2024 Q38: the average of all eight was never given
 (14049, [], [], r'the working never gave the average length of all eight crocodiles the question asks for ($2.6$ m), and mixed up the old and new crocodile numbers', _mcq(r"""\textbf{First capture} (7 crocodiles in order of length $C_1,\ldots,C_7$), read from the box plot:
$$C_1 = 1.7,\quad Q_1 = C_2 = 2.0,\quad \text{median } C_4 = 2.4,\quad Q_3 = C_6 = 3.2,\quad C_7 = 3.7$$
\textbf{Second capture} (8 crocodiles in order $L_1,\ldots,L_8$): min $1.7$, $Q_1 = 2.0$, median $2.4$, $Q_3 = 3.3$, max $3.7$.

$Q_3$ rose from $3.2$ to $3.3$ and the maximum is still $3.7$, so the new crocodile is longer than $3.2$ m:
$$L_6 = 3.2,\ L_8 = 3.7, \qquad Q_3 = \dfrac{L_6 + L_7}{2} = \dfrac{3.2 + L_7}{2} = 3.3 \ \Rightarrow\ L_7 = 3.4$$
$$\therefore\ \text{the 8th crocodile is } 3.4 \text{ m long.}$$
The other first-capture lengths now follow from the second box plot:
$$Q_1 = \dfrac{L_2 + L_3}{2} = \dfrac{2.0 + C_3}{2} = 2.0 \ \Rightarrow\ C_3 = 2.0, \qquad \text{median} = \dfrac{L_4 + L_5}{2} = \dfrac{2.4 + C_5}{2} = 2.4 \ \Rightarrow\ C_5 = 2.4$$
So the eight lengths are $1.7,\ 2.0,\ 2.0,\ 2.4,\ 2.4,\ 3.2,\ 3.4,\ 3.7$.
$$\begin{aligned} \text{Average} &= \dfrac{1.7 + 2.0 + 2.0 + 2.4 + 2.4 + 3.2 + 3.4 + 3.7}{8} \\ &= \dfrac{20.8}{8} \\ &= 2.6 \text{ m} \end{aligned}$$
$$\therefore\ \text{8th crocodile } 3.4 \text{ m; average of all eight } 2.6 \text{ m}$$""")),
 # Riverview 2024 Q20: the cut line added flows, not cut capacities
 (13782, [(r'\text{Minimum cut} &= 30 + 24 + 54 + 30 + 20 + 40 \\ &= 198', r'\text{Minimum cut} &= BE + BF + DF + GF \\ &= 30 + 54 + 60 + 54 \\ &= 198')], [],
  r'the cut line added path flows ($30+24+54+30+20+40$); the minimum cut drawn is $BE+BF+DF+GF=30+54+60+54=198$ (answer unchanged)', None),
 # St George Girls 2024 Q24: 10 pi + 16 is 47.4159...
 (13859, [(r'&= 47.41519265\ldots \\ &\approx 47.415 \text{ cm}', r'&= 47.41592653\ldots \\ &\approx 47.416 \text{ cm}')], [], r'$10\pi+16$ was written $47.41519265\ldots\approx47.415$; it is $47.41592653\ldots\approx47.416$ cm', None),
 # St George Girls 2024 Q33: digits
 (13880, [('2926.209406', '2926.209906')], [], r'$2900(1.0006)^{15}$ was written $2926.209406\ldots$; it is $2926.209906\ldots$ ($\$2926.21$ unchanged)', None),
 # Sydney Grammar 2024 Q33(b): 3.5776 comes from the unrounded angle
 (13924, [(r'\angle R &= 180^\circ-57.4^\circ-119^\circ \\ &= 3.5776^\circ', r'\angle R &= 180^\circ-57.4223\ldots^\circ-119^\circ \\ &= 3.5776\ldots^\circ')], [],
  r'the line $180^\circ-57.4^\circ-119^\circ=3.5776^\circ$ is $3.6^\circ$ as written; $3.5776^\circ$ comes from the unrounded $57.4223\ldots^\circ$ (answer unchanged)', None),
 # Sydney Grammar 2024 Q36(b): 30 2/3 is 30.7 to 1 d.p.
 (13932, [(r'(\approx 30.6\text{ cm})', r'(\approx 30.7\text{ cm})')], [], r'$30\tfrac23$ was given as $\approx30.6$; it is $30.666\ldots\approx30.7$ cm (the paper\'s $30.6$ is $30.\dot6$)', None),
]
for sid, lat, crit, note, extra in C35:
    if db.execute("select 1 from solutions where id=? and meta_json like '%\"corrected\"%'", (sid,)).fetchone(): continue
    apply(sid, lat, crit, note, extra)
    m = json.loads(db.execute('select meta_json from solutions where id=?', (sid,)).fetchone()[0])
    if 'corrected' not in m: continue   # skipped by apply (re-run)
    m['overwritten_from_source'] = m['corrected']
    db.execute('update solutions set meta_json=? where id=?', (json.dumps(m, ensure_ascii=False), sid))
db.commit(); print('done C35 (s17)')

# s17 (30 Nov, batch_check blockers before the s17 publish): 2024 Riverview AT4 Q31(c) prints its own probability table (figure 6011_q31_2,
# just above the question) but says "the probability table provided on the previous page", which is wrong in any exam built from the bank
_r = db.execute("select p.id from parts p join question_keys k on k.question_id=p.question_id where k.key='2024-Riverview-AT4-STD-Q31' and p.latex like '%probability table provided on the previous page%'").fetchone()
if _r: db.execute("update parts set latex=replace(latex, 'using the probability table provided on the previous page', 'using the probability table above') where id=?", _r)
# 2024 Sydney Grammar AT4 Q23 table 6045_q23_t1: the corner cell's words were outside \text{} (render italic)
db.execute(r"update data_tables set rows_json=replace(rows_json, '\\diag{Period}{Rate}', '\\diag{\\text{Period}}{\\text{Rate}}') where id='6045_q23_t1'")
db.commit(); print('done s17 blocker fixes')

# Standard batch s18 (30 Nov): the 2023 papers from the 28 Nov folder scan have no school_formal / task_code, so exam_name.py could not
# label them; set from each paper's parsed cover (state/out/<doc>.json cover: school_formal, task_code AT4, year 2023), which match the
# formal names the bank already uses for these schools (Manly = Northern Beaches Secondary College Manly Campus; Riverview = Saint
# Ignatius' College). Set before the held build, so the question keys come out as 2023-<School>-AT4-STD-Q*. All nine already carry the
# short names (documents.school) the inventory uses.
for _d, _s in ((5846, 'Abbotsleigh'), (5876, 'Blacktown Boys High School'), (5900, 'Gosford High School'), (5913, 'Hunters Hill High School'),
               (5924, 'Hurlstone Agricultural High School'), (5941, 'Killara High School'),
               (5955, 'Northern Beaches Secondary College Manly Campus'), (6010, "Saint Ignatius' College"), (6035, 'St George Girls High School')):
    db.execute("update documents set school_formal=?, task_code='AT4' where id=? and school_formal is null", (_s, _d))
db.commit(); print('done s18 naming')

# Standard batch s18 (30 Nov, found by the API verifier; 2023 Abbotsleigh, Blacktown Boys, Gosford, Hunters Hill, Hurlstone, Killara,
# Manly, Riverview, St George Girls AT4), checked by hand against the paper. Left for review (triage shows them): Abbotsleigh Q10 (key D
# weak positive; the plot reads as moderate to strong), Q26 (rack side 26.3 cm = 10 radii; a triangle holding 5 balls a side is about
# 30.1 cm), Q36(b) (school: weak negative; the points sit fairly close to the line, r about -0.87); Gosford Q33(c) (school: windows
# 150-200 mm from 1.7 mm on a 1:100 plan; scaled against the 6050 mm dimension each window is about 1800 mm); St George Girls Q35 (the
# stem says 250 people, the table totals 240).
C36 = [
 # Abbotsleigh 2023 Q20(c): cost = 420 + 4n, so 100 masks cost $820
 (14215, [(r'\text{Profit}&=1000-810\\&=\$190', r'\text{Cost}&=420+4\times100\\&=\$820\\\text{Profit}&=1000-820\\&=\$180')], [],
  r'the cost of 100 masks was read as $\$810$; the model $420+4n$ (and the graph\'s cost line) gives $\$820$, so the profit is $\$180$, not $\$190$', None),
 # Blacktown Boys 2023 Q17: 200 / 14.628... = 13.67
 (14257, [(r'&\approx 7.31 \text{ ml} \end{aligned}$$', r'&= 7.3142\ldots \text{ ml} \end{aligned}$$'),
          (r'$$\text{Daily dose} = 7.31\times 2 = 14.628 \text{ ml}$$', r'$$\text{Daily dose} = 7.3142\ldots\times 2 = 14.628\ldots \text{ ml}$$'),
          (r'\dfrac{200}{14.628} \\ &\approx 13.68 \text{ days}', r'\dfrac{200}{14.628\ldots} \\ &= 13.671875 \\ &\approx 13.67 \text{ days}'),
          (r'\text{the bottle lasts about } 13.68 \text{ days}', r'\text{the bottle lasts about } 13.67 \text{ days (13 full days)}')], [],
  r'$7.31\times2$ was written $14.628$ and $200\div14.628$ as $13.68$; unrounded, $200\div14.628\ldots=13.671875\approx13.67$ days', None),
 # Blacktown Boys 2023 Q25(d): the line from (c) is l = 0.15m + 210.6
 (14272, [(r'275 &= 0.15m+210 \\ m &= \dfrac{275-210}{0.15} \\ &\approx 433.33', r'275 &= 0.15m+210.6 \\ m &= \dfrac{275-210.6}{0.15} \\ &= 429.33\ldots'),
          (r'$$\therefore\ m\approx 433 \text{ g}$$', r'$$\therefore\ m\approx 429 \text{ g}$$' + '\n' + r'(With the calculator\'s unrounded gradient $0.152571\ldots$: about $422$ g.)')], [],
  r'the working substituted $210$ for the intercept $210.6$ found in (c) ($433$ g); with $l=0.15m+210.6$ the mass is $429$ g ($422$ g with the unrounded gradient)', None),
 # Blacktown Boys 2023 Q28: AC is in triangle ACD (3, 8); theta is in triangle ABC (AB 4.9)
 (14278, [(r"In right-angled triangle $ABC$, use Pythagoras' theorem.", r"In right-angled triangle $ACD$, use Pythagoras' theorem.")], [],
  r'the working named triangle $ABC$; $AC^2=8^2+3^2$ is in triangle $ACD$ (answer unchanged)', None),
 (14279, [(r'In right-angled triangle $ACD$, use the cosine ratio.', r'In right-angled triangle $ABC$, use the cosine ratio.')], [],
  r'the working named triangle $ACD$; $\cos\theta=\dfrac{4.9}{8.5}$ is in triangle $ABC$ (answer unchanged)', None),
 # Blacktown Boys 2023 Q36(a): the hemisphere is at the bottom; 17.59 / 5 = 3.52
 (14295, [(r'The container has a curved cylinder surface, a hemisphere top and a circular base.', r'The container has a curved cylinder surface, a hemisphere at the bottom and a circular top.'),
          (r'\dfrac{17.59}{5} \\ &\approx 3.51', r'\dfrac{17.59}{5} \\ &\approx 3.52')], [],
  r'the working put the hemisphere on top (the figure has it at the bottom, with the flat circle on top) and gave $17.59\div5\approx3.51$ ($3.52$); answer unchanged', None),
 # Blacktown Boys 2023 Q37(c): sin^-1(0.9904) = 82.0
 (14299, [(r'&\approx 82.7^\circ \\ &\approx 83^\circ', r'&= 82.03\ldots^\circ \\ &\approx 82^\circ'), (r'$$\therefore\ \angle CWD \approx 83^\circ$$', r'$$\therefore\ \angle CWD \approx 82^\circ$$')], [],
  r'$\sin^{-1}\left(\dfrac{12\sin50^\circ}{9.282}\right)$ was given as $82.7^\circ\approx83^\circ$; it is $82.03^\circ\approx82^\circ$ (the cosine rule agrees)', None),
 # Gosford 2023 Q1: the box plot (140, 150, 155, 190, 200) is positively skewed; the school keyed C (negatively skewed)
 (14666, [], [], r'the school\'s key was C (negatively skewed); the plot\'s upper whisker and box are far longer than the lower ones, so the data are positively skewed: key changed to B', None),
 # Gosford 2023 Q16: 7/20
 (14301, [(r'P(\text{clubs}) &= \dfrac{7}{25}', r'P(\text{clubs}) &= \dfrac{7}{20}')], [], r'$P(\text{clubs})$ was written $\dfrac{7}{25}$; it is $\dfrac{7}{20}$ (answer unchanged)', None),
 # Gosford 2023 Q23: the figure is in cm
 (14309, [(r'&\approx 12.57 \text{ m}', r'&\approx 12.57 \text{ cm}'), (r'&= 36.57 \text{ m}', r'&= 36.57 \text{ cm}'), (r'P \approx 36.6 \text{ m}', r'P \approx 36.6 \text{ cm}')], [],
  r'the working gave the lengths in metres; the figure is in centimetres ($36.6$ cm)', None),
 # Gosford 2023 Q40: 1200^2 + 1200^2 - 2(1200)(1200)cos 50 = 1 028 772
 (14683, [(r'&\approx 1\,028\,837', r'&\approx 1\,028\,772')], [], r'$XY^2$ was written $1\,028\,837$; it is $1\,028\,771.7\ldots$, which gives the stated $XY\approx1014.28$ mm (answer unchanged)', None),
 # Hunters Hill 2023 Q19: the semicircle has diameter 24 (radius 12)
 (14342, [(r'a semicircle of diameter $12$ (radius $6$)', r'a semicircle of diameter $24$ (radius $12$)')], [], r'the working said the semicircle has diameter $12$ (radius $6$); the figure and the working use diameter $24$, radius $12$ (answer unchanged)', None),
 # Hunters Hill 2023 Q36(b): AB to 13 also gives 37
 (14382, [(r'Only edge $CB$ can be increased to give an increase of $3$ L/min.' + '\n' + r'$$\therefore\ \text{edge } CB$$',
           r'Raising $CB$ from $6$ to $9$ lets $C$ pass on all it receives ($12$ from $S$ and $6$ from $A$): $B$ then receives $10+9=19$ and $E$ receives $9+9=18$, a maximum flow of $37$ L/min.' + '\n\n' +
           r'Raising $AB$ from $10$ to $13$ also works: $A$ sends $13$ to $B$ and $3$ to $C$, $C$ sends $6$ to $B$ and $9$ to $E$, $D$ sends $9$ to $E$, so $19$ reach $T$ through $B$ and $18$ through $E$: $37$ L/min.' + '\n' +
           r'$$\therefore\ \text{edge } CB \text{ (the school\'s answer; } AB \text{ also gives } 37 \text{ L/min)}$$')], [],
  r'the working said only $CB$ gives $+3$ L/min; raising $AB$ to $13$ also gives $37$ L/min (the school\'s criterion accepts $BC$)', None),
 # Hunters Hill 2023 Q37(b): to the nearest square kilometre
 (14384, [(r'$$56.7311 + 47.6927 = 104.4 \text{ km}^2$$', r'$$56.7311 + 47.6927 = 104.42\ldots \approx 104 \text{ km}^2$$')], [], r'the total was left as $104.4$ km$^2$; the question asks for the nearest square kilometre: $104$ km$^2$', None),
 # Killara 2023 Q27(b): 157.426... x 2.5, to the nearest litre
 (14462, [(r'V &= 157\times 2.5 \\ &= 392.5 \text{ m}^3 \\ &= 392\,500 \text{ L}', r'V &= 157.426\ldots\times 2.5 \\ &= 393.566\ldots \text{ m}^3 \\ &\approx 393\,566 \text{ L}')], [],
  r'the working used the area rounded to $157$ m$^2$ ($392\,500$ L); with part (a)\'s $157.426\ldots$ m$^2$ the volume is $393\,566$ L to the nearest litre ($393\,500$ L from $157.4$)', None),
 # Killara 2023 Q33(c): C runs from 0 to the node with LST 17
 (14475, [(r'$$\text{Float time for activity C}=5 \text{ weeks}$$', r'Activity $C$ starts at time $0$ and ends at the node with latest start time $17$.' + '\n' + r'$$\begin{aligned} \text{Float} &= 17-0-3 \\ &= 14 \text{ weeks} \end{aligned}$$' + '\n' + r'$$\therefore\ \text{float time for activity } C = 14 \text{ weeks}$$')], [],
  r'the school\'s answer was $5$ weeks; $C$ (3 weeks) runs from the start to the node whose latest time is $17$, so its float is $17-0-3=14$ weeks', None),
 (14473, [], [], r'the school\'s network had three wrong latest start times (after $A$ $10$, after $B$ $14$, after $G$ $14$); from the backward scan they are $11$, $9$ and $15$ (critical path $B$-$E$-$F$-$H$-$J$, 18 weeks); the redrawn network shows the corrected values', None),
 # Gosford 2023 Q43(a): the node after A
 (14335, [], [], r'the school\'s network gave the node after $A$ as EST $3$ / LST $3$; its latest start time is $14-7=7$ (the redrawn network shows $3$ / $7$)', None),
 # Manly 2023 Q9: option B has 8 edges
 (14724, [(r'Option B has 7 edges and contains the cycle $A$-$B$-$D$-$E$-$A$.', r'Option B has 8 edges and contains the cycles $A$-$B$-$D$-$E$-$A$ and $D$-$F$-$G$-$D$.')], [],
  r'the working said option B has 7 edges; it has 8 ($CB$, $BA$, $BD$, $AE$, $ED$, $DF$, $DG$, $FG$) and a second cycle $D$-$F$-$G$ (key A unchanged)', None),
 # Manly 2023 Q17: 2:30 pm Tuesday - 15 h = 11:30 pm Monday
 (14491, [(r'2{:}30\text{ pm Tuesday} - 15\text{ h} &= 11{:}30\text{ am Monday}', r'2{:}30\text{ pm Tuesday} - 15\text{ h} &= 11{:}30\text{ pm Monday}'), (r'$$\therefore\ \text{11:30 am Monday}$$', r'$$\therefore\ \text{11:30 pm Monday}$$')], [],
  r'the school\'s answer was 11:30 am Monday; 15 hours before 2:30 pm Tuesday is 11:30 pm Monday', None),
 # St George Girls 2023 Q11: adding 5 leaves the mean at 5
 (14605, [(r'Adding $5$ or $4$ would lower the mean.', r'Adding $5$ would leave the mean at $\dfrac{45}{9}=5$ (and make the median $5$); adding $4$ would lower it.')], [],
  r'the working said adding $5$ lowers the mean; it leaves it at $5$ (key B unchanged)', None),
 # St George Girls 2023 Q18: measurements to the nearest 0.1 cm
 (14612, [('Each measurement is correct to the nearest $0.5$ cm... the maximum values are half a unit above the measurement.\n\n', '')], [], r'the first line said the measurements are to the nearest $0.5$ cm, against the next line ($0.1$ cm); removed (answer unchanged)', None),
 # St George Girls 2023 Q26(b): 60 pi = 188.4956
 (14629, [(r'&= 188.5 \text{ cm}^2 \\ &\approx 189 \text{ cm}^2', r'&= 188.4955\ldots \text{ cm}^2 \\ &\approx 188 \text{ cm}^2')], [], r'$60\pi=188.4955\ldots$ was rounded to $188.5$ and then up to $189$; to the nearest square centimetre it is $188$ cm$^2$', None),
 # St George Girls 2023 Q29: 583.3 rounds to 583
 (14634, [('Round up, as a population is a whole number of magpies.\n\n', ''), (r'$$\therefore\ P \approx 584 \text{ magpies}$$', r'$$\therefore\ P \approx 583 \text{ magpies}$$')], [],
  r'the school rounded $583.3$ up to $584$ ("a population is a whole number"); an estimate is rounded to the nearest whole number: $583$', None),
 # St George Girls 2023 Q34(a): four decimal places
 (14640, [(r'$$r = 0.96158$$', r'$$\begin{aligned} r &= 0.96158\ldots \\ &\approx 0.9616 \end{aligned}$$')], [], r'$r$ was left as $0.96158$; the question asks for four decimal places: $0.9616$', None),
 # St George Girls 2023 Q35(a): nearest percent; 240 people
 (14643, [(r'From the table, $20$ of the $240$ females do not enjoy fishing.', r'From the table, $20$ of the $240$ people are females who do not enjoy fishing.'),
          (r'&= \dfrac{1}{12} \end{aligned}$$', r'&= \dfrac{1}{12} \\ &= 8.33\ldots\% \\ &\approx 8\% \end{aligned}$$' + '\n' + r'(With the $250$ people of the stem: $\dfrac{20}{250}=8\%$.)')], [],
  r'the working spoke of "the $240$ females" (there are $85$; $240$ is everyone in the table) and stopped at $\dfrac{1}{12}$; to the nearest percent it is $8\%$', None),
]
for sid, lat, crit, note, extra in C36:
    if db.execute("select 1 from solutions where id=? and meta_json like '%\"corrected\"%'", (sid,)).fetchone(): continue
    apply(sid, lat, crit, note, extra)
    m = json.loads(db.execute('select meta_json from solutions where id=?', (sid,)).fetchone()[0])
    if 'corrected' not in m: continue   # skipped by apply (re-run)
    m['overwritten_from_source'] = m['corrected']
    db.execute('update solutions set meta_json=? where id=?', (json.dumps(m, ensure_ascii=False), sid))
if db.execute("select is_correct from mcq_options where question_id=9369 and label='C'").fetchone()[0]:   # 2023 Gosford AT4 Q1: key C -> B (positively skewed)
    db.execute("update mcq_options set is_correct=(label='B') where question_id=9369")
# 2023 Manly AT4 Q26 (QID 9549): '10%' unescaped in the question text (LaTeX drops the rest of the line)
db.execute(r"update parts set latex=replace(latex, 'at a rate of 10% per annum', 'at a rate of 10\% per annum') where id=15087")   # idempotent: the escaped text no longer matches
# Gosford 2023 Q38(c) and Q43(d): no solution after the import (the parse left them blank)
if not db.execute('select 1 from solutions where part_id=14868').fetchone():
    db.execute("insert into solutions(id,part_id, question_id, source, latex, model, prompt_version, criteria_json, meta_json) values (" + NEW_ID('solutions') + ",14868, 9406, 'generated', ?, 'claude-opus-5-5', 'by-hand-s18', ?, ?)",
               (r"""From part (b), Alexa's $z$-score is $-0.82$. By symmetry and the table:
$$\begin{aligned} P(z<-0.82) &= 1-P(z<0.82) \\ &= 1-0.7939 \\ &= 0.2061 \end{aligned}$$
$$\begin{aligned} \text{Number of residents} &= 0.2061\times 10\,000 \\ &= 2061 \end{aligned}$$
$$\therefore\ \text{about } 2061 \text{ residents}$$""",
                json.dumps([[2, "Correct answer"], [1, "Finds $P(z<-0.82)=0.2061$, or equivalent merit"]]), json.dumps({'generated_note': 'Written by hand on 30 Nov: the part had no solution after the import.'})))
if not db.execute('select 1 from solutions where part_id=14878').fetchone():
    db.execute("insert into solutions(id,part_id, question_id, source, latex, model, prompt_version, criteria_json, meta_json) values (" + NEW_ID('solutions') + ",14878, 9411, 'generated', ?, 'claude-opus-5-5', 'by-hand-s18', ?, ?)",
               (r"""Activity $E$ (5 days) starts at the node with earliest start time $2$ and ends at the node with latest start time $14$.
$$\begin{aligned} \text{Float} &= 14-2-5 \\ &= 7 \text{ days} \end{aligned}$$
$$\therefore\ \text{the float time of } E \text{ is } 7 \text{ days}$$""",
                json.dumps([[1, "Correct answer"]]), json.dumps({'generated_note': 'Written by hand on 30 Nov: the part had no solution after the import.'})))
db.commit(); print('done C36 (s18)')

# s18 (30 Nov, batch_check blockers before the s18 publish): 2023 Riverview AT4 Q29 prints its own extract of the probability table
# (figure 6010_q29_1, just above) but asks to use "the probability table provided", which reads as a table at the back (ztable check)
db.execute("update parts set latex=replace(latex, 'Using the standardised scores and the probability table provided,', 'Using the standardised scores and the probability table above,') where id=15161")
# 2023 Hurlstone AT4 Q21 table Tf6089 (figure 5924_q21_1): the formula I = Prn read as a word to the italics check; written I = P r n
# (renders the same in maths mode)
_r = db.execute("select rows_json from data_tables where id='Tf6089'").fetchone()
if _r and 'I = Prn' in _r[0]:
    db.execute("update data_tables set rows_json=? where id='Tf6089'", (_r[0].replace('I = Prn', 'I = P r n'),))
db.commit(); print('done s18 blocker fixes')

# Standard batch s19 (30 Nov): the papers from the 28 Nov folder scan have no school_formal / task_code (and 8 of 9 no short name), so
# exam_name.py could not label them; set from each paper's parsed cover (state/out/<doc>.json cover: school, task AT4, year), with the formal
# name as the official NSW school list (site/project/nsw_schools.csv) spells it (Shore's cover: "Sydney Church of England Grammar School"; the
# list: "SHORE - Sydney Church of England Grammar School"). Short names (documents.school, the key's school) as the inventory already uses
# for these schools' other papers (Kambala, Shore) or the bank's other papers (Barker, Merewether, Pymble, Abbotsleigh). The run's held build
# had already given these questions keys doc<id>-Q* / 2021-Abbotsleigh-TRIAL-STD-Q* (no names yet; papers held, never published, no page
# decision names them): those rows are dropped so the next build assigns 2023-<School>-AT4-STD-Q*.
for _d, _sh, _s in ((5845, 'Abbotsleigh', 'Abbotsleigh'), (5871, 'Barker', 'Barker College'), (5934, 'Kambala', 'Kambala'), (5935, 'Kambala', 'Kambala'),
                    (5960, 'Merewether', 'Merewether High School'), (5997, 'Pymble', "Pymble Ladies' College"), (5998, 'Pymble', "Pymble Ladies' College"),
                    (6030, 'Shore', 'SHORE - Sydney Church of England Grammar School'), (6031, 'Shore', 'SHORE - Sydney Church of England Grammar School')):
    db.execute("update documents set school=coalesce(school, ?), school_formal=?, task_code='AT4' where id=? and school_formal is null", (_sh, _s, _d))
db.execute("delete from question_keys where document_id in (5845,5871,5934,5935,5960,5997,5998,6030,6031) and (key like 'doc%' or key like '2021-Abbotsleigh-TRIAL-%')")
db.commit(); print('done s19 naming')

# Standard batch s19 (30 Nov, found by the API verifier; 2023 Barker, Kambala, Merewether, Pymble, Shore; 2022 Kambala, Pymble, Shore;
# 2021 Abbotsleigh AT4), checked by hand against the paper. Left for review (triage shows them): Merewether 2023 Q14 (K to P has 14 simple
# paths; the options are 4, 8, 12, 16, key C 12); Kambala 2023 Q13 (the paper's stem says 347 people, its table totals 581; the parse wrote
# 581), Q12 ("flat rate" against the key's daily compounding), Q37(b) (the school's "cut 4 = 50" leaves out D to C); Kambala 2022 Q28 and
# Pymble 2023 Q23 (same question: bought at the start of 2019, five-year life to the end of 2024, value "at the end of 2021" after two
# years: the dates do not agree); Merewether 2023 Q30(b) ("compounding annually" against the monthly working); Pymble 2022 Q37(a) (struck
# out in the school's guidelines: "Question removed"; only C precedes G) and Q37(b) (2 marks on the paper, the guideline's criteria go to
# 3); Pymble 2023 Q5 (the third bar reaches 78%, not 80%); Shore 2022 Q12, Q17, Q34 (the PDF's figures have lost the angle each needs:
# not solvable as printed), Q20 (the PDF's network is printed twice over itself), Q33 (Bill's curve is missing from the graph; the
# generated (c) and (d) assume 20 more years of $3270). Shore 2022 and Abbotsleigh 2021 have no solutions in their PDFs: generated.
C37 = [
 # Barker 2023 Q14: 52.42 / 10 = 5.242
 (14755, [(r'10N &= 52.42 \\ N &\approx 5.292', r'10N &= 52.42 \\ N &= 5.242')], [], r'$52.42\div10$ was written $5.292$; it is $5.242$ (key A unchanged)', None),
 # Kambala 2022 Q4: the only cycle is B-C-E
 (15057, [(r'The network has one cycle, $BCDE$ or similar,', r'The network has one cycle, the triangle $BCE$ (there is no edge $DE$; $D$ joins only $C$),')], [],
  r'the working named the cycle $BCDE$; there is no edge $DE$, and the only cycle is $BCE$ (key B unchanged)', None),
 # Kambala 2022 Q22(a): the intersection is the break-even point
 (15077, [(r'This means that Fiona will make a profit if she makes and sells more than 60 masks.',
           r'This is the break-even point: at $60$ masks the cost and the revenue are both $\$600$. Fiona makes a profit if she makes and sells more than $60$ masks.')], [],
  r'the working did not say what the intersection means: it is the break-even point', None),
 # Kambala 2022 Q23(a): 0.5% per month
 (15080, [(r'&= 0.5\% \text{ p.a.} \\', r'&= 0.5\% \text{ per month} \\')], [], r'the monthly rate $0.5\%$ was labelled "p.a."', None),
 # Kambala 2022 Q27(b): the unrounded daily rate
 (15088, [(r'&= \$20.14 \end{aligned}$$', r'&= \$20.14 \end{aligned}$$' + '\n\n' + r'(With the unrounded daily rate $\dfrac{0.225}{365}$ the interest is $\$20.03$.)')], [],
  r'the working used the rounded rate $0.00062$ only; the unrounded rate gives $\$20.03$', None),
 # Kambala 2022 Q34(c): home Q3 = 80 = away maximum; IQR is spread
 (15110, [(r'Their top $25\%$ of home scores are more than any away game score.', r'Their top $25\%$ of home scores are at least as high as the highest away game score.'),
          (r'The interquartile range is higher for home games than away games. This also suggests that home scores are greater than away scores.',
           r'The interquartile range is larger for home games than away games, so the home scores are more spread out.')], [],
  r'the top quarter of home scores was called "more than any away score" (the home upper quartile equals the away maximum), and a larger interquartile range was read as higher scores; it shows a wider spread', None),
 # Merewether 2023 Q17(b): the comparison the question asks for
 (14892, [(r'$$s_A = 9.04 \text{ (2 d.p.)}$$', r'$$s_A = 9.04 \text{ (2 d.p.)}$$' + '\n\n' + r'The standard deviations are almost equal ($9.04$ and $9.00$), so the two teams\' scores are about equally spread out about their means.')], [],
  r'the working gave the standard deviation but not the comparison the question asks for', None),
 # Merewether 2023 Q19(b): 26.6 recurring %
 (14896, [(r'&= 26 \cdot \dot{6}\%', r'&= 26.\dot{6}\%')], [], r'$26.\dot{6}\%$ was typeset with a centred dot', None),
 # Merewether 2023 Q24(b): to one decimal place
 (14906, [(r'&= 306.25 \text{ cm}^2 \end{aligned}', r'&= 306.25 \\ &\approx 306.3 \text{ cm}^2 \end{aligned}'), (r'&= 342.25 \text{ cm}^2 \end{aligned}', r'&= 342.25 \\ &\approx 342.3 \text{ cm}^2 \end{aligned}')], [],
  r'the bounds were left as $306.25$ and $342.25$ cm$^2$; the question asks for one decimal place', None),
 # Merewether 2023 Q36(c): the school's sample answer stops mid-sentence
 (14931, [(r'While this score is outside the range, the correlation suggests a strong negative correlation...',
           r'Not reliably. A Mathematics score of $85$ is outside the range of the data ($30$ to $80$), so the estimate would be an extrapolation; even with a fairly strong correlation ($r=-0.777$) the pattern may not hold beyond the data.')], [],
  r'the school\'s sample answer stopped mid-sentence ("the correlation suggests a strong negative correlation...") and gave no conclusion; completed', None),
 # Pymble 2022 Q33(b): 69.7 / 15 = 4.6466...
 (15165, [(r'69.7\div15 &= 4.6313\ldots', r'69.7\div15 &= 4.6466\ldots')], [], r'$69.7\div15$ was written $4.6313\ldots$; it is $4.6466\ldots$ (5 bags, $\$175$ unchanged)', None),
 # Pymble 2023 Q23(b): criterion text
 (14964, [], [(r'Substitutes $n=5$ (as printed in the guidelines)', r'Substitutes into $S=V_0(1-r)^n$')], r'the 1-mark criterion said "Substitutes $n=5$"; the working (and the answer $\$117\,760$) uses $n=3$', None),
 # Shore 2023 Q34: whole cans
 (15045, [(r'&= 8355.63\ldots \\ &\approx 8356 \text{ cans} \end{aligned}$$', r'&= 8355.63\ldots \end{aligned}$$' + '\n' + r'Only whole cans can be filled, so round down:' + '\n' + r'$$\therefore\ 8355 \text{ cans}$$')], [],
  r'the school rounded $8355.63$ up to $8356$; there is not enough soup for an $8356$th full can, so $8355$', None),
]
for sid, lat, crit, note, extra in C37:
    if db.execute("select 1 from solutions where id=? and meta_json like '%\"corrected\"%'", (sid,)).fetchone(): continue
    apply(sid, lat, crit, note, extra)
    m = json.loads(db.execute('select meta_json from solutions where id=?', (sid,)).fetchone()[0])
    if 'corrected' not in m: continue   # skipped by apply (re-run)
    m['overwritten_from_source'] = m['corrected']
    db.execute('update solutions set meta_json=? where id=?', (json.dumps(m, ensure_ascii=False), sid))
# Generated solutions (Shore 2022, Abbotsleigh 2021: no solutions in the PDFs) fixed after the verifier; not "from source"
def _gfix(sid, pairs, why):
    l, m = db.execute('select latex, meta_json from solutions where id=?', (sid,)).fetchone(); m = json.loads(m or '{}')
    if m.get('fixed_after_verify'): return
    for o, n in pairs: assert o in l, (sid, o); l = l.replace(o, n)
    m['fixed_after_verify'] = why
    db.execute('update solutions set latex=?, meta_json=? where id=?', (l, json.dumps(m, ensure_ascii=False), sid))
# Abbotsleigh 2021 Q41(c): B can send 4 to G and 3 to F, so the flow is not forced
_gfix(15246, [(r'All other edges carry their full capacity. This flow is forced, because the total of $17$ requires every edge from $s$ to be full, and $G\to t$ and $E\to t$ must carry $5$ and $6$.' + '\n' + r'$$\therefore\ \text{the edges not saturated are } B\to F \text{ and } F\to t$$',
               r'All other edges carry their full capacity.' + '\n\n' + r'The flow is not forced: $B$ receives $7$ and can instead send $4$ to $G$ and $3$ to $F$. Then $B\to F$ and $F\to t$ are full, and $B\to G$ ($4$ of $5$) and $G\to t$ ($4$ of $5$) are not.' + '\n' + r'$$\therefore\ \text{not saturated: } B\to F \text{ and } F\to t \text{ (or, with the other flow, } B\to G \text{ and } G\to t)$$')],
      'Verifier 30 Nov: the working said the maximum flow is forced; B can split its 7 as 4 + 3 instead, so (c) has two answers.')
# Shore 2022 Q31(a): 1.236 x 26 - 14.58 = 17.56
_gfix(15303, [(r'the predicted right hand length is about } 17.5 \text{ cm}', r'the predicted right hand length is about } 17.6 \text{ cm}')],
      'Verifier 30 Nov: the final line said 17.5 cm against its own 17.6.')
# Shore 2022 Q28(b): split from 28(a), so the 10 km was not in the part; the paper's "the same distance" is (a)'s 10 km
db.execute("update parts set latex=replace(latex, 'Hugo cycled the same distance the next day', 'Hugo cycled the same distance ($10$ km) the next day') where id=15743 and latex not like '%(\$10\$ km)%'")
_l = db.execute('select meta_json from solutions where id=15328').fetchone()
if _l and 'fixed_after_verify' not in (_l[0] or ''):
    db.execute('update solutions set latex=?, meta_json=? where id=15328', (r"""Convert the time to hours: $38$ minutes $=\dfrac{38}{60}$ hours.
$$\begin{aligned} \text{speed} &= \dfrac{\text{distance}}{\text{time}} \\ &= \dfrac{10}{\frac{38}{60}} \\ &= 15.789\ldots \\ &\approx 15.8 \text{ km/h} \end{aligned}$$
$$\therefore\ \text{Hugo's average speed is about } 15.8 \text{ km/h}$$""",
        json.dumps({'confidence': 0.95, 'self_check': '10 / (38/60) = 15.789...', 'generated_note': None,
                    'fixed_after_verify': 'Verifier 30 Nov: the split part had lost the 10 km from (a), so the generated solution had no answer; rewritten.'})))
db.commit(); print('done C37 (s19)')

# s19 (30 Nov, batch_check blockers): Kambala 2023 Q37(b) and 2022 Q30(a) flow-route tables (Ts14872_1, Ts15096_1) name routes by their
# vertices ("SAW", "SACBEFT"), which the italics check reads as words; written with spaces between the vertex letters, as the s18 fix
# I = P r n (renders the same in maths mode)
for _t in ('Ts14872_1', 'Ts15096_1'):
    _r = db.execute('select rows_json from data_tables where id=?', (_t,)).fetchone()
    if _r:
        _rows = [[(' '.join(c) if re.fullmatch(r'[A-Z]{3,}', str(c)) else c) for c in row] for row in json.loads(_r[0])]
        db.execute('update data_tables set rows_json=? where id=?', (json.dumps(_rows, ensure_ascii=False), _t))
db.commit(); print('done s19 blocker fixes')

# Standard batch s20 (1 Dec, the Message Batches trial): as s19, the papers have no school_formal / task_code, so exam_name.py could not
# label them; set from each paper's parsed cover (state/out/<doc>.json: school, AT4 trial, year) BEFORE the held build, so the keys come out
# <year>-<School>-AT4-STD-Q*. Formal names as the official NSW school list (site/project/nsw_schools.csv) spells them; short names as the
# bank's other papers of these schools use (Newington is new: "Newington", formal "Newington College").
for _d, _sh, _s in ((5856, 'Ascham', 'Ascham School'), (5855, 'Ascham', 'Ascham School'), (6044, 'Sydney Grammar', 'Sydney Grammar School'),
                    (5870, 'Barker', 'Barker College'), (5933, 'Kambala', 'Kambala'), (5958, 'Merewether', 'Merewether High School'),
                    (5984, 'Newington', 'Newington College'), (6029, 'Shore', 'SHORE - Sydney Church of England Grammar School'),
                    (5844, 'Abbotsleigh', 'Abbotsleigh')):
    db.execute("update documents set school=coalesce(school, ?), school_formal=?, task_code='AT4' where id=? and school_formal is null", (_sh, _s, _d))
db.commit(); print('done s20 naming')

# Standard batch s20 (1 Dec, the Message Batches trial; found by the API verifier; 2021 Ascham, Sydney Grammar, Barker, Kambala,
# Merewether, Shore AT4; 2020 Abbotsleigh, Ascham AT4), checked by hand against the paper. Left for review (triage shows them): Barker
# 2021 Q35 (needs a measurement of the printed plan: the guideline's 4.4 cm x 4.5 cm against the verifier's ~4.2 cm); Merewether 2021
# Q16 (the plot holds 29 scores, 15 F and 14 M, where the stem says 28; and the females' leaves "7 2 4" on stem 5 are out of order: check
# the parse against the paper), Q42 (labelled TO SCALE: the redraw 5958_q42_1 flattens the peak, so measuring it gives about 1570 m^2
# against the guideline's 1650: keep the crop or redraw to scale), Q43(c) (the school's "FG, EG or DL by 2" is true but DL can go up by 4,
# raising the flow to 24: which answer the question wants is a call); Kambala 2021 Q23 (the bar labels sum to 1800 while the left axis
# puts 100% at 900: corrected to the labels below); Sydney Grammar 2021 Q36 (the guideline's diagram 6044_q36_s1 draws B south of the
# equator; with theta = -2 it is north). Shore 2021 and Ascham 2020 have no solutions in their PDFs: generated.
C38 = [
 # Abbotsleigh 2020 Q18(f): 86.2 + 37.77 is 123.97; with the unrounded heights 124.004...
 (15745, [(r'&\approx 86.2 \text{ m}', r'&= 86.232\ldots \text{ m}'), (r'&\approx 37.77 \text{ m}', r'&= 37.772\ldots \text{ m}'),
          (r'X + Y &= 86.2 + 37.77 \\ &= 123.972 \\', r'X + Y &= 86.232\ldots + 37.772\ldots \\ &= 124.004\ldots \\')], [],
  r'the working added the rounded heights and wrote $86.2+37.77=123.972$ (it is $123.97$); with the unrounded heights the sum is $124.004\ldots$ ($124.0$ m unchanged)', None),
 # Barker 2021 Q13: Corn Flakes is the step from Muesli to Corn Flakes on the cumulative line
 (15471, [(r'The Corn Flakes percentage is the step in the cumulative percentage line from Corn Flakes to the next cereal, which is approximately $17\%$.',
           r'The Corn Flakes percentage is the step in the cumulative percentage line from Muesli (about $70\%$) up to Corn Flakes (about $86\%$), about $16\%$.' + '\n'
           + r'From the bars: $\dfrac{55}{100+80+60+55+35+12}=\dfrac{55}{342}\approx 16.1\%$, so the closest option is $17\%$.')], [],
  r'the working took the step from Corn Flakes to the next cereal (that is Porridge\'s share); Corn Flakes\' share is the step from Muesli up to Corn Flakes, $\dfrac{55}{342}\approx16\%$ (key A unchanged)', None),
 # Barker 2021 Q19: 519.59 is the closing balance, not the interest
 (15480, [(r'The interest is' + '\n' + r'$$\begin{aligned} \text{Interest} &= 203.99 + 315.60 \\ &= \$519.59 \end{aligned}$$',
           r'The closing balance is' + '\n' + r'$$\begin{aligned} \text{Balance} &= 203.99 + 315.60 \\ &= \$519.59 \end{aligned}$$' + '\n' + r'(The interest is $519.59-512=\$7.59$.)')], [],
  r'the working called the closing balance $\$519.59$ "interest"; the interest is $\$7.59$ (minimum payment $\$7.79$ unchanged)', None),
 # Barker 2021 Q32(a): to the nearest dollar
 (15506, [(r'&= \$4700.75 \end{aligned}$$', r'&= \$4700.75\ldots \\ &\approx \$4701 \text{ (nearest dollar)} \end{aligned}$$')], [],
  r'the contribution was left as $\$4700.75$; the question asks for the nearest dollar: $\$4701$', None),
 (15507, [(r'&= \$12\,394 \end{aligned}$$', r'&= \$12\,394 \end{aligned}$$' + '\n' + r'(With the rounded contribution of $\$4701$: $50\,000-8\times4701=\$12\,392$.)')], [],
  r'the interest used the unrounded contribution; with part (a)\'s $\$4701$ it is $\$12\,392$', None),
 # Kambala 2021 Q23: the bar labels add to 1800
 (15547, [(r'The Pareto chart\'s cumulative percentage reaches $100\%$ at a count of 900.' + '\n' + r'$$\therefore\ \text{Number of customers surveyed} = 900$$',
           r'Add the counts on the bars:' + '\n' + r'$$810+630+126+108+72+54=1800$$' + '\n' + r'(The cumulative line agrees: $\dfrac{810}{1800}=45\%$ after Overpriced, $80\%$ after Slow Service.)' + '\n' + r'$$\therefore\ \text{Number of customers surveyed} = 1800$$')], [],
  r'the guideline read $900$ off the left axis where the line reaches $100\%$; the bar counts add to $1800$, and the cumulative percentages match $1800$', None),
 (15548, [(r'\text{Percentage} &= 89\%-81\% \\ &= 8\%', r'\text{Percentage} &= \dfrac{126}{1800}\times100\% \\ &= 7\%'),
          (r'$$\therefore\ 8\% \text{ of customers', r'$$\therefore\ 7\% \text{ of customers')], [],
  r'the guideline read $89\%-81\%=8\%$ off the line; $\dfrac{126}{1800}=7\%$ (the line goes from $80\%$ to $87\%$)', None),
 # Kambala 2021 Q24(c)(d): two decimal places
 (15551, [(r'$$\therefore\ s=-2.2d+19.9$$', r'$$\therefore\ s=-2.20d+19.85$$')], [], r'the line was written $s=-2.2d+19.9$; to 2 decimal places it is $s=-2.20d+19.85$', None),
 (15552, [(r'Substitute $s=10$ into $s=-2.2d+19.9$.', r'Substitute $s=10$ into $s=-2.20d+19.85$.'),
          (r'10 &= -2.2d+19.9 \\ -9.9 &= -2.2d \\ d &= \dfrac{-9.9}{-2.2} \\ &= 4.5 \end{aligned}$$', r'10 &= -2.20d+19.85 \\ -9.85 &= -2.20d \\ d &= \dfrac{-9.85}{-2.20} \\ &= 4.477\ldots \\ &\approx 4.48 \end{aligned}$$'),
          (r'from 4.5 metres from the goal.', r'from about 4.48 metres from the goal.')], [],
  r'part (d) used the line rounded to 1 decimal place; with part (c)\'s $s=-2.20d+19.85$, $d\approx4.48$ m', None),
 # Kambala 2021 Q25: the division was the wrong way round
 (15553, [(r'\text{Time} &= (960\div 492.3518) \text{ hours} \\ &\approx 1.9498 \text{ hours} \\ &\approx 116.99 \text{ minutes}',
           r'\text{Time} &= (492.3518\div 960) \text{ hours} \\ &\approx 0.5129 \text{ hours} \\ &\approx 30.77 \text{ minutes}'),
          (r'Amanda must swim for 117 minutes.', r'Amanda must swim for 31 minutes.')], [],
  r'the guideline divided $960\div492.35$; the time is the energy over the rate, $492.35\div960=0.513$ h, about $31$ minutes', None),
 # Kambala 2021 Q32(b): compound daily, as the stem says
 (15570, [(r'\text{Payment} &= \$580+14\times\dfrac{0.054}{100}\times\$580 \\ &= \$580+\$4.38 \\ &= \$584.38',
           r'\text{Payment} &= 580\left(1+\dfrac{0.054}{100}\right)^{14} \\ &= \$584.40'),
          (r'Shane paid } \$584.38', r'Shane paid } \$584.40')], [],
  r'the guideline used simple interest ($\$584.38$); the stem says compound interest charged daily: $580\times1.00054^{14}=\$584.40$', None),
 # Kambala 2021 Q39: 12 x 0.2332 = 2.7984
 (15587, [(r'\approx 2.7895\%', r'\approx 2.7984\%')], [], r'$12\times0.2332\%$ was written $2.7895\%$; it is $2.7984\%$ ($2.8\%$ unchanged)', None),
 # Merewether 2021 Q16(d): the male median is 23
 (15606, [(r'whereas the median of the males is $24$.', r'whereas the median of the males is $\dfrac{22+24}{2}=23$.')], [],
  r'the male median was written $24$; the $14$ male scores give $\dfrac{22+24}{2}=23$ (conclusion unchanged)', None),
 # Merewether 2021 Q28(b): 180 - 44 50' = 135 10'
 (15623, [(r'$$79^\circ 50\' - 35^\circ = 44^\circ 50\'$$' + '\n' + r'Hence' + '\n' + r'$$\text{Bearing} = 135^\circ 50\' \approx 136^\circ\text{T}$$',
           r'$$79^\circ 50\' - 35^\circ = 44^\circ 50\'$$' + '\n' + r'So $E$ is on a bearing of $360^\circ-44^\circ 50\'=315^\circ 10\'$ from $P$, and the bearing of $P$ from $E$ is the back bearing:' + '\n'
           + r'$$\text{Bearing} = 315^\circ 10\' - 180^\circ = 135^\circ 10\' \approx 135^\circ\text{T}$$')], [],
  r'the bearing was written $135^\circ50\'\approx136^\circ$T; $180^\circ-44^\circ50\'=135^\circ10\'\approx135^\circ$T', None),
 # Merewether 2021 Q38(b): 288/13 = 22.1538...
 (15642, [(r'b &= 22.16\end{aligned}$$' + '\n' + r'$$\therefore\ M = \dfrac{8}{13}I + 22.16$$', r'b &= \dfrac{288}{13} = 22.153\ldots \approx 22.15\end{aligned}$$' + '\n' + r'$$\therefore\ M = \dfrac{8}{13}I + 22.15$$')], [],
  r'$b=\dfrac{288}{13}=22.153\ldots$ was rounded to $22.16$; it is $22.15$', None),
 # Sydney Grammar 2021 Q23(c): the unrounded AB
 (15424, [(r'Using the cosine rule in $\triangle OAB$ to find $\angle OAB$, with $AB\approx 44$:' + '\n' + r'$$\cos A=\dfrac{35^2+44^2-50^2}{2\times 35\times 44}$$' + '\n' + r'$$A=77.6^\circ\approx 78^\circ$$',
           r'Using the cosine rule in $\triangle OAB$ to find $\angle OAB$, with the unrounded $AB=\sqrt{1975}$:' + '\n' + r'$$\cos A=\dfrac{35^2+1975-50^2}{2\times 35\times \sqrt{1975}}$$' + '\n' + r'$$A=77.0^\circ\approx 77^\circ$$'),
          (r'$B$ is $78^\circ$ clockwise of that direction.', r'$B$ is $77^\circ$ clockwise of that direction.'),
          (r'270^\circ+78^\circ=348^\circ\text{T}', r'270^\circ+77^\circ=347^\circ\text{T}')], [],
  r'the angle was found with $AB$ rounded to $44$ ($77.6^\circ$, bearing $348^\circ$T); with the unrounded $AB=44.44\ldots$ it is $77.0^\circ$ and the bearing $347^\circ$T', None),
 # Sydney Grammar 2021 Q30(c): rounded too early
 (15444, [(r'2.5-0.55=1.95 \text{ m}', r'2.5-0.5499\ldots=1.9500\ldots \text{ m}'),
          (r'&= \pi\times 3^2\times 1.95 \\ &= 55.1349\ldots \text{ m}^3 \\ &= 55.1349\ldots \text{ kL} \\ &\approx 55\,135 \text{ L}',
           r'&= \pi\times 3^2\times 2.5-15.55 \\ &= 55.1358\ldots \text{ m}^3 \\ &= 55.1358\ldots \text{ kL} \\ &\approx 55\,136 \text{ L}')], [],
  r'the working used the depth rounded to $0.55$ m and got $55\,135$ L; unrounded it is $9\pi\times2.5-15.55=55.1358$ m$^3$, $55\,136$ L (the rounded working\'s $55\,135$ may be accepted)', None),
 # Sydney Grammar 2021 Q36: theta comes out negative
 (15457, [(r'So the second city is $43^\circ$ from the equator, on the other side from the first city\'s $45^\circ\text{N}$... ',
           r'So $\theta=43.007\ldots-45\approx-2$: the arc of $43^\circ$ from the first city ($45^\circ$N) stops $2^\circ$ short of the equator, so the second city is north of it (the diagram draws it south, with $\theta$ negative).')], [],
  r'the working read the $43^\circ$ as "from the equator, on the other side" and broke off with "..."; $\theta=-2$, so the city is $43^\circ$ south of the first, at $2^\circ$N (answer unchanged)', None),
]
# the raw strings above write an apostrophe as \' (as the earlier blocks' notes do); the stored LaTeX has a plain '
C38 = [(sid, [(o.replace("\\'", "'"), n.replace("\\'", "'")) for o, n in lat], crit, note.replace("\\'", "'"), extra) for sid, lat, crit, note, extra in C38]
for sid, lat, crit, note, extra in C38:
    if db.execute("select 1 from solutions where id=? and meta_json like '%\"corrected\"%'", (sid,)).fetchone(): continue
    apply(sid, lat, crit, note, extra)
    m = json.loads(db.execute('select meta_json from solutions where id=?', (sid,)).fetchone()[0])
    if 'corrected' not in m: continue   # skipped by apply (re-run)
    m['overwritten_from_source'] = m['corrected']
    db.execute('update solutions set meta_json=? where id=?', (json.dumps(m, ensure_ascii=False), sid))
# Shore 2021 Q27 (generated; no solutions in the PDF): (2/3) pi 13^3 = 4601.39
_gfix(15863, [(r'&\approx 4601.47 \text{ cm}^3', r'&\approx 4601.39 \text{ cm}^3'), (r'V &= 38\,088 - 4601.47', r'V &= 38\,088 - 4601.39')],
      'Verifier 1 Dec: the hemisphere line said 4601.47 against (2/3) pi 13^3 = 4601.39 (the next line used 4601.39).')
# Barker 2021 Q28(a): the redraw 5870_q28_s1 copied the guidelines' 4/4 at the node after B and the dummy; its latest start is 6 - 1 = 5
# (state/tikz/tex/5870_q28_s1.tex now 4/5; float of E = 1 unchanged)
db.commit(); print('done C38 (s20)')

# s20 (1 Dec, batch_check blockers): Merewether 2021 Q21 table 5958_q21_t1 has the share code outside \text{} ("LOL \text{ market price}"),
# and Barker 2021 Q33's solution table Ts15510_1 the heading "IQR": both read as italic words. Written inside \text{} (renders upright).
for _t, _o, _n in (('5958_q21_t1', 'LOL \\\\text{ market price}', '\\\\text{LOL market price}'), ('Ts15510_1', '"IQR"', '"\\\\text{IQR}"')):
    _r = db.execute('select rows_json from data_tables where id=?', (_t,)).fetchone()
    if _r and _o in _r[0]: db.execute('update data_tables set rows_json=? where id=?', (_r[0].replace(_o, _n), _t))
db.commit(); print('done s20 blocker fixes')

# s20 (1 Dec, page test at the v387 lane publish): Barker 2021 Q8 part 15972, the questionnaire box writes
# "Yes $\square$ \quad No $\square$": \quad in text mode shows as raw LaTeX on the page. Moved inside maths.
_r = db.execute('select latex from parts where id=15972').fetchone()
if _r and '$\\square$ \\quad No' in _r[0]:
    db.execute('update parts set latex=? where id=15972', (_r[0].replace('$\\square$ \\quad No', '$\\square\\quad$ No'),))
db.commit(); print('done s20 page-test fix')

# Standard batch s21 (2 Dec, Standard batches 20 + 21; held build ran before the naming): as s19/s20, the papers have no school_formal /
# task_code (and 9 of 16 no short name), so exam_name.py could not label them ("16 need attention"). Every cover reads Trial / AT4 with the
# year the documents row already has; most covers carry the school only as a logo, so the school is the paper's folder in the exams drive
# (documents.source_path "<School>/Yr 12 Std/...") and the formal and short names are the ones the bank's other papers of these schools use.
# The run's held build had already given these questions keys doc<id>-Q* / <year>-<School>-TRIAL-STD-Q* (papers held, never published, no
# page decision names them): those rows are dropped so the next build assigns <year>-<School>-AT4-STD-Q* (the s19 precedent).
_S21 = ((5854, 'Ascham', 'Ascham School'), (5868, 'Barker', 'Barker College'), (5869, 'Barker', 'Barker College'),
        (5874, 'Blacktown Boys', 'Blacktown Boys High School'), (5886, 'Caringbah', 'Caringbah High School'),
        (5911, 'Hunters Hill', 'Hunters Hill High School'), (5922, 'Hurlstone', 'Hurlstone Agricultural High School'),
        (5931, 'Kambala', 'Kambala'), (5932, 'Kambala', 'Kambala'), (5953, 'Manly', 'Northern Beaches Secondary College Manly Campus'),
        (5957, 'Merewether', 'Merewether High School'), (5995, 'Pymble', "Pymble Ladies' College"), (5996, 'Pymble', "Pymble Ladies' College"),
        (6027, 'Shore', 'SHORE - Sydney Church of England Grammar School'), (6028, 'Shore', 'SHORE - Sydney Church of England Grammar School'),
        (6043, 'Sydney Grammar', 'Sydney Grammar School'))
for _d, _sh, _s in _S21:
    db.execute("update documents set school=coalesce(school, ?), school_formal=?, task_code='AT4' where id=? and school_formal is null", (_sh, _s, _d))
db.execute("delete from question_keys where document_id in (%s) and (key like 'doc%%' or key like '%%-TRIAL-STD-%%')" % ','.join(str(d) for d, _, _ in _S21))
db.commit(); print('done s21 naming')

# Standard batch s21 (2 Dec, found by the API verifier: 33 findings; 2019 Ascham, Barker, Kambala, Manly, Pymble, Shore, Sydney Grammar AT4;
# 2020 Barker, Blacktown Boys, Caringbah, Hunters Hill, Hurlstone, Kambala, Merewether, Pymble, Shore AT4), checked by hand against the paper
# (src/<doc>.pdf) and by recomputing. Left for review (triage shows them): Barker 2020 Q27(ii), Kambala 2019 Q29(b), Shore 2020 Q19(c)(c)
# (each uses the previous part's rounded answer: 63 cm^2 / 3198 kJ / 98 deg; unrounded 64 / 3199 / 99: which to accept is a marking call);
# Barker 2020 Q36(ii) (solution box plot 5869_q36_s1: right whisker at 34, Team A's maximum is 35: redraw); Hunters Hill 2020 Q24(c) (the
# paper asks for a dividend yield but gives no dividend; the guideline's 0.75/4 is the capital gain: reword or drop); Caringbah 2020 Q31(b)
# (split from 31(a): the stem with the table of future values of $1 is on 31(a) only); Hurlstone 2020 Q26 (solution figures 5922_q26_s1/s2:
# the arrow on T-3 may point the wrong way: check the redraw); Manly 2019 Q26(b) (cost pro rata, as the guideline; whole 8.2 m^2 lots
# would give $850); Blacktown Boys 2020 Q32(b) (the guideline also accepts y = 1.5x + 2.5 read off the plotted line); Sydney Grammar 2019
# Q25 (Kruskal list in 6043_q25_s1 says GF = 17 where the network has CF: redraw label), Q38 (question redraw 6043_q38_1 does not label s),
# Q39(b) (the school lists 3 causes, cumulative 75%; reaching 80% needs a 4th). Verifier wrong: Ascham 2019 Q20(c) and Caringbah 2020 Q27
# (the tables' captions "Monthly repayment per $1000 borrowed" / "Monthly Repayments on a $1000 loan" are stored and shown).
C39 = [
 # Ascham 2019 Q17(b): 11.25 / 646
 (16370, [(r'&= 0.017412\ldots', r'&= 0.017414\ldots')], [], r'$\dfrac{11.25}{646}$ was written $0.017412\ldots$; it is $0.017414\ldots$ (answer unchanged)', None),
 # Ascham 2019 Q20(a)(d): r sigma_C / sigma_n = 3.5709...
 (16399, [(r'&= 3.5711\ldots \\', r'&= 3.5709\ldots \\'),
          (r'&= \bar{x}_C-\text{Gradient}\times\bar{x}_n \\ &= 51.825 \\', r'&= \bar{x}_C-\text{Gradient}\times\bar{x}_n \\ &= 150-3.57\times27.5 \\ &= 51.825 \\'),
          (r'$$\therefore\ C=3.57n+51.83$$', r'$$\therefore\ C=3.57n+51.83$$' + '\n' + r'(With the unrounded gradient $3.5709\ldots$ the intercept is $51.80$; the line given uses the gradient rounded to $3.57$.)')], [],
  r'the gradient was written $3.5711\ldots$ (it is $0.99464\times\dfrac{51.560}{14.361}=3.5709\ldots$), and the intercept $51.825$ comes from the rounded gradient $3.57$, which the working now shows (unrounded: $51.80$)', None),
 # Barker 2020 Q33(iv): t = 3 is the start of 2013
 (16160, [('$N<400$ first happens when $t=3$.', r'So $N$ drops below $400$ between $t=2$ (the start of 2012) and $t=3$ (the start of 2013): $850(0.7)^t=400$ at $t\approx2.11$.')], [],
  r'the working said $N<400$ "first happens when $t=3$", which is the start of 2013; $N$ passes $400$ at $t\approx2.11$, during 2012 (answer unchanged)', None),
 # Blacktown Boys 2020 Q32(b): c from the unrounded gradient
 (15920, [(r'$s_x=0.87$ (or $0.94$) and $r=0.972$, so $m=1.4$.', r'$s_x=0.88$ (or $0.94$) and $r=0.972$, so $m=1.4371\ldots\approx1.4$.'),
          (r'&= 5.7-1.4(2.1625) \\ &= 2.6725 \end{aligned}$$', r'&= 5.7-1.4371\ldots\times2.1625 \\ &= 2.592\ldots \\ &\approx 2.6 \end{aligned}$$')], [],
  r'the extra working used the rounded gradient: $5.7-1.4\times2.1625=2.6725$ rounds to $2.7$, not the $2.6$ given; with $m=1.4371\ldots$, $c=2.592\ldots\approx2.6$; and $s_x=0.8788\ldots$ was written $0.87$', None),
 # Hunters Hill 2020 Q25(c): the second quarter starts from $347 500
 (16003, [(r'The quarterly rate is $\dfrac{4\%}{4}=1\%$, so the interest on \$350000 is:' + '\n' + r'$$\begin{aligned} A &= 0.01\times\$350000 \\ &= \$3500 \end{aligned}$$' + '\n'
           + r'The source gives $A=\$3475$ and $B=\$344975$, which are the values for the second quarter. These are kept as written.',
           r'The quarterly rate is $\dfrac{4\%}{4}=1\%$. Quarter 2 starts from the balance at the end of quarter 1, $\$347500$:' + '\n'
           + r'$$\begin{aligned} A &= 0.01\times\$347500 \\ &= \$3475 \end{aligned}$$' + '\n' + r'$$\begin{aligned} B &= 347500+3475-6000 \\ &= \$344975 \end{aligned}$$')], [],
  r'the working computed $A=0.01\times350\,000=\$3500$ (that is quarter 1) and then kept the source\'s $\$3475$; $A$ is quarter 2\'s interest on $\$347\,500$ (answers unchanged)', None),
 # Hunters Hill 2020 Q40(c): x is angle BAC, opposite BC = 8.5 (as the school wrote)
 (16036, [(r'Let $x^\circ=\angle ACB$.', r'Let $x^\circ=\angle BAC$ (opposite $BC=8.5$).'),
          (r'\dfrac{\sin x^\circ}{14}&=\dfrac{\sin 106^\circ}{18.27}\end{aligned}$$', r'\dfrac{\sin x^\circ}{8.5}&=\dfrac{\sin 106^\circ}{18.27} \\ \sin x^\circ &= 0.44722\ldots \\ x &= 26.57^\circ\end{aligned}$$')], [],
  r'the working called $x$ the angle $ACB$ and used $\dfrac{\sin x}{14}$ (that gives $47.4^\circ$), then used $26.57^\circ$; the school\'s $\dfrac{\sin x}{8.5}$ for $\angle BAC$ was right (bearing $269^\circ$ unchanged)', None),
 # Hunters Hill 2020 Q41(b): the intercept line used the unrounded gradient
 (16038, [(r'$$y\text{-intercept}=2.46-0.6115\times 5.67\approx -1.00$$', r'$$y\text{-intercept}=2.46-0.61\times 5.67\approx -1.00$$' + '\n\n' + r'(With the unrounded gradient $0.6115\ldots$ the intercept is $-1.0072\ldots\approx-1.01$.)')], [],
  r'the line $2.46-0.6115\times5.67\approx-1.00$ is false ($-1.0072$); $-1.00$ comes from the rounded gradient $0.61$, which the working now uses', None),
 # Hurlstone 2020 Q21: the displayed values give 43 986.57
 (16064, [(r'$P+I = \$44\,486.58$.', r'$P+I = 44\,191.96+294.61 = \$44\,486.57$.'),
          (r'&= 44\,486.58-500 \\ &= \$43\,986.58 \end{aligned}$$' + '\n' + r'The source gives $\$43\,986.57$.', r'&= 44\,486.57-500 \\ &= \$43\,986.57 \end{aligned}$$' + '\n' + r'(Unrounded spreadsheet values give $\$43\,986.58$.)')], [],
  r'the working gave $P+I=\$44\,486.58$ and $Y=\$43\,986.58$, then answered $\$43\,986.57$; from the displayed balance $44\,191.96+294.61=44\,486.57$, so $Y=\$43\,986.57$', None),
 # Hurlstone 2020 Q40(b): only TV
 (16103, [(r'Increasing $TV$, $TW$ or $TX$ by $15$ raises both the $145$ and $149$ cuts to $160$ or above. Increasing $TW$ would not affect the $152$ cut, which leaves $TV$ or $TX$.',
           r'Only $TV$ is in all three cuts: increasing it by $15$ raises the $145$, $149$ and $152$ cuts to $160$ or above, and the maximum flow becomes $160$. Increasing $TX$ by $15$ leaves the cut $RU+TV+XL=45+23+84=152$; increasing $TW$ by $15$ gives a maximum flow of only $148$.'),
          (r'trail } TV \text{ (or } TX\text{) by 15 people per hour.}$$', r'trail } TV \text{ by 15 people per hour.}$$')], [],
  r'the guideline also allowed $TX$; with $TX$ raised by $15$ the cut $RU+TV+XL=152$ remains, so only $TV$ gives $160$ (the same question in Merewether 2020 Q44 keys $TV$ only)', None),
 # Kambala 2020 Q23: 9 h 2.93 min after 11:30 pm
 (16202, [('at approximately 8:32 am on Sunday morning', 'at approximately 8:33 am on Sunday morning')], [],
  r'the answer said 8:32 am; $9.0488$ h is $9$ h $2.93$ min (the working\'s own $9$ h $3$ min), so 11:30 pm $+$ that is 8:33 am Sunday (8:32 am if the minutes are cut, not rounded)', None),
 # Manly 2019 Q20(c): 15 / 34
 (16431, [(r'$$15\div 34 = 0.4417\ldots\text{ min}$$', r'$$15\div 34 = 0.4411\ldots\text{ min}$$'), (r'$$0.4417\ldots\times 60', r'$$0.4411\ldots\times 60')], [],
  r'$15\div34$ was written $0.4417\ldots$; it is $0.4411\ldots$ ($26.47$ s and $37$ m unchanged)', None),
 # Manly 2019 Q26(a): the scale bar on this paper is 1800 mm
 (16446, [(r'The width of the house is 9 times the width of the scale.' + '\n' + r'$$9 \times 1200 = 10\,800 \text{ mm}$$' + '\n' + r'The length of the house is 7.5 times the width of the scale.' + '\n' + r'$$7.5 \times 1200 = 7800 \text{ mm}$$',
           r'The width of the house is 6 times the scale bar of $1800$ mm.' + '\n' + r'$$6 \times 1800 = 10\,800 \text{ mm}$$' + '\n' + r'The length of the house is $4\tfrac13$ times the scale bar.' + '\n' + r'$$4\tfrac13 \times 1800 = 7800 \text{ mm}$$')], [],
  r'the guideline measured with a $1200$ mm scale bar ($9\times1200$, and $7.5\times1200$ written as $7800$, which is $9000$); this paper\'s bar is $1800$ mm: $6\times1800=10\,800$ and $4\tfrac13\times1800=7800$ ($37.2$ m unchanged)', None),
 # Merewether 2020 Q15: the stem's $1.68 per litre
 (16252, [(r'&= 8.56796 \times 1.64 \\ &= \$14.05 \\', r'&= 8.56796 \times 1.68 \\ &= \$14.39 \\')], [],
  r'the guideline (another version of the paper) used $\$1.64$ per litre; the stem says $\$1.68$: $8.568\times1.68=\$14.39$ (option B unchanged)', None),
 # Merewether 2020 Q42: 70 169 needs the unrounded angle
 (16286, [(r'$$\theta = 74^\circ \text{ (nearest degree)}$$', r'$$\theta = 74.06\ldots^\circ$$'), (r'\times\sin 74^\circ \\ &= 70\,169', r'\times\sin 74.06\ldots^\circ \\ &= 70\,169')], [],
  r'the area line used $\theta=74^\circ$ but gave $70\,169$ m$^2$, which needs the unrounded $74.06^\circ$ (with $74^\circ$: $70\,148$ m$^2$)', None),
 # Shore 2019 Q17(c)(i): h = 4.8 in each application
 (16737, [(r'each strip of width $2.4$ m (total width $4.8$ m)', r'each strip of width $4.8$ m (total width $9.6$ m)')], [],
  r'the working said each strip is $2.4$ m wide; the formula $\dfrac{4.8}{2}(\ldots)$ (and the diagram) have strips of $4.8$ m (answer unchanged)', None),
 # Shore 2019 Q20(b)(ii): sin^-1(3 sin 70 / 4)
 (16765, [(r'&= 44.8169\ldots^\circ', r'&= 44.8109\ldots^\circ')], [], r'$\theta$ was written $44.8169\ldots^\circ$; it is $44.8109\ldots^\circ$ (bearing $005^\circ$ unchanged)', None),
 # Shore 2019 Q20(c)(ii): 5.283 + 4.224 + 4.4
 (16767, [(r'&= 13.966\ldots', r'&= 13.906\ldots')], [], r'the total was written $13.966\ldots$; $5.283+4.224+4.4=13.906\ldots$ ($14$ cm$^2$ unchanged)', None),
 # Sydney Grammar 2019 Q17: the edge of 2 crosses back
 (16462, [(r'$$11+4+8+2+8=33$$' + '\n' + r'$$\therefore\ \text{capacity}=33$$',
           r'$$11+4+8+8=31$$' + '\n' + r'The edge of capacity $2$ runs from the sink side back to the source side, so it is not counted.' + '\n' + r'$$\therefore\ \text{capacity}=31$$')], [],
  r'the school\'s answer $11+4+8+2+8=33$ counts the edge of $2$, which crosses the cut from the sink side to the source side; the capacity is $31$ (the same question in 2021 doc 721 Q8 keys $31$)', None),
 # Sydney Grammar 2019 Q29: 17 July counts
 (16484, [(r'$14$ days in July (17 to 31) and $10$ days in August.' + '\n\n' + r'The source counts the days as $25$.', r'$15$ days in July (17 to 31, counting the day of purchase) and $10$ days in August: $25$ days.')], [],
  r'the working counted $14$ days in July ($24$ in all) and then used the school\'s $25$; interest runs from the date of purchase, so 17 July counts: $15+10=25$ (answer unchanged)', None),
 # Sydney Grammar 2019 Q38(a): the school's numbers are the augmenting paths
 (16499, [('Adding the flows out of the source:', 'Adding the flows sent along each augmenting path:')], [],
  r'the working called $10+9+4+4+1$ "the flows out of the source"; they are the flows along the school\'s augmenting paths (out of $s$: $10+5+13$; $28$ unchanged)', None),
]
C39 = [(sid, [(o.replace("\\'", "'"), n.replace("\\'", "'")) for o, n in lat], crit, note.replace("\\'", "'"), extra) for sid, lat, crit, note, extra in C39]
for sid, lat, crit, note, extra in C39:
    if db.execute("select 1 from solutions where id=? and meta_json like '%\"corrected\"%'", (sid,)).fetchone(): continue
    apply(sid, lat, crit, note, extra)
    m = json.loads(db.execute('select meta_json from solutions where id=?', (sid,)).fetchone()[0])
    if 'corrected' not in m: continue   # skipped by apply (re-run)
    m['overwritten_from_source'] = m['corrected']
    db.execute('update solutions set meta_json=? where id=?', (json.dumps(m, ensure_ascii=False), sid))
# Ascham 2019 Q6 (generated working): option A's cycle has 4 vertices, not 3
_gfix(16774, [('Option A: it contains a cycle (a triangle), so it is not a tree.', 'Option A: it contains a cycle, so it is not a tree.')],
      'Verifier 2 Dec: the working called the cycle in option A a triangle; it has four vertices (key C unchanged).')
# Sydney Grammar 2019 Q12 table Tp17134_1: Lines 1-3 began with a stray "[2mm] " (a \\[2mm] spacing left by the parse), shown as text
_r = db.execute("select rows_json from data_tables where id='Tp17134_1'").fetchone()
if _r and '[2mm] ' in _r[0]:
    db.execute("update data_tables set rows_json=? where id='Tp17134_1'", (_r[0].replace('[2mm] ', ''),))
db.commit(); print('done C39 (s21)')

# b22 (Advanced lane Batch 17, 7 Dec; owner 7 Dec: "ok in the background import 3 new batches of advanced. Using normal import here"):
# verifier findings, 11. Fixed below: 9. Left for review (question flawed, the school's key kept): 2025 Abbotsleigh AT4 Q16(b) (at
# r = sqrt3/pi the area formula is negative: no real minimum), 2025 Barker AT4 Q8 (strictly no option must be true; key C as the school),
# and the 2026 Hunters Hill AT4 Q27(c) sketch does not label the point of inflection (2, 5).
C40 = [
 # 2025 Abbotsleigh AT4 Q12(b)(c): PQ from the unrounded lengths
 (17155, [(r'CP &= \dfrac{4\sin 40^\circ}{\sin 75^\circ} \\ &\approx 2.7 \text{ km} \end{aligned}$$', r'CP &= \dfrac{4\sin 40^\circ}{\sin 75^\circ} \\ &= 2.6618\ldots \text{ km} \end{aligned}$$'),
          (r'PQ &= CQ-CP \\ &= 5.3-2.7 \\ &= 2.6 \text{ km} \end{aligned}$$', r'PQ &= CQ-CP \\ &= 5.3157\ldots-2.6618\ldots \\ &= 2.6538\ldots \\ &\approx 2.65 \text{ km} \end{aligned}$$')], [],
  r'$PQ$ was found as $5.3-2.7=2.6$ km from the rounded lengths; unrounded, $5.3157\ldots-2.6618\ldots=2.654\ldots\approx2.65$ km ($2.7$ km to 1 d.p.)', None),
 # 2025 Barker AT4 Q14(ii): the unrounded side
 (17201, [(r'Using $\text{Area}=\dfrac{1}{2}ab\sin C$ with the sides $24$ and $19.38$:', r'Using $\text{Area}=\dfrac{1}{2}ab\sin C$ with the sides $24$ and $19.3758\ldots$ (from (i), unrounded):'),
          (r'\dfrac{1}{2}\times 24\times 19.38\times\sin 65^\circ \\ &\approx 210.77 \text{ cm}^2', r'\dfrac{1}{2}\times 24\times 19.3758\ldots\times\sin 65^\circ \\ &\approx 210.72 \text{ cm}^2')], [],
  r'the area used the rounded side $19.38$ and gave $210.77$ cm$^2$; with the unrounded $19.3758\ldots$ it is $210.72$ cm$^2$ to 2 d.p.', None),
 # 2025 Barker AT4 Q32(iii): the pdf with its domain
 (17231, [(r'$$F'"'"r'(x)=\dfrac{1}{128}(2x-12)$$', r'$$F'"'"r'(x)=\dfrac{1}{128}(2x-12)=\dfrac{x-6}{64}$$' + '\n' + r'$$\therefore\ f(x)=\begin{cases}\dfrac{x-6}{64}, & 10\le x\le 18\\[1mm] 0, & \text{otherwise}\end{cases}$$')], [],
  r'the working stopped at $F'"'"r'(x)$ with no domain; the pdf is $f(x)=\dfrac{x-6}{64}$ for $10\le x\le18$ and $0$ otherwise', None),
 # 2025 Baulkham Hills AT1 Q15(b): negative m
 (17259, [('If $m$ is negative, there are no solutions.', r'If $m$ is negative there is at most one solution (for $m<-2$ the line meets the left branch once).')], [],
  r'the working said negative $m$ gives no solutions; for $m<-2$ there is exactly one (e.g. $m=-3$, $x=-7$) (answer unchanged)', None),
 # 2026 Fort Street AT4 Q29: 2 decimal places
 (16976, [(r'&= 0.68+\dfrac{0.997-0.68}{2} \\ &= 83.85\% \end{aligned}$$', r'&= 0.68+\dfrac{0.997-0.68}{2} \\ &= 0.8385 \\ &\approx 0.84 \end{aligned}$$')], [],
  r'the answer was given as $83.85\%$; the question asks for the probability to 2 decimal places: $0.84$', None),
 # 2026 Gosford AT4 Q27(c): editorial lines left in the working
 (17022, [(r'plus the triangle under the normal from $x=\ln16$ to $R$ (base $8$ is the horizontal distance from the $y$ axis to $R$ less... see note), height $4$.' + '\n\n' + r'The source uses the triangle with base $8$ and height $4$.',
           r'plus the triangle under the normal from $x=\ln16$ to $R(8+\ln16,\,0)$: base $(8+\ln16)-\ln16=8$, height $4$.')], [],
  r'the working held a garbled line ("base $8$ is the horizontal distance from the $y$ axis to $R$ less... see note") and an editorial note; the base is the distance from $x=\ln16$ to $R$ (answer $22$ unchanged)', None),
 # 2026 Hunters Hill AT4 Q23(c): 160.62 rounds to 161
 (17058, [(r'&= 160.62 \\ &\approx 160 \text{ ml} \end{aligned}$$' + '\n' + r'$$\therefore\ \text{the predicted evaporation is about } 160 \text{ ml}$$',
           r'&= 160.62 \\ &\approx 161 \text{ ml} \end{aligned}$$' + '\n' + r'$$\therefore\ \text{the predicted evaporation is about } 161 \text{ ml}$$')], [],
  r'$160.62$ was rounded to $160$; it rounds to $161$ (the unrounded line gives $160.75\approx161$ ml)', None),
 # 2026 Hunters Hill AT4 Q27(a): y''(3)
 (17068, [(r"y'' &= 6(3) - 12 = 24 > 0", r"y'' &= 6(3) - 12 = 6 > 0")], [], r"the line read $y''=6(3)-12=24$; it is $6$ (nature unchanged)", None),
 # 2026 Hunters Hill AT4 Q10: the square roots are absolute values
 (17041, [(r'&= \sqrt{(x+1)^2}-\sqrt{(x-1)^2} \\ &= (x+1)-(x-1) \\ &= 2 \end{aligned}$$', r'&= \sqrt{(x+1)^2}-\sqrt{(x-1)^2} \\ &= |x+1|-|x-1| \\ &= (x+1)-(x-1) \quad (x\ge 1) \\ &= 2 \end{aligned}$$' + '\n' + r'(For $-1\le x\le 1$ the expression is $2x$, and for $x\le-1$ it is $-2$; the intended answer, $2$, takes $x\ge1$.)')], [],
  r'the working dropped the absolute values: $\sqrt{(x+1)^2}-\sqrt{(x-1)^2}=|x+1|-|x-1|$, which is $2$ only for $x\ge1$ (key unchanged)', None),
]
for sid, lat, crit, note, extra in C40:
    if db.execute("select 1 from solutions where id=? and meta_json like '%\"corrected\"%'", (sid,)).fetchone(): continue
    apply(sid, lat, crit, note, extra)
    m = json.loads(db.execute('select meta_json from solutions where id=?', (sid,)).fetchone()[0])
    if 'corrected' not in m: continue   # skipped by apply (re-run)
    m['overwritten_from_source'] = m['corrected']
    db.execute('update solutions set meta_json=? where id=?', (json.dumps(m, ensure_ascii=False), sid))
# 2026 Hurlstone AT4 Q14 stem (question 11104): \ldots outside maths shows as raw LaTeX on the page (page test, 7 Dec)
db.execute(r"update questions set stem_latex=replace(stem_latex, 'years 2, 3, \ldots, 8', 'years $2, 3, \ldots, 8$') where id=11104")
db.commit(); print('done C40 (b22)')

# C41 (b23, 7 Dec): verifier findings in Advanced Batch 18, each checked by hand before the fix
def _c41(sid, old, new):
    t = db.execute('select latex from solutions where id=?', (sid,)).fetchone()[0]
    if new in t: return   # already applied (re-run, 10 Dec; new may contain old, e.g. 17758)
    assert t.count(old) == 1, (sid, old, t.count(old))
    db.execute('update solutions set latex=? where id=?', (t.replace(old, new), sid))
_c41(17519, r'&=1.75 \end{aligned}', r'&=1.7475 \\ &\approx 1.75 \end{aligned}')                    # 2024 Barker AT1 Q9(ii): 4.15-1.55^2=1.7475
_c41(17278, 'So the minimum occurs just after 6 months, that is around July.',
     'So the minimum occurs at $x\\approx 6.17$, nearest to $x=6$: $T(6)\\approx 6.02$ and $T(7)\\approx 6.71$, so the lowest average monthly temperature is in June.')   # 2025 Baulkham Hills AT3 Q8(c): x=1 is January
_c41(17290, r'\$265402.27', r'\$265702.27')                                                     # 2025 Baulkham Hills AT3 Q12(b): 20000(1.005^120-1)/(1.005^12-1)
_c41(17393, r'\approx 0.6$', r'\approx 0.55$')                                                    # 2025 Burwood Girls AT4 Q32: ln3/2=0.549
_c41(17532, 'Options A and D have period $4\\pi$', 'Options A and D have period $2\\pi$')          # 2025 Glenwood AT4 Q5: cos x and -cos x
_c41(17422, r'\dfrac{CP}{\sin70^\circ}', r'\dfrac{CP}{\sin40^\circ}')                             # 2025 Glenwood AT4 Q19(c): CP is opposite angle PTC=40
_c41(17422, r'\dfrac{4\times\sin70^\circ}{\sin75^\circ}', r'\dfrac{4\times\sin40^\circ}{\sin75^\circ}')
_c41(17422, r'&\approx 2.7 \text{ (1 d.p.)}', r'&\approx 2.662')
_c41(17422, r'PQ &= 5.3-2.7 \\ &= 2.6 \text{ km}', r'PQ &= 5.316-2.662 \\ &= 2.654 \\ &\approx 2.7 \text{ km (1 d.p.)}')   # unrounded values
_c41(17502, r'=2.559\ldots', r'=2.5559\ldots')                                                    # 2025 William Clarke AT2 Q3(c)
_c41(17502, r't\approx 3.15\text{ am (nearest minute)}', r't\approx 3{:}15\text{ am (nearest minute)}')
db.commit(); print('done C41 (b23)')
# C41b (b23, 7 Dec): 2025 Glenwood AT4 Q21 solution names a completed table that the import never made (integrity blocker); values from the solution's own line t = 1200/N
if not db.execute("select 1 from data_tables where id='1986_q21_s1_t'").fetchone():
    db.execute("insert into data_tables (id, owner_table, owner_id, caption, header_rows, label_col, rows_json, source_latex, spans_json) values (?,?,?,?,?,?,?,?,?)",
               ('1986_q21_s1_t', 'solutions', 17426, 'completed table of values of t against N', 0, 1,
                '[["N", "10", "30", "60", "120"], ["t", "120", "40", "20", "10"]]', None, '[]'))
db.commit(); print('done C41b (b23)')
# C42 (b24, 7 Dec): verifier findings in Advanced Batch 19, each checked by hand before the fix
def _c42(sid, old, new):
    t = db.execute('select latex from solutions where id=?', (sid,)).fetchone()[0]
    if new in t: return   # already applied (re-run, 10 Dec; new may contain old, e.g. 17758)
    assert t.count(old) == 1, (sid, old, t.count(old))
    db.execute('update solutions set latex=? where id=?', (t.replace(old, new), sid))
_c42(17854, r'\sigma^2 = 1.29$$', r'\sigma^2 = 1.29 \approx 1.3 \text{ (1 d.p.)}$$')
_c42(17872, r'&\approx 478\,203 \\', r'&\approx 478\,202 \\')
_c42(17737, r'$$\therefore\ RA=13.3\text{ m}$$', r'$$\therefore\ RA\approx 13.296\text{ m}$$' + '\n' + r'The distance from the goalkeeper $G$ is the side adjacent to the $5^\circ$ angle in the right-angled triangle $RGA$:' + '\n' + r'$$RG=RA\cos5^\circ\approx 13.25\text{ m}$$')
_c42(17758, 'Setting this to zero gives $\\theta=2$.', 'Setting this to zero gives $\\theta=2$.\n\nFor $0<\\theta<2$, $\\dfrac{dA}{d\\theta}>0$, and for $\\theta>2$, $\\dfrac{dA}{d\\theta}<0$, so $\\theta=2$ gives a maximum.\n$$A=\\dfrac{72\\times 2}{(2+2)^2}=\\dfrac{144}{16}=9$$\nSo the maximum area is 9 units$^2$.')
_c42(17827, 'The curve $y=f(x)$ has a point of inflection at $A$ and is decreasing there, so $f\'(x)<0$.\n\nOn the graph of $y=f\'(x)$ there is a minimum turning point at $A$, so $f\'(x)$ has a positive gradient there. Hence $f\'\'(x)>0$.', 'The curve $y=f(x)$ is decreasing at $A$, so $f\'(x)<0$.\n\n$A$ lies past the point of inflection, on the part of the curve that is concave up as it falls towards the minimum turning point. Hence $f\'\'(x)>0$.')
_c42(17710, 'Substituting into $g(x)=13-2x$ gives $y=11$ or $y=3$... \n\nCheck: $g(1)=11$ and $g(5)=3$.', 'Substituting into $g(x)=13-2x$: $g(1)=11$ and $g(5)=3$, so the points of intersection are $(1,11)$ and $(5,3)$.\n\nFrom the graph, the parabola lies below the line between these points, so $(x-4)^2+2<13-2x$ for\n$$1<x<5$$')
db.commit(); print('done C42 (b24)')
# C42b (b24, 7 Dec): \quad outside maths shows as raw text on the page (02_text.js renders only $...$ as maths): put it in maths
for _t, _i in [('parts', 18136), ('mcq_options', 15493), ('mcq_options', 15494), ('mcq_options', 15495), ('mcq_options', 15496)]:
    _s = db.execute(f'select latex from {_t} where id=?', (_i,)).fetchone()[0]
    if _s.count('$ \\quad ') == 1: db.execute(f'update {_t} set latex=? where id=?', (_s.replace('$ \\quad ', '$ $\\quad$ '), _i))
db.commit(); print('done C42b (b24)')
# C43 (b26, Year 11 Advanced batch 1, 10 Dec): verifier findings, each checked by hand before the fix (owner 12 Nov: "if you are
# certain the source is wrong and your maths is right, just overwrite it"). Rejected: Cherrybrook Tech AP2 (doc 188) Q25, solution 19654:
# its figure is right, f(x)=-(x^4/4-7x^3/3+5x^2) is negative and increasing for x<0, matching f'(x)=-x(x-2)(x-5)>0 there.
def _c43crit(fn):
    return lambda l, c: (l, fn(c))
def _c43_19664(l, c):
    i = l.index('Substitute the rule for $g(x)$')
    return l[:i] + 'From the first part, $g(x)=e^{x+2}$, so\n$$\\begin{aligned} h(g(x))&=\\ln\\left(e^{x+2}\\right)^2 \\\\ &=\\ln e^{2x+4} \\\\ &=2x+4 \\end{aligned}$$', c
C43 = [
 (18878, [], [('Factorises using a common factor and attempts to complete the square', 'Sketch with some correct features (shape, intercepts or vertex)')],
  'the 1-mark criterion for the sketch was copied from part (a)', None),
 (18892, [(r'$$(-3)-(-2)\ \text{in reverse: } 2-(-3)=5$$', r'$$2-(-3)=5$$')], [], 'the working line for the shift was garbled', None),
 (19664, [], [], r'the solution never found $g$; with $g(x)=e^{x+2}$ the answer is $2x+4$', _c43_19664),
 (19441, [(r'+2-3\left(-\dfrac12\right)^2', r'+2+3\left(-\dfrac12\right)^2')], [], r'the completing-the-square line subtracted $3\left(\dfrac12\right)^2$ instead of adding it', None),
 (19613, [(r'0.5x &= 4x \end{aligned}$$', r'0.5x &= 4x \\ 3.5x &= 0 \\ x &= 0 \end{aligned}$$')], [], 'the working stopped before the answer $x=0$', None),
 (18957, [(r'N(2) &= 2(2)^4-5(2)^3+2^2+7 \\ &= 32-40+4+7 \\ &= 3 \end{aligned}$$' + '\nThis matches option A, the keyed answer.',
           r"N'(t) &= 8t^3-15t^2+2t \\ N'(2) &= 8(8)-15(4)+2(2) \\ &= 8 \end{aligned}$$" + '\nThe rate of growth is the derivative, so the answer is B. (Option A, $3$, is $N(2)$, the size of the colony.)'),
          ('Evaluating the function at $t=2$:', 'The instantaneous rate of growth is $N\'(2)$:')], [],
  r"the key was A ($N(2)=3$); the instantaneous rate of growth is $N'(2)=8$, option B", None),
 (19059, [(r"14^\circ 35'", r"15^\circ 35'")], [], r"the second angle at $G$ read $14^\circ 35'$; $180^\circ-30^\circ-134^\circ 25'=15^\circ 35'$", None),
 (19065, [(r'&=39.97\ldots', r'&=39.946\ldots')], [], r'$\tan^{-1}\left(\dfrac{1.34}{1.6}\right)$ is $39.946\ldots$, not $39.97\ldots$', None),
 (19145, [(r'&\approx 22 \text{ seconds}', r'&\approx 21 \text{ seconds (nearest second)}'),
          (r'At 21 seconds the water has not yet reached $60^\circ\text{C}$.', r'(The water first reaches $60^\circ\text{C}$ during the 22nd second, so the school also accepted $22$; to the nearest second the answer is $21$.)')], [],
  r'the answer was rounded up to $22$ s; $t=21.4077\ldots$ is $21$ s to the nearest second', None),
 (19176, [(r'Using the area formula $A=\dfrac{1}{2}ab\sin C$ with $\angle Y\approx47^\circ$:', r'Using the area formula $A=\dfrac{1}{2}ab\sin C$ with the unrounded $\angle Y=46.567\ldots^\circ$:'),
          (r'\sin47^\circ \\ &\approx 82 \text{ cm}^2', r'\sin46.567\ldots^\circ \\ &=81.33\ldots \\ &\approx 81 \text{ cm}^2')],
  [], r'the area used the rounded $47^\circ$ and gave $82$; the unrounded angle gives $81.33\ldots\approx81$ cm$^2$ (using $47^\circ$ gives $81.9\approx82$)', None),
 (19213, [(r'$$\therefore\ \theta = 180^\circ$$', r'In $0^\circ\le\theta\le360^\circ$ this gives $\theta=180^\circ$, but there $\sin\theta=0$, so $\cot\theta$ and $\operatorname{cosec}\theta$ are undefined and $\theta=180^\circ$ is not a solution.' + '\n' + r'$$\therefore\ \text{the equation has no solutions for } 0^\circ\le\theta\le360^\circ.$$')],
  [], r'the answer was $\theta=180^\circ$, where $\cot\theta$ and $\operatorname{cosec}\theta$ are undefined', None),
 (19262, [], [], r'the factor was written $(2x-1)$; $2x^4+x^3-8x^2-4x=x(x-2)(x+2)(2x+1)$',
  lambda l, c: (l.replace('(2x-1)', '(2x+1)'), [[m, t.replace('(2x-1)', '(2x+1)')] for m, t in c])),
 (19319, [('The number studying both is the total minus those studying neither, History only and Geography only. Using inclusion–exclusion on the students who study at least one subject:\n$$40-7-20-18 = -5$$\nso the overlap is $5$ students.',
           'The students who study at least one subject number $40-7=33$. By inclusion–exclusion:\n$$20+18-33=5$$\nso $5$ students study both.')], [],
  r'the working line read $40-7-20-18=-5$', None),
 (19327, [], [], 'the criteria gave up to 3 marks for a 2-mark question (copied from the guideline)',
  _c43crit(lambda c: [[2, 'Correct answer'], [1, 'Correctly factorises at least two expressions and multiplies by the reciprocal, or equivalent merit']])),
 (19376, [(r'&=3.2 \end{aligned}$$', r'&=0+0.15+1.48+0.72 \\ &=2.35 \end{aligned}$$'), (r'&=3.2-1.13^2', r'&=2.35-1.13^2')], [],
  r'$E(X^2)$ was written $3.2$; it is $2.35$, and $2.35-1.13^2=1.0731$', None),
]
for sid, lat, crit, note, extra in C43:
    if db.execute("select 1 from solutions where id=? and meta_json like '%\"corrected\"%'", (sid,)).fetchone(): continue
    apply(sid, lat, crit, note, extra)
    m = json.loads(db.execute('select meta_json from solutions where id=?', (sid,)).fetchone()[0])
    if 'corrected' not in m: continue   # skipped by apply (re-run)
    m['overwritten_from_source'] = m['corrected']
    db.execute('update solutions set meta_json=? where id=?', (json.dumps(m, ensure_ascii=False), sid))
# Cherrybrook Tech AP2 (doc 188) Q23(c), question 12867: split off without the shared stem of Q23, so g(x) was undefined
_s23 = 'The function $f(x)=-e^x$ is reflected about the $x$-axis and translated to the left by 2 units to give the function $g(x)$.'
db.execute("update questions set stem_latex=? where id=12867 and coalesce(stem_latex,'')=''", (_s23,))
# Knox (doc 2256) Q2, question 12293: key B ($N'(2)=8$), not A
if db.execute("select is_correct from mcq_options where question_id=12293 and label='A'").fetchone()[0]:
    db.execute("update mcq_options set is_correct=(label='B') where question_id=12293")
# Normanhurst Boys (doc 2885) Q19(b): both triangles are obtuse; say which one the answer uses
_t = db.execute('select latex from solutions where id=19059').fetchone()[0]
if 'also obtuse' not in _t:
    db.execute('update solutions set latex=? where id=19059', (_t + '\n' + r"(The triangle with $\theta=134^\circ 25'$ is also obtuse; its area is $\dfrac12\times7\times10\times\sin15^\circ 35'\approx 9.40$ cm$^2$.)", ))
# Moriah (doc 2860) Section II Q8, question 12336: its solution figure 2860_q8_s1 was attached to Section I Q8 (12328), so the graph was missing
db.execute("update figures set question_id=12336 where id=7954 and question_id=12328")
db.commit(); print('done C43 (b26)')
# b26 naming (Year 11 Advanced batch 1, 10 Dec): the papers came in with no school_formal / task_code, so exam_name.py could not label them.
# School from the exams-drive folder, file name or cover (official NSW list spelling); task from the file name or cover (work/b26/names.json).
# 1839 (a Year 11 Diagnostic Test: no AT/AP number) is left unnamed and held for the owner. The held build gave these questions keys
# <year>-<School>-INTERNALEXAM-Y11-Q* (or -UNKNOWN-); the papers were never published, so those rows are dropped and the next build assigns the AT keys (s21 precedent).
_B26 = (
        (188, 'Cherrybrook Technology High School', 'AP2'), (193, 'Cherrybrook Technology High School', 'AP1'), (545, 'Baulkham Hills High School', 'AT1'),
        (550, 'Baulkham Hills High School', 'AT3'), (1562, 'William Clarke College', 'AT3'), (1734, 'Baulkham Hills High School', 'AT1'),
        (1735, 'Baulkham Hills High School', 'AT2'), (1935, 'Girraween High School', 'AT1'), (1936, 'Girraween High School', 'AT3'),
        (2011, 'Gosford High School', 'AT3'), (2080, 'Hornsby Girls High School', 'AT1'), (2081, 'Hornsby Girls High School', 'AT2'),
        (2118, 'Hurlstone Agricultural High School', 'AT1'), (2119, 'Hurlstone Agricultural High School', 'AT3'), (2120, 'Hurlstone Agricultural High School', 'AT3'),
        (2256, 'Knox Grammar School', 'AT3'), (2860, 'Moriah College', 'AT3'), (2885, 'Normanhurst Boys High School', 'AT2'),
        (3002, "Saint Ignatius' College", 'AT3'), (3056, 'St George Girls High School', 'AT3'), (3177, 'Trinity Grammar School', 'AT3'),
        (3202, 'William Clarke College', 'AT2'), (4054, 'Abbotsleigh', 'AT1'), (4055, 'Abbotsleigh', 'AT1'),
        )
for _d, _s, _t in _B26:
    db.execute("update documents set school_formal=?, task_code=? where id=? and school_formal is null", (_s, _t, _d))
db.execute("delete from question_keys where document_id in (%s) and (key like '%%-INTERNALEXAM-%%' or key like '%%-UNKNOWN-%%')" % ','.join(str(d) for d, _, _ in _B26))
db.commit(); print('done b26 naming')
# b27 naming (Year 11 Advanced batches 4-6, 10 Dec): as b26, school from folder/file name/cover (official NSW list spelling), task from the
# file name or cover. Oakhill (440, 441), CTHS (623) and William Clarke (1560, 1561) came in with no year: 2024 from the file name.
# Barker 1663 is "2024 Year 11 Preliminary Examination" (10 Sep 2024) with no task number on the cover: AT3 (Barker's AT1 is March, AT2 May).
_B27 = (
        (2179, 'Kambala', 'AT3'), (2191, 'Killara High School', 'AT3'), (2255, 'Knox Grammar School', 'AT1'),
        (2859, 'Moriah College', 'AT3'), (2884, 'Normanhurst Boys High School', 'AT2'), (2898, 'North Sydney Boys High School', 'AT3'),
        (2991, "Pymble Ladies' College", 'AT2'), (3001, "Saint Ignatius' College", 'AT3'), (3055, 'St George Girls High School', 'AT3'),
        (1663, 'Barker College', 'AT3'), (1664, 'Barker College', 'AT2'), (1665, 'Barker College', 'AT1'),
        (440, 'Oakhill College', 'AT1'), (441, 'Oakhill College', 'AT3'), (623, 'Cherrybrook Technology High School', 'AT2'),
        (1560, 'William Clarke College', 'AT1'), (1561, 'William Clarke College', 'AT2'),
        (4052, 'Abbotsleigh', 'AT1'), (4053, 'Abbotsleigh', 'AT3'), (544, 'Baulkham Hills High School', 'AT1'), (549, 'Baulkham Hills High School', 'AT3'),
        )
for _d, _s, _t in _B27:
    db.execute("update documents set school_formal=?, task_code=? where id=? and school_formal is null", (_s, _t, _d))
db.execute("update documents set year=2024 where id in (440, 441, 623, 1560, 1561) and year is null")
db.execute("delete from question_keys where document_id in (%s) and (key like '%%-INTERNALEXAM-%%' or key like '%%-UNKNOWN-%%')" % ','.join(str(d) for d, _, _ in _B27))
db.commit(); print('done b27 naming')
# C44 (b27, 10 Dec, found by the API verifier and re-checked by hand): working lines and answers that do not follow from the question
_c44_12988 = ("Noumea is the origin; Sydney is $694$ M south and $761$ M west, so the flight heads south-west.\n\n"
    "By Pythagoras' theorem:\n$$\\begin{aligned}d&=\\sqrt{694^2+761^2}\\\\&\\approx1029.93\\\\&\\approx1030\\text{ M}\\end{aligned}$$\n"
    "Let $\\alpha$ be the angle between due south and the flight path:\n$$\\tan\\alpha=\\dfrac{761}{694},\\quad\\alpha\\approx47.64^\\circ$$\n"
    "The bearing is measured clockwise from north, so\n$$\\theta=180^\\circ+47.64^\\circ\\approx228^\\circ$$\n"
    "$$\\therefore\\ \\text{distance }1030\\text{ M, bearing }228^\\circ\\text{T}$$\n"
    "(The school's answer, $048^\\circ$T, is the bearing of Noumea from Sydney, the return flight.)")
_c44_13208 = ("The question asks for the incorrect statement.\n\n"
    "A: there is a closed dot at $(0,-1)$, so $x=0$ is in the domain; the domain is all real $x$. A is incorrect.\n\n"
    "B: the line comes up from the open circle at $(0,-4)$ and the curve stays between $-1$ and $2$, so the range is $y>-4$. B is correct.\n\n"
    "C: the line through $(0,-4)$ has gradient $-\\dfrac{3}{2}$, so at $x=-4$, $y=6-4=2$. C is correct.\n\n"
    "D: the graph has no symmetry about the $y$-axis or the origin. D is correct.\n\n"
    "The answer is A. (The school's guideline accepted A, B or C.)")
C44 = [
 (20174, [(r'$$\therefore\ x=2\sqrt{10} \text{ cm or } x=4 \text{ cm}$$',
           r'If $x=4$, then $\cos\alpha=\dfrac{16-32}{16}=-1$, so $\alpha=180^\circ$ and $P$ lies on the line $BC$ outside the square ($PB+BC=2+4=6=PC$). So $x=4$ is rejected.' + '\n' + r'$$\therefore\ x=2\sqrt{10} \text{ cm}$$')],
  [], r'the answer kept $x=4$, which puts $P$ on line $BC$ outside the square', None),
 (20005, [('The $y$-values lie above the asymptote $y=-3$... the curve stays above $-3$ and reaches a maximum of $-1$, so the range is $(-3,-1]$.',
           'The curve starts at the open point $(2,-3)$, rises to a maximum of $-1$, then falls towards the asymptote $y=-2.5$, so the range is $(-3,-1]$.')],
  [], r'the range line called $y=-3$ the asymptote; the asymptote is $y=-2.5$ and $-3$ is the open end point', None),
 (20025, [(r'\dfrac{5}{19}\times\dfrac{4}{18}+\dfrac{14}{19}\times\dfrac{5}{18}', r'\dfrac{5}{19}\times\dfrac{14}{18}+\dfrac{14}{19}\times\dfrac{5}{18}'),
          (r'&= \dfrac{20}{342}+\dfrac{70}{342} \\ &= \dfrac{90}{342} \\ &= \dfrac{5}{19} \end{aligned}$$', r'&= \dfrac{70}{342}+\dfrac{70}{342} \\ &= \dfrac{140}{342} \\ &= \dfrac{70}{171} \end{aligned}$$'),
          (r'$$\therefore\ P(\text{different colours}) = \dfrac{5}{19}$$', r'$$\therefore\ P(\text{different colours}) = \dfrac{70}{171}$$')],
  [], r'$P(RG)$ used $\dfrac{4}{18}$ (red again) instead of $\dfrac{14}{18}$; the answer is $\dfrac{70}{171}$, as the school had', None),
 (20121, [], [], 'only A is incorrect (closed dot at $x=0$); the school accepted A, B or C', lambda l, c: (_c44_13208, c)),
 (19764, [(r'A &= \dfrac{1}{2}\times 27\times 24\times\sin50^\circ \\ &= 247.279\ldots', r'A &= \dfrac{1}{2}\times 26.915\ldots\times 24\times\sin50^\circ \\ &= 247.418\ldots')],
  [], r'the working used the rounded $KM=27$ but wrote $247.279$; the unrounded $KM$ gives $247.4\approx247$ (with $27$ it is $248.2$)', None),
 (19815, [(r'A&=\dfrac{1}{2}\times24\times27\times\sin50^\circ\\&\approx247', r'A&=\dfrac{1}{2}\times24\times26.915\ldots\times\sin50^\circ\\&=247.418\ldots\\&\approx247')],
  [], r'the working used the rounded $KM=27$, which gives $248$; the unrounded $KM$ gives $247$', None),
 (19778, [(r'EG &= \dfrac{276}{\tan25^\circ}', r'EG &= \dfrac{276.49\ldots}{\tan25^\circ}'),
          (r'&= -0.95859\ldots \end{aligned}$$', r'&= -0.95335\ldots \end{aligned}$$'),
          (r'\angle EGF=162.4759\ldots^\circ', r'\angle EGF=162.43\ldots^\circ'),
          (r'If the rounded $HG$ is not used, $EG\approx592\text{ m}$', r'If the rounded $HG=276$ is used, $EG\approx592\text{ m}$')],
  [], r'$592.93$ needs the unrounded $HG$; with $EG=593$, $\cos\angle EGF=-0.95335$, and the note on rounding had the two cases swapped', None),
 (19856, [], [], r'the bearing was $048^\circ$T, the return direction; Sydney is south-west of Noumea, so the bearing is $228^\circ$T', lambda l, c: (_c44_12988, c)),
 (20286, [('(with $D$ due north of $A$ level with $B$)', '(with $D$ due east of $A$ and due south of $B$)'),
          ('Find the angle at $A$ from the north-south line.', 'Find the angle at $A$ above the east line.'),
          ('so $CB=68.1$ km.', 'so $CB=68.36$ km.'), ('so $CA=95.8$ km.', 'so $CA=95.79$ km.'),
          (r'&= 68.1+95.8+91.181 \\ &= 255.081\ldots', r'&= 68.36+95.79+91.18 \\ &= 255.33\ldots')],
  [], r'$CB$ is $68.36$, not $68.1$ (total $255.33$), and $D$ is due east of $A$, not north', None),
 (20373, [(r'$$k=\dfrac{4}{4\times8}=\dfrac{1}{8}$$', r'$$k=\dfrac{4}{4\times8}=\dfrac{1}{8}$$' + '\n' + r'(If $k=0$ the equation is linear, $2x+8=0$, with the single root $x=-4$; the question intends a quadratic, so $k=\dfrac{1}{8}$.)')],
  [], r'$k=0$ also gives one root (a linear equation); noted', None),
]
for sid, lat, crit, note, extra in C44:
    if db.execute("select 1 from solutions where id=? and meta_json like '%\"corrected\"%'", (sid,)).fetchone(): continue
    apply(sid, lat, crit, note, extra)
    m = json.loads(db.execute('select meta_json from solutions where id=?', (sid,)).fetchone()[0])
    if 'corrected' not in m: continue
    m['overwritten_from_source'] = m['corrected']
    db.execute('update solutions set meta_json=? where id=?', (json.dumps(m, ensure_ascii=False), sid))
# Barker AT1 (doc 1665) Q5, question 13208: keyed A, B and C (the guideline accepted all three); only A is incorrect
db.execute("update mcq_options set is_correct=(label='A') where question_id=13208")
db.commit(); print('done C44 (b27)')
# b27 keys (10 Dec, page test "CSSA 2022 copies share keys"): the held build keyed the papers before they were named, so Oakhill, CTHS 623,
# William Clarke and Barker got placeholder keys doc<id>-Q<n>, and Abbotsleigh 4052/4053 (both "2023-Abbotsleigh-INTERNALEXAM-Y11")
# looked like one paper filed twice: same-numbered questions were grouped and 4052 Q13 took the key of CSSA 2022 Q11 (4053 Q13's real copy).
# None of the 21 papers was published, so all their keys are dropped once (while any doc<id> key is left) and the next build assigns them
# from the names above; genuine copies (related_questions 'duplicate') get the shared key again.
_b27ids = ','.join(str(d) for d, _, _ in _B27)
if db.execute("select 1 from question_keys where document_id in (%s) and key like 'doc%%'" % _b27ids).fetchone():
    db.execute("delete from question_keys where document_id in (%s)" % _b27ids)
    db.commit(); print('done b27 keys (dropped for re-assignment)')
# St George 2024 AT4 (doc 394) Q8, question 1897: "\qquad" sat between two maths spans, outside maths, and showed as raw LaTeX
db.execute(r"update parts set latex=replace(latex, '$g(x)=\dfrac{x^2}{8}$ \qquad $h(x)=\sqrt{2x}+3$', '$g(x)=\dfrac{x^2}{8}\qquad h(x)=\sqrt{2x}+3$') where id=3069")
db.commit()
