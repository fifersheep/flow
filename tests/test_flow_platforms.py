import os, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "hooks" / "flow_platforms.py"
sys.path.insert(0, str(ROOT / "hooks"))

import flow_platforms  # noqa: E402
from flow_platforms import ConfigError, resolve  # noqa: E402

MONOREPO = """# Flow config
verify: npm run lint
setup: npm ci
artifacts-dir: docs/tasks
worktrees: .worktrees/<branch>

## platforms
<!-- android first, so output order is config order, not alphabetical -->
- android
  - paths: android/
  - setup: cd android && ./gradlew dependencies
  - verify: cd android && ./gradlew test
- ios
  - paths: ios/
  - verify: cd ios && xcodebuild test
  - verify-app: cd ios && ./ui-test.sh
- web
  - paths: web/, packages/ui/, *.web.json
  - verify: npm --prefix web test
- ignore
  - paths: docs/, README.md

## on
- implementation: echo hi
"""


def git(root, *args):
    subprocess.run(["git", "-C", str(root), *args], capture_output=True, check=True,
                   env=dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t",
                            GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t"))


class Repo(unittest.TestCase):
    """A temp git repo on main, with one commit holding every platform dir."""

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        git(self.dir, "init", "-b", "main")
        for f in ("android/app/Main.kt", "android/Foo.kt", "ios/App.swift",
                  "web/index.ts", "shared/util.ts", "docs/guide.md", "README.md"):
            self.write(f, "x\n")
        self.config(MONOREPO)
        self.commit("base")
        git(self.dir, "checkout", "-b", "flow/task")

    def write(self, rel, body="y\n"):
        p = self.dir / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(body)

    def config(self, body):
        (self.dir / ".flow.md").write_text(body)

    def commit(self, msg="c"):
        git(self.dir, "add", "-A")
        git(self.dir, "commit", "-m", msg)

    def lines(self, kind="verify", platforms=None, base=None):
        return resolve(self.dir, kind, platforms, base)

    def runs(self, out):
        return [l for l in out if l.startswith("run")]

    def cli(self, *args):
        return subprocess.run(["python3", str(SCRIPT), "commands", *args,
                               "--root", str(self.dir)],
                              capture_output=True, text=True)


class TestNoPlatforms(Repo):
    def test_no_section_is_todays_single_verify(self):
        self.config("verify: make test\n")
        out = self.lines()
        self.assertEqual(out, ["scope: none (no platforms configured)", "run: make test"])

    def test_no_flow_md_says_none(self):
        (self.dir / ".flow.md").unlink()
        out = self.lines()
        self.assertEqual(self.runs(out), [])
        self.assertIn("none: no verify command configured", out)

    def test_kind_not_configured_says_none(self):
        self.config("verify: make test\n")
        out = self.lines("verify-app")
        self.assertEqual(self.runs(out), [])
        self.assertIn("none: no verify-app command configured", out)

    def test_braces_inside_a_real_command_are_kept(self):
        self.config(MONOREPO.replace("npm --prefix web test",
                                     "docker inspect -f '{{.Id}}' web"))
        self.assertIn("run [web]: docker inspect -f '{{.Id}}' web",
                      self.lines(platforms="web"))

    def test_heading_is_case_insensitive(self):
        self.config(MONOREPO.replace("## platforms", "## Platforms"))
        self.assertEqual(self.lines(platforms="web")[0], "scope: web (declared)")

    def test_placeholder_value_is_not_a_command(self):
        self.config("verify: {{e.g. flutter test}}\n")
        self.assertIn("none: no verify command configured", self.lines())

    def test_shipped_template_parses_clean_and_has_no_platforms(self):
        self.config((ROOT / "templates" / "flow-config-example.md").read_text())
        top, platforms, ignore = flow_platforms.parse_config(
            (self.dir / ".flow.md").read_text())
        self.assertEqual(platforms, {})
        self.assertEqual(ignore, [])
        self.assertEqual(self.lines()[0], "scope: none (no platforms configured)")
        r = self.cli("verify")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stderr, "")


