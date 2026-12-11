"""Small tests of the tools that make decisions (9 Dec; owner: "Yes do that please." to "Add a list of Python packages with fixed
versions, plus about 10 small tests of the tools that make decisions, run as part of every pre-publish check").
Standard library only (unittest), no database or network: each test builds what it needs in memory.
Run: python3 -m unittest discover -s tests -q   (tools/prepublish.sh runs it first; a failure stops the publish)."""
import os, sys, sqlite3, tempfile, unittest
from datetime import datetime, timedelta
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools'))
import db_delta, exam_name, fracstyle, pagedb_usage, publish_lock, qkeys, triage_keep


class TriageKeep(unittest.TestCase):
    """9 Dec: a full re-triage moved 80 tiers on 56 papers already in Review (Batches 3 and 11 reopened). An import's triage keeps
    every existing entry; only questions with no entry take this run's tier."""
    OLD = {'1': {'tier': 'auto', 'why': ['Cleared'], 'look': []},
           '2': {'tier': 'sample', 'why': ['Random spot-check: passed every automatic che'], 'look': ['Read it']}}
    NEW = {1: {'tier': 'check', 'why': ['Verifier disagrees'], 'look': []},
           2: {'tier': 'auto', 'why': ['Random spot-check: passed every automatic check'], 'look': []},
           3: {'tier': 'decide', 'why': ['Possible source error'], 'look': []}}

    def test_existing_tiers_never_move(self):
        kept, _ = triage_keep.keep(self.OLD, self.NEW)
        self.assertEqual(kept['1']['tier'], 'auto')
        self.assertEqual(kept['2']['tier'], 'sample')

    def test_new_questions_get_this_runs_tier(self):
        kept, _ = triage_keep.keep(self.OLD, self.NEW)
        self.assertEqual(kept['3']['tier'], 'decide')

    def test_cut_reason_is_put_back_in_full(self):
        kept, longer = triage_keep.keep(self.OLD, self.NEW)
        self.assertEqual(kept['2']['why'], ['Random spot-check: passed every automatic check'])
        self.assertEqual(longer, 1)

    def test_keeping_is_the_default(self):
        self.assertTrue(triage_keep.keeping(['triage.py']))
        self.assertTrue(triage_keep.keeping(['triage.py', '--refresh', '5']))
        self.assertFalse(triage_keep.keeping(['triage.py', '--all']))

    def test_refresh_takes_this_runs_entry(self):
        kept, _ = triage_keep.keep(self.OLD, self.NEW, refresh={'1'})
        self.assertEqual(kept['1']['tier'], 'check')


class Ids(unittest.TestCase):
    """Lane ids (30 Nov): imports take ids below RESERVED, flag runs take ids from RESERVED up, so the two never collide."""
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        self.db.execute('create table t(id integer primary key, v text)')
        self.db.executemany('insert into t values (?, ?)', [(5, 'a'), (db_delta.RESERVED + 2, 'flag')])
        self.env = os.environ.pop('QG_LANE', None)

    def tearDown(self):
        os.environ.pop('QG_LANE', None)
        if self.env is not None: os.environ['QG_LANE'] = self.env

    def test_import_lane_stays_below_reserved(self):
        self.assertEqual(db_delta.next_id(self.db, 't'), 6)
        self.assertEqual(self.db.execute(f'select {db_delta.new_id_sql("t")}').fetchone()[0], 6)

    def test_flag_lane_uses_reserved_range(self):
        os.environ['QG_LANE'] = 'flags'
        self.assertEqual(db_delta.next_id(self.db, 't'), db_delta.RESERVED + 3)


