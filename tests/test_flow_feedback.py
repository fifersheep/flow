"""flow_feedback: the evidence a wind-down feedback draft starts from, and the
save that keeps feedback out of every repo."""
import json, os, shutil, subprocess, tempfile, unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "hooks" / "flow_feedback.py"
GIT_ENV = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t",
               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")


def git(d, *args):
    subprocess.run(["git", "-C", str(d), *args], check=True, capture_output=True, env=GIT_ENV)


def wf(phase, extra=""):
    return (f"---\ntask: demo\nmode: full\nphase: {phase}\nbranch: flow/demo\n"
            f"created: 2026-12-01\n---\n\n## Next action\nx\n\n## Decision log\n"
            f"- 2026-12-02 gate 1: plan approved by user\n"
            f"- 2026-12-03 Q: a question that mentions gate 2 in passing? A: yes\n"
            f"- 2026-12-03 Q: tag friction with [flow]? A: yes\n"
            f"{extra}\n## Progress\n- [x] 1. a\n- [x] 2. [flow] tagging\n\n## Deviations\n"
            f"<!-- record at the moment -->\n- 2026-12-04 [flow] verify-app was the wrong surface\n"
            f"- 2026-12-04 added a file the plan missed\n")


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.home = self.tmp / "home"
        self.home.mkdir()
        self.repo = self.tmp / "proj"
        subprocess.run(["git", "init", "-q", "-b", "main", str(self.repo)], check=True)
        (self.repo / "README").write_text("x")
        git(self.repo, "add", "README")
        git(self.repo, "commit", "-q", "-m", "init")

    def run_ff(self, *args, cwd=None, stdin="", **env):
        e = dict(os.environ, HOME=str(self.home))
        e.pop("FLOW_FEEDBACK_DIR", None)
        e.update(env)
        return subprocess.run(["python3", str(SCRIPT), *args], input=stdin,
                              capture_output=True, text=True, cwd=cwd or self.repo, env=e)


