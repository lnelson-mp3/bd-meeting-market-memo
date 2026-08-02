#!/usr/bin/env python3
"""Batch-generate BD meeting-to-market memos.

Reads every meeting note in meeting-notes/, matches it to a research file in
research/ by prospect name, and applies the rules in skill/SKILL.md to
produce a completed memo for each — via the local, already-authenticated
Claude Code CLI (`claude -p`), run as a subprocess. One failure never stops
the batch.
"""

from __future__ import annotations

import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from striprtf.striprtf import rtf_to_text

BASE_DIR = Path(__file__).resolve().parent
MEETING_NOTES_DIR = BASE_DIR / "meeting-notes"
RESEARCH_DIR = BASE_DIR / "research"
OUTPUT_DIR = BASE_DIR / "output"
SKILL_PATH = BASE_DIR / "skill" / "SKILL.md"

CLAUDE_TIMEOUT_SECONDS = 180


@dataclass
class Result:
    meeting_file: str
    status: str  # "success" | "skipped" | "failed"
    detail: str = ""


def load_skill_instructions() -> str:
    if not SKILL_PATH.exists():
        raise FileNotFoundError(f"Skill file not found at {SKILL_PATH}")
    text = SKILL_PATH.read_text(encoding="utf-8").strip()
    if not text:
        raise ValueError(f"Skill file at {SKILL_PATH} is empty")
    return text


def read_meeting_note(path: Path) -> str:
    raw = path.read_text(encoding="utf-8", errors="replace")
    text = rtf_to_text(raw)
    # RTF soft line breaks convert to U+2028/U+2029, which Python's `.`
    # regex does NOT treat as a line terminator — normalize to \n so
    # field extraction (e.g. "Prospect:") stops at the actual line end.
    text = text.replace(" ", "\n").replace(" ", "\n")
    return text.strip()


def extract_prospect(meeting_text: str) -> str | None:
    match = re.search(r"Prospect:\s*(.+)", meeting_text)
    return match.group(1).strip() if match else None


def normalize(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", name.lower())


def find_matching_research(prospect: str, research_files: list[Path]) -> Path | None:
    """Match by the research file's own 'Meeting: <Prospect> BD Meeting' header,
    not by filename, since filenames are inconsistently formatted."""
    target = normalize(prospect)
    if not target:
        return None

    candidates = []
    for path in research_files:
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        first_line = text.splitlines()[0] if text else ""
        header_match = re.search(r"Meeting:\s*(.+?)\s+BD Meeting", first_line)
        header_name = normalize(header_match.group(1)) if header_match else ""
        if header_name and (target in header_name or header_name in target):
            candidates.append(path)

    if len(candidates) == 1:
        return candidates[0]
    return None


def sanitize_filename(name: str) -> str:
    cleaned = re.sub(r"[^\w\s-]", "", name).strip()
    return re.sub(r"\s+", " ", cleaned)


def build_prompt(
    skill_instructions: str,
    meeting_filename: str,
    meeting_text: str,
    research_filename: str,
    research_text: str,
) -> str:
    return (
        f"{skill_instructions}\n\n"
        "---\n"
        "You are running as an unattended batch job with no human present to "
        "answer follow-up questions. Follow the process and rules above exactly. "
        "Output ONLY the memo, or ONLY the WARNING block if the meeting is too "
        "vague, using the exact template structure from the skill. Do not add "
        "any commentary before or after it.\n\n"
        f"MEETING NOTE FILE: {meeting_filename}\n"
        f"MEETING NOTE TEXT:\n{meeting_text}\n\n"
        f"RESEARCH FILE: {research_filename}\n"
        f"RESEARCH TEXT:\n{research_text}\n"
    )


def generate_memo(prompt: str) -> str:
    """Ask the local, already-authenticated Claude Code CLI to produce the memo."""
    try:
        result = subprocess.run(
            ["claude", "-p", prompt],
            capture_output=True,
            text=True,
            timeout=CLAUDE_TIMEOUT_SECONDS,
        )
    except FileNotFoundError as exc:
        raise RuntimeError(
            "`claude` executable not found on PATH — install Claude Code and make sure "
            "it's on your PATH and logged in."
        ) from exc
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"`claude -p` timed out after {CLAUDE_TIMEOUT_SECONDS}s") from exc

    if result.returncode != 0:
        raise RuntimeError(f"`claude -p` exited with {result.returncode}: {result.stderr.strip()}")

    return result.stdout.strip()


