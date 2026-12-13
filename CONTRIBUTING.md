# Contributing

Bug reports, wrong findings and rule proposals are welcome.

## Set up

```bash
git clone https://github.com/WilliamSampaio/repo-polish
cd repo-polish
python3 -m unittest discover -s tests
```

There is nothing to install. Scripts use only the Python standard library and must run on Python 3.11.

## Where things are

| Path | Purpose |
|---|---|
| `skills/repo-polish/` | Everything that is installed. The paths below are inside it |
| `SKILL.md` | Instructions the agent always reads. Keep it short |
| `references/` | Details read only when needed |
| `assets/rubric.json` | Weights. Each project type must add up to 100 |
| `scripts/` | Fact collection, validation and score |
| `evals/evals.json` | Prompts to check the skill in a real agent |

## Changing a rule

Explain the problem it solves and show evidence from several independent projects. Popularity alone is not enough. A new practice starts in `references/trends.md` and enters the rubric only after it is measured.

## Before opening a pull request

1. Run the tests.
2. If you changed instructions, run at least one prompt from `skills/repo-polish/evals/evals.json` in a new agent session and describe the result.
3. Add a line to `CHANGELOG.md`.

Do not make the skill depend on a specific agent.
