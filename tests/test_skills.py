"""The skills keep the task record inline: each phase commits its task folder
when it advances, implementation commits the tick with the code, and the
record is pushed before the PR steps the validator checks (flow_record)."""
import re
import unittest
from pathlib import Path

SKILLS = Path(__file__).resolve().parent.parent / "skills"
PHASE_SKILLS = ("flow-start", "flow-research", "flow-plan", "flow-implement",
                "flow-review", "flow-report", "flow-wrap")
FOLDER_COMMIT = re.compile(r'git commit -m "[^"]+" -- <task dir>')


def skill(name):
    return (SKILLS / name / "SKILL.md").read_text()


class TestRecordStaysInline(unittest.TestCase):
    def test_every_phase_commits_its_task_folder(self):
        for name in PHASE_SKILLS:
            self.assertRegex(skill(name), FOLDER_COMMIT, name)

    def test_a_tick_rides_in_the_commit_with_the_code(self):
        text = skill("flow-implement")
        tick, commit = text.index("3. Tick the task"), text.index("4. Commit the code and the tick")
        self.assertLess(tick, commit)
        self.assertNotIn("add the commit sha", text)

    def test_push_before_the_pr_and_the_merge(self):
        report, wrap = skill("flow-report"), skill("flow-wrap")
        self.assertLess(report.index("git push -u origin"), report.index("gh pr create", report.index("First")))
        close = wrap.index("Close the record on the branch")
        self.assertLess(close, wrap.index("git push", close))
        self.assertLess(wrap.index("git push", close), wrap.index("3. **Merge**"))

    def test_nothing_writes_the_record_after_the_merge(self):
        wrap = skill("flow-wrap")
        merge = wrap[wrap.index("3. **Merge**"):wrap.index("4. **Cleanup")]
        self.assertNotIn("record `tracker-synced`", merge)
        self.assertIn("never write it to\n   workflow.md", merge)
        self.assertIn("`merged` is the exception",
                      (SKILLS.parent / "templates" / "tracker-sync.md").read_text())

    def test_a_deferred_merge_completes_the_record_right_before_merging(self):
        wrap = skill("flow-wrap")
        self.assertNotIn("leave `phase: wind-down` until they actually merge", wrap)
        self.assertIn("Merge deferred?", wrap)



class TestWorkflowFeedback(unittest.TestCase):
    """Wind-down leaves feedback on Flow itself, before the record closes, in
    a private inbox: feedback names projects, and a task record can be public."""
    def test_feedback_follows_learnings_and_precedes_closing_the_record(self):
        wrap = skill("flow-wrap")
        a = wrap.index("a. **Project learnings.**")
        b = wrap.index("b. **Workflow feedback.**")
        self.assertLess(a, b)
        self.assertLess(b, wrap.index("2. **Close the record on the branch.**"))

    def test_feedback_is_saved_by_the_script_and_never_committed(self):
        wrap = skill("flow-wrap")
        part = wrap[wrap.index("b. **Workflow feedback.**"):wrap.index("2. **Close the record")]
        self.assertIn("flow_feedback.py evidence", part)
        self.assertIn("flow_feedback.py save", part)
        self.assertIn("never the Write tool", part)
        self.assertIn("**never committed**", part)
        self.assertIn("ONE question", part)

    def test_the_template_cites_evidence_and_stays_private(self):
        t = (SKILLS.parent / "templates" / "feedback.md").read_text()
        for field in ("project:", "task:", "mode:", "flow-version:", "date:", "outcome:"):
            self.assertIn(field, t)
        for heading in ("## Friction", "## Missing step", "## Worked", "## Idea"):
            self.assertIn(heading, t)
        self.assertIn("never\n     committed", t)

    def test_flow_retro_is_routed(self):
        self.assertIn("**`/flow retro`**: invoke the `flow-retro` skill", skill("flow"))

    def test_retro_scrubs_its_descriptions_and_writes_no_repo(self):
        retro = skill("flow-retro")
        self.assertIn("no project names, ticket ids, people, PR numbers or\nproject file paths", retro)
        self.assertIn("its record is public; cite inbox evidence in these same general terms", retro)
        self.assertIn("never in\na repo", retro)
        self.assertIn("two or more distinct tasks", retro)

if __name__ == "__main__":
    unittest.main()
