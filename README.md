# BD Meeting-to-Market Memo Pipeline

## Project Overview

This project automates business-development follow-up by combining two inputs: business-development meeting notes and market research gathered through live web searches. A custom Claude Code Skill applies the same decision-making process to every meeting, generating a standardized meeting-to-market memo that summarizes the discussion, identifies relevant market signals, and recommends evidence-based follow-up actions.

The project includes a Python batch script that processes multiple meetings in one run, ensuring consistent analysis across all prospects.
Turns business-development meeting notes and their matched market research
summaries into completed, structured follow-up memos — in batch.

## How it works

1. `batch_process.py` reads every `.rtf` file in `meeting-notes/`.
2. For each meeting note, it reads the `Prospect:` field and matches it to
   the research file in `research/` whose header names the same prospect.
3. It builds a single prompt containing the rules in
   [`skill/SKILL.md`](skill/SKILL.md), the meeting text, and the research
   text. `SKILL.md` is the single source of truth for the memo's structure
   and rules (meeting and opportunity, what happened, client concern,
   relevant market signal, meeting-to-market connection, recommended
   follow-up, owner, timeline, risks and uncertainties, sources, and a
   human-review flag — no invented facts, only research directly tied to
   the meeting, owner/timeline must come from the meeting note or be
   flagged as needing human input, and a warning instead of a memo if a
   meeting is too vague).
4. That prompt is passed to the local, already-authenticated Claude Code
   CLI via `claude -p "<prompt>"` (run as a subprocess). The returned text
   is captured and saved directly as the finished memo — no manual pasting
   step.
5. The script never modifies anything in `meeting-notes/` or `research/` —
   it only reads from those folders.

## Setup

This script calls the `claude` CLI directly, so **Claude Code must already
be installed and logged in** — no API key needed.

```bash
# One-time: install Claude Code and log in, if you haven't already
npm install -g @anthropic-ai/claude-code
claude login
```

Then install the one remaining Python dependency (used only for RTF → text
conversion):

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Running it

```bash
python3 batch_process.py
```

Make sure `claude` runs from your shell first (`claude --version`) — the
script shells out to it by name, so it must be on your `PATH`.

## Output

- `output/Memo - <Prospect>.txt` — the completed memo for a meeting with a
  matched research file and enough detail to act on.
- If the meeting was too vague for SKILL.md's rules to support a
  recommendation, Claude returns a `WARNING` block instead of a memo; it's
  still saved to the same `Memo - <Prospect>.txt` path, and the meeting is
  reported as **skipped** (not failed) in the summary.
- If a meeting has no `Prospect:` field, or no unique matching research
  file, it's also **skipped** and noted in the summary.
- If reading the meeting note, matching, or the `claude -p` call raises an
  error for one meeting (including `claude` not being on `PATH`), it's
  recorded as **failed** and the batch continues with the rest.

At the end, the script prints a summary of how many meetings were
successful, skipped, and failed, with a one-line reason for each.

## Project layout

```
meeting-notes/   Source .rtf meeting notes (read-only input)
research/        Source .txt research summaries (read-only input)
skill/SKILL.md   The rules and template the memo must follow
output/          Generated memos (git-ignored, regenerable)
batch_process.py Batch runner
```
## Limitations

- The generated memos should always be reviewed by a human before they are shared externally or used to guide business decisions.
- Memo quality depends on the completeness of the meeting notes and the relevance of the supporting research.
- The Skill is designed to avoid inventing missing information. When a meeting lacks enough detail, it produces a warning instead of unsupported recommendations, as demonstrated in the project's edge-case validation.