class TestEvidence(Base):
    def make_task(self, phases, final_text=None):
        """Commit workflow.md once per phase on branch flow/demo, in a worktree."""
        wt = self.repo / ".worktrees" / "flow" / "demo"
        git(self.repo, "worktree", "add", "-q", "-b", "flow/demo", str(wt))
        task = wt / "docs" / "tasks" / "2026-12-01-demo"
        task.mkdir(parents=True)
        for p in phases:
            (task / "workflow.md").write_text(wf(p))
            git(wt, "add", "-A")
            git(wt, "commit", "-q", "-m", p)
        if final_text is not None:
            (task / "workflow.md").write_text(final_text)
        return wt, task

    def test_lists_tags_deviations_gates_and_transitions(self):
        wt, task = self.make_task(
            ["research", "planning", "plan-review", "implementation", "code-review",
             "reporting", "implementation", "code-review", "reporting", "wind-down"],
            final_text=wf("wind-down", "- 2026-12-09 gate 2: merge approved by user\n"))
        r = self.run_ff("evidence", "--task", str(task), cwd=wt)
        self.assertEqual(r.returncode, 0, r.stderr)
        out = r.stdout
        tagged = out.split("## Deviations")[0]
        self.assertIn("[flow] verify-app was the wrong surface", tagged)
        self.assertNotIn("tag friction with", tagged)
        self.assertNotIn("[flow] tagging", tagged)
        self.assertIn("added a file the plan missed", out.split("## Deviations")[1])
        gates = out.split("## Gate lines")[1].split("##")[0]
        self.assertIn("gate 1: plan approved", gates)
        self.assertIn("gate 2: merge approved", gates)
        self.assertNotIn("in passing", gates)
        self.assertIn("reporting → implementation  (backward)", out)
        self.assertIn("entries into reporting: 2", out)

    def test_reads_the_task_branch_from_the_main_checkout(self):
        wt, task = self.make_task(["research", "planning", "plan-review"])
        # main never saw the task: evidence must still walk flow/demo's history
        r = self.run_ff("evidence", "--task", str(task), cwd=self.repo)
        self.assertIn("planning → plan-review", r.stdout)

    def test_squash_merged_with_the_branch_gone_says_history_unavailable(self):
        wt, task = self.make_task(["research", "reporting", "implementation", "wind-down"])
        git(self.repo, "merge", "-q", "--squash", "flow/demo")
        git(self.repo, "commit", "-q", "-m", "squash")
        git(self.repo, "worktree", "remove", "--force", str(wt))
        git(self.repo, "branch", "-D", "flow/demo")
        task = self.repo / "docs" / "tasks" / "2026-12-01-demo"
        r = self.run_ff("evidence", "--task", str(task))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("history unavailable", r.stdout)

    def test_refusals_match_repo_branch_and_date(self):
        wt, task = self.make_task(["research", "planning"])
        repo_git = str((self.repo / ".git").resolve())
        log = self.home / ".cache" / "flow" / "refusals.jsonl"
        log.parent.mkdir(parents=True)
        rows = [
            {"ts": "2026-12-02T10:00:00+00:00", "repo": repo_git, "branch": "flow/demo",
             "tool": "Write", "reason": "MATCH locked until gate 1"},
            {"ts": "2026-11-30T10:00:00+00:00", "repo": repo_git, "branch": "flow/demo",
             "tool": "Write", "reason": "TOO EARLY"},
            {"ts": "2026-12-02T10:00:00+00:00", "repo": repo_git, "branch": "main",
             "tool": "Bash", "reason": "OTHER BRANCH"},
            {"ts": "2026-12-02T10:00:00+00:00", "repo": "/elsewhere/.git", "branch": "flow/demo",
             "tool": "Edit", "reason": "OTHER REPO"},
        ]
        log.write_text("\n".join(json.dumps(r) for r in rows) + "\nnot json\n")
        r = self.run_ff("evidence", "--task", str(task), cwd=wt)
        refusals = r.stdout.split("## Validator refusals")[1]
        self.assertIn("MATCH", refusals)
        for other in ("TOO EARLY", "OTHER BRANCH", "OTHER REPO"):
            self.assertNotIn(other, refusals)

    def test_a_quiet_task_prints_none_everywhere(self):
        wt = self.repo
        task = self.repo / "docs" / "tasks" / "t"
        task.mkdir(parents=True)
        (task / "workflow.md").write_text("---\ntask: t\nmode: lite\nphase: wind-down\n"
                                          "branch: main\ncreated: 2026-12-01\n---\n")
        r = self.run_ff("evidence", "--task", str(task))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.count("(none)"), 4)
        self.assertIn("history unavailable", r.stdout)


class TestSave(Base):
    def test_saves_to_the_default_inbox_and_prints_the_path(self):
        r = self.run_ff("save", "--task", "demo", stdin="# feedback\n")
        self.assertEqual(r.returncode, 0, r.stderr)
        path = Path(r.stdout.strip())
        self.assertEqual(path.parent, self.home / ".local" / "share" / "flow" / "feedback")
        self.assertTrue(path.name.endswith("-proj-demo.md"))
        self.assertEqual(path.read_text(), "# feedback\n")

    def test_the_project_is_the_main_checkout_even_from_a_worktree(self):
        wt = self.repo / ".worktrees" / "flow" / "demo"
        git(self.repo, "worktree", "add", "-q", "-b", "flow/demo", str(wt))
        r = self.run_ff("save", "--task", "demo", stdin="x", cwd=wt)
        self.assertTrue(r.stdout.strip().endswith("-proj-demo.md"), r.stdout + r.stderr)

    def test_flow_feedback_dir_overrides_the_inbox(self):
        box = self.tmp / "box"
        r = self.run_ff("save", "--task", "demo", stdin="x", FLOW_FEEDBACK_DIR=str(box))
        self.assertEqual(Path(r.stdout.strip()).parent, box)

    def test_an_inbox_inside_a_repo_is_refused_even_before_it_exists(self):
        box = self.repo / "feedback" / "deeper"
        r = self.run_ff("save", "--task", "demo", stdin="x", FLOW_FEEDBACK_DIR=str(box))
        self.assertEqual(r.returncode, 2)
        self.assertIn("inside a git work tree", r.stderr)
        self.assertFalse((self.repo / "feedback").exists())

    def test_git_dir_in_the_environment_does_not_fool_the_check(self):
        box = self.tmp / "box"
        r = self.run_ff("save", "--task", "demo", stdin="x", FLOW_FEEDBACK_DIR=str(box),
                        GIT_DIR=str(self.repo / ".git"), GIT_WORK_TREE=str(self.tmp))
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_a_second_file_for_the_same_task_is_refused_unless_replace(self):
        self.assertEqual(self.run_ff("save", "--task", "demo", stdin="one").returncode, 0)
        r = self.run_ff("save", "--task", "demo", stdin="two")
        self.assertEqual(r.returncode, 2)
        self.assertIn("already exists", r.stderr)
        r = self.run_ff("save", "--task", "demo", "--replace", stdin="two")
        self.assertEqual(r.returncode, 0, r.stderr)
        box = self.home / ".local" / "share" / "flow" / "feedback"
        self.assertEqual([p.read_text() for p in box.glob("*.md")], ["two\n"])

    def test_an_empty_draft_saves_nothing(self):
        r = self.run_ff("save", "--task", "demo", stdin="  \n")
        self.assertEqual(r.returncode, 2)
        self.assertFalse((self.home / ".local").exists())


