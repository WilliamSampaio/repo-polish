# Rubric

Rate each criterion `good`, `partial`, `missing`, `not_applicable` or `unverified`, with evidence. Weights are in [../assets/rubric.json](../assets/rubric.json) and `scripts/plan.py` applies them. They are informed by the survey below but have not been validated against outcomes, so treat the score as a guide to priorities.

How to choose:

- `good`: every part of the definition that applies is met, and the evidence points to each one.
- `partial`: some of it is met. The evidence names what is missing. If you cannot name it, the rating is `good`.
- `missing`: none of it is met, or what exists fails when followed as written.
- `not_applicable`: only where the definition or the kind of project rules it out, never because the owner prefers to leave it.
- `unverified`: you could not check it. What depends on seeing or using something counts as checked only if you saw or used it. Reading its source, or a screenshot in the repository, is not enough.

One fault lowers one criterion, the one whose definition names it.

Write the evidence from the files as they are now, not from memory.

A repository is **not ready** without a license or a working path to first use, whatever the score.

## README

| Criterion | `good` means |
|---|---|
| `purpose` | The first lines say what it is and what it is for. A stranger understands without opening a link. The audience may be implied by the use. Confusion with something similar belongs to `fit` |
| `quickstart` | Shortest path from nothing to a first result, with the expected result. Commands are complete and plausible. `missing` if the first example fails as written, for example because it uses a package the install command does not bring, or if there are no instructions. `partial` if the README only leads to instructions elsewhere that look complete, or if the first command or its result is not shown |
| `show` | Proof of what it does. App: real screenshot or recording. Library: minimal working example with its result. CLI: command with its real output, as text or recording. `partial` if only minor results are shown. An example that fails is judged in `quickstart`, not here |
| `routes` | Clear links to what the README leaves out: docs, website, changelog |
| `help` | Where to ask, where to report a bug, how to contribute. For a small project, one link to the issues that says it is for questions and bugs is enough. An invitation without a link is `partial` |
| `fit` | Requirements, supported versions or systems, project status and known limits. Nothing contradicts them, such as a failing build for a version the README promises. Library: also when not to use it |
| `link_health` | No confirmed broken link, missing file or dead anchor. A link that now lands on a home page instead of what its text promises is broken: check `redirected_to_home`. One or two broken links are `partial` |

A logo or banner is not proof. Do not penalize length alone: penalize a visitor having to dig for the start. Move long option lists, per-distribution installs and troubleshooting to the docs, unless the README is the only manual.

**Recommended order**

- **App:** name and one sentence, main links, few useful badges, real screenshot, quick start, 4 to 8 features stated as benefits, docs by task, help, contributing, security and license.
- **Library:** what it solves and for whom, install, smallest working example, supported versions, API reference, changes and migration, help and license.
- **CLI:** what it does and what it replaces, terminal demo, install per system, 3 to 5 common uses, main options or manual link, configuration and shell completion, troubleshooting, license.

If the project is frozen, deprecated or a mirror, that belongs at the top.

## Repository information

| Criterion | `good` means |
|---|---|
| `description` | What it is and what someone does with it, in about 50 to 120 characters. `partial` if it names only the technology, the standard or the category. `missing` if empty, only the name or a slogan |
| `website` | Points to the product site, docs or package page, and opens. Empty is `missing` when the project has a useful page elsewhere, and `not_applicable` when nothing useful exists. The repository's own address is `missing` |
| `topics` | About 5 to 12 that cover what it is, what it is for, where it runs and what it connects to. No event tags such as `hacktoberfest`, and no spelling variants of the same term, such as `cli-tool` and `cli-tools`. A broad topic next to a specific one is fine |
| `social_preview` | Custom image that identifies the project when the link is shared |

GitHub accepts up to 20 topics of up to 50 characters, with lowercase letters, numbers and hyphens. Social preview: PNG, JPG or GIF under 1 MB, ideally 1280×640.

## Trust and community

| Criterion | `good` means |
|---|---|
| `license` | License file that GitHub recognizes, or clear terms when there are several. Bundled content by other people has its own stated origin and terms: `partial` while they are unknown |
| `releases` | Versions published, with notes that say what changed and how to upgrade. Notes may live in the release, tag or changelog. `partial` if versions exist without notes, or a changelog announces versions that have no tag, release or package. `not_applicable` for content that is not versioned |
| `security` | Private channel to report a vulnerability: `private_vulnerability_reporting` is true in the facts, or a policy gives a private contact. Either is enough. `unverified` if no contact was found and the fact is null, as in private repositories |
| `contributing` | Setup to first pull request, plus useful issue forms. `not_applicable` if the project says it does not take contributions |

## Website

Judge only the address in the Website field. Use `not_applicable` for all three if the field is empty, even if the project has a page elsewhere: then propose filling the field, under `website`. Say in the report whether one would be worth creating. See [website-docs.md](website-docs.md).

`site_clarity`, `site_action`, `site_trust`

## Documentation

Judge wherever the documentation lives: site, wiki, generated reference, `docs/` folder or README. See [website-docs.md](website-docs.md).

`docs_start`, `docs_reference`, `docs_tasks`, `docs_upkeep`

## What popular projects do

Survey of December 2026: 100 applications, 100 libraries with the most dependent packages and 100 of the most installed CLIs. It shows what is common, not what works. Use it as context, never as the reason for a task.

| | Apps | Libraries | CLIs |
|---|---:|---:|---:|
| README words, median | 554 | 532 | 958 |
| Product or terminal image in README | 60% | 9% | 34% |
| Usage example in code | 42% | 71% | 76% |
| README has a confirmed broken link | 10% | 9% | 7% |
| Description length, median | 68 | 46 | 54 |
| Topics, median | 8 | 3 | 6 |
| Custom social preview | 45% | 9% | 30% |
| License | 99% | 99% | 99% |
| Notes in the latest release | 80% | 61% | 78% |
| Security policy | 63% | 72% | 67% |
| Documentation outside the README | 88% | 92% | 74% |

Documentation sites went along with more pull requests in apps and CLIs. That is correlation: larger teams also document more. Never promise stars or growth.
