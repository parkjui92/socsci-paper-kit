"""Bind a design/draft decision to the exact bytes reviewed. Python 3.8+."""
import argparse
from hashlib import sha256
from pathlib import Path
import re
import sys

FILES = {
    "design": ("01_research_design.md", "02_design_review.md"),
    "draft": ("04_paper_draft.md", "05_draft_review.md"),
}


def fingerprint(workspace, stage):
    data = (workspace / FILES[stage][0]).read_bytes()
    if not data.decode("utf-8-sig").strip():
        raise ValueError("빈 검토 대상")
    return sha256(data).hexdigest()


def check(workspace, stage):
    digest = fingerprint(workspace, stage)
    report = (workspace / FILES[stage][1]).read_text(encoding="utf-8-sig").strip()
    lines = report.splitlines()
    if len(lines) < 2 or sum(line.lstrip().startswith("REVIEW ") for line in lines) != 1:
        raise ValueError("검토 본문과 마지막 판정 한 줄이 필요합니다")
    if lines[-1] != f"REVIEW {stage} {digest} APPROVE 0":
        raise ValueError("단계·검토본·승인 여부·미해결 건수를 확인하세요")
    body = "\n".join(lines[:-1])
    if "[필수]" in body or re.search(
        r"(?im)^\s*(?:[-*#]+\s*)?(?:판정|VERDICT)\s*[:：]\s*"
        r"(?:조건부|보류|반려|NO-GO|HOLD)", body
    ):
        raise ValueError("미해결 필수 지적 또는 보류 판정이 있습니다")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["hash", "check"])
    parser.add_argument("stage", choices=FILES)
    parser.add_argument("workspace", type=Path)
    args = parser.parse_args()
    try:
        if args.action == "hash":
            print(fingerprint(args.workspace, args.stage))
        else:
            check(args.workspace, args.stage)
            print("PASS", args.stage)
    except (ValueError, OSError) as exc:
        print("HOLD", exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
