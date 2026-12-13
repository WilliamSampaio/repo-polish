import json, os, subprocess, sys, tempfile, unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(ROOT, "skills", "repo-polish")
sys.path.insert(0, os.path.join(SKILL, "scripts"))
import collect


def git(cwd, *a):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false", *a], cwd=cwd, check=True, capture_output=True)


def write(folder, name, text):
    with open(os.path.join(folder, name), "w") as f:
        f.write(text)


class Targets(unittest.TestCase):
    def test_forms(self):
        for t, want in {"https://github.com/a/b": ("a/b", None), "https://github.com/a/b.git": ("a/b", None), "git@github.com:a/b.git": ("a/b", None),
                        "a/b.js": ("a/b.js", None), "https://github.com/a/b/tree/feat/x": ("a/b", "feat/x"), "github.com/a/b/#readme": ("a/b", None)}.items():
            self.assertEqual(collect.parse_target(t)[1:], want, t)

    def test_rejects_other_hosts(self):
        for t in ("https://gitlab.com/a/b", "nothing", "https://github.com.evil.io/a/b"):
            self.assertIsNone(collect.parse_target(t)[0], t)


class Readme(unittest.TestCase):
    def test_facts(self):
        text = ("# Tool\n\n[![ci](https://img.shields.io/x)](https://ci.example)\n![Demo](docs/demo.gif)\n\nDoes things.\n\n"
                "```sh\nnpm install tool\n# not a heading\n```\n\nSetext\n------\n\n"
                "[ok](LICENSE) [gone](docs/no.md) [top](#tool) [bad](#nope) [dir](docs/) <a href=\"CHANGES.md\">c</a> `[not](a-link.md)`\n")
        r = collect.read_readme("README.md", text, {"README.md", "LICENSE", "docs/demo.gif"})
        self.assertEqual(r["headings"], ["# Tool", "## Setext"])
        self.assertEqual((r["badges"], len(r["images"]), r["code_blocks"], r["install_command"]), (1, 1, 1, True))
        self.assertEqual(r["missing_relative_targets"], ["docs/no.md", "CHANGES.md"])
        self.assertEqual(r["missing_anchors"], ["#nope"])

    def test_slug(self):
        self.assertEqual(collect.slug("What's `new` in 2.0?"), "whats-new-in-20")

    def test_generated_docs_of_a_dependency_are_ignored(self):
        links = ["https://docs.rs/regex/latest", "https://docs.rs/my-tool"]
        self.assertEqual(collect.docs_candidates(links, "my_tool"), ["https://docs.rs/my-tool"])


class SiteSources(unittest.TestCase):
    def find(self, repo, home, others):
        listing = [{"name": n, "full_name": f"o/{n}", "homepage": h} for n, h in others.items()]
        with mock.patch.object(collect, "soft", return_value=(True, listing)):
            return [c["repo"] for c in collect.site_sources(repo, [], home)]

    def test_project_pages_on_the_same_host_are_unrelated(self):
        others = {"game": "https://o.github.io/game/", "calc": "https://o.github.io/calc/", "o.github.io": "https://o.github.io"}
        self.assertEqual(self.find("o/game", "https://o.github.io/game/", others), [])

    def test_real_sources_are_kept(self):
        self.assertEqual(self.find("o/tool", "https://o.github.io/manual/", {"manual": None, "calc": None}), ["o/manual"])
        self.assertEqual(self.find("o/tool", "https://o.github.io", {"o.github.io": None, "calc": None}), ["o/o.github.io"])
        self.assertEqual(self.find("o/tool", "https://tool.dev/", {"pages": "https://tool.dev/docs", "calc": "https://calc.dev"}), ["o/pages"])
        self.assertEqual(self.find("o/tool", None, {"tool-website": None, "calc": ""}), ["o/tool-website"])


class Safety(unittest.TestCase):
    def test_private_addresses_are_refused(self):
        for u in ("http://127.0.0.1/", "http://localhost/", "http://169.254.169.254/latest", "http://[::1]/", "file:///etc/passwd"):
            self.assertIsNone(collect.fetch(u)["status"], u)


class Local(unittest.TestCase):
    def collect(self, *args):
        out = tempfile.mkdtemp()
        p = subprocess.run([sys.executable, os.path.join(SKILL, "scripts/collect.py"), *args, "--no-web", "--out", out], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        with open(os.path.join(out, "facts.json")) as f:
            return json.load(f)

    def test_readme_only_in_another_branch(self):
        with tempfile.TemporaryDirectory() as d:
            git(d, "init", "-q", "-b", "main")
            write(d, "LICENSE", "MIT")
            git(d, "add", "."), git(d, "commit", "-qm", "a"), git(d, "checkout", "-qb", "develop")
            write(d, "README.md", "# Hi\n")
            git(d, "add", "."), git(d, "commit", "-qm", "b"), git(d, "checkout", "-q", "main")
            self.assertIsNone(self.collect(d)["requested_view"]["readme"])
            f = self.collect(d, "--branch", "develop")
            self.assertEqual(f["requested_view"]["readme"]["headings"], ["# Hi"])
            self.assertTrue(any("not verified" in n for n in f["not_verified"]))

    def test_does_not_follow_symlinks_out_of_the_folder(self):
        with tempfile.TemporaryDirectory() as d, tempfile.NamedTemporaryFile("w", suffix=".md") as secret:
            secret.write("# secret")
            secret.flush()
            git(d, "init", "-q")
            os.symlink(secret.name, os.path.join(d, "README.md"))
            self.assertEqual(self.collect(d)["requested_view"]["readme"]["error"], "not read")


class LostPage(unittest.TestCase):
    def test_only_a_specific_page_that_ends_at_a_home_page(self):
        self.assertTrue(collect.lost_page("https://a.org/page/1/layout", "https://a.org/"))
        self.assertFalse(collect.lost_page("https://a.org/page/1/layout", "https://a.org/new/layout"))
        self.assertFalse(collect.lost_page("https://a.org/", "https://a.org/"))
        self.assertFalse(collect.lost_page("https://a.org/docs", "https://docs.a.org/"))


class PrivateReporting(unittest.TestCase):
    def facts(self, answer):
        def api(path, body=None):
            return answer if path.endswith("/private-vulnerability-reporting") else None
        with mock.patch.object(collect, "api", api), mock.patch.object(collect, "token", lambda: None):
            return collect.repo_facts("o/r", {"default_branch": "main"})["private_vulnerability_reporting"]

    def test_unknown_is_not_disabled(self):
        self.assertIs(self.facts({"enabled": True}), True)
        self.assertIs(self.facts({"enabled": False}), False)
        self.assertIsNone(self.facts(None))


if __name__ == "__main__":
    unittest.main()
