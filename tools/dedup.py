"""Layers 2-3: text fingerprint per document and near-duplicate questions (Jaccard on word 3-shingles of the NORMALISED text).

  python3 tools/dedup.py [<doc id> ...] [--dry-run]   recompute related_questions (only pairs touching these papers; none = all).
                                                      Deterministic and idempotent: run it again (e.g. under the publish lock) and the
                                                      same database gives the same rows.
  python3 tools/dedup.py --numbers <doc id> ...       re-classify this batch's recorded pairs once its diagrams exist (run_batch 'dupes')
  python3 tools/dedup.py --numbers --all              the same for every recorded pair; add --dry-run to only print
  python3 tools/dedup.py --self-check                 read-only test (fixed strings, then real bank pairs)
  --floor F                                           the queue floor for this run (default FLOOR)

Owner 25 Nov: "I found two trapezoidal rule questions which are duplicates. I thought we were checking for dupes upon import? Or at
least after import?" (plan: "same numbers everywhere -> duplicate; any number differs -> keep as numbers_changed"; "Yes do that.").
Owner 1 Dec: "We need a more robust duplicate checker or else it will keep happenning." and "Questions can go across courses."
Owner 1 Dec: "Should questions get thrown into a duplicate checker queue if falling below a certain confidence percetage? This should
never allow duplicates through. be conservative"

Three bands per pair of questions on different papers (score = Jaccard of the normalised text, see words()):
  'duplicate'  AUTO-HIDE, only when it is certain: score >= HIGH, every number the same (text, MCQ options, option tables, data
               tables, diagram labels), the maths the same as one stream, the same names, the same option wording, the same shape
               (MCQ or not, number of parts), and every diagram pinned by numbers in its labels (a crop, or a diagram that prints only
               letters, can differ in the drawing: Arden 2022 AT2 Q3 ~ Knox 2021 AT2 Q2(a), same stem, different curves). build_bank
               hides one copy.
  'check'      QUEUE for the checker: every other same-course pair at score >= FLOOR that is not a clear variant: names only, diagram or
               options only, numbers that cannot be compared (a crop), a score under HIGH with the same numbers, one number or one
               formula different, a different shape. Review shows the pair side by side ('Same question (hide one)' / 'Different
               questions'); until the checker decides, the newer copy is held out of exams (build_bank 'dq').
  'numbers_changed' (score >= 0.65) / 'variant' (>= 0.5)   PASS: a clear variant (two or more numbers differ, the 25 Nov rule) or a
               pair across courses; both stay visible, linked "similar to".
A pair across courses is never hidden or queued (owner 1 Dec: "Questions can go across courses."): a question set in both the
Standard and the Advanced paper shows in both courses' banks.
"""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import paths  # repo locations (tools/paths.py)
import sqlite3, re, hashlib, itertools, collections, os, sys

# owner 1 Dec: "be conservative" (above): auto-hide only at HIGH with everything the same; queue everything in doubt from FLOOR up
HIGH = 0.75    # owner 25 Nov: "Yes do that." (text nearly the same + every number the same -> duplicate)
FLOOR = 0.5    # owner 1 Dec ("a duplicate checker queue ... be conservative"): the queue floor; measured at 0.4 / 0.5 / 0.6 (IMPORT_PLAYBOOK)
SHORT = 6      # texts under SHORT words are compared exactly (normalised), not by shingles (they were skipped before 1 Dec)
MAXDF = 400    # candidate pairs: a shingle shared by more questions than this is too common to find a pair by


def norm(s): return re.sub(r'[^a-z0-9]+', ' ', (s or '').lower().replace('\\dfrac', '\\frac')).split()   # the documents' fingerprint (unchanged)
def sh(w): return {' '.join(w[i:i+3]) for i in range(max(1, len(w) - 2))}


# ---- normalised text (owner 1 Dec: "We need a more robust duplicate checker") -------------------------------------------------
_STOP = {'the', 'a', 'an', 'of', 'is', 'and', 'to', 'in', 'what', 'which', 'that', 'marks', 'mark', 'm', 'cm', 'mm', 'km', 'units', 'unit'}
_WRAP = re.compile(r'\\(?:text|mathrm|textrm|mbox|textbf|textit|emph|operatorname|mathit|mathbf|mathsf)\s*\{([^{}]*)\}')
_SEG = re.compile(r'(\$\$.+?\$\$|\$[^$]*\$|\\\[.+?\\\]|\\\(.+?\\\))', re.S)
_CAP = re.compile(r'(?<![\\A-Za-z])[A-Z][a-z]{2,}(?![A-Za-z])')


