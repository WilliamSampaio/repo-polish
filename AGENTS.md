# Working on this repository

This repository holds an Agent Skill in `skills/repo-polish/`. Its `SKILL.md` is the product, not instructions for developing it.

- Run `python3 -m unittest discover -s tests` after any change.
- Python 3.11, standard library only. Scripts never prompt for input.
- Keep `SKILL.md` short and independent of any specific agent.
- Inside the skill, rubric ids must match in `assets/rubric.json` and `references/rubric.md`.
- See `CONTRIBUTING.md` for how rules are accepted.
