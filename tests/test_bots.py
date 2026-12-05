"""Offline behavior tests: every bot script runs against a fake GitHub client."""
import json
import re
import pathlib
import subprocess
import tempfile
import unittest

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
WF = ROOT / '.github' / 'workflows'


def script_of(name):
 data = yaml.safe_load((WF / name).read_text(encoding='utf-8'))
 return list(data['jobs'].values())[0]['steps'][0]['with']['script']


def section(name, end):
 text = script_of(name)
 start = text.index('let hasStarred = isOwner;')
 return text[start:text.index(end, start)]


def run_node(harness, script, cases):
 source = harness.replace('__SCRIPT__', json.dumps(script)).replace('__CASES__', json.dumps(cases))
 with tempfile.NamedTemporaryFile('w', suffix='.js', delete=False, encoding='utf-8') as handle:
  handle.write(source)
  handle.close()
  path = handle.name
  try:
   result = subprocess.run(['node', path], capture_output=True, text=True, encoding='utf-8', timeout=120)
  finally:
   pathlib.Path(path).unlink()
  if result.returncode != 0:
   raise AssertionError(result.stderr)
 return [json.loads(line) for line in result.stdout.splitlines() if line.strip()]


STAR_HARNESS = r'''
const SCRIPT = __SCRIPT__;
const CASES = __CASES__;
const WHO = 'targetuser';
let log = [];
function fakeGithub(c) {
 return {
 rest: { activity: { listStargazersForRepo: async (args) => {
 log.push('rest' + args.page);
 if (c.restFail) throw new Error('Resource not accessible by integration');
 const logins = c.restLogins.slice((args.page - 1) * 100, args.page * 100);
 return { data: logins.map((login) => ({ login })) };
 } } },
 graphql: async (query, vars) => {
 log.push('gql');
 if (c.gqlFail) throw new Error('Resource not accessible by integration');
 const first = vars.after === null;
 const logins = first ? c.gqlLogins.slice(0, 100) : c.gqlLogins.slice(100);
 return { repository: { stargazers: {
 nodes: logins.map((login) => ({ login })),
 pageInfo: { hasNextPage: first && c.gqlLogins.length > 100, endCursor: first ? 'c1' : null },
 } } };
 },
 };
}
(async () => {
 for (const c of CASES) {
 log = [];
 const warnings = [];
 const core = { warning: (message) => warnings.push(message), info: () => {} };
 const github = fakeGithub(c);
 const AsyncFunction = Object.getPrototypeOf(async function () {}).constructor;
 const check = new AsyncFunction('owner', 'repo', 'github', 'core', 'isOwner', 'authorLower', 'commenterLower',
 SCRIPT + String.fromCharCode(10) + 'return { starred: hasStarred, failed: starCheckFailed };');
 const result = await check('owner', 'repo', github, core, false, WHO, WHO);
 console.log(JSON.stringify({ name: c.name, starred: result.starred, failed: result.failed, lookups: log.slice(), warnings: warnings.length }));
 }
})();
'''

STAR_CASES = [
 dict(name='rest-hit', restLogins=['someone', 'TargetUser'], restFail=False, gqlLogins=[], gqlFail=False),
 dict(name='rest-page-2', restLogins=['x'] * 100 + ['TargetUser'], restFail=False, gqlLogins=[], gqlFail=False),
 dict(name='gql-hit', restLogins=['nobody'], restFail=True, gqlLogins=['TargetUser'], gqlFail=False),
 dict(name='gql-page-2', restLogins=[], restFail=True, gqlLogins=['y'] * 100 + ['TargetUser'], gqlFail=False),
 dict(name='no-star', restLogins=['a'], restFail=False, gqlLogins=['b'], gqlFail=False),
 dict(name='all-down', restLogins=[], restFail=True, gqlLogins=[], gqlFail=True),
]
STAR_EXPECTED = {
 'rest-hit': (True, False, ['rest1'], 0),
 'rest-page-2': (True, False, ['rest1', 'rest2'], 0),
 'gql-hit': (True, False, ['rest1', 'gql'], 1),
 'gql-page-2': (True, False, ['rest1', 'gql', 'gql'], 1),
 'no-star': (False, False, ['rest1'], 0),
 'all-down': (False, True, ['rest1', 'gql'], 2),
}


class StarGateTest(unittest.TestCase):
    def test_star_lookup_in_both_bots(self):
        ends = (('auto-merge-arena.yml', 'if (hasStarred) {'), ('galaxy-brain-bot.yml', 'if (!hasStarred && starCheckFailed) {'))
        for workflow, end in ends:
            with self.subTest(workflow=workflow):
                rows = run_node(STAR_HARNESS, section(workflow, end), STAR_CASES)
                self.assertEqual([r['name'] for r in rows], [c['name'] for c in STAR_CASES])
                for row in rows:
                    got = (row['starred'], row['failed'], row['lookups'], row['warnings'])
                    self.assertEqual(got, STAR_EXPECTED[row['name']], row['name'])