def process_meeting(
    skill_instructions: str,
    meeting_path: Path,
    research_files: list[Path],
) -> Result:
    try:
        meeting_text = read_meeting_note(meeting_path)
    except Exception as exc:
        return Result(meeting_path.name, "failed", f"Could not read/convert RTF: {exc}")

    if not meeting_text:
        return Result(meeting_path.name, "failed", "Meeting note is empty after conversion")

    prospect = extract_prospect(meeting_text)
    if not prospect:
        return Result(meeting_path.name, "skipped", "No 'Prospect:' field found in meeting note")

    research_path = find_matching_research(prospect, research_files)
    if research_path is None:
        return Result(
            meeting_path.name,
            "skipped",
            f"No unique matching research file found for prospect '{prospect}'",
        )

    try:
        research_text = research_path.read_text(encoding="utf-8", errors="replace")
    except Exception as exc:
        return Result(meeting_path.name, "failed", f"Could not read {research_path.name}: {exc}")

    prompt = build_prompt(skill_instructions, meeting_path.name, meeting_text, research_path.name, research_text)

    try:
        memo_text = generate_memo(prompt)
    except Exception as exc:
        return Result(meeting_path.name, "failed", f"Claude call failed: {exc}")

    if not memo_text:
        return Result(meeting_path.name, "failed", "Claude returned empty output")

    safe_prospect = sanitize_filename(prospect) or meeting_path.stem
    out_path = OUTPUT_DIR / f"Memo - {safe_prospect}.txt"
    try:
        out_path.write_text(memo_text, encoding="utf-8")
    except Exception as exc:
        return Result(meeting_path.name, "failed", f"Could not write memo file: {exc}")

    if memo_text.lstrip().upper().startswith("WARNING"):
        return Result(meeting_path.name, "skipped", f"Meeting too vague for a memo — see {out_path.name}")

    return Result(meeting_path.name, "success", f"Saved {out_path.name}")


def print_summary(results: list[Result]) -> None:
    successes = [r for r in results if r.status == "success"]
    skipped = [r for r in results if r.status == "skipped"]
    failed = [r for r in results if r.status == "failed"]

    print("\n" + "=" * 60)
    print("BATCH SUMMARY")
    print("=" * 60)
    print(f"Total meetings processed: {len(results)}")

    print(f"\nSuccessful ({len(successes)}):")
    for r in successes:
        print(f"  - {r.meeting_file}: {r.detail}")

    print(f"\nSkipped ({len(skipped)}):")
    for r in skipped:
        print(f"  - {r.meeting_file}: {r.detail}")

    print(f"\nFailed ({len(failed)}):")
    for r in failed:
        print(f"  - {r.meeting_file}: {r.detail}")
    print("=" * 60)


def main() -> None:
    if not MEETING_NOTES_DIR.exists():
        print(f"ERROR: meeting-notes folder not found at {MEETING_NOTES_DIR}", file=sys.stderr)
        sys.exit(1)

    try:
        skill_instructions = load_skill_instructions()
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)

    OUTPUT_DIR.mkdir(exist_ok=True)

    meeting_files = sorted(MEETING_NOTES_DIR.glob("*.rtf"))
    research_files = sorted(RESEARCH_DIR.glob("*.txt")) if RESEARCH_DIR.exists() else []

    if not meeting_files:
        print(f"No .rtf meeting notes found in {MEETING_NOTES_DIR}")
        return

    results = []
    for meeting_path in meeting_files:
        print(f"Processing {meeting_path.name} ...")
        try:
            result = process_meeting(skill_instructions, meeting_path, research_files)
        except Exception as exc:  # belt-and-suspenders: one bad file must never kill the batch
            result = Result(meeting_path.name, "failed", f"Unexpected error: {exc}")
        results.append(result)
        print(f"  -> {result.status.upper()}: {result.detail}")

    print_summary(results)


if __name__ == "__main__":
    main()
