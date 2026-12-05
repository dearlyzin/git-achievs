import argparse
import base64
import json
import subprocess
import sys
import time

REPO_ENV_HINT = 'Set ACHIEVS_REPO=owner/name or pass --repo owner/name'


def gh(args, input_data=None, retries=3):
    delay = 2
    for attempt in range(1, retries + 1):
        proc = subprocess.run(['gh'] + args, input=input_data, text=True, capture_output=True, encoding='utf-8')
        if proc.returncode == 0:
            return proc.stdout.strip()
        err = proc.stderr.strip()
        retryable = any(m in err for m in ('rate limit', '502', '503', 'timeout'))
        if retryable and attempt < retries:
            print('  retry ' + str(attempt) + '/3 after ' + err.split(chr(10))[0][:80])
            time.sleep(delay)
            delay *= 2
            continue
        raise RuntimeError('gh ' + ' '.join(args) + ' failed: ' + err)
    raise RuntimeError('gh failed after retries')


def current_user():
    return json.loads(gh(['api', 'user']))


def ensure_star(repo):
    print('Starring ' + repo + ' ...')
    gh(['api', '-X', 'PUT', '/user/starred/' + repo])
    print('Starred.')


def coauthor(user):
    return 'Co-authored-by: ' + user['login'] + ' <' + str(user['id']) + '+' + user['login'] + '@users.noreply.github.com>'


def unlock_quickdraw(repo, dry):
    print('[quickdraw] open + close issue in <15s')
    if dry:
        print('  DRY-RUN: POST /repos/' + repo + '/issues then PATCH state=closed')
        return None
    issue = json.loads(gh(['api', '-X', 'POST', '/repos/' + repo + '/issues', '-f',
    'title=[Quickdraw] CLI unlock run',
    '-f', 'body=Unlocking Quickdraw via scripts/arena_cli.py']))
    num = issue['number']
    time.sleep(2)
    gh(['api', '-X', 'PATCH', '/repos/' + repo + '/issues/' + str(num),
    '-f', 'state=closed', '-f', 'state_reason=completed'])
    print('  Quickdraw via issue #' + str(num) + ': ' + issue['html_url'])
    return num


def contributor_payload(user, runs):
    return json.dumps({
    'username': user['login'],
    'name': user.get('name') or user['login'],
    'target_badges': ['Pull Shark', 'Pair Extraordinaire', 'Quickdraw', 'Galaxy Brain'],
    'arena_prs_count': runs,
    'updated_at': time.strftime('%Y-%m-%d'),
    }, indent=2) + chr(10)


def unlock_pull_shark(user, repo, count, dry):
    login = user['login']
    trailer = coauthor(user)
    print('[pull-shark] ' + str(count) + ' PR(s) as ' + login)
    if dry:
        print('  DRY-RUN plan:')
        print('  1. fork ' + repo)
        print('  2. branch feat/arena-<ts>-<i> per iteration')
        print('  3. PUT contributors/' + login + '.json with incrementing arena_prs_count')
        print('  4. open PR with body trailer: ' + trailer)
        print('  5. wait ~16s per PR for auto-merge')
        return
    gh(['api', '-X', 'POST', '/repos/' + repo + '/forks'])
    time.sleep(3)
    fork = login + '/' + repo.split('/')[1]
    for i in range(1, count + 1):
        ref = json.loads(gh(['api', '/repos/' + fork + '/git/ref/heads/main']))
        up = json.loads(gh(['api', '/repos/' + repo + '/git/ref/heads/main']))
        if ref['object']['sha'] != up['object']['sha']:
            gh(['api', '-X', 'PATCH', '/repos/' + fork + '/git/refs/heads/main', '-f', 'sha=' + up['object']['sha'], '-F', 'force=true'])
            print(' Fork main synced to the upstream main')
        base = up['object']['sha']
        branch = 'feat/arena-' + login + '-' + str(int(time.time())) + '-' + str(i)
        gh(['api', '-X', 'POST', '/repos/' + fork + '/git/refs', '-f', 'ref=refs/heads/' + branch, '-f', 'sha=' + base])
        runs = i
        existing_sha = None
        try:
            cur = json.loads(gh(['api', '/repos/' + fork + '/contents/contributors/' + login + '.json?ref=' + branch]))
            existing_sha = cur.get('sha')
            runs = int(json.loads(base64.b64decode(cur['content']).decode('utf-8')).get('arena_prs_count', 0)) + 1
        except Exception:
            pass
        payload = contributor_payload(user, runs)
        msg = 'feat(arena): milestone #' + str(runs) + chr(10) + chr(10) + trailer
        put = ['api', '-X', 'PUT', '/repos/' + fork + '/contents/contributors/' + login + '.json',
        '-f', 'message=' + msg, '-f',
        'content=' + base64.b64encode(payload.encode()).decode(), '-f', 'branch=' + branch]
        if existing_sha:
            put += ['-f', 'sha=' + existing_sha]
        gh(put)
        pr = json.loads(gh(['api', '-X', 'POST', '/repos/' + repo + '/pulls',
        '-f', 'title=feat(arena): ' + login + ' milestone #' + str(runs),
        '-f', 'head=' + login + ':' + branch, '-f', 'base=main',
        '-f', 'body=Arena PR #' + str(runs) + chr(10) + chr(10) + trailer]))
        gh(['api', '-X', 'POST', '/repos/' + repo + '/issues/' + str(pr['number']) + '/comments', '-f', 'body=/recheck'])
        print('  PR #' + str(pr['number']) + ' opened; waiting 16s for auto-merge')
        time.sleep(16)