def clean(s):
    """Layout and formatting that never changes a question: figure/table keys, \\text{} wrappers, \\overline/\\bar, \\% and \\$, dashes,
    thousands separators, sizing."""
    s = (s or '').replace('\\dfrac', '\\frac').replace('\\tfrac', '\\frac').replace('\\overline', '\\bar').replace('\\widehat', '\\hat')
    s = _LAYOUT_KEEP.sub(' ', s)
    s = re.sub(r'\\(?:begin|end)\{[^{}]*\}(?:\{[^{}]*\})?|\\(?:item|hline|cline\{[^{}]*\}|newline|noindent|centering|par|medskip|smallskip|'
               r'bigskip|linebreak|pagebreak|newpage|tabularnewline|vfill|hfill)(?![A-Za-z])|\\\\', ' ', s)
    for _ in range(2): s = _WRAP.sub(r' \1 ', s)
    s = s.replace('\\%', '%').replace('\\$', ' ').replace('–', '-').replace('—', '-').replace('−', '-')
    s = re.sub(r'(\d)(?:\\,|\{,\}|\\ |~)(?=\d{3}\b)', r'\1', s); s = re.sub(r'(\d)[ ,](?=\d{3}\b)', r'\1', s)
    s = re.sub(r'\^\{?\\text\{?(st|nd|rd|th)\}?\}?', r'\1', s)
    return re.sub(r'\\(?:left|right|big|Big|bigg|Bigg|displaystyle|quad|qquad)(?![A-Za-z])|\\[,;!: ]', ' ', s)


def vocab(db):
    """Words of 3+ letters seen in lower case outside maths anywhere in the bank: a capitalised word NOT in it is a name (Mia, Charles,
    Sydney) and is masked for the score; the names are compared separately (a pair whose names differ is never auto-hidden)."""
    v = set()
    for (t,) in db.execute("select coalesce(stem_latex,'') from questions union all select coalesce(latex,'') from parts "
                           "union all select coalesce(latex,'') from mcq_options"):
        v.update(re.findall(r'(?<![\\A-Za-z])[a-z]{3,}', _SEG.sub(' ', t)))
    return v


def words(text, voc):
    """(normalised word list, set of masked names). Names outside maths become 'qname'; 5cm -> 5 cm; 7^{\\text{th}} -> 7th -> 7 th."""
    names = set()
    def nm(m):
        w = m.group(0)
        if w.lower() in voc: return w
        names.add(w); return ' qname '
    s = ''.join(p if _SEG.fullmatch(p) else _CAP.sub(nm, p) for p in _SEG.split(clean(text)))
    s = re.sub(r'[^a-z0-9]+', ' ', s.lower().replace('\\', ' '))
    s = re.sub(r'(?<=\d)(?=[a-z])|(?<=[a-z])(?=\d)', ' ', s)
    return [w for w in s.split() if w not in _STOP], names


def score(wa, wb):
    """Jaccard of word 3-shingles; a text under SHORT words matches only when it is the same normalised text (1.0), else 0."""
    if not wa or not wb: return 0.0
    if len(wa) < SHORT or len(wb) < SHORT: return 1.0 if wa == wb else 0.0
    a, b = sh(wa), sh(wb)
    return len(a & b) / len(a | b)


# ---- numbers of a question (owner 25 Nov, above) ---------------------------------------------------------------------------
_NUMWORDS = set('one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen '
                'nineteen twenty thirty forty fifty sixty seventy eighty ninety hundred thousand million half quarter twice double triple '
                'second third fourth fifth sixth seventh eighth ninth tenth'.split())
_LAYOUT = re.compile(r'\\(?:exfigure|extable|label|ref|includegraphics|hspace\*?|vspace\*?|fontsize|scalebox|raisebox|resizebox|color|textcolor)'
                     r'(?:\[[^\]]*\])?\{[^{}]*\}(?:\{[^{}]*\})?|\\rule(?:\[[^\]]*\])?\{[^{}]*\}\{[^{}]*\}|\\\\\[[^\]]*\]'
                     r'|\\(?:makebox|parbox)\[[^\]]*\]|\\begin\{(?:array|tabular)\}\{[^{}]*\}|\\[a-zA-Z]+\*?')
_LAYOUT_KEEP = re.compile(r'\\(?:exfigure|extable)\{[^{}]*\}')
_NUM = re.compile(r'(?<![A-Za-z_\d.])(-?)(\d+(?:\.\d+)?)')


def _numval(v):
    v = v.lstrip('0') or '0'
    if '.' in v: v = v.rstrip('0').rstrip('.') or '0'
    return '0' + v if v.startswith('.') else v


def numbers_in(text):
    """(set of numbers as strings, Counter of number words) in a piece of LaTeX or label text. Layout commands, figure keys and
    thousands separators are ignored; '-2' keeps its sign only where it is not a subtraction (after a bracket, '=', ',' or the start)."""
    t = _LAYOUT.sub(' ', re.sub(r'\\[dt]?frac\{-', r'-\\frac{', text or ''))   # \frac{-1}{6} = -\frac{1}{6}
    t = re.sub(r'(\d)(?:\\,|\{,\}|\\ |~)(?=\d{3}\b)', r'\1', t)   # 10\,000 / 10{,}000 -> 10000
    t = re.sub(r'(\d),(?=\d{3}\b)', r'\1', t)
    t = re.sub(r'(?<![\d.,])(\d{1,3})((?: \d{3})+)(?!\d|\.\d)', lambda m: m.group(1) + m.group(2).replace(' ', ''), t)   # 370 000 (1 Dec)
    t = re.sub(r'([=(\[,{$]|^)\s*-\s*(?=\d)', r'\1 -', t)
    t = re.sub(r'(?<=[\w)}])\s*-\s*(?=\d)', ' ', t)                 # subtraction: drop the sign
    nums = {m.group(1) + _numval(m.group(2)) for m in _NUM.finditer(t)}
    words = collections.Counter(w for w in re.findall(r'[a-z]+', t.lower()) if w in _NUMWORDS)
    return nums, words


