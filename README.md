# Repo Polish

[![Tests](https://github.com/WilliamSampaio/repo-polish/actions/workflows/test.yml/badge.svg)](https://github.com/WilliamSampaio/repo-polish/actions/workflows/test.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

An [Agent Skill](https://agentskills.io) that reviews how your GitHub repository looks to someone who has just found it. It checks the README, description, topics, community files, website and documentation, then returns a scored report and a plan your AI agent can carry out.

It is for maintainers, and works with agents that support the open Agent Skills format. It does not review code.

## Quick start

1. Install it in the folder shared by compatible agents, such as Codex:

   ```bash
   git clone https://github.com/WilliamSampaio/repo-polish ~/.agents/skills/repo-polish
   ```

   Claude Code reads a different folder, so add a link:

   ```bash
   mkdir -p ~/.claude/skills && ln -s ~/.agents/skills/repo-polish ~/.claude/skills/repo-polish
   ```

2. Open a new session in your agent and ask:

   ```text
   Use repo-polish to review https://github.com/owner/repo
   ```

You get a report in your language. Nothing in the repository changes unless you ask.

**Requirements:** Python 3.9 or newer, git and internet access. Log in with the [GitHub CLI](https://cli.github.com) (`gh auth login`) to analyze private repositories and avoid the low anonymous rate limit. Tested on Linux and macOS.

## What you can ask

| Goal | Example |
|---|---|
| Review a public repository | `Use repo-polish on owner/repo` |
| Review the folder you are in | `Review how this repository presents itself` |
| Check a branch before merging it | `Use repo-polish on owner/repo, branch develop` |
| Get only the plan | `Give me the repo-polish plan for another agent to apply` |
| Apply the changes | `Apply the high-priority tasks from the plan` |
| See what is new | `Which repository trends should I consider?` |

## What you get

<!-- example:start -->
<!-- example:end -->

- **A score by project type.** Applications, libraries and command-line tools are judged differently.
- **Evidence for every finding.** What could not be checked is listed as not verified and stays out of the score.
- **Ready-to-use text,** not just advice.
- **A self-contained plan** in Markdown and JSON, with location, acceptance checks and risk for each task.

## How it works

1. A read-only script collects facts from GitHub, your files and public pages.
2. Your agent reads the content and rates it against the [rubric](references/rubric.md).
3. A second script validates the ratings, calculates the score and writes the plan.
4. If you ask, the agent applies the plan on a new branch and checks the result.

The rules draw on a survey of 300 popular applications, libraries and command-line tools made in December 2026. The weights are a proposal and have not been validated, so use the score to set priorities, not to compare projects.

### What it accesses

The scripts read the GitHub API and open the links found in the repository, refusing private network addresses. They use your existing GitHub login and send it only to `api.github.com`. Your agent may send repository content to its model provider, as in any other task.

### Limits

- GitHub only.
- Phone layout and pages built with JavaScript need an agent with a browser.
- The social preview image must be uploaded by hand, because GitHub offers no API for it.

## Update or remove

```bash
git -C ~/.agents/skills/repo-polish pull
rm -rf ~/.agents/skills/repo-polish ~/.claude/skills/repo-polish
```

The first line updates. The second removes the skill.

## Help and contributing

Ask a question or report a wrong finding in [Issues](https://github.com/WilliamSampaio/repo-polish/issues). To change a rule or a script, read [CONTRIBUTING.md](CONTRIBUTING.md). Report vulnerabilities as described in [SECURITY.md](SECURITY.md). Changes are listed in the [changelog](CHANGELOG.md).

## License

[MIT](LICENSE)