class TestDeclaredScope(Repo):
    def test_top_level_then_declared_platform_only(self):
        out = self.lines(platforms="web")
        self.assertEqual(out[0], "scope: web (declared)")
        self.assertEqual(self.runs(out), ["run: npm run lint",
                                          "run [web]: npm --prefix web test"])

    def test_names_are_case_insensitive_and_config_ordered(self):
        out = self.lines(platforms="Web, iOS")
        self.assertEqual(out[0], "scope: ios, web (declared)")
        self.assertEqual(self.runs(out), ["run: npm run lint",
                                          "run [ios]: cd ios && xcodebuild test",
                                          "run [web]: npm --prefix web test"])

    def test_no_platforms_given_means_all_and_says_so(self):
        for given in (None, ""):
            out = self.lines(platforms=given)
            self.assertEqual(out[0], "scope: android, ios, web (all: no --platforms given)")
            self.assertEqual(len(self.runs(out)), 4)

    def test_declared_all(self):
        self.assertEqual(self.lines(platforms="all")[0],
                         "scope: android, ios, web (all: declared)")

    def test_setup_resolves_the_same_way_and_names_missing(self):
        out = self.lines("setup", platforms="android,web")
        self.assertEqual(self.runs(out), ["run: npm ci",
                                          "run [android]: cd android && ./gradlew dependencies"])
        self.assertIn("missing setup: web", out)

    def test_verify_app_only_platform_commands(self):
        out = self.lines("verify-app", platforms="ios,web")
        self.assertEqual(self.runs(out), ["run [ios]: cd ios && ./ui-test.sh"])
        self.assertIn("missing verify-app: web", out)

    def test_nothing_at_all_for_kind_in_scope_says_none(self):
        out = self.lines("verify-app", platforms="web")
        self.assertIn("none: no verify-app command configured", out)
        self.assertIn("missing verify-app: web", out)


class TestErrors(Repo):
    def assertFails(self, needle, *args):
        r = self.cli(*args)
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn(needle, r.stderr)
        self.assertNotIn("run", r.stdout)

    def test_unknown_platform_lists_configured(self):
        self.assertFails("unknown platform 'windows' (configured: android, ios, web)",
                         "verify", "--platforms", "web,windows")

    def test_platforms_given_but_none_configured(self):
        self.config("verify: make test\n")
        self.assertFails("unknown platform 'web' (configured: none)",
                         "verify", "--platforms", "web")

    def test_unknown_key_under_platform(self):
        self.config(MONOREPO.replace("  - verify: npm --prefix web test",
                                     "  - verfiy: npm --prefix web test"))
        self.assertFails("platform 'web': unknown key 'verfiy'", "verify")

    def test_platform_without_paths(self):
        self.config(MONOREPO.replace("  - paths: ios/\n", ""))
        self.assertFails("platform 'ios' has no paths", "verify")

    def test_one_line_form_is_rejected(self):
        self.config("verify: x\n## platforms\n- android: android/\n")
        self.assertFails("line 'android: android/'", "verify")

    def test_ignore_takes_only_paths(self):
        self.config(MONOREPO.replace("  - paths: docs/, README.md",
                                     "  - paths: docs/\n  - verify: nope"))
        self.assertFails("'ignore' takes only paths", "verify")

    def test_placeholder_platform_name_fails_instead_of_merging(self):
        self.config(MONOREPO.replace("- ios\n", "- {{name}}\n"))
        self.assertFails("unfilled placeholder", "verify")

    def test_duplicate_key_fails(self):
        self.config(MONOREPO.replace("  - paths: web/, packages/ui/, *.web.json",
                                     "  - paths: web/\n  - paths: packages/ui/"))
        self.assertFails("platform 'web': 'paths' given twice", "verify")

    def test_bad_base_fails_never_narrows(self):
        self.assertFails("git merge-base", "verify", "--platforms", "web",
                         "--base", "nosuch")

    def test_raises_for_callers(self):
        with self.assertRaises(ConfigError):
            self.lines(platforms="nope")


