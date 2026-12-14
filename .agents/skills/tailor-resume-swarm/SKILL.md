---
name: tailor-resume-swarm
description: Orchestrates parallel /swarm LaTeX resume tailoring into disjoint tailored/<company>-<track>.tex and .pdf files while preserving base resume.tex and resume.pdf, enforcing factual grounding, building with Tectonic, and verifying single-page ATS-clean PDFs.
---

# Tailor Resume Swarm

Use this skill to produce track-specific LaTeX resume variants in parallel via `/swarm` from the repository's base `resume.tex` without modifying base files or inventing unverified claims.

## Workflow

### 1. Partition Role Tracks with Disjoint Output Paths

Assign one `/swarm` worker per role track (for example, `gpu-cuda`, `ai-agents`, `cloud-infra`, `bio-physical`). Each worker owns exactly one output pair:

- `tailored/<company>-<track>.tex`
- `tailored/<company>-<track>.pdf`

Rules for parallel safety:

- **Never modify `resume.tex` or `resume.pdf`.** Treat both as read-only inputs.
- **One disjoint file per worker.** Two workers must never edit the same `.tex` file.
- Start each variant by copying `resume.tex` to `tailored/<company>-<track>.tex` before applying track edits.

### 2. Enforce the Strict Truthfulness Contract

Every tailored resume must remain 100% factual and defensible in technical interviews:

- **Grounded facts only**: every employer, title, date range, institution, degree, metric, project, and technology must come directly from `resume.tex` or verified local source repositories inspected during the session.
- **No fabrication**: never invent experience, roles, metrics, certifications, publications, or skills merely because they appear in a job description.
- **No hidden text or keyword stuffing**: keep all visible text legible and keep the PDF text layer honest. Never add white-on-white text or hidden layers.

### 3. Apply Allowed Tailoring Within the 1-Page Budget

The base `resume.tex` template has approximately **+2 lines of vertical headroom** before spilling onto page 2. Stay strictly within 1 US Letter page using only these levers:

1. **PDF metadata (`\hypersetup`)**: update `pdftitle`, `pdfsubject`, and `pdfkeywords` with truthful, track-relevant terms extracted from the target JDs.
2. **Skills section**: reorder and `\textbf{...}` languages, platforms, and specialties so the most track-relevant truthful skills appear first.
3. **Projects section**: reorder projects so the strongest track-aligned project leads, and tighten descriptions to highlight relevant truthful architecture details.
4. **Work and Experience bullets**: rephrase or tighten existing bullets to foreground verified work matching the target track's vocabulary while keeping total line count within the 1-page budget.
5. **Typography and ATS cleanliness**: preserve `\hyphenpenalty=10000`, `\exhyphenpenalty=10000`, `fontspec`/`hyperref` setup, and the vector background motif.

### 4. Build with Tectonic via Nix

Each worker compiles its own `.tex` file using the repository's pinned Tectonic toolchain (`flake.nix`):

```sh
nix develop --command tectonic tailored/<company>-<track>.tex
```

Tectonic writes `tailored/<company>-<track>.pdf` next to the `.tex` source.

### 5. Verify Every PDF Before Reporting Done

Run `scripts/verify_pdf.sh` against every generated PDF:

```sh
# If pdfinfo and pdftotext are installed on PATH:
bash .agents/skills/tailor-resume-swarm/scripts/verify_pdf.sh \
  tailored/<company>-<track>.pdf

# Inside a Nix environment without poppler-utils on PATH:
nix shell nixpkgs#poppler-utils --command \
  bash .agents/skills/tailor-resume-swarm/scripts/verify_pdf.sh \
  tailored/<company>-<track>.pdf
```

`scripts/verify_pdf.sh` fails unless all checks pass:

- Strictly **1 page** (`pdfinfo`).
- **US Letter** page size (`612 x 792 pts`).
- Clean **`pdftotext` extraction**: non-empty text, no replacement (`U+FFFD`) or broken `(cid:...)` glyphs, no soft hyphens (`U+00AD`), and no unintended line-end hyphenated word breaks.
- Base **`resume.tex` and `resume.pdf` are unmodified** in Git (both working tree and index).

If a variant spills onto 2 pages, tighten phrasing by 1 to 2 lines without dropping key truthful facts, rebuild with Tectonic, and re-run `scripts/verify_pdf.sh` until it passes.

### 6. Consolidate Track Outputs

Each worker reports back to the coordinator with:

- Output paths (`tailored/<company>-<track>.tex` and `.pdf`)
- Target Req IDs / track focus
- Concise summary of truthful edits made (metadata, skills ordering, project ordering, bullet phrasing)
- `verify_pdf.sh` pass output (page count, page size, character count, base-file clean status)
