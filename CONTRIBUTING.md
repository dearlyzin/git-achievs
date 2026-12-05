# Contributing

Every merged pull request counts towards **Pull Shark**. Its merge commit carries a `Co-authored-by:` trailer that names you, which counts towards **Pair Extraordinaire**.

## 1. Star the repository

The moderation bot merges pull requests from stargazers only.

## 2. Change only your own files

| Path | Rule |
| :--- | :--- |
| `contributors/<your-username>.json` | Your card. `username` must be your GitHub login. Required fields: `username`, `name` and a non-empty `target_badges` list. Example: [contributors/dearlyzin.json](contributors/dearlyzin.json). |
| `lessons/community/<your-username>-<topic>.json` | An engineering lesson. Required fields: `id`, `author`, `title`, `category`, `language`, `problem`, `solution`. `title`, `problem` and `solution` need at least 15 characters. |
| `HALL_OF_FAME.md` | Append one row. Removing or rewriting other rows is rejected. |

Every other path, and every file under `.github/`, is routed to manual review by the maintainer. Deleted files are always rejected. Files must stay under 15 KB and must not contain tokens, script tags, `javascript:` links or URL shorteners.

## 3. Validate locally

Requires Python 3.10 or newer:

```bash
python3 scripts/validate_submission.py
```

To run the full offline test suite, install [PyYAML](https://pyyaml.org/) and [Node.js](https://nodejs.org/) 18 or newer:

```bash
python3 -m unittest discover -s tests -p "test_*.py"
```

## 4. Open the pull request

Write a description of at least 10 characters and comment `/recheck` on the pull request. The moderation bot runs its five gates, approves it and merges it. Commit messages follow `type: subject`, for example `feat: add my contributor card`.