class TestDiffWidening(Repo):
    def test_committed_change_adds_platform_with_reason(self):
        self.write("android/app/X.kt")
        self.commit()
        out = self.lines(platforms="web", base="main")
        self.assertEqual(out[0], "scope: android, web (declared: web; widened by diff)")
        self.assertIn("added: android (diff android/app/X.kt)", out)
        self.assertIn("run [android]: cd android && ./gradlew test", out)

    def test_uncommitted_and_untracked_changes_count(self):
        self.write("ios/App.swift", "changed\n")          # tracked, unstaged
        self.write("android/New.kt")                      # untracked
        out = self.lines(platforms="web", base="main")
        self.assertIn("added: android (diff android/New.kt)", out)
        self.assertIn("added: ios (diff ios/App.swift)", out)

    def test_rename_out_of_a_platform_counts_both_sides(self):
        git(self.dir, "mv", "android/Foo.kt", "web/Foo.kt")
        self.commit()
        out = self.lines(platforms="web", base="main")
        self.assertIn("added: android (diff android/Foo.kt)", out)

    def test_deletion_counts(self):
        git(self.dir, "rm", "-q", "ios/App.swift")
        self.commit()
        self.assertIn("added: ios (diff ios/App.swift)",
                      self.lines(platforms="web", base="main"))

    def test_unmapped_path_widens_to_all(self):
        self.write("shared/util.ts", "changed\n")
        out = self.lines(platforms="web", base="main")
        self.assertEqual(out[0], "scope: android, ios, web (declared: web; widened by diff)")
        self.assertIn("added: android (diff shared/util.ts, unmapped)", out)
        self.assertIn("added: ios (diff shared/util.ts, unmapped)", out)

    def test_ignored_artifacts_and_worktrees_widen_nothing(self):
        self.write("docs/guide.md", "changed\n")
        self.write("README.md", "changed\n")
        self.write("docs/tasks/2026-12-01-x/workflow.md")
        self.write(".worktrees/flow/other/stray.txt")
        self.commit()
        out = self.lines(platforms="web", base="main")
        self.assertEqual(out[0], "scope: web (declared)")
        self.assertFalse([l for l in out if l.startswith("added")])

    def test_custom_artifacts_dir_is_excluded(self):
        self.config(MONOREPO.replace("artifacts-dir: docs/tasks", "artifacts-dir: work"))
        self.commit()  # the config edit itself is unmapped; commit, then diff from here
        git(self.dir, "branch", "-f", "base2")
        self.write("work/2026-12-01-x/plan.md")
        self.assertEqual(self.lines(platforms="web", base="base2")[0], "scope: web (declared)")

    def test_platform_claim_beats_ignore(self):
        self.config(MONOREPO.replace("  - paths: docs/, README.md",
                                     "  - paths: docs/, README.md, android/"))
        self.commit()
        git(self.dir, "branch", "-f", "base2")
        self.write("android/app/Y.kt")
        self.assertIn("added: android (diff android/app/Y.kt)",
                      self.lines(platforms="web", base="base2"))

    def test_dot_slash_config_dirs_are_excluded(self):
        self.config(MONOREPO.replace("artifacts-dir: docs/tasks", "artifacts-dir: ./work")
                            .replace("worktrees: .worktrees/<branch>", "worktrees: ./wt/<branch>"))
        self.commit()
        git(self.dir, "branch", "-f", "base2")
        self.write("work/2026-12-01-x/plan.md")
        self.write("wt/flow/x/stray.txt")
        self.assertEqual(self.lines(platforms="web", base="base2")[0], "scope: web (declared)")

    def test_paths_git_would_quote_still_map(self):
        self.write('ios/we"ird\tname.swift')
        out = self.lines(platforms="web", base="main")
        self.assertIn('added: ios (diff ios/we"ird\tname.swift)', out)
        self.assertNotIn("unmapped", " ".join(out))

    def test_glob_paths(self):
        self.write("site.web.json")
        out = self.lines(platforms="ios", base="main")
        self.assertIn("added: web (diff site.web.json)", out)

    def test_prefix_does_not_match_sibling_dir(self):
        self.config(MONOREPO.replace("  - paths: ios/", "  - paths: ios"))
        self.commit()
        git(self.dir, "branch", "-f", "base2")
        self.write("iosx/thing.swift")   # unmapped, not ios: widens to all, labelled unmapped
        self.assertIn("added: ios (diff iosx/thing.swift, unmapped)",
                      self.lines(platforms="web", base="base2"))

    def test_no_base_no_widening(self):
        self.write("android/app/X.kt")
        self.assertEqual(self.lines(platforms="web")[0], "scope: web (declared)")

    def test_declared_all_skips_diff(self):
        out = self.lines(platforms="all", base="main")
        self.assertFalse([l for l in out if l.startswith("added")])


class TestCli(Repo):
    def test_prints_lines_and_exits_zero(self):
        r = self.cli("verify", "--platforms", "web")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.splitlines(), ["scope: web (declared)",
                                                 "run: npm run lint",
                                                 "run [web]: npm --prefix web test"])

    def test_root_defaults_to_cwd_checkout(self):
        r = subprocess.run(["python3", str(SCRIPT), "commands", "verify",
                            "--platforms", "web"],
                           capture_output=True, text=True, cwd=self.dir / "web")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("run [web]: npm --prefix web test", r.stdout)

    def test_rejects_unknown_kind(self):
        r = self.cli("lint")
        self.assertEqual(r.returncode, 2)


if __name__ == "__main__":
    unittest.main()