class DeltaReplay(unittest.TestCase):
    """A replayed change applies only to the row it was made on; a row that moved on since is a conflict, and nothing is guessed."""
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        self.db.execute('create table t(id integer primary key, v text)')
        self.db.executemany('insert into t values (?, ?)', [(1, 'old'), (2, 'other'), (3, 'gone')])

    def run_ops(self, ops):
        conflicts, counts = [], {'same': 0, 'changed': 0}
        db_delta.apply_ops(self.db, ops, conflicts, counts)
        return conflicts, counts

    def test_change_insert_delete_and_skip(self):
        conflicts, counts = self.run_ops([
            {'table': 't', 'key': {'id': 1}, 'before': {'id': 1, 'v': 'old'}, 'after': {'id': 1, 'v': 'new'}},
            {'table': 't', 'key': {'id': 4}, 'before': None, 'after': {'id': 4, 'v': 'added'}},
            {'table': 't', 'key': {'id': 3}, 'before': {'id': 3, 'v': 'gone'}, 'after': None},
            {'table': 't', 'key': {'id': 2}, 'before': {'id': 2, 'v': 'x'}, 'after': {'id': 2, 'v': 'other'}}])
        self.assertEqual(conflicts, [])
        self.assertEqual(counts, {'same': 1, 'changed': 3})
        self.assertEqual(dict(self.db.execute('select id, v from t')), {1: 'new', 2: 'other', 4: 'added'})

    def test_row_that_moved_on_is_a_conflict(self):
        conflicts, counts = self.run_ops([{'table': 't', 'key': {'id': 2}, 'before': {'id': 2, 'v': 'stale'}, 'after': {'id': 2, 'v': 'fix'}}])
        self.assertEqual(len(conflicts), 1)
        self.assertEqual(self.db.execute('select v from t where id = 2').fetchone()[0], 'other')

    def test_delta_file_is_byte_identical(self):
        with tempfile.TemporaryDirectory() as d:
            a, b = os.path.join(d, 'a.json.gz'), os.path.join(d, 'b.json.gz')
            db_delta.write(a, {'name': 'x', 'ops': [1, 2]}); db_delta.write(b, {'name': 'x', 'ops': [1, 2]})
            with open(a, 'rb') as fa, open(b, 'rb') as fb: self.assertEqual(fa.read(), fb.read())


class DeltaOrder(unittest.TestCase):
    """10 Dec (question split in flag run flags_1796862776688): ops replay owners first and deletes last, so moving a part and its
    figure to a new question passes the integrity trigger even though diff() lists 'figures' before 'parts'."""
    def test_split_replays_in_owner_order(self):
        db = sqlite3.connect(':memory:')
        db.executescript("""create table questions(id integer primary key, n text);
          create table parts(id integer primary key, question_id int);
          create table figures(id integer primary key, question_id int, part_id int);
          create trigger chk before update on figures when NEW.question_id != (select question_id from parts where id=NEW.part_id)
            begin select raise(abort, 'figures.question_id must match its part''s question'); end;
          create trigger mv after update of question_id on parts begin update figures set question_id=NEW.question_id where part_id=NEW.id; end;
          insert into questions values (1, 'Q14'); insert into parts values (10, 1); insert into figures values (100, 1, 10);""")
        ops = [  # the order diff() gives: tables by name
            {'table': 'figures', 'key': {'id': 100}, 'before': {'id': 100, 'question_id': 1, 'part_id': 10}, 'after': {'id': 100, 'question_id': 2, 'part_id': 10}},
            {'table': 'parts', 'key': {'id': 10}, 'before': {'id': 10, 'question_id': 1}, 'after': {'id': 10, 'question_id': 2}},
            {'table': 'questions', 'key': {'id': 1}, 'before': {'id': 1, 'n': 'Q14'}, 'after': None},
            {'table': 'questions', 'key': {'id': 2}, 'before': None, 'after': {'id': 2, 'n': 'Q14a'}}]
        self.assertEqual([o['table'] for o in db_delta.ordered(ops)], ['questions', 'parts', 'figures', 'questions'])
        conflicts, counts = [], {'same': 0, 'changed': 0}
        db_delta.apply_ops(db, ops, conflicts, counts)
        self.assertEqual(conflicts, [])
        self.assertEqual(db.execute('select question_id from figures').fetchone()[0], 2)
        self.assertEqual([r[0] for r in db.execute('select id from questions')], [2])


class PublishLock(unittest.TestCase):
    """One publish at a time: a lock past its `until` is stale and may be taken over; otherwise another lane waits."""
    T = datetime(2026, 12, 9, 12, 0, tzinfo=publish_lock.TZ)

    def test_states(self):
        until = (self.T + timedelta(minutes=10)).isoformat()
        self.assertEqual(publish_lock.state({}, 'me', self.T), 'free')
        self.assertEqual(publish_lock.state({'holder': 'me', 'until': until}, 'me', self.T), 'mine')
        self.assertEqual(publish_lock.state({'holder': 'other', 'until': until}, 'me', self.T), 'held')
        self.assertEqual(publish_lock.state({'holder': 'other', 'until': (self.T - timedelta(minutes=1)).isoformat()}, 'me', self.T), 'stale')


