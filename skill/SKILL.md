---
name: bd-meeting-memo
description: Turn one business-development meeting note and its matched market research summary into a structured BD follow-up memo (meeting and opportunity, what happened, client concern, relevant market signal, meeting-to-market connection, recommended follow-up, owner, timeline, risks and uncertainties, sources, human review required). Use when the user asks to draft, write, or generate a business-development memo, follow-up memo, or meeting-to-market memo from files in this project's meeting-notes/ and research/ folders, or names a specific prospect (e.g. "write the memo for Lakeside").
---

# BD Meeting-to-Market Memo

Convert one meeting note + its matched research summary into a single business-development memo. Ground every sentence in those two source files — nothing else.

## Inputs

- `meeting-notes/*.rtf` — one BD meeting per file. Fields: Date, Prospect, Participants, then a narrative of what was discussed.
- `research/*.txt` — one or more research sources per matched meeting. Each source already includes `Connection to the Meeting` and `Recommended Follow-Up Impact` fields written specifically against that meeting.

### Reading the meeting note

The `.rtf` files contain raw RTF markup. Do not read them with a plain text viewer and treat the markup as content. Convert first:

```bash
textutil -convert txt -stdout "meeting-notes/Meeting 1 - Northstar.rtf"
```

### Matching a meeting to its research file

Do not rely on filename numbering alone (it can drift). Match on the actual prospect name:

1. Read the `Prospect:` field from the meeting note.
2. Find the research file whose first line (`Meeting: <Prospect> BD Meeting (<date>)`) names the same prospect and date.
3. Normalize before comparing (case-insensitive, ignore spacing/punctuation differences — e.g. "TwinCities" vs "Twin Cities Specialty").
4. If no research file matches, or more than one plausibly matches, stop and ask the user which file to use rather than guessing.

## Hard rules (non-negotiable)

- **Never invent facts, deadlines, meeting details, or market evidence.** If it isn't written in the meeting note or the research file, it does not go in the memo.
- **Only include research that has an explicit, direct tie to something actually discussed in that meeting.** Use each source's `Connection to the Meeting` field as the test — if a research source doesn't clearly answer or inform a concern, question, or topic raised in the meeting note, leave it out, even if it's interesting.
- **A complete follow-up requires an action, an owner, and a timeline — all three, all sourced from the meeting note.** If the owner or timeline is missing from the meeting note, do not supply one. State plainly that human assignment or confirmation is required for that field.
- **If the meeting note is too vague** — no identifiable client concern, no concrete topic of discussion, or no next step of any kind — do not produce a memo. Output a warning instead (see "Vague meeting" below) and stop.

## Process

1. Read the meeting note (converted to plain text) in full.
2. Check it isn't too vague (see below). If it is, stop and output the warning instead of a memo.
3. Identify the matching research file and read it in full.
4. From the meeting note, extract: the main topic/opportunity, the client's stated concern(s) or objection(s), and whatever was agreed as next steps — including who said they'd do what, and any date mentioned.
5. From the research file, select only the source(s) whose `Connection to the Meeting` field ties directly to the concern(s) you just extracted.
6. Draft the memo using the template below. For the "Recommended Follow-Up" section, you may let a source's `Recommended Follow-Up Impact` shape *how* the action is framed, but the underlying action, owner, and timeline must come from the meeting note itself, not from the research file.
7. Fill Owner and Timeline strictly from what participants actually agreed to in the meeting note. Missing either one → write the human-assignment-required language, don't leave it blank and don't infer one.
8. Populate Sources with exactly the research items you cited (title, publisher, URL, publication date as stated — write "Not stated" if the research file says so).
9. Always include the "Human Review Required" section — this memo is a draft input to a human BD rep, not a final communication.

## Memo template

```
BUSINESS DEVELOPMENT MEMO
Prospect: <name>
Meeting Date: <date from meeting note>
Prepared: <today's date>

MEETING AND OPPORTUNITY
<one or two sentences naming the prospect and the core business opportunity this meeting is about>

WHAT HAPPENED
<2-4 factual sentences: who met, what was discussed, what was the state of the deal>

CLIENT CONCERN
<the primary objection/concern as actually stated by the client's participants>

RELEVANT MARKET SIGNAL
<the research finding(s) that directly relate; cite title + publisher for each>

MEETING-TO-MARKET CONNECTION
<explicit sentence(s) connecting the client concern above to the market signal above>

RECOMMENDED FOLLOW-UP
<the specific action(s) agreed to or implied as next step, grounded in the meeting note>

OWNER
<person named in the meeting note, OR: "Not specified in the meeting note — human assignment required.">

TIMELINE
<date/window named in the meeting note, OR: "Not specified in the meeting note — human confirmation required.">

RISKS AND UNCERTAINTIES
<risks, objections, or blockers surfaced in the meeting and/or research — do not soften or omit a stated blocker>

SOURCES
- Meeting note: <filename>
- Research: <filename> — <Title>, <Publisher>, <URL>, <Publication Date or "Not stated">
  (repeat per cited source)

HUMAN REVIEW REQUIRED
This memo was generated from meeting notes and research summaries and has not been reviewed by a human. Confirm accuracy before sending externally or acting on it.
<if Owner and/or Timeline were marked "required" above, restate that here explicitly>
```

## Vague meeting

If the meeting note doesn't give you a clear client concern, a clear topic, and at least some indication of a next step, do not force a memo. Output instead:

```
WARNING: Insufficient detail to produce a BD memo for <prospect/file>.
Missing: <list what's missing — e.g. "no client concern stated," "no next step or owner mentioned">
No memo was generated. Provide more detail or clarify the meeting note before retrying.
```

## Output

Save the memo (or warning) as a plain-text file. If this project's `output/` folder exists, write there as `output/Memo - <Prospect>.txt`; otherwise ask the user where to save it. Also show the memo directly in the response.