_MATH = re.compile(r'\$\$(.+?)\$\$|\$(.+?)\$|\\\[(.+?)\\\]|\\\((.+?)\\\)', re.S)


_FN = set('sin cos tan sec csc cosec cot arcsin arccos arctan log ln exp lim int sum sqrt frac binom infty pi theta alpha beta gamma '
           'delta lambda mu sigma phi omega angle triangle parallel perp cap cup cdot times div pm mp le ge leq geq ne neq approx bar hat vec '
           'circ prime'.split())


def maths_in(text):
    """The STRUCTURE of the maths of a piece of LaTeX as one stream (owner 1 Dec: "We need a more robust duplicate checker"): the
    functions, Greek letters and operators of every formula, in order, joined. Numbers are compared as a set (numbers_in) and letters
    by the text score, so formatting cannot make two copies "differ": '$a$, $b$' = '$a,b$', '$2$ metres' = '2 metres', '$6\\%$' = '6%',
    a coordinate split over two formulas, \\text{Male} against Male, [ ] against ( ), \\overline against \\bar, \\dfrac against \\frac.
    sin x against cos x, x/(x^2+1) against x/(x^2-1), x < 6 against x > 6 or 3(x-2) against 3x-2 still differ."""
    t = _LAYOUT_KEEP.sub(' ', (text or '').replace('\\$', ' '))
    out = []
    for m in _MATH.finditer(t):
        f = next(g for g in m.groups() if g is not None)
        f = f.replace('\\dfrac', '\\frac').replace('\\tfrac', '\\frac').replace('\\overline', '\\bar').replace('\\equiv', '=')
        f = f.replace('\\lt', '<').replace('\\gt', '>').replace('\\leqslant', '\\le').replace('\\geqslant', '\\ge').replace('\\leq', '\\le').replace('\\geq', '\\ge')
        f = f.replace('\\cosec', '\\csc').replace('\\neq', '\\ne').replace('−', '-').replace('[', '(').replace(']', ')')
        f = _WRAP.sub(lambda m_: ('\\' + m_.group(1).strip()) if m_.group(1).strip() in _FN else ' ', f)   # \text{cosec} = \cosec
        f = re.sub(r'\^\{?\\circ\}?|°', ' ', f); f = re.sub(r'\\frac\{-', r'-\\frac{', f)
        if re.fullmatch(r'[\s\d.,{}\-+~%\\%]*', f.replace('\\%', '').replace('\\,', '')): continue   # a number alone ('$-3$', '$6\%$')
        toks = re.findall(r'\\([A-Za-z]+)|([+\-*/=<>|()^_!])', f)
        out.append(''.join(('\\' + c if c in _FN else '') if c else o for c, o in toks))
    return ''.join(out)


def _balanced(s, i, o='{', c='}'):
    """s[i] == o: return (inner text, index after the closing bracket)."""
    d = 0
    for j in range(i, len(s)):
        if s[j] == o: d += 1
        elif s[j] == c:
            d -= 1
            if d == 0: return s[i + 1:j], j + 1
    return s[i + 1:], len(s)


def _foreach_values(lst):
    out = []
    items = [x.strip() for x in lst.split(',')]
    for k, x in enumerate(items):
        if x == '...' and 0 < k < len(items) - 1:
            try:
                a = float(items[k - 1]); b = float(items[k + 1]); st = (a - float(items[k - 2])) if k >= 2 else (1 if b >= a else -1)
                v = a + st; n = 0
                while st and (v < b if st > 0 else v > b) and n < 500: out.append(('%g' % v)); v += st; n += 1
            except ValueError: pass
        else: out.append(x)
    return out


def tikz_labels(src):
    """Text a TikZ / pgfplots source prints: node text (\\node, '... node[...] {..}', label=, pin=), \\foreach lists whose
    values a node prints, and pgfplots tick lists. Coordinates are drawing, not labels (two redraws of one diagram differ there)."""
    s = re.sub(r'(?<!\\)%.*', '', src)
    m = re.search(r'\\begin\{tikzpicture\}', s); s = s[m.start():] if m else s
    texts = []
    for m in re.finditer(r'(?<![A-Za-z])node(?![A-Za-z/])', s):
        i = m.end()
        while i < len(s):
            while i < len(s) and s[i].isspace(): i += 1
            if s.startswith('[', i): i = _balanced(s, i, '[', ']')[1]
            elif s.startswith('(', i): i = _balanced(s, i, '(', ')')[1]
            elif s.startswith('at', i) and not s[i + 2:i + 3].isalpha(): i += 2
            elif s.startswith('{', i): texts.append(_balanced(s, i)[0]); break
            else: break
    for m in re.finditer(r'\b(?:label|pin)\s*=\s*', s):
        i = m.end()
        v = _balanced(s, i)[0] if s.startswith('{', i) else re.match(r'[^,\]]*', s[i:]).group()
        texts.append(v.split(':', 1)[1] if ':' in v else v)
    for m in re.finditer(r'\b[xyz](?:tick|ticklabels)\s*=\s*\{', s):
        texts.append(_balanced(s, m.end() - 1)[0])
    for m in re.finditer(r'\\foreach\s*((?:\\[A-Za-z]+\s*/?\s*)+)(?:\[[^\]]*\])?\s*in\s*\{', s):
        vs = re.findall(r'\\[A-Za-z]+', m.group(1)); lst, j = _balanced(s, m.end() - 1)
        while j < len(s) and s[j].isspace(): j += 1
        body = _balanced(s, j)[0] if s.startswith('{', j) else s[j:s.find(';', j) + 1 if ';' in s[j:] else len(s)]
        shown = [t for t in texts if any(v in t for v in vs) and t in body]
        if not shown: continue
        for item in _foreach_values(lst):
            vals = item.split('/')
            for t in shown:
                for v, x in sorted(zip(vs, vals), key=lambda p: -len(p[0])): t = t.replace(v, x)
                texts.append(t)
    fv = set(re.findall(r'\\foreach\s*((?:\\[A-Za-z]+\s*/?\s*)+)', s)); fv = {v for g in fv for v in re.findall(r'\\[A-Za-z]+', g)}
    return [t for t in texts if not any(re.search(re.escape(v) + r'(?![A-Za-z])', t) for v in fv)]   # loop text is kept substituted


