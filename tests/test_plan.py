import copy, json, os, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(ROOT, "skills", "repo-polish")
sys.path.insert(0, os.path.join(SKILL, "scripts"))
import plan

with open(plan.RUBRIC) as f:
    RUBRIC = json.load(f)["criteria"]
TASK = {"id": "a", "title": "t", "priority": "high", "criteria": ["purpose"], "change": "c", "why": "w", "evidence": "e", "acceptance": ["x"], "risk": "low",
        "needs_confirmation": False, "needs_input": [], "target": {"kind": "file", "repository": "o/r", "branch": "main", "path": "README.md"}}


def sample(kind="cli", **ratings):
    task = copy.deepcopy(TASK)
    task["criteria"] = [next(k for k, r in RUBRIC.items() if r.get(kind))]
    return {"repository": "o/r", "branch": "main", "project_type": kind, "language": "en", "tasks": [task],
            "criteria": {k: {"rating": ratings.get(k, "good"), "evidence": "e"} for k, r in RUBRIC.items() if r.get(kind)}}


class Plan(unittest.TestCase):
    def test_weights_add_up(self):
        for t in plan.TYPES:
            self.assertEqual(sum(r.get(t, 0) for r in RUBRIC.values()), 100, t)

    def test_rubric_text_lists_every_criterion(self):
        with open(os.path.join(SKILL, "references/rubric.md"), encoding="utf-8") as f:
            text = f.read()
        self.assertEqual([k for k in RUBRIC if f"`{k}`" not in text], [])

    def test_score(self):
        self.assertEqual(plan.validate(sample(), RUBRIC), [])
        self.assertEqual(plan.calculate(sample(), RUBRIC)["total"], 100)
        s = plan.calculate(sample(site_clarity="not_applicable", purpose="unverified", topics="partial"), RUBRIC)
        self.assertEqual((s["total"], s["verified_percent"]), (98, 92))

    def test_readiness(self):
        self.assertFalse(plan.calculate(sample(license="missing"), RUBRIC)["ready"])
        self.assertIsNone(plan.calculate(sample(license="unverified"), RUBRIC)["ready"])

    def test_skill_type(self):
        self.assertEqual(plan.validate(sample("skill"), RUBRIC), [])
        self.assertTrue(plan.calculate(sample("skill", readme_first_use="partial", readme_catalog="not_applicable"), RUBRIC)["ready"])
        self.assertEqual(plan.calculate(sample("skill", readme_install="partial"), RUBRIC)["blockers"], ["readme_install"])
        self.assertFalse(plan.calculate(sample("skill", readme_first_use="missing"), RUBRIC)["ready"])
        self.assertEqual(plan.calculate(sample("skill", skill_actions="partial"), RUBRIC)["total"], 95)
        a = sample("skill")
        a["criteria"]["purpose"] = {"rating": "good", "evidence": "e"}
        self.assertIn("criteria.purpose: unknown id", plan.validate(a, RUBRIC))

    def test_errors(self):
        a = sample()
        a["tasks"][0].update(criteria=["llms_txt"], target={"kind": "github_setting", "repository": "o/r", "setting": "topics"})
        del a["criteria"]["purpose"]
        err = "\n".join(plan.validate(a, RUBRIC))
        for part in ("missing purpose", "rubric id", "must be true"):
            self.assertIn(part, err)

    def test_malformed_input_is_reported(self):
        for a in ([], {}, {"criteria": [], "tasks": [1, {}]}, {"criteria": {"purpose": 1}, "tasks": None}):
            self.assertTrue(plan.validate(a, RUBRIC))


if __name__ == "__main__":
    unittest.main()