MOD_HARNESS = r'''
const SCRIPT = __SCRIPT__;
const CASES = __CASES__;
function fakeGithub(c) {
 const rec = { review: 0, merge: [], comments: [], labels: 0 };
 const stargazers = (c.stargazers || []).map((login) => ({ login }));
 return { rec, rest: {
 pulls: {
 get: async () => ({ data: { state: 'open', merged: false, user: { login: 'Alice', id: 7 }, body: c.body || 'Adds my contributor card to the arena.', head: { repo: { owner: { login: 'fork-owner' }, name: 'fork' }, sha: 'abc' } } }),
 listFiles: async () => ({ data: c.files }),
 createReview: async () => { rec.review += 1; },
 merge: async (args) => { rec.merge.push(args); },
 },
 repos: { getContent: async () => ({ data: { content: Buffer.from(c.card || '{}', 'utf8').toString('base64') } }) },
 issues: {
 createComment: async (args) => { rec.comments.push(args.body); },
 addLabels: async () => { rec.labels += 1; },
 },
 activity: { listStargazersForRepo: async () => {
 if (c.restFail) throw new Error('Resource not accessible by integration');
 return { data: stargazers };
 } },
 }, graphql: async (query) => {
 if (query.startsWith('query')) {
 if (c.gqlFail) throw new Error('Resource not accessible by integration');
 return { repository: { stargazers: { nodes: stargazers, pageInfo: { hasNextPage: false, endCursor: null } } } };
 }
 throw new Error('unexpected mutation');
 } };
}
(async () => {
 for (const c of CASES) {
 const github = fakeGithub(c);
 const context = { repo: { owner: 'owner', repo: 'repo' }, payload: { issue: { number: 12 } } };
 const run = new Function('context', 'github', 'core', 'return (async () => {' + SCRIPT + '})();');
 await run(context, github, { warning: () => {}, info: () => {} });
 const rec = github.rec;
 const lastFull = rec.comments[rec.comments.length - 1] || '';
 console.log(JSON.stringify({
 name: c.name, review: rec.review, merges: rec.merge.length, labels: rec.labels,
 last: lastFull.split('\n')[0], retry: lastFull.includes('could not read the stargazer list'),
 mergeTitle: rec.merge[0] ? rec.merge[0].commit_title : null, mergeMsg: rec.merge[0] ? rec.merge[0].commit_message : null,
 }));
 }
})();
'''


def change(filename, status='added', additions=10, deletions=0, patch='+{}'):
 return dict(filename=filename, status=status, additions=additions, deletions=deletions, patch=patch)


CARD = {'username': 'Alice', 'name': 'Alice', 'target_badges': ['Pull Shark']}
LESSON = {'id': 'alice-atomic-writes', 'author': 'Alice', 'title': 'Write files atomically', 'category': 'reliability', 'language': 'python',
 'problem': 'A crashed process left a half-written configuration file behind.',
 'solution': 'Write to a temporary file in the same directory, then rename it over the target.'}
OWN_CARD = [change('contributors/Alice.json')]
STARRED = ['alice']
MERGED = (1, 1, 0, '## 🎉 5/5 Gates Passed')
BLOCKED = (0, 0, 0, '## 🛑 5-Gate Verdict')
WAITING = (0, 0, 0, '## ⭐ 4/5 Gates Passed')
MOD_CASES = [
 dict(name='valid-card', files=OWN_CARD, card=json.dumps(CARD), stargazers=STARRED, expect=MERGED),
 dict(name='lesson-valid', files=[change('lessons/community/Alice-atomic-writes.json')], card=json.dumps(LESSON), stargazers=STARRED, expect=MERGED),
 dict(name='hall-of-fame-append', files=[change('HALL_OF_FAME.md', 'modified', 1, 0)], stargazers=STARRED, expect=MERGED),
 dict(name='no-star', files=OWN_CARD, card=json.dumps(CARD), stargazers=['bob'], expect=WAITING),
 dict(name='lookups-down', files=OWN_CARD, card=json.dumps(CARD), restFail=True, gqlFail=True, expect=WAITING),
 dict(name='workflow-edit', files=[change('.github/workflows/ci.yml')], stargazers=STARRED, expect=BLOCKED),
 dict(name='deletion', files=[change('contributors/Alice.json', 'removed', 0, 10)], stargazers=STARRED, expect=BLOCKED),
 dict(name='short-description', files=OWN_CARD, card=json.dumps(CARD), stargazers=STARRED, body='short', expect=BLOCKED),
 dict(name='username-mismatch', files=OWN_CARD, card=json.dumps(dict(CARD, username='bob')), stargazers=STARRED, expect=BLOCKED),
 dict(name='token-leak', files=[change('contributors/Alice.json', patch='+ "' + 'ghp_' + 'a' * 36 + '"')], card=json.dumps(CARD), stargazers=STARRED, expect=BLOCKED),
 dict(name='broken-json', files=OWN_CARD, card='{not json', stargazers=STARRED, expect=BLOCKED),
 dict(name='core-path', files=[change('README.md', 'modified', 1, 0)], stargazers=STARRED, expect=(0, 0, 1, '## 🟡 Pre-Flight Passed')),
 dict(name='hall-of-fame-removes-lines', files=[change('HALL_OF_FAME.md', 'modified', 1, 2)], stargazers=STARRED, expect=BLOCKED),
 dict(name='other-contributor-card', files=[change('contributors/bob.json')], card=json.dumps(dict(CARD, username='bob')), stargazers=STARRED, expect=BLOCKED),
]