_MATHCMD = set('alpha beta gamma delta epsilon varepsilon theta vartheta lambda mu pi rho sigma tau phi varphi omega Delta Theta Omega '
               'sin cos tan sec csc cot log ln sqrt frac angle int infty'.split())


def label_words(texts):
    """Letters a diagram prints ($A$, $\\theta$, y=f(x)): single letters as printed, words in lower case, Greek letters and functions;
    not font, size or style commands, nor NOT TO SCALE."""
    out = set()
    for x in texts:
        for t in re.findall(r'\\\\|\\[A-Za-z]+|[A-Za-z]+', x):
            if t.startswith('\\'):
                if t[1:] in _MATHCMD: out.add(t)
            elif len(t) == 1: out.add(t)
            elif t.lower() not in ('not', 'to', 'scale'): out.add(t.lower())
    return out


def _content_numbers(labels):
    """The label numbers of a diagram that are not axis ticks: runs of 4+ evenly spaced values (0, 10, 20, 30) are dropped."""
    vals = sorted({float(x) for x in labels if not x.startswith('w:')})
    ticks = set()
    i = 0
    while i < len(vals) - 3:
        d = round(vals[i + 1] - vals[i], 9); j = i + 1
        while j + 1 < len(vals) and round(vals[j + 1] - vals[j], 9) == d: j += 1
        if j - i >= 3: ticks.update(vals[i:j + 1])
        i = max(j, i + 1)
    return [v for v in vals if v not in ticks]


_QN = {}   # question_numbers cache for one run (cleared by main/recheck)


def question_numbers(db, qid):
    """{'text': set, 'words': Counter, 'figs': {figure key: set of label numbers | None (no TikZ source: a crop)}, 'maths': stream,
    'unpinned': [figure keys a drawing could differ in], 'opts': [normalised option words, in order]} for a question: stem + parts + MCQ options +
    option table + data tables + each figure's TikZ labels."""
    if qid in _QN: return _QN[qid]
    txt = [db.execute('select stem_latex, options_table_json from questions where id=?', (qid,)).fetchone() or ('', '')]
    txt = [txt[0][0] or '', txt[0][1] or '']
    parts = db.execute('select id, latex from parts where question_id=? order by ordinal', (qid,)).fetchall()
    opts = db.execute('select id, latex, figure_key from mcq_options where question_id=? order by label', (qid,)).fetchall()
    txt += [p[1] or '' for p in parts] + [o[1] or '' for o in opts]
    keys = []
    for t in txt + [o[2] or '' for o in opts]:
        keys += re.findall(r'\\exfigure\{([^}]*)\}', t) + ([t] if re.fullmatch(r'\d+_[\w]+', t) else [])
    optkeys = {k for o in opts for k in re.findall(r'\\exfigure\{([^}]*)\}', o[1] or '') + ([o[2]] if o[2] else [])}
    figrows = {os.path.basename(r[1])[:-4]: r for r in db.execute('select id, png_path, tikz_path, redraw_table_id from figures where question_id=?', (qid,))}
    owners = [('questions', qid)] + [('parts', p[0]) for p in parts] + [('mcq_options', o[0]) for o in opts] + [('figures', r[0]) for r in figrows.values()]
    for ot, oid in owners:
        for rows, cap in db.execute('select rows_json, caption from data_tables where owner_table=? and owner_id=?', (ot, oid)): txt += [rows or '', cap or '']
    maths = ''.join(maths_in(t) for t in txt[:1] + [p[1] or '' for p in parts] + [o[1] or '' for o in opts])
    plain = set(re.findall(r'[a-z]+', ' '.join(re.sub(r'\$[^$]*\$|\\[A-Za-z]+', ' ', t) for t in txt[:1] + [p[1] or '' for p in parts]).lower()))
    nums, words_ = set(), collections.Counter()
    for t in txt:
        n, w = numbers_in(t); nums |= n; words_ += w
    figs, unpinned = {}, []
    for k in dict.fromkeys(keys):
        r = figrows.get(k)
        tex = paths.S + (r[2] if r and r[2] else 'tikz/tex/%s.tex' % k)
        if r and r[3]: figs[k] = set()            # a figure redrawn as a data table: its cells are in the text numbers
        elif os.path.exists(tex):
            lab = tikz_labels(open(tex).read())
            figs[k] = set().union(*[numbers_in(x)[0] for x in lab] or [set()]) | {'w:' + w for w in label_words(lab)}
            # owner 1 Dec "be conservative": a diagram whose labels are only letters, or only axis ticks (an even run of 4+ values), does
            # not pin what is drawn (two curves on the same axes); neither does a diagram as an MCQ option (the options are the drawings)
            if not _content_numbers(figs[k]) or k in optkeys: unpinned.append(k)
        else: figs[k] = None; unpinned.append(k)
    shape = db.execute("select q.question_type='mcq', d.course, (select count(*) from parts where question_id=q.id) from questions q "
                       "join documents d on d.id=q.document_id where q.id=?", (qid,)).fetchone()
    out = {'text': nums, 'words': words_, 'figs': figs, 'maths': maths, 'plain': plain, 'shape': list(shape or []), 'unpinned': unpinned,
           'opts': [sorted(set(re.findall(r'(?<![\\a-z])[a-z]{3,}', _SEG.sub(' ', clean(o[1])).lower()))) for o in opts]}   # option words
    _QN[qid] = out
    return out


