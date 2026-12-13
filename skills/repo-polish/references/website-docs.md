# Website and documentation

## Website

Answer these in order, as a first-time visitor:

| Criterion | Question | `good` means |
|---|---|---|
| `site_clarity` | What is it, and what does it look like? | Concrete headline, product or example visible early, useful meta description |
| `site_action` | How do I start? | One main action on the first screen that leads to download, install or docs |
| `site_trust` | Can I trust it? | Opens without errors, works at phone width, and leads to the code, docs, license and whoever maintains it. A link to the repository is enough when it holds them |

The script reads static HTML. It cannot measure phone width, speed or a page built by JavaScript. Check those in a browser at 390 px if you have one. Otherwise list them as not verified. If the page is built by JavaScript and you did not open it in a browser, `site_clarity`, `site_action` and `site_trust` are all `unverified`.

A missing site is not a fault. A good README beats an empty site, and an empty Website field beats a broken link. Never leave the website out of the report. When there is none, say so, say that it does not lower the score, and judge whether one is worth creating. It usually is when:

- The audience does not use GitHub, such as people who only want to download and run the program.
- The product needs to be seen or tried.
- Something outside GitHub sends people there, such as a QR code, a store page or an ad.

If it is worth it, add a task with the structure and the text of the page. Otherwise say that the README is enough.

When the Website field points to documentation or a package page, judge it as documentation and mark the site criteria `not_applicable`.

## Documentation

| Criterion | `good` means |
|---|---|
| `docs_start` | Path from installation to first result, in order |
| `docs_reference` | Options, configuration or API are complete and findable. Generated reference counts. It does not have to be in the README: what matters is that links lead there |
| `docs_tasks` | Guides for real goals, plus help for common problems. Count a problem as common only with evidence, such as repeated issues or a limit the project states |
| `docs_upkeep` | Navigation or search that fits the size, version shown, and a way to correct a page. If the README is the only documentation, clear headings and content that matches the current version are enough |

Size the need before recommending a portal. A CLI with a complete README and `--help` may need nothing else. Platforms, APIs and self-hosted software usually do.

### Measuring whether it works

Structure is a proxy. If the user wants to know whether the docs work, propose this and do not claim a result you did not measure:

1. Five people who do not know the project try to install it using only the docs. Target: four succeed.
2. They look for the answers to five common questions. Target: one minute each.
3. Quick start commands and links run in CI.
4. Compare usage questions per month before and after the change. GitHub keeps only 14 days of traffic, so export it first.

## Source in another repository

The website or docs often live elsewhere. Evidence, strongest first:

1. An "edit this page" link that leads to a repository.
2. A `CNAME` file or GitHub Pages address.
3. A repository of the same owner with the same website field.
4. A similar name, which is only a hint.

Confirm the source before proposing a file change. Each task names its own repository. Check write access there separately, and use one branch or pull request per repository.