class PageDbUsage(unittest.TestCase):
    """9 Dec: warn at 60% of the page database's 25,000-document limit, and when the count was last seen over 14 days ago."""
    NOW = datetime(2026, 12, 9, 12, 0, tzinfo=publish_lock.TZ)

    def test_thresholds(self):
        at = self.NOW.isoformat()
        self.assertEqual(pagedb_usage.check({'used': 8242, 'limit': 25000, 'at': at}, self.NOW), [])
        self.assertEqual(len(pagedb_usage.check({'used': 15000, 'limit': 25000, 'at': at}, self.NOW)), 1)
        old = (self.NOW - timedelta(days=20)).isoformat()
        self.assertIn('20 days ago', pagedb_usage.check({'used': 100, 'limit': 25000, 'at': old}, self.NOW)[0])


class Names(unittest.TestCase):
    """Exam naming rule (owner 11 Nov) and the permanent question keys built from it."""
    def test_exam_label(self):
        self.assertEqual(exam_name.label(2025, 'Baulkham Hills High School', 'AT1'), '2025 Baulkham Hills High School AT1')
        self.assertEqual(exam_name.label(2024, 'anything', 'HSC'), '2024 NESA HSC')

    def test_year11_label_and_key(self):
        # owner 9 Dec: "2024 Abbotsleigh Y11 AT1 (Recommended)"; the Year 12 paper of the same school, year and task keeps its name
        self.assertEqual(exam_name.label(2024, 'Abbotsleigh', 'AT1', 11), '2024 Abbotsleigh Y11 AT1')
        self.assertEqual(exam_name.label(2024, 'Abbotsleigh', 'AT1', 12), '2024 Abbotsleigh AT1')
        d = {'id': 9, 'school': 'Abbotsleigh', 'school_formal': None, 'task_code': 'AT1', 'task_type': None, 'year': 2024, 'course': 'advanced'}
        self.assertNotEqual(qkeys.paper_key({**d, 'year_level': 11}), qkeys.paper_key({**d, 'year_level': 12}))

    def test_paper_key_and_number(self):
        d = {'id': 9, 'school': 'CSSA', 'school_formal': None, 'task_code': 'AT4', 'task_type': None, 'year': 2022,
             'course': 'advanced', 'year_level': 12}
        self.assertTrue(qkeys.paper_key(d).startswith('2022-CSSA-AT4'))
        self.assertEqual(qkeys.paper_key({**d, 'year': None}), 'doc9')
        self.assertEqual(qkeys.number_token('11(b)'), 'Q11b')


class HouseStyle(unittest.TestCase):
    """Owner rule: fractions are \\dfrac, except one nested in another fraction or in a superscript/subscript (\\frac)."""
    def test_fractions(self):
        self.assertEqual(fracstyle.restyle(r'$\frac{1}{2}$'), r'$\dfrac{1}{2}$')
        self.assertEqual(fracstyle.restyle(r'$\frac{\frac{1}{2}}{3}$'), r'$\dfrac{\frac{1}{2}}{3}$')
        self.assertEqual(fracstyle.restyle(r'$e^{\frac{x}{2}}$'), r'$e^{\frac{x}{2}}$')


class PermissionRules(unittest.TestCase):
    # owner 11 Dec: "i'm happy for all of it to be just done without me can that be possible? Mostly its around git and drve"
    def test_git_and_drive_named(self):
        import json
        allow = json.load(open(os.path.join(os.path.dirname(__file__), '..', '.claude', 'settings.json')))['permissions']['allow']
        for rule in ('Bash(git push:*)', 'Bash(git -c push.negotiate=true push:*)', 'Bash(git fetch:*)', 'Bash(git merge:*)',
                     'Bash(git commit:*)', 'mcp__Google_Drive__create_file', 'mcp__Google_Drive__update_file',
                     'mcp__Google_Drive__search_files', 'mcp__claude-code-remote__delete_trigger'):
            self.assertIn(rule, allow)
        self.assertNotIn('mcp__Google_Drive__trash_file', allow)   # standing rule: never trash Drive files


if __name__ == '__main__':
    unittest.main()