def same_numbers(db, a, b):
    """('same' | 'differ' | 'unknown', detail). 'same': every number of the text and every diagram label agree, the maths is the same
    stream, and no number word conflicts (one side's extra "four applications" is not a conflict; "three" against "four" is). Also needed:
    the same question type and number of parts (one paper's extra part, e.g. "Complete the table", is a variant, not a copy). MCQ or not
    counts, short vs extended does not (a parser call). The course is not compared here (classify: a pair across courses is never hidden,
    owner 1 Dec "Questions can go across courses."). 'unknown': a figure has no TikZ source to read labels from (a crop).
    detail['n_differ']: how many numbers were changed (per side, the smaller count, in the text and in the diagram labels; a number-word
    conflict counts 1)."""
    A, B = question_numbers(db, a), question_numbers(db, b)
    det = {'text_only_a': sorted(A['text'] - B['text']), 'text_only_b': sorted(B['text'] - A['text'])}
    wa, wb = set(A['words']) - set(B['words']), set(B['words']) - set(A['words'])
    if wa and wb: det['words'] = [sorted(wa), sorted(wb)]
    if A['shape'][0] != B['shape'][0] or A['shape'][2] != B['shape'][2]: det['shape'] = [A['shape'], B['shape']]
    if A['maths'] != B['maths']: det['maths'] = [A['maths'], B['maths']]
    det['wording'] = [sorted(A['plain'] - B['plain']), sorted(B['plain'] - A['plain'])]   # shown in reports, not a verdict
    fa = [v for v in A['figs'].values()]; fb = [v for v in B['figs'].values()]
    det['figs'] = [list(A['figs']), list(B['figs'])]
    if len(fa) != len(fb): det['figs_count'] = [len(fa), len(fb)]
    crops = [k for k, v in list(A['figs'].items()) + list(B['figs'].items()) if v is None]
    if crops: det['crops'] = crops
    if A['unpinned'] or B['unpinned']: det['unpinned'] = A['unpinned'] + B['unpinned']
    if A['opts'] != B['opts']: det['options'] = [A['opts'], B['opts']]
    la = set().union(*[v for v in fa if v] or [set()]); lb = set().union(*[v for v in fb if v] or [set()])
    det['labels_only_a'] = sorted(la - lb); det['labels_only_b'] = sorted(lb - la)   # numbers, and 'w:<letters>' a diagram prints
    num = lambda xs: [x for x in xs if not x.startswith('w:')]
    # owner 1 Dec "be conservative": a number counts as CHANGED only where each side has one the other lacks; numbers on one side only
    # (an extra sentence, a redraw that labels every tick) are not a change, so such a pair goes to the checker, not past him
    det['n_differ'] = (min(len(det['text_only_a']), len(det['text_only_b'])) + min(len(num(det['labels_only_a'])), len(num(det['labels_only_b'])))
                       + (1 if det.get('words') else 0))
    if det.get('shape') or det['text_only_a'] or det['text_only_b'] or det.get('maths') or det.get('words') or det.get('figs_count') or det['labels_only_a'] or det['labels_only_b']:
        return 'differ', det
    if crops: return 'unknown', det
    return 'same', det


# ---- the three bands (owner 1 Dec: "This should never allow duplicates through. be conservative") ------------------------------
_W = {}   # qid -> (words, names, doc, course) for one run


def _words_of(db, qid, voc=None):
    if qid not in _W:
        r = db.execute('select q.document_id, d.course, coalesce(q.stem_latex,\'\') from questions q join documents d on d.id=q.document_id '
                       'where q.id=?', (qid,)).fetchone()
        txt = ' '.join([r[2]] + [x[0] or '' for x in db.execute('select latex from parts where question_id=? order by ordinal', (qid,))]
                       + [x[0] or '' for x in db.execute('select latex from mcq_options where question_id=? order by label', (qid,))])
        w, n = words(txt, voc if voc is not None else _vocab(db))
        _W[qid] = (w, n, r[0], r[1])
    return _W[qid]