def unlock_galaxy(repo, count, dry):
    print('[galaxy-brain] answer + accept ' + str(count) + ' Q&A discussion(s)')
    if dry:
        print('  DRY-RUN: list open Q&A discussions, comment answer, bot accepts')
        return
    qs = json.loads(gh(['api', 'graphql', '-f',
    'query=query($o:String!,$n:String!){repository(owner:$o,name:$n){discussionCategories(first:10){nodes{id name}}}}',
    '-F', 'o=' + repo.split('/')[0], '-F', 'n=' + repo.split('/')[1]]))
    cats = qs['data']['repository']['discussionCategories']['nodes']
    qa = next((c for c in cats if c['name'].lower() in ('q&a', 'q & a', 'questions')), cats[0] if cats else None)
    if not qa:
        raise RuntimeError('no discussion category found')
    print('  using category ' + qa['name'])
    for i in range(1, count + 1):
        created = json.loads(gh(['api', 'graphql', '-f',
        'query=mutation($i:ID!,$c:ID!,$t:String!,$b:String!){createDiscussion(input:{repositoryId:$i,categoryId:$c,title:$t,body:$b}){discussion{number id}}}',
        '-F', 'i=' + get_repo_node_id(repo),
        '-F', 'c=' + qa['id'],
        '-F', 't=Arena Q&A #' + str(i) + ' (CLI run)',
        '-F', 'b=What is your favorite tip for earning GitHub achievements?']))
        disc = created['data']['createDiscussion']['discussion']
        time.sleep(3)
        gh(['api', 'graphql', '-f',
        'query=mutation($d:ID!,$b:String!){addDiscussionComment(input:{discussionId:$d,body:$b}){comment{id}}}',
        '-F', 'd=' + disc['id'],
        '-F', 'b=Answer: consistency beats intensity. One real PR per day compounds fast.'])
        print('  discussion #' + str(disc['number']) + ' answered; bot will accept it')
        time.sleep(8)


_repo_node_ids = {}


def get_repo_node_id(repo):
    if repo not in _repo_node_ids:
        q = json.loads(gh(['api', 'graphql', '-f',
        'query=query($o:String!,$n:String!){repository(owner:$o,name:$n){id}}',
        '-F', 'o=' + repo.split('/')[0], '-F', 'n=' + repo.split('/')[1]]))
        _repo_node_ids[repo] = q['data']['repository']['id']
    return _repo_node_ids[repo]


def plan(repo, user):
    who = user['login'] if user else '(offline)'
    print('Plan for', who, 'on ' + repo + ':')
    print(' 1. star repo (required by Gate 4)')
    print(' 2. quickdraw: 1 issue open+close (<15s)')
    print(' 3. pull-shark + pair: contributor card PRs with Co-authored-by trailer')
    print(' 4. galaxy-brain: Q&A answers accepted by bot')
    print(' All steps support --dry-run; nothing runs without it being intended.')

def main():
    ap = argparse.ArgumentParser(prog='arena_cli', description='Git Achievs arena unlocker (educational tool)')
    ap.add_argument('--repo', default=None, help='owner/name (default: $ACHIEVS_REPO)')
    ap.add_argument('--all', action='store_true')
    ap.add_argument('--quickdraw', action='store_true')
    ap.add_argument('--pull-shark', action='store_true')
    ap.add_argument('--galaxy-brain', action='store_true')
    ap.add_argument('--count', type=int, default=1)
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--plan', action='store_true')
    args = ap.parse_args()
    repo = args.repo
    if not repo:
        import os
        repo = os.environ.get('ACHIEVS_REPO')
    if not repo:
        print('error: ' + REPO_ENV_HINT, file=sys.stderr)
        return 2
    if args.plan:
        plan(repo, None)
        return 0
    user = current_user()
    if not (args.all or args.quickdraw or args.pull_shark or args.galaxy_brain):
        print('nothing to do: pass --all, --quickdraw, --pull-shark or --galaxy-brain', file=sys.stderr)
        return 2
    if not args.dry_run:
        ensure_star(repo)
    if args.all or args.quickdraw:
        unlock_quickdraw(repo, args.dry_run)
    if args.all or args.pull_shark:
        unlock_pull_shark(user, repo, args.count, args.dry_run)
    if args.all or args.galaxy_brain:
        unlock_galaxy(repo, args.count, args.dry_run)
    print('Done. Check https://github.com/' + user['login'] + '?tab=achievements')
    return 0

if __name__ == '__main__':
    sys.exit(main())
