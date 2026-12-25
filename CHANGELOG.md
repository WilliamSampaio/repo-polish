# Changelog

This project follows [Semantic Versioning](https://semver.org).

## Unreleased

- Changed: the README says which version produced the sample report, and shows how to review an Agent Skills repository.

## 0.2.0 - 2026-12-24

- Added: type `skill` for Agent Skills repositories, with its own 15 criteria and readiness rule. It replaces rating them as `cli`.
- Added: each skill criterion is marked `check` or `judgment`, and the rubric says how much two agents agreed when they applied it.
- Changed: each project type is rated only on the criteria that have a weight for it.

## 0.1.2 - 2026-12-13

- Changed: the report has a firm limit of 500 words. Details and long replacement texts go in the plan.
- Changed: the README starts with an example you can copy as is, shows how to give website and documentation addresses, and names the plan files.
- Changed: clearer rules for choosing a rating, after two agents scored the same repository 15 points apart. A first example that fails as written now counts as missing.
- Added: README links that now land on a home page are reported.
- Added: the README says how much the score varies between agents.
- Added: the facts say whether private vulnerability reporting is enabled.
- Added: the report says when the reviewer also wrote what is being reviewed.

## 0.1.1 - 2026-12-13

- Changed: the skill moved to `skills/repo-polish/`, so installers can find it. If you cloned 0.1.0 into your skills folder, remove the clone and install again.
- Added: the report always covers the website, and says whether one is worth creating when there is none.
- Added: checks for bundled content by other people and for README claims that do not match the project.
- Fixed: links to a private repository under review were reported as broken.
- Fixed: other projects of the same owner on `github.io` were suggested as the source of the website.

## 0.1.0 - 2026-12-13

First version.

- Reviews a GitHub link or local folder, with an optional branch.
- Separate weights for applications, libraries and command-line tools.
- Report, plus a plan in Markdown and JSON.
- Optional trend suggestions, kept out of the score.
