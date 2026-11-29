# resume-forge

**Layout-safe text editing for designed `.docx` resumes.**

Most resume "AI rewriting" fails on the last mile: the text changes, and the
design breaks. This package exists to make the opposite true — every edit touches
text nodes only, and every result is checked against the template's measured
geometry before it is accepted.

```
$ resumeforge inspect template.docx -o profile.json     # measure every text box
$ resumeforge edit resume.docx --edits edits.json -o out.docx --check
$ resumeforge verify out.docx
```

## Why not just edit the XML?

A resume laid out with floating text boxes stores each box **twice** (DrawingML
`mc:Choice` + VML `mc:Fallback`). Editing one branch is the classic bug where a
section looks fine in Word and empty in WPS. Word also silently drops a shape
that was appended to `w:p` instead of `w:r`. And "does it still fit?" needs real
font metrics, not a character count.

Those four failures are encoded as checks in `resumeforge/verify.py` and as
regression tests in `tests/`:

| Failure | Check |
|---|---|
| Shape appended outside a run → section invisible | `check_shapes_in_runs` |
| Only the DrawingML branch edited → stale text in WPS | `check_branch_parity` |
| Text needs more lines than the box → spills into the next section | `check_fit` |
| A two-tone line (blue role + dark note) flattened to one colour | `check_style_collapse` |

## Install

```bash
pip install -e .          # lxml + pillow
```

Text measurement uses an installed CJK font (`Microsoft YaHei` on Windows, PingFang
on macOS, Noto CJK on Linux). Pass `--font <file>` to override.

## Quick start for someone else

```bash
git clone https://github.com/hygytfhgkygvfkyu-code/resume-forge
cd resume-forge
pip install -e .

# 1. measure the template you already have
resumeforge inspect 我的简历.docx -o templates/mine.json

# 2. write an edit spec (see examples/), then apply + check
resumeforge edit 我的简历.docx --edits edits.json -o 新简历.docx --check

# 3. optional: make it an agent skill
mkdir -p ~/.dsh/skills && cp -r skills/resume-tailor ~/.dsh/skills/
```

The bundled `templates/canvas-template.json` is one concrete layout (a designed
resume with five floating text boxes, 19pt exact line spacing). It is an example,
not a requirement — run `inspect` on your own file and the numbers come from it.

For an agent workflow, `SKILL.md` adds the judgement layer: read the JD, check
each box's line budget from the profile, write the spec, apply with `--check`.

## The three commands

### 1. `inspect` — measure the template

```bash
resumeforge inspect 初始简历.docx -o templates/liulu-canvas.json
```

The profile records, per text box: position, width/height, line height, text
insets, **lines that fit**, and CJK capacity per line. It is the contract every
edit is planned against; re-run it whenever the template changes.

### 2. `edit` — apply a spec

```json
{
  "boxes": [
    {"match": "办公软件：熟练 Excel", "set": {"0": "办公与数据：熟练 Excel（数据清洗、筛选汇总）"}}
  ],
  "moves": [{"match": "自我评价", "dy": -20}],
  "resize": [{"match": "语言类：大学英语四级", "height": 71.4}]
}
```

* `match` is a substring of the box's current text;
* `set` maps a paragraph index to its new text — formatting (font, size,
  colour, bold) comes from the first run of that paragraph, so it is never restated;
* `moves` / `resize` change geometry in points, keeping the VML branch in sync.

```bash
resumeforge edit resume.docx --edits edits.json -o out.docx --check
```

`--check` verifies the result and fails the command when a rule is broken.

### 3. `verify` — insist on the invariants

```bash
resumeforge verify out.docx        # exit code 1 when anything is wrong
```

## Agent workflow (skill)

`skills/resume-tailor/SKILL.md` packages the JD-driven workflow on top of the CLI:
read the JD, check the box budgets from the profile, write the edit spec, run
`edit --check`, report. The engine is deterministic; the skill only carries the
judgement.

## Limitations

* Targets **text-box templates** (the "designed resume" style). Flow-layout
  documents are editable too, but there is no line budget to enforce.
* `check_fit` trusts insets and line heights recorded in the file; a template
  that draws at odd scales may need its profile hand-tuned.
* No rendering. The checks catch the failures listed above, not aesthetics.

## Privacy

Resumes contain personal data. Keep real files out of the repository: tests build
their own XML fixtures, and the bundled `templates/` profile contains layout
numbers only.
