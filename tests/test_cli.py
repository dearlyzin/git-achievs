"""Offline tests for scripts/arena_cli.py with the GitHub CLI replaced by a recorder."""
import base64
import importlib.util
import json
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('arena_cli', ROOT / 'scripts' / 'arena_cli.py')
cli = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cli)
cli.time.sleep = lambda seconds: None

USER = {'login': 'u', 'id': 99, 'name': None}
TRAILER = 'Co-authored-by: u <99+u@users.noreply.github.com>'


class Recorder:
 def __init__(self, routes):
  self.routes = routes
  self.calls = []

 def __call__(self, args, input_data=None, retries=3):
  self.calls.append(args)
  route = self.routes.get(self.key(args))
  if route is None:
   raise AssertionError('unexpected call: ' + ' '.join(args[:4]))
  if isinstance(route, Exception):
   raise RuntimeError('gh failed: ' + str(route))
  return route if isinstance(route, str) else json.dumps(route)

 @staticmethod
 def key(args):
  if len(args) > 3 and args[1] == '-X':
   return args[2], args[3].split('?')[0]
  return 'GET', args[1].split('?')[0]

 def order(self):
  return [self.key(call) for call in self.calls]

 def args_for(self, method, path):
  for call in self.calls:
   if self.key(call) == (method, path):
    return call
  return None


def routes(existing=None):
 table = {
  ('POST', '/repos/o/r/forks'): {},
  ('GET', '/repos/u/r/git/ref/heads/main'): {'object': {'sha': 'old'}},
  ('GET', '/repos/o/r/git/ref/heads/main'): {'object': {'sha': 'new'}},
  ('PATCH', '/repos/u/r/git/refs/heads/main'): {},
  ('POST', '/repos/u/r/git/refs'): {},
  ('PUT', '/repos/u/r/contents/contributors/u.json'): {},
  ('POST', '/repos/o/r/pulls'): {'number': 7},
  ('POST', '/repos/o/r/issues/7/comments'): {},
 }
 card = json.dumps({'username': 'u', 'arena_prs_count': 4})
 table[('GET', '/repos/u/r/contents/contributors/u.json')] = existing or {
  'content': base64.b64encode(card.encode()).decode(), 'sha': 'blob1'}
 return table


SYNC = ('PATCH', '/repos/u/r/git/refs/heads/main')
BRANCH = ('POST', '/repos/u/r/git/refs')
PULL = ('POST', '/repos/o/r/pulls')
RECHECK = ('POST', '/repos/o/r/issues/7/comments')


class PullSharkTest(unittest.TestCase):
 def run_cli(self, table, dry=False):
  recorder = Recorder(table)
  cli.gh = recorder
  cli.unlock_pull_shark(USER, 'o/r', 1, dry)
  return recorder

 def test_fork_main_is_synced_before_the_branch(self):
  recorder = self.run_cli(routes())
  sync = recorder.args_for(*SYNC)
  self.assertIn('sha=new', sync)
  self.assertIn('force=true', sync)

 def test_branch_starts_from_the_upstream_main(self):
  recorder = self.run_cli(routes())
  created = recorder.args_for(*BRANCH)
  self.assertIn('sha=new', created)
  branch = next(a.split('=', 1)[1] for a in created if a.startswith('ref=refs/heads/')).replace('refs/heads/', '')
  self.assertIn('branch=' + branch, recorder.args_for('PUT', '/repos/u/r/contents/contributors/u.json'))
  self.assertIn('head=u:' + branch, recorder.args_for(*PULL))

 def test_commit_and_pull_request_carry_the_trailer(self):
  recorder = self.run_cli(routes())
  commit = recorder.args_for('PUT', '/repos/u/r/contents/contributors/u.json')
  self.assertTrue(any(a.startswith('message=feat(arena): milestone #5') and TRAILER in a for a in commit))
  pull = recorder.args_for(*PULL)
  self.assertIn('base=main', pull)
  self.assertTrue(any('Arena PR #5' in a and TRAILER in a for a in pull))

 def test_recheck_is_posted_after_the_pull_request(self):
  recorder = self.run_cli(routes())
  self.assertIn('body=/recheck', recorder.args_for(*RECHECK))
  order = recorder.order()
  self.assertLess(order.index(SYNC), order.index(BRANCH))
  self.assertLess(order.index(BRANCH), order.index(PULL))
  self.assertLess(order.index(PULL), order.index(RECHECK))

 def test_fork_in_sync_is_not_patched(self):
  table = routes()
  table[('GET', '/repos/u/r/git/ref/heads/main')] = {'object': {'sha': 'new'}}
  recorder = self.run_cli(table)
  self.assertNotIn(SYNC, recorder.order())

 def test_existing_card_is_replaced(self):
  recorder = self.run_cli(routes())
  self.assertIn('sha=blob1', recorder.args_for('PUT', '/repos/u/r/contents/contributors/u.json'))

 def test_no_legacy_endpoint(self):
  recorder = self.run_cli(routes())
  self.assertFalse(any('merge-upstream' in ' '.join(call) for call in recorder.calls))

 def test_dry_run_calls_nothing(self):
  recorder = self.run_cli(routes(), dry=True)
  self.assertEqual(recorder.calls, [])


class QuickdrawTest(unittest.TestCase):
 def test_issue_is_closed_as_completed(self):
  recorder = Recorder({
   ('POST', '/repos/o/r/issues'): {'number': 3, 'html_url': 'issue-url'},
   ('PATCH', '/repos/o/r/issues/3'): {},
  })
  cli.gh = recorder
  self.assertEqual(cli.unlock_quickdraw('o/r', False), 3)
  patch = recorder.args_for('PATCH', '/repos/o/r/issues/3')
  self.assertIn('state=closed', patch)
  self.assertIn('state_reason=completed', patch)


class HelpersTest(unittest.TestCase):
 def test_coauthor_trailer(self):
  self.assertEqual(cli.coauthor(USER), TRAILER)

 def test_payload(self):
  payload = json.loads(cli.contributor_payload(USER, 2))
  self.assertEqual((payload['username'], payload['name'], payload['arena_prs_count']), ('u', 'u', 2))
  self.assertNotIn('YOLO', payload['target_badges'])

 def test_plan_needs_no_github(self):
  cli.gh = lambda *a, **k: (_ for _ in ()).throw(AssertionError('network call'))
  cli.plan('o/r', None)


if __name__ == '__main__':
 unittest.main()