_V = {}
def _vocab(db):
    if id(db) not in _V: _V[id(db)] = vocab(db)
    return _V[id(db)]


def passed(s):
    """The PASS band's relation by score (linked "similar to"; nothing hidden or queued)."""
    return 'numbers_changed' if s >= 0.65 else ('variant' if s >= 0.5 else None)


def classify(db, a, b, s, floor=None):
    """(relation or None, why) for a pair with normalised score s. See the module docstring for the bands."""
    floor = FLOOR if floor is None else floor
    A, B = _words_of(db, a), _words_of(db, b)
    if (A[3] or 'advanced') != (B[3] or 'advanced'): return passed(s), 'across courses'
    if s < floor: return passed(s), 'below the floor'
    v, det = same_numbers(db, a, b)
    # a CLEAR variant (25 Nov: "any number differs -> keep as numbers_changed"): at least two changes, each side having its own number,
    # or a changed number and a changed formula (sin 6x against sin 4x). One change alone could be a typo or a parse slip: the checker.
    if v == 'differ' and det['n_differ'] + (1 if det.get('maths') else 0) >= 2: return passed(s) or 'variant', 'numbers differ'
    why = []
    if v == 'unknown': why.append('a diagram is a crop (labels cannot be read)')
    if v == 'differ':
        why += [w for k, w in (('shape', 'MCQ / parts differ'), ('figs_count', 'number of diagrams differs'), ('maths', 'a formula differs'),
                               ('words', 'a number word differs')) if det.get(k)]
        if det['n_differ'] == 1: why.append('one number differs')
        elif det['text_only_a'] or det['text_only_b']: why.append('numbers on one side only')
        if (det['labels_only_a'] or det['labels_only_b']) and not det['n_differ']: why.append('diagram labels differ on one side')
    if A[1] != B[1]: why.append('names differ (%s / %s)' % (', '.join(sorted(A[1])) or '-', ', '.join(sorted(B[1])) or '-'))
    if det.get('unpinned') and v != 'unknown': why.append('a diagram could differ in the drawing (it prints only letters or axis ticks, or the options are diagrams)')
    if det.get('options'): why.append('option wording differs')
    if s < HIGH: why.append('text %.0f%% the same' % (s * 100))
    if not why: return 'duplicate', 'same'
    return 'check', '; '.join(why)


def pair_score(db, a, b):
    return score(_words_of(db, a)[0], _words_of(db, b)[0])


def candidates(W, docs, low, new=None):
    """{(a, b): score} for pairs on different papers at score >= low. W: {qid: words}. Long texts through an inverted shingle index;
    short texts (< SHORT words) by equal normalised text. new: only pairs touching these question ids."""
    S = {q: sh(w) for q, w in W.items() if len(w) >= SHORT}
    inv = collections.defaultdict(list)
    for q, s in S.items():
        for g in s: inv[g].append(q)
    cnt = collections.Counter()
    for g, ids in inv.items():
        if len(ids) > MAXDF: continue
        for a, b in itertools.combinations(sorted(ids), 2):
            if docs[a] != docs[b] and (new is None or a in new or b in new): cnt[(a, b)] += 1
    out = {}
    for (a, b), c in cnt.items():
        j = c / (len(S[a]) + len(S[b]) - c)   # exact Jaccard when no shared shingle was skipped; checked below when it may be
        if j >= low * 0.8:
            j = len(S[a] & S[b]) / len(S[a] | S[b])
            if j >= low: out[(a, b)] = j
    short = collections.defaultdict(list)
    for q, w in W.items():
        if 0 < len(w) < SHORT: short[tuple(w)].append(q)
    for ids in short.values():
        for a, b in itertools.combinations(sorted(ids), 2):
            if docs[a] != docs[b] and (new is None or a in new or b in new): out[(a, b)] = 1.0
    return out


def recheck(db, docs=None, dry=False, quiet=False, floor=None):
    """--numbers: re-classify the recorded pairs touching these papers (None = all) with the current rows and diagrams (after
    apply_diagrams). Returns [(a, b, score, old relation, new relation, why)]."""
    _QN.clear(); _W.clear()
    out = []
    for a, b, sim, rel in db.execute('select question_id, related_id, similarity, relation from related_questions').fetchall():
        if docs:
            da, db_ = (db.execute('select document_id from questions where id=?', (x,)).fetchone() for x in (a, b))
            if not ((da and da[0] in docs) or (db_ and db_[0] in docs)): continue
        s = pair_score(db, a, b)
        new, why = classify(db, a, b, s, floor)
        new = new or rel   # a recorded pair stays linked
        if rel in ('duplicate', 'check') and new not in ('duplicate', 'check'): new = 'check'   # owner 2 Dec (main): never let a recorded or waiting pair through
        out.append((a, b, s, rel, new, why))
        if not dry and (new != rel or round(s, 3) != sim):
            db.execute('update related_questions set relation=?, similarity=? where question_id=? and related_id=?', (new, round(s, 3), a, b))
    if not dry: db.commit()
    if not quiet:
        ch = [x for x in out if x[3] != x[4]]
        print(f'dedup --numbers: {len(out)} pair(s) checked, {len(ch)} changed{" (dry run)" if dry else ""}',
              *[f'  {a} ~ {b} ({s:.2f}) {o} -> {n}: {w}' for a, b, s, o, n, w in ch], sep='\n')
    return out


