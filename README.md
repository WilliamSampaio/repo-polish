# Repo Polish

[![Tests](https://github.com/WilliamSampaio/repo-polish/actions/workflows/test.yml/badge.svg)](https://github.com/WilliamSampaio/repo-polish/actions/workflows/test.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

An [Agent Skill](https://agentskills.io) that reviews how your GitHub repository looks to someone who has just found it. It checks the README, description, topics, community files, website and documentation, then returns a scored report and a plan your AI agent can carry out.

It is for maintainers, and works with agents that support the open Agent Skills format. It does not review code.

## Quick start

1. Install it with [Node.js](https://nodejs.org) 22.20 or newer, and choose your agents when asked:

   ```bash
   npx skills add WilliamSampaio/repo-polish -g
   ```

   This installer collects [anonymous usage data](https://github.com/vercel-labs/skills#telemetry). Set `DISABLE_TELEMETRY=1` to turn that off, along with its security check. No Node.js? See [other ways to install](#other-ways-to-install).

2. Open a new session in your agent and ask:

   ```text
   Use repo-polish to review https://github.com/WilliamSampaio/repo-polish
   ```

   Then replace the link with your own repository.

You get a report in your language. Nothing in the repository changes unless you ask.

**Requirements:** Python 3.11 or newer, git and internet access. Log in with the [GitHub CLI](https://cli.github.com) (`gh auth login`) or set `GITHUB_TOKEN` to analyze private repositories and avoid the low anonymous rate limit. Tested on Linux and macOS.

## What you can ask

| Goal | Example |
|---|---|
| Review a public repository | `Use repo-polish on owner/repo` |
| Review the folder you are in | `Review how this repository presents itself` |
| Review an Agent Skills repository | `Use repo-polish on owner/skills-repo, skill pdf-tools` |
| Check a branch before merging it | `Use repo-polish on owner/repo, branch develop` |
| Say where the website and documentation are | `Use repo-polish on owner/repo. The website is https://example.com and the docs are at https://docs.example.com` |
| Get only the plan | `Give me the repo-polish plan for another agent to apply` |
| Apply the changes | `Apply the high-priority tasks from the plan` |
| See what is new | `Which repository trends should I consider?` |

## What you get

A summary, translated from Portuguese, of the first review of this repository on 2026-12-13, before the fixes it suggested:

> **79/100 · ready · command-line tool**
>
> A visitor understands what the skill does and how to install it, but cannot see a result before installing.
>
> 1. **Make the tests pass on every promised version.** The badge at the top shows a failure.
> 2. **Show a real report in the README.** "What you get" describes the report without showing one.
> 3. **Publish version 0.1.0.** The changelog announces it, but there is no tag or release.
>
> | Area | Score |
> |---|---:|
> | README | 74 |
> | Repository information | 75 |
> | Trust and community | 82 |
> | Documentation | 88 |

This review used version 0.1.0. Since 0.2.0, Agent Skills repositories like this one are rated with their own criteria, so a new review shows the type `skill` and a different score.

Every review includes:

- **A score by project type.** Applications, libraries, command-line tools and Agent Skills are judged differently.
- **Evidence for every finding.** What could not be checked is listed as not verified and stays out of the score.
- **Ready-to-use text,** not just advice.
- **A self-contained plan** in two files, `plan.md` to read and `plan.json` for other tools, with location, acceptance checks and risk for each task. See the [plan format](skills/repo-polish/references/plan-format.md).

## How it works

1. A read-only script collects facts from GitHub, your files and public pages.
2. Your agent reads the content and rates it against the [rubric](skills/repo-polish/references/rubric.md).
3. A second script validates the ratings, calculates the score and writes the plan.
4. If you ask, the agent applies the plan on a new branch and checks the result.

The rules draw on a survey of 300 popular applications, libraries and command-line tools, and of 100 Agent Skills repositories, made in December 2026. The weights are a proposal and have not been validated, so use the score to set priorities, not to compare projects.

**The score varies between agents.** In six tests in December 2026, two agents reviewed the same repository separately. Their scores differed by up to 7 points, they gave the same rating to 15 to 20 of the 22 criteria, and once they disagreed on whether the repository was ready. For Agent Skills, a Claude agent and a Codex agent rated 24 repositories: they gave the same rating to about 9 in 10 criteria and agreed on readiness about 9 times in 10. Read the evidence, not just the number.

### What it accesses

The scripts read the GitHub API and open the links found in the repository, refusing private network addresses. They use your existing GitHub login and send it only to `api.github.com`. Your agent may send repository content to its model provider, as in any other task.

### Limits

- GitHub only.
- Phone layout and pages built with JavaScript need an agent with a browser.
- The social preview image must be uploaded by hand, because GitHub offers no API for it.

## Troubleshooting

- **The agent does not know the skill:** open a new session. If it still does not appear, check that `repo-polish/SKILL.md` is in your agent's skills folder, and not one level deeper.
- **Rate limit or repository not found:** run `gh auth login`. Private repositories need an account with access.

## Other ways to install

**GitHub CLI**, in preview. Replace `claude-code` with your agent:

```bash
gh skill install WilliamSampaio/repo-polish repo-polish --scope user --agent claude-code
```

**By hand:** download the repository and copy the folder `skills/repo-polish` to your agent's skills folder. Many agents, including Codex, read `~/.agents/skills`. Claude Code reads `~/.claude/skills`.

## Update or remove

| Installed with | Update | Remove |
|---|---|---|
| `npx skills` | `npx skills update repo-polish -g` | `npx skills remove repo-polish -g` |
| GitHub CLI | `gh skill update repo-polish` | Delete the `repo-polish` folder from your agent's skills folder |
| By hand | Copy the folder again | Delete the folder |

**Cloned version 0.1.0 into your skills folder?** The skill moved inside the repository, so `git pull` stops it from loading. Remove that clone, and the link if you created one, then install again.

## Help and contributing

Ask a question or report a wrong finding in [Issues](https://github.com/WilliamSampaio/repo-polish/issues). To change a rule or a script, read [CONTRIBUTING.md](CONTRIBUTING.md). Report vulnerabilities as described in [SECURITY.md](SECURITY.md). Changes are listed in the [changelog](CHANGELOG.md).

## License

[MIT](LICENSE)
