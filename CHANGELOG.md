# Changelog

This project follows [Semantic Versioning](https://semver.org).

## Unreleased

- Changed: the report has a firm limit of one page, about 500 words. Details and long replacement texts go in the plan.
- Changed: the README starts with an example you can copy as is, shows how to give website and documentation addresses, and names the plan files.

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
