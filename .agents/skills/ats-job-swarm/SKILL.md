---
name: ats-job-swarm
description: Orchestrates parallel /swarm job-board discovery across Workday CXS and Greenhouse public ATS APIs, filtering out already-applied Req IDs and ranking verified openings by role track.
allowed-tools:
  - Read
  - Bash
  - WebFetch
---

# ATS Job Swarm

Use this skill to search a target company's public Workday CXS or Greenhouse job board across multiple role tracks in parallel using `/swarm`, inspect full job descriptions (JDs), and produce a single deduplicated, ranked shortlist ready for resume tailoring and application drafting. Browser application drafting for additional platforms (including Lever, Ashby, and SmartRecruiters) is documented in `ats-apply-browser`.

## Workflow

### 1. Gather Scope and Exclusions

Collect these inputs before spawning search workers:

- **Target company and ATS coordinates**: provider (`workday` or `greenhouse`) and board identifier (`--host`, `--tenant`, `--site` for Workday; `--slug` for Greenhouse). See [references/ats-endpoints.md](references/ats-endpoints.md) for discovering coordinates from a public career URL.
- **Exclusion list**: active, inactive, withdrawn, declined, or closed (employer filled or removed the posting) Req IDs already harvested from Candidate Home (see `ats-apply-browser`) or prior runs. Save them to a file or pass them via `--exclude-req`.
- **Eligibility filters**: approved locations (for example, specific US cities or US-Remote), target seniority or years-of-experience (YoE) range, and work-mode preferences.
- **Role tracks**: 2 to 5 disjoint technical tracks that match the candidate's real background (for example: `gpu-cuda`, `ai-agents`, `cloud-infra`, `bio-physical`, `fullstack-systems`).

### 2. Partition the Board Across `/swarm` Workers

Spawn one worker per role track with a disjoint set of query keywords so workers do not duplicate work. Each worker's brief should specify:

- Its assigned track name and 2 to 5 search queries.
- The exact ATS CLI coordinates and exclusion list.
- Approved location filters and YoE bounds.
- Expected output format: shortlist of top candidates (typically 3 to 6 per track) with exact Req ID, direct apply URL, location, stated YoE/level, extracted JD keywords, and fit caveats.

### 3. Query Public Read-Only Endpoints

Workers run `scripts/query_ats.py` (Python 3 standard library only) against public, read-only ATS endpoints. From the skill directory (or with the path to `scripts/query_ats.py`) inside this repository's Nix dev shell:

```sh
# Workday CXS search (table output)
nix develop --command python3 scripts/query_ats.py \
  --provider workday \
  --host nvidia.wd5.myworkdayjobs.com \
  --tenant nvidia \
  --site NVIDIAExternalCareerSite \
  --query "CUDA" \
  --location "Santa Clara" \
  --location "Remote" \
  --exclude-req JR1990001 \
  --limit 25

# Greenhouse search with full job descriptions (JSON output)
nix develop --command python3 scripts/query_ats.py \
  --provider greenhouse \
  --slug examplecorp \
  --query "Systems Engineer" \
  --location "United States" \
  --detail \
  --limit 10 \
  --format json
```

Supported public read-only providers:

- `workday`: `POST https://<host>/wday/cxs/<tenant>/<site>/jobs` and `GET .../job/<slug>`
- `greenhouse`: `GET https://boards-api.greenhouse.io/v1/boards/<slug>/jobs?content=true`

Pass `--exclude-file <path>` when excluding many Req IDs (one per line or comma-separated). Use `--detail` only after narrowing with `--query` and `--location` so request volume stays polite.

### 4. Inspect Full JDs and Filter Rigorously

For every promising match, inspect the full job description (`--detail`) and verify:

1. **Exact Req ID**: confirm it is not in the exclusion list.
2. **Location eligibility**: verify country and state explicitly (distinguish US-only roles from EMEA/APAC listings that also contain the word `Remote`).
3. **Level and YoE alignment**: compare minimum and preferred YoE against the candidate's actual resume timeline; note stretch roles clearly as caveats rather than hiding them.
4. **Hard requirements**: flag security clearances, required PhDs, mandatory onsite relocation, or specialized domain licenses.
5. **Tailoring keywords**: extract exact technical terms from the JD that truthfully overlap with the candidate's real background.

### 5. Consolidate the Ranked Table

The coordinator merges all track reports, removes duplicate Req IDs (keeping the strongest track assignment), and delivers a single ranked table:

| Rank | Track | Role Title | Req ID | Location | Level / YoE | Direct URL | Key JD Keywords (Truthful Overlap) | Fit & Caveats |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |

Include a short summary below the table noting:

- Total postings scanned per track and count excluded by Req ID or location.
- Recommended application batch order (respecting any employer cap on concurrent active applications).
- Suggested `tailored/<company>-<track>.tex` resume tracks to hand off to `tailor-resume-swarm`.

## Operating Boundaries

- Query only public, unauthenticated read-only Workday CXS and Greenhouse job board endpoints.
- Honor HTTP 429 / 503 responses using `scripts/query_ats.py`'s built-in `Retry-After` and exponential backoff; do not flood endpoints with unbounded concurrency.
- If a board requires login or human verification, stop and coordinate with the user rather than attempting workarounds.
