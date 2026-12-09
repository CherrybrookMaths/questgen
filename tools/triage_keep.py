"""Keep each question's last triage entry (moved out of tools/triage.py on 9 Dec so tests/test_core.py can test it on its own;
owner: "Yes do that please." to "about 10 small tests of the tools that make decisions"). triage.py calls keep() unless --all is given.
--keep-tiers (24 Nov; Next up note triage-drift-1123: a full re-triage flips unrelated tiers): keep every question's last entry and
only put back the reasons in full (owner 24 Nov: "the why this is here box get cut off": the reasons were cut at 200-240
characters). A reason of the last run that this run has in full is replaced; any other reason, the tier and the lists stay.
--refresh <qid,qid,...> takes this run's whole entry for those questions (a fix that changed what their reasons should say).
9 Dec, owner: "yes go ahead with all three" (fix 3: an import's triage touches only the papers being imported). The b25 publish ran
a full re-triage: 80 tiers on 56 papers already in Review moved (Batches 3 and 11 reopened). Keeping tiers is now the DEFAULT; only
questions with no entry yet get this run's tier. A full re-triage of every paper needs --all (never during an import)."""


def keeping(argv):
    """True unless --all was given (--keep-tiers, the 24 Nov flag, is now the default and still accepted)."""
    return '--keep-tiers' in argv or '--all' not in argv


def keep(old, out, refresh=()):
    """old: the last triage.json ({'<qid>': entry}); out: this run ({qid int: entry}); refresh: qids (str) that take this run's entry.
    Returns (entries keyed by str qid, number of reasons put back in full)."""
    kept, longer = {}, 0
    for k, v in old.items():
        n = out.get(int(k)) if k.isdigit() else None
        if n is None or k in refresh: kept[k] = n if n is not None else v; continue
        why = []
        for w in v.get('why', []):
            full = next((x for x in n['why'] if len(x) > len(w) and x.startswith(w)), None)
            why.append(full or w); longer += full is not None
        kept[k] = {**v, "why": why}
    for k, v in out.items():
        if str(k) not in kept: kept[str(k)] = v
    return kept, longer