class TestReviewFixes(Base):
    def test_a_project_whose_name_ends_another_projects_is_not_a_duplicate(self):
        box = self.tmp / "box"
        self.assertEqual(self.run_ff("save", "--project", "bee-topia", "--task", "x", stdin="a",
                                     FLOW_FEEDBACK_DIR=str(box)).returncode, 0)
        r = self.run_ff("save", "--project", "topia", "--task", "x", "--replace", stdin="b",
                        FLOW_FEEDBACK_DIR=str(box))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(len(list(box.glob("*.md"))), 2)

    def test_git_ceiling_directories_cannot_hide_the_repo(self):
        (self.repo / "notes").mkdir()
        # the ceiling stops git's search for .git above notes/, at the repo root
        r = self.run_ff("save", "--task", "demo", stdin="x",
                        FLOW_FEEDBACK_DIR=str(self.repo / "notes" / "inbox"),
                        GIT_CEILING_DIRECTORIES=str(self.repo))
        self.assertEqual(r.returncode, 2)

    def test_a_refusal_counts_on_its_local_date(self):
        task = self.repo / "docs" / "tasks" / "t"
        task.mkdir(parents=True)
        (task / "workflow.md").write_text("---\ntask: t\nmode: full\nphase: research\n"
                                          "branch: main\ncreated: 2026-12-01\n---\n")
        log = self.home / ".cache" / "flow" / "refusals.jsonl"
        log.parent.mkdir(parents=True)
        # 23:00 UTC on 30 Nov is 09:00 on 1 Dec at UTC+10: the creation day
        log.write_text(json.dumps({"ts": "2026-11-30T23:00:00+00:00",
                                   "repo": str((self.repo / ".git").resolve()),
                                   "branch": "main", "tool": "Write", "reason": "LOCAL"}) + "\n")
        r = self.run_ff("evidence", "--task", str(task), TZ="Etc/GMT-10")
        self.assertIn("LOCAL", r.stdout.split("## Validator refusals")[1])

    def test_a_task_under_a_nested_flow_root_still_shows_its_history(self):
        sub = self.repo / "sub"
        (sub / "docs" / "tasks" / "t").mkdir(parents=True)
        (sub / ".flow.md").write_text("verify: true\n")
        for p in ("research", "planning", "reporting", "implementation"):
            (sub / "docs/tasks/t/workflow.md").write_text(
                f"---\ntask: t\nmode: full\nphase: {p}\nbranch: main\ncreated: 2026-12-01\n---\n")
            git(self.repo, "add", "-A")
            git(self.repo, "commit", "-q", "-m", p)
        r = self.run_ff("evidence", "--task", str(sub / "docs/tasks/t"))
        self.assertIn("reporting → implementation  (backward)", r.stdout)

if __name__ == "__main__":
    unittest.main()
