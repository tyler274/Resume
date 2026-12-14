# Public ATS Endpoints Reference

This reference documents how to discover public read-only Workday CXS and Greenhouse coordinates from a company's career page URL and avoid common filtering mistakes.

## Discovering ATS Coordinates

| Provider | Typical Career URL Pattern | CLI Coordinates | Public Read-Only API |
| --- | --- | --- | --- |
| **Workday** | `https://<tenant>.wd<N>.myworkdayjobs.com/en-US/<site>` or `https://<tenant>.wd<N>.myworkdaysite.com/recruiting/<tenant>/<site>` | `--host <host> --tenant <tenant> --site <site>` | `POST https://<host>/wday/cxs/<tenant>/<site>/jobs` and `GET .../job/<slug>` |
| **Greenhouse** | `https://boards.greenhouse.io/<slug>` or `https://job-boards.greenhouse.io/<slug>` | `--slug <slug>` | `GET https://boards-api.greenhouse.io/v1/boards/<slug>/jobs?content=true` |

When a company embeds a job board on its own domain (for example, `careers.example.com`), inspect any single job's "Apply" link or the page's iframe target to find the underlying Workday host or Greenhouse board slug.

## Platform Notes

### Workday CXS

- **Pagination cap**: Workday's CXS `/jobs` endpoint typically caps `limit` at `20` per page and advances via `offset` (`0`, `20`, `40`, ...). `query_ats.py` paginates automatically up to `--limit`.
- **`appliedFacets`**: The `/jobs` response includes a `facets` array listing opaque facet parameter names and IDs (such as `locationCountry`, `locations`, or `jobFamilyGroup`). Pass known facet pairs with `--facet KEY=VALUE` to narrow large boards server-side.
- **Req IDs**: `bulletFields[0]` in list responses usually holds the requisition ID (for example `JR1991234` or `R-12345`). Detail responses confirm it under `jobPostingInfo.jobReqId`.
- **Detail path**: Each posting's `externalPath` (for example `/job/US-CA-Santa-Clara/Senior-Engineer_JR1991234`) maps to `GET /wday/cxs/<tenant>/<site>/job/<slug-without-leading-job-prefix>`.
- **Multiple locations**: List items sometimes display `"2 Locations"` in `locationsText`. Always fetch `--detail` before rejecting or shortlisting a multi-location posting so you see the exact city/state list.

### Greenhouse

- A single `GET /jobs?content=true` call returns all active postings with HTML descriptions.
- `requisition_id` may be empty on some boards; `query_ats.py` falls back to the numeric `id` in that case.

## Common Pitfalls

### US vs Non-US Location Filtering

- Never filter solely on `--location "Remote"`. Many global boards list `"Remote, Germany"` or `"Remote - India"`. Combine specific US states/cities (`--location "Santa Clara" --location "New York" --location "US,"`) and confirm country eligibility in `--detail`.
- Watch for state abbreviations vs full names (`CA` vs `California`, `NY` vs `New York`, `US` vs `United States`).

### Years-of-Experience (YoE) Normalization

- Separate **Minimum / Basic Qualifications** from **Preferred / Nice-to-Have** bullets.
- Count only truthful, verifiable experience (full-time roles, founding engineering roles, and relevant research/internships where the employer counts them). Do not inflate dates or durations to meet a senior/staff threshold; note any YoE gap transparently in the consolidated table's `Fit & Caveats` column.

### Polite Querying

- Narrow searches with `--query` and `--location` before enabling `--detail` on Workday (which makes one extra request per matched job).
- Keep `--delay` at `0.25s` or higher when multiple `/swarm` workers query the same ATS host concurrently.
