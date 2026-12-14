import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

SKILL = Path(__file__).resolve().parents[1]
ROOT = SKILL.parents[1]
SCRIPT = SKILL / "scripts/review_gate.py"


class ReviewGateTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.draft = self.base / "04_paper_draft.md"
        self.draft.write_text("표 1. 성과지표\n", encoding="utf-8")
        self.report = self.base / "05_draft_review.md"
        self.sha = self.cli("hash").stdout.strip()
        self.verdict = f"REVIEW draft {self.sha} APPROVE 0"

    def cli(self, action, stage="draft"):
        return subprocess.run([sys.executable, str(SCRIPT), action, stage, str(self.base)],
                              capture_output=True, text=True)

    def save(self, text):
        self.report.write_text(text, encoding="utf-8")

    def test_correct_stage_and_bytes(self):
        self.save("[해결] 원문 대조 완료\n" + self.verdict)
        self.assertEqual(self.cli("check").returncode, 0)
        self.draft.write_text("표 1. 다른 값", encoding="utf-8")
        self.assertNotEqual(self.cli("check").returncode, 0)

    def test_design(self):
        self.draft.rename(self.base / "01_research_design.md")
        self.report = self.base / "02_design_review.md"
        self.save("승인\n" + self.verdict)
        self.assertNotEqual(self.cli("check", "design").returncode, 0)
        self.save("승인\n" + self.verdict.replace("draft", "design"))
        self.assertEqual(self.cli("check", "design").returncode, 0)

    def test_incomplete_or_conflicting(self):
        ok = self.verdict
        for text in ["", ok, "승인", "본문\n" + ok + "\n" + ok, "[필수] 근거 누락\n" + ok,
                     "판정: 보류\n" + ok, "VERDICT: NO-GO\n" + ok,
                     "본문\n" + ok[:-1] + "1", "본문\n" + ok.replace("APPROVE", "HOLD")]:
            with self.subTest(text=text):
                self.save(text)
                self.assertNotEqual(self.cli("check").returncode, 0)

    def test_missing_files_and_empty_input(self):
        self.assertNotEqual(self.cli("check").returncode, 0)
        self.assertNotEqual(self.cli("hash", "design").returncode, 0)
        self.draft.write_text("  ", encoding="utf-8")
        self.assertNotEqual(self.cli("hash").returncode, 0)

    def test_distribution(self):
        config = ROOT / ".claude-plugin"
        plugin = json.loads((config / "plugin.json").read_text(encoding="utf-8"))
        listing = json.loads((config / "marketplace.json").read_text(encoding="utf-8"))
        self.assertEqual(plugin["version"], listing["plugins"][0]["version"])
        for filename in ["README.md", "README.en.md"]:
            self.assertIn("version-" + plugin["version"] + "-", (ROOT / filename).read_text(encoding="utf-8"))
        reviewer, = (ROOT / "agents").glob("*-reviewer.md")
        header = reviewer.read_text(encoding="utf-8").split("---")[1]
        tools, = [line[6:].strip() for line in header.splitlines() if line.startswith("tools:")]
        self.assertEqual(set(tools.split(", ")), {"Read", "Glob", "Grep", "WebSearch", "WebFetch"})


if __name__ == "__main__":
    unittest.main()
