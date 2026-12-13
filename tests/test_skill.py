import os, re, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read(*p):
    with open(os.path.join(*p), encoding="utf-8") as f:
        return f.read()


class Skill(unittest.TestCase):
    def setUp(self):
        self.text = read(ROOT, "SKILL.md")
        self.front = self.text.split("---")[1]

    def field(self, name):
        return re.search(rf"^{name}: (.+)$", self.front, re.M).group(1)

    def test_frontmatter_follows_the_specification(self):
        self.assertEqual(self.field("name"), "repo-polish")
        self.assertLessEqual(len(self.field("description")), 1024)
        self.assertLessEqual(len(self.field("compatibility")), 500)
        self.assertNotIn(": ", self.field("description"))
        self.assertLess(self.text.count("\n"), 500)

    def test_local_links_exist(self):
        for d, _, files in os.walk(ROOT):
            for f in files:
                if f.endswith(".md") and ".git" + os.sep not in d + os.sep:
                    for link in re.findall(r"\]\(([^)#\s]+)", read(d, f)):
                        if "://" not in link and not link.startswith("mailto:"):
                            self.assertTrue(os.path.exists(os.path.join(d, link)), f"{f}: {link}")


if __name__ == "__main__":
    unittest.main()
