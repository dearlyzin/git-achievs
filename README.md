<div align="center">

# Git Achievs

**A study tool for GitHub automation: bots that review, approve, merge and sign your contribution, so any visitor can earn real GitHub achievements.**

[![CI](https://github.com/dearlyzin/git-achievs/actions/workflows/ci.yml/badge.svg)](../../actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Workflows](https://img.shields.io/badge/Workflows-6-8957e5?logo=githubactions&labelColor=24292f)](.github/workflows)
[![Command line](https://img.shields.io/badge/CLI-arena_cli.py-30363c?logo=gnubash&labelColor=24292f)](scripts/arena_cli.py)
[![Discussions](https://img.shields.io/badge/Questions-Q%26A-1f6feb?logo=github&labelColor=24292f)](../../discussions)

[🚀 **Start in 3 minutes**](../../issues/new?template=01-one-click-unlock.yml)
· [❓ Ask in Q&A](../../discussions/new?category=q-a)
· [🎓 Career audit](../../issues/new?template=04-career-audit.yml)
· [⭐ Star this repo](../../stargazers)
· [💬 Report a problem](../../issues/new/choose)

</div>

## 🏆 Badges you can unlock

| | Badge | GitHub requirement | How you earn it here |
| :---: | :--- | :--- | :--- |
| ⚡ | **Quickdraw** | Close an issue or pull request within 5 minutes of opening it | Open a Starter Pack issue. The bot closes it within seconds. |
| 🦈 | **Pull Shark** | Get pull requests merged | Every valid contribution is approved and merged by the moderation bot. |
| 👯 | **Pair Extraordinaire** | Co-author a merged pull request | The merge commit carries a `Co-authored-by:` trailer with your username. |
| 🧠 | **Galaxy Brain** | Get answers accepted in Q&A discussions | Reply in a Q&A discussion. The bot marks your reply as the accepted answer. |

The badge tiers and thresholds are listed in [docs/UNLOCK_ALL_BADGES_GUIDE.md](docs/UNLOCK_ALL_BADGES_GUIDE.md).

> [!NOTE]
> GitHub adds a badge to your profile after processing it, which can take a little while.

## 🚀 Quick start

No coding required.

### 1 · ⭐ Star this repository

The bots accept contributions from stargazers only. Click **Star** at the top of [this repository](../../).

### 2 · 🎫 Open a Starter Pack issue

[![Open the Starter Pack issue](https://img.shields.io/badge/🚀-Open%20the%20Starter%20Pack%20issue-44cc11?style=for-the-badge)](../../issues/new?template=01-one-click-unlock.yml)

The form is pre-filled. Click **Submit new issue**. The Quickdraw bot closes it within seconds, which unlocks ⚡ **Quickdraw**, and replies with your personal contribution link.

### 3 · 🍴 Open the link and create the pull request

Open the link from the bot's comment. GitHub **forks the repository for you** and pre-fills `contributors/<your-username>.json`, the commit message and the co-author trailer.

1. Click **Propose changes**. The first time, GitHub creates your fork and a patch branch.
2. Keep the pre-filled title, add a short description if the body is empty, then click **Create pull request**.

### 4 · ✅ Comment `/recheck`

Comment `/recheck` on your pull request. The moderation bot runs its five gates, approves the pull request and merges it with a `Co-authored-by:` trailer that names you, which counts for 🦈 **Pull Shark** and 👯 **Pair Extraordinaire**.

> [!IMPORTANT]
> Not merged yet? Star the repository and comment `/recheck` again. A new star also triggers the merge by itself.

### 5 · 🧠 Answer a question

[![Ask a question in Q&A](https://img.shields.io/badge/🧠-Ask%20a%20question%20in%20Q%26A-1f6feb?style=for-the-badge)](../../discussions/new?category=q-a)

Post a question in the **Q&A** category, then reply to it with your answer. The Galaxy Brain bot marks your reply as the accepted answer. Two accepted answers unlock the first 🧠 **Galaxy Brain** tier.

<details>
<summary>🧪 Other ways in</summary>

| Goal | Action |
| :--- | :--- |
| ⚡ Quickdraw only | [Open a Quickdraw Instant issue](../../issues/new?template=02-quickdraw-instant.yml) |
| 🎓 Profile scorecard | [Request a career audit](../../issues/new?template=04-career-audit.yml). The bot replies with a 100-point scorecard and closes the issue. |
| 🧠 Galaxy Brain checklist | [Open a Q&A hunt reminder](../../issues/new?template=03-galaxy-qa-hunt.yml) |
| ⌨️ Terminal | Use the [command line tool](#️-command-line) |

</details>

---

## 🤖 The bots

Every bot is a GitHub Actions workflow in [`.github/workflows`](.github/workflows). Each one declares its own permissions and concurrency group.

| Bot | Trigger | What it does |
| :--- | :--- | :--- |
| ⚡ Quickdraw and onboarding | New issues with `Quickdraw` or `Unlock` in the title | Closes the issue within seconds and replies with the one-click contribution link. Issues labeled `good first issue` or `pinned-quest` are never closed. |
| 🛡️ Moderation and auto-merge | `/recheck` comments on pull requests | Runs five gates, approves and merges safe pull requests with the co-author trailer. Other paths are queued for maintainer review. |
| ⭐ Star merge | New stargazers | Approves and merges the open safe pull request of the new stargazer. |
| 🧠 Galaxy Brain | New comments in Q&A discussions | Marks replies from stargazers as accepted answers. |
| 🎓 Career auditor | New issues with `[Audit]` or `[Career]` in the title | Replies with a 100-point profile scorecard and closes the issue. |
| ✅ CI | Every push to the default branch | Validates workflows, embedded scripts, JSON schemas and the command line tool, and runs offline behavior tests for every bot. |

<details>
<summary>🛡️ The five gates of the moderation bot</summary>

| # | Gate | Rule |
| :---: | :--- | :--- |
| 1 | Paths and ownership | Contributors may add or edit only `contributors/<username>.json`, `lessons/community/<username>-<topic>.json` and appended rows of `HALL_OF_FAME.md`. Deletions and `.github/` edits are rejected. |
| 2 | Schema | Valid JSON with all required fields. `username` must match the pull request author. |
| 3 | Content | Leaked tokens, script tags, `javascript:` links and URL shorteners are rejected. |
| 4 | Star | The pull request author must be a stargazer. If the stargazer list cannot be read in a run, the bot asks for a new `/recheck` instead of merging. |
| 5 | Description | The pull request description needs at least 10 characters. |

Pull requests that pass all five gates are approved and merged with `merge_method: merge`, titled `feat(arena): merge validated contribution #N from @<username>`.

</details>

## ⌨️ Command line

Requires Python 3.10 or newer and a logged-in [GitHub CLI](https://cli.github.com/).

```bash
export ACHIEVS_REPO=dearlyzin/git-achievs

python3 scripts/arena_cli.py --plan # show the steps, change nothing
python3 scripts/arena_cli.py --all --count 2 # star, Quickdraw, 2 pull requests, 2 Q&A answers
python3 scripts/arena_cli.py --pull-shark --count 3 # three more merged pull requests
python3 scripts/arena_cli.py --galaxy-brain --count 2 # two more accepted answers
```

Run it without `ACHIEVS_REPO` by passing `--repo owner/name`. Add `--dry-run` to print every request without sending it. Per-badge flags: `--quickdraw`, `--pull-shark`, `--galaxy-brain`.

---

<details>
<summary>🧭 More to explore</summary>

**🏆 Hall of Fame**

After your first merged pull request, append your row to `HALL_OF_FAME.md`. The file is append-only for contributors.

[![Append your row](https://img.shields.io/badge/🏆-Open%20HALL_OF_FAME.md%20in%20the%20editor-8957e5?style=for-the-badge)](../../new/main?filename=HALL_OF_FAME.md)

**📖 Engineering lessons**

Share a short lesson as `lessons/community/<username>-<topic>.json` with the fields `id`, `author`, `title`, `category`, `language`, `problem` and `solution`. See [the example lesson](lessons/community/) and [CONTRIBUTING.md](CONTRIBUTING.md).

</details>

---

<details>
<summary>🔧 Run the arena in your own fork</summary>

1. Fork or use this repository as a template.
2. Set `ACHIEVS_REPO` to your `owner/repo` if you use the command line tool.
3. Under **Settings → General → Features**, enable **Discussions** and keep the **Q&A** category.
4. Under **Settings → Actions → General → Workflow permissions**, select **Read and write permissions** and allow GitHub Actions to create and approve pull requests.
5. Star your repository (optional for the owner, required for visitors).

All links in this README are relative, so they keep working in your fork.

</details>

---

<details>
<summary>❓ Troubleshooting</summary>

| Symptom | Fix |
| :--- | :--- |
| Nothing happened after opening the pull request | Comment `/recheck` on it. |
| The bot answered 4 of 5 gates | Star the repository, then comment `/recheck` on the pull request. |
| The bot says it could not read the stargazer list | Comment `/recheck` a little later. |
| The bot requested changes | Fix the rows marked with a cross in its table, push again or comment `/recheck`. |
| The pull request is queued for maintainer review | It changes a path other than the three contributor paths. A maintainer reviews it. |
| An issue was not closed by the Quickdraw bot | Its title must contain `Quickdraw` or `Unlock`. |
| The Galaxy Brain bot did not accept a reply | Star the repository. Make sure the discussion is in the **Q&A** category. |
| The badge does not show on the profile yet | GitHub processes achievements in the background. Check later. |

</details>

<details>
<summary>🚫 Not unlocked by this tool</summary>

| Badge | Why not |
| :--- | :--- |
| 🚀 YOLO | It needs a pull request merged without any review. Every pull request merged here receives an approval review first. |
| 🌟 Starstruck | It needs stars on a repository you own. These bots cannot give stars. |

</details>

---

## 🗂️ Repository layout

```text
.github/ISSUE_TEMPLATE/ issue forms for every entry point
.github/workflows/ the bots and the CI
contributors/ one JSON card per user
lessons/community/ engineering lessons in JSON format
docs/ badge thresholds and guide
scripts/ command line tool and validators
tests/ offline behavior tests for the bots and the command line tool
HALL_OF_FAME.md rows appended by contributors
```

## 🤝 Contributing

Read [CONTRIBUTING.md](CONTRIBUTING.md). Validate your files locally with `python3 scripts/validate_submission.py`; the CI runs the same checks on every push.

## 📄 License

MIT. See [LICENSE](LICENSE).

<div align="center">

**Built as a study of GitHub Actions automation, least-privilege tokens and moderation rules.**

[⭐ Star](../../stargazers) · [🚀 Start](../../issues/new?template=01-one-click-unlock.yml) · [❓ Ask](../../discussions/new?category=q-a)

</div>