def self_check(db):
    """--self-check (read only): the comparison on fixed strings, then on real bank pairs. Exit 1 on a failure."""
    fails = []
    def ok(c, m):
        print(('ok   ' if c else 'FAIL ') + m)
        if not c: fails.append(m)
    ok(numbers_in(r'Area $10\,000$ m$^2$, point $(-2, 3)$, $x-4$, 0.50, \exfigure{823_q24_1}')[0] == {'10000', '2', '-2', '3', '4', '0.5'},
       'numbers_in: thousands, signs, figure keys')
    ok(maths_in(r'$\dfrac{1}{2}ab\sin C$ and $2$ metres and $5\text{ cm}^2$') == maths_in(r'$\frac12 ab \sin C$ and 2 metres and 5 cm$^2$'),
       'maths_in: one stream ($2$ metres = 2 metres, units, \\dfrac)')
    ok(maths_in(r'$a$, $b$ at $(58^\circ\text{N}$, $16^\circ\text{E})$ is $6\%$') == maths_in(r'$a, b$ at $(58^\circ\text{N}, 16^\circ\text{E})$ is 6%'),
       'maths_in: formulas split differently, \\%')
    ok(maths_in(r'$\overline{A}$') == maths_in(r'$\bar{A}$') and maths_in(r'$\sin x$') != maths_in(r'$\cos x$'), 'maths_in: \\overline = \\bar, sin != cos')
    voc = {'the', 'wants', 'invest', 'for', 'total', 'years'}
    ok(words(r'Mia wants to invest \$42 000 for a total of 5years at $6\%$', voc)[0] == words(r'Ava wants to invest $\$42000$ for a total of 5 years at 6%', voc)[0],
       'words: names masked, \\$ forms, thousands, 5years = 5 years, \\%')
    lab = tikz_labels(r'\begin{tikzpicture}\node at (1,2) {5 m}; \draw (0,0) -- node[above] {$3$} (1,0); '
                      r'\foreach \x in {10,20,...,40} \node at (\x,0) {\x}; \end{tikzpicture}')
    ok(set().union(*[numbers_in(t)[0] for t in lab]) == {'5', '3', '10', '20', '30', '40'}, 'tikz_labels: node text, path nodes, \\foreach lists')
    ids = (874, 7896, 6645, 6620, 6972, 1313, 3419, 2272, 2545, 3129, 5287, 7460, 9915, 6719, 7776, 5365, 5647, 2694, 4233, 1596, 5051)
    have = {r[0] for r in db.execute('select id from questions where id in (%s)' % ','.join(map(str, ids)))}
    if len(have) < len(ids): print('skip the bank pairs: not in this database'); return _done(fails)
    rel = lambda a, b: classify(db, a, b, pair_score(db, a, b))
    # owner 25 Nov: the two trapezoidal rule questions (2022 Caringbah AT4 Q24, 2022 NEAP AT4 Q29): same numbers in text and diagram
    ok(rel(6620, 6972)[0] == 'duplicate', '6620 ~ 6972 (trapezoidal rule, 25 Nov) -> duplicate')
    # owner 1 Dec (the audit's misses): formatting, names, short texts
    ok(rel(7460, 9915)[0] == 'duplicate', '7460 ~ 9915 (Oakhill 2021 AT1 Q10 ~ Pymble 2022 Q44, $6\\%$ against 6%) -> duplicate')
    ok(rel(5365, 5647)[0] == 'duplicate', '5365 ~ 5647 (Hurlstone Q12 ~ Manly Q14 "Differentiate e^{x sin x}", 4 words) -> duplicate')
    r = rel(6719, 7776)
    ok(r[0] == 'check' and 'names differ' in r[1] and pair_score(db, 6719, 7776) >= HIGH,
       '6719 ~ 7776 (Hurlstone 2022 Q3 ~ Cherrybrook 2020 AP4 Q12, Charles / Charlie) -> found at >= HIGH, queued: names differ (%s)' % r[1])
    r = rel(2694, 4233)
    ok(r[0] == 'check', '2694 ~ 4233 (Arden 2022 AT2 Q3 ~ Knox 2021 AT2 Q2(a), same stem, different curves) -> queued, not hidden (%s)' % r[1])
    # owner 25 Nov: "any number differs -> keep as numbers_changed"; owner 1 Dec "be conservative": ONE number -> the checker
    ok(rel(1596, 5051)[0] in ('numbers_changed', 'variant'), '1596 ~ 5051 (Hurlstone 2024 Q32 ~ Blacktown 2020 Q23, 4 numbers differ) -> passes, both visible')
    ok(same_numbers(db, 3129, 5287)[0] == 'differ', '3129 ~ 5287 (extra diagram ticks 15, 25 .. 75 on one side) -> differ')
    ok(rel(3129, 5287)[0] == 'check', '3129 ~ 5287 (numbers on one side only: not a clear change) -> queued (hidden by the old 0.85 rule)')
    ok(rel(874, 3419)[0] == 'check', '874 ~ 3419 (option C x < 6 against x < -6, \\dfrac{-1}{6} against -\\dfrac{1}{6}) -> queued (hidden by the old rule)')
    ok(rel(7896, 6645)[0] == 'check', '7896 ~ 6645 (y = 2/x, the options are diagrams) -> queued, never hidden')
    ok(rel(1313, 3419)[0] == 'check', '1313 ~ 3419 (x < 6 against x < -6: one number) -> queued, never hidden')
    ok(rel(2272, 2545)[0] == 'check', '2272 ~ 2545 (x/(x^2+1) against x/(x^2-1): a formula) -> queued, never hidden')
    return _done(fails)


