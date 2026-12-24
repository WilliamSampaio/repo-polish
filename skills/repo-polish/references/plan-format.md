# Assessment and plan format

Write `assessment.json` in the folder where the facts are, then run `python3 scripts/plan.py assessment.json`.

```json
{
  "repository": "owner/name",
  "branch": "main",
  "project_type": "cli",
  "language": "en",
  "criteria": {
    "purpose": {"rating": "partial", "evidence": "Opens with 'A modern tool', which does not say what it does"}
  },
  "tasks": [
    {
      "id": "readme-purpose",
      "title": "Say what the tool does in the first sentence",
      "priority": "high",
      "criteria": ["purpose"],
      "target": {"kind": "file", "repository": "owner/name", "branch": "main", "path": "README.md"},
      "change": "Replace the first paragraph with: \"...\"",
      "why": "A visitor cannot tell what problem it solves",
      "evidence": "README.md, first paragraph",
      "acceptance": ["The first sentence names the category and the main use"],
      "risk": "low",
      "needs_confirmation": false,
      "needs_input": []
    }
  ]
}
```

- `criteria` must include every id that has a weight for the project type in `assets/rubric.json`, each with evidence.
- `project_type`: `app`, `library`, `cli` or `skill`. Each type has its own criteria in `assets/rubric.json`.
- `target.kind`:
  - `file`: needs `repository`, `branch` and `path`.
  - `github_setting`: needs `repository` and `setting`, for example `description`. Always set `needs_confirmation` to true.
  - `external`: work outside GitHub. Needs `where`.
- `priority`: `high` blocks understanding or first use, `medium` weakens trust, `low` is finish.
- `needs_input`: facts only the owner knows, such as the license or a contact.
- `change` must be complete enough for someone who has not seen this conversation. Include the proposed text.
- Trends do not belong in `tasks`. Mention them only in the report.

`plan.json` is the same content plus the calculated score. Any agent or tool can consume it.