class ModerationBotTest(unittest.TestCase):
    def test_gates(self):
        rows = run_node(MOD_HARNESS, script_of('auto-merge-arena.yml'), MOD_CASES)
        self.assertEqual([r['name'] for r in rows], [c['name'] for c in MOD_CASES])
        for row in rows:
            with self.subTest(case=row['name']):
                expected = next(c['expect'] for c in MOD_CASES if c['name'] == row['name'])
                self.assertEqual((row['review'], row['merges'], row['labels']), expected[:3])
                self.assertTrue(row['last'].startswith(expected[3]), row['last'])
                self.assertEqual(row['retry'], row['name'] == 'lookups-down')
                if row['merges']:
                    self.assertEqual(row['mergeTitle'], 'feat(arena): merge validated contribution #12 from @Alice')
                    self.assertTrue(row['mergeMsg'].startswith('Co-authored-by: Alice <7+Alice@users.noreply.github.com>'))

QD_HARNESS = r'''
const SCRIPT = __SCRIPT__;
const CASES = __CASES__;
const AsyncFunction = Object.getPrototypeOf(async function () {}).constructor;
(async () => {
 for (const c of CASES) {
 const out = { comments: [], closed: false };
 const github = { rest: { issues: {
 createComment: async (args) => { out.comments.push(args.body); },
 update: async (args) => { out.closed = args.state === 'closed'; },
 } } };
 const issue = { number: c.number, title: c.title, user: { login: c.login, id: 42 }, labels: c.labels.map((name) => ({ name })) };
 const context = { eventName: 'issues', payload: { issue }, repo: { owner: 'owner', repo: 'repo' } };
 await new AsyncFunction('context', 'github', 'core', SCRIPT)(context, github, { info: () => {} });
 let raw = null, payload = null;
 const match = (out.comments[0] || '').match(/\]\((https:\/\/github\.com\/owner\/repo\/new\/main\?[^\n]*?)\)\n/);
 if (match) {
 raw = match[1];
 const params = new URL(raw).searchParams;
 payload = { filename: params.get('filename'), message: params.get('message'), description: params.get('description'), badges: JSON.parse(params.get('value')).target_badges };
 }
 console.log(JSON.stringify({ name: c.name, comments: out.comments.length, closed: out.closed, rawParens: raw ? /[()]/.test(raw) : null, payload }));
 }
})();
'''

QD_CASES = [
 dict(name='starter-pack', number=5, title='[Unlock] Starter pack', login='visitor', labels=[], close=True),
 dict(name='quickdraw', number=6, title='[Quickdraw] Unlock request', login='visitor', labels=[], close=True),
 dict(name='qa-checklist', number=7, title='[Unlock] Q&A hunt checklist', login='visitor', labels=['galaxy-brain'], close=True),
 dict(name='other-title', number=8, title='[Bug] Something broke', login='visitor', labels=[], close=False),
 dict(name='pinned', number=9, title='[Unlock] Pinned quest', login='visitor', labels=['pinned-quest'], close=False),
 dict(name='good-first-issue', number=10, title='[Unlock] Good first issue', login='visitor', labels=['good first issue'], close=False),
 dict(name='owner', number=11, title='[Unlock] Starter pack', login='owner', labels=[], close=False),
]