def _done(fails):
    print('self-check:', 'FAILED' if fails else 'all ok')
    if fails: sys.exit(1)


def main(argv):
    db = sqlite3.connect(paths.DBS)
    floor = float(argv[argv.index('--floor') + 1]) if '--floor' in argv else FLOOR
    argv = [a for i, a in enumerate(argv) if a != '--floor' and not (i and argv[i - 1] == '--floor')]
    dry = '--dry-run' in argv
    if '--self-check' in argv: self_check(db); return
    if '--numbers' in argv:
        docs = {int(a) for a in argv if a.isdigit()}
        if not docs and '--all' not in argv: sys.exit('name the document ids, or --all')
        recheck(db, docs or None, dry=dry, floor=floor); return
    _QN.clear(); _W.clear()
    voc = _vocab(db)
    qs = {}
    for qid, doc, num, stem in db.execute("select id,document_id,number,stem_latex from questions order by id"):
        txt = ' '.join([stem or ''] + [r[0] or '' for r in db.execute('select latex from parts where question_id=? order by ordinal', (qid,))]
                       + [r[0] or '' for r in db.execute('select latex from mcq_options where question_id=? order by label', (qid,))])
        qs[qid] = (doc, num, norm(txt))
        _words_of(db, qid, voc)
    # layer 2: document fingerprint (raw text, unchanged)
    bydoc = collections.defaultdict(list)
    for qid, (doc, num, w) in sorted(qs.items()): bydoc[doc].append(' '.join(w))
    if not dry:
        for doc, ts in bydoc.items():
            db.execute('update documents set text_fingerprint=? where id=?', (hashlib.sha256(''.join(ts).replace(' ', '').encode()).hexdigest(), doc))
    NEW = {int(a) for a in argv if a.isdigit()}   # import batches (11 Nov): only pairs touching these papers are recomputed; earlier pairs stay
    newq = {k for k, v in qs.items() if v[0] in NEW} if NEW else None
    W = {q: _W[q][0] for q in qs}
    cand = candidates(W, {q: v[0] for q, v in qs.items()}, min(floor, 0.5), newq)
    rows = []
    for (a, b), s in sorted(cand.items()):
        rel, why = classify(db, a, b, s, floor)
        if rel: rows.append((a, b, round(s, 3), rel, why))
    # owner 2 Dec: "there are still old flags back open" / "This should never allow duplicates through. be conservative": a pair already
    # recorded as a duplicate (its copy hidden, never reviewed on its own) is never let through as different by a later run: at worst it goes
    # to the checker ('check'), so an old paper never reopens with a copy nobody reviewed
    olddup = {tuple(sorted(r[:2])): r[2] for r in db.execute("select question_id, related_id, similarity from related_questions where relation in ('duplicate', 'check')")}   # a pair waiting for the checker stays there too: only his call clears it
    if NEW: olddup = {k: v for k, v in olddup.items() if k[0] in newq or k[1] in newq}
    seen = set()
    for i, r in enumerate(rows):
        k = tuple(sorted(r[:2])); seen.add(k)
        if k in olddup and r[3] not in ('duplicate', 'check'): rows[i] = (r[0], r[1], r[2], 'check', 'was a recorded duplicate (owner 2 Dec)')
    for (a, b), sim in olddup.items():
        if (a, b) not in seen: rows.append((a, b, sim, 'check', 'was a recorded duplicate (owner 2 Dec)'))
    if not dry:
        if NEW:
            _ids = ','.join(map(str, newq)) or '0'
            db.execute(f'delete from related_questions where question_id in ({_ids}) or related_id in ({_ids})')
        else:
            db.execute('delete from related_questions')
        db.executemany('insert into related_questions values (?,?,?,?)', [r[:4] for r in rows])
        db.commit()
    c = collections.Counter(r[3] for r in rows)
    print(f'dedup{" (dry run)" if dry else ""}: {len(rows)} pair(s) at floor {floor}: ' + ', '.join(f'{k} {v}' for k, v in sorted(c.items())))
    fp = collections.Counter(r[0] for r in db.execute("select text_fingerprint from documents where text_fingerprint is not null"))
    print('identical doc fingerprints:', sum(v - 1 for v in fp.values() if v > 1))
    return rows


if __name__ == '__main__':
    main(sys.argv[1:])