class QuickdrawBotTest(unittest.TestCase):
    def test_issues(self):
        rows = {r['name']: r for r in run_node(QD_HARNESS, script_of('quickdraw-arena.yml'), QD_CASES)}
        self.assertEqual(len(rows), len(QD_CASES))
        for case in QD_CASES:
            with self.subTest(case=case['name']):
                row = rows[case['name']]
                if not case['close']:
                    self.assertEqual((row['comments'], row['closed'], row['payload']), (0, False, None))
                    continue
                self.assertEqual((row['comments'], row['closed']), (1, True))
                self.assertFalse(row['rawParens'])
                payload = row['payload']
                self.assertEqual(payload['filename'], 'contributors/visitor.json')
                self.assertEqual(payload['message'], 'feat(arena): add @visitor profile')
                self.assertEqual(payload['description'], 'Co-authored-by: visitor <42+visitor@users.noreply.github.com>')
                self.assertNotIn('YOLO', payload['badges'])

GX_HARNESS = r'''
const SCRIPT = __SCRIPT__;
const CASES = __CASES__;
const AsyncFunction = Object.getPrototypeOf(async function () {}).constructor;
(async () => {
 for (const c of CASES) {
 const rec = { mark: 0, comments: [] };
 const stargazers = (c.stargazers || []).map((login) => ({ login }));
 const github = {
 rest: { activity: { listStargazersForRepo: async () => {
 if (c.restFail) throw new Error('Resource not accessible by integration');
 return { data: stargazers };
 } } },
 graphql: async (query, vars) => {
 if (query.startsWith('query')) {
 if (c.gqlFail) throw new Error('Resource not accessible by integration');
 return { repository: { stargazers: { nodes: stargazers, pageInfo: { hasNextPage: false, endCursor: null } } } };
 }
 if (query.includes('markDiscussionCommentAsAnswer')) { rec.mark += 1; return { markDiscussionCommentAsAnswer: { discussion: { id: 'd' } } }; }
 rec.comments.push(vars.body);
 return { addDiscussionComment: { comment: { id: 'c' } } };
 },
 };
 const comment = { user: { login: c.login }, node_id: 'c1' };
 const context = { repo: { owner: 'owner', repo: 'repo' }, payload: { comment, discussion: { node_id: 'd1' }, sender: { type: c.senderType || 'User' } } };
 await new AsyncFunction('context', 'github', 'core', SCRIPT)(context, github, { warning: () => {}, info: () => {} });
 console.log(JSON.stringify({ name: c.name, mark: rec.mark, comments: rec.comments }));
 }
})();
'''

GX_CASES = [
 dict(name='stargazer', login='alice', stargazers=['alice'], expect=(1, 0)),
 dict(name='no-star', login='alice', stargazers=[], expect=(0, 1)),
 dict(name='lookups-down', login='alice', restFail=True, gqlFail=True, expect=(0, 1)),
 dict(name='bot', login='some[bot]', stargazers=[], expect=(0, 0)),
 dict(name='bot-sender', login='some', senderType='Bot', stargazers=[], expect=(0, 0)),
 dict(name='owner', login='owner', stargazers=[], expect=(1, 0)),
]


class GalaxyBrainBotTest(unittest.TestCase):
    def test_answers(self):
        rows = run_node(GX_HARNESS, script_of('galaxy-brain-bot.yml'), GX_CASES)
        self.assertEqual([r['name'] for r in rows], [c['name'] for c in GX_CASES])
        by_name = {r['name']: r for r in rows}
        for row in rows:
            with self.subTest(case=row['name']):
                expected = next(c['expect'] for c in GX_CASES if c['name'] == row['name'])
                self.assertEqual((row['mark'], len(row['comments'])), expected)
        self.assertIn('Star', by_name['no-star']['comments'][0])
        self.assertIn('could not read the stargazer list', by_name['lookups-down']['comments'][0])

class GraphqlContractTest(unittest.TestCase):
    call = re.compile(r"github\.graphql\(\s*(['\"`])(.*?)\1", re.S)
    def test_every_graphql_document_declares_the_variables_it_uses(self):
        for path in sorted(WF.glob('*.yml')):
            with self.subTest(workflow=path.name):
                data = yaml.safe_load(path.read_text(encoding='utf-8'))
                script = chr(10).join(((step.get('with') or {}).get('script') or '' for job in data['jobs'].values() for step in job['steps']))
                for _, document in self.call.findall(script):
                    head = re.match(r'(query|mutation)\s*\(([^)]*)\)\s*(.*)', document, re.S)
                    self.assertIsNotNone(head, document[:60])
                    declared = set(re.findall(r'\$(\w+)\s*:', head.group(2)))
                    used = set(re.findall(r'\$(\w+)', head.group(3)))
                    self.assertLessEqual(used, declared, document[:80])
