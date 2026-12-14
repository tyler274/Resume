#!/usr/bin/env python3
"""Read-only public ATS job board query CLI (Python 3 stdlib only).

Supports public job listing endpoints for Workday CXS and Greenhouse
with polite retry/backoff on HTTP 429/503 responses.
"""

from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
from html import unescape
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
import time
from typing import Any
import urllib.error
import urllib.parse
import urllib.request


USER_AGENT = "ats-job-swarm/1.0 (+public-read-only-job-search)"
WORKDAY_HOST_RE = re.compile(
    r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?"
    r"(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)*"
    r"\.(?:myworkdayjobs|myworkdaysite)\.com$"
)
SAFE_SEGMENT_RE = re.compile(r"^[A-Za-z0-9._-]+$")
MAX_RETRY_AFTER_SECONDS = 60.0
WORKDAY_MAX_PAGE_SIZE = 20


class _HTMLTextExtractor(HTMLParser):
    """Converts HTML job descriptions into clean, readable plain text."""

    _BLOCK_TAGS = {
        "p",
        "div",
        "br",
        "li",
        "ul",
        "ol",
        "h1",
        "h2",
        "h3",
        "h4",
        "h5",
        "h6",
        "tr",
        "section",
    }

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._chunks: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        lower = tag.lower()
        if lower == "li":
            self._chunks.append("\n- ")
        elif lower in self._BLOCK_TAGS:
            self._chunks.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() in self._BLOCK_TAGS:
            self._chunks.append("\n")

    def handle_data(self, data: str) -> None:
        self._chunks.append(data)

    def get_text(self) -> str:
        raw = unescape("".join(self._chunks))
        lines = [re.sub(r"[ \t]+", " ", line).strip() for line in raw.splitlines()]
        compact: list[str] = []
        for line in lines:
            if line:
                compact.append(line)
            elif compact and compact[-1] != "":
                compact.append("")
        return "\n".join(compact).strip()


def html_to_text(markup: str | None) -> str:
    if not markup:
        return ""
    parser = _HTMLTextExtractor()
    parser.feed(markup)
    parser.close()
    return parser.get_text()


@dataclass
class JobPosting:
    provider: str
    req_id: str
    title: str
    location: str
    url: str
    department: str = ""
    posted_at: str = ""
    source_id: str = ""
    description: str = ""


class HTTPClient:
    """Polite HTTPS-only JSON client with Retry-After and exponential backoff."""

    def __init__(
        self,
        timeout: float = 20.0,
        max_retries: int = 4,
        delay: float = 0.25,
    ) -> None:
        self.timeout = timeout
        self.max_retries = max_retries
        self.delay = max(0.0, delay)
        self._request_count = 0

    def request_json(
        self,
        method: str,
        url: str,
        payload: dict[str, Any] | None = None,
    ) -> Any:
        parsed = urllib.parse.urlparse(url)
        if parsed.scheme != "https" or not parsed.netloc:
            raise ValueError(f"Only HTTPS URLs are permitted: {url!r}")

        if self._request_count > 0 and self.delay > 0:
            time.sleep(self.delay)
        self._request_count += 1

        headers = {
            "Accept": "application/json",
            "User-Agent": USER_AGENT,
        }
        body: bytes | None = None
        if payload is not None:
            body = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"

        attempt = 0
        while True:
            req = urllib.request.Request(url, data=body, headers=headers, method=method)
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    charset = resp.headers.get_content_charset() or "utf-8"
                    raw = resp.read().decode(charset, errors="replace")
                    return json.loads(raw)
            except urllib.error.HTTPError as exc:
                if exc.code in (429, 503) and attempt < self.max_retries:
                    wait = self._compute_backoff(exc, attempt)
                    print(
                        f"[ats] HTTP {exc.code} from {parsed.netloc}; retrying in {wait:.1f}s "
                        f"(attempt {attempt + 1}/{self.max_retries})",
                        file=sys.stderr,
                    )
                    time.sleep(wait)
                    attempt += 1
                    continue
                detail = ""
                try:
                    detail = exc.read().decode("utf-8", errors="replace")[:240].strip()
                except Exception:
                    detail = ""
                raise RuntimeError(
                    f"HTTP {exc.code} for {method} {url}" + (f": {detail}" if detail else "")
                ) from exc
            except urllib.error.URLError as exc:
                if attempt < self.max_retries:
                    wait = min(MAX_RETRY_AFTER_SECONDS, 2.0 * (2**attempt))
                    print(
                        f"[ats] Network error ({exc.reason}); retrying in {wait:.1f}s "
                        f"(attempt {attempt + 1}/{self.max_retries})",
                        file=sys.stderr,
                    )
                    time.sleep(wait)
                    attempt += 1
                    continue
                raise RuntimeError(f"Network error for {method} {url}: {exc.reason}") from exc

    @staticmethod
    def _compute_backoff(exc: urllib.error.HTTPError, attempt: int) -> float:
        retry_after = exc.headers.get("Retry-After") if exc.headers else None
        if retry_after:
            try:
                parsed = float(retry_after.strip())
                if parsed > 0:
                    return min(MAX_RETRY_AFTER_SECONDS, parsed)
            except ValueError:
                pass
        return min(MAX_RETRY_AFTER_SECONDS, 2.0 * (2**attempt))


def validate_segment(value: str, label: str) -> str:
    cleaned = value.strip()
    if not cleaned or not SAFE_SEGMENT_RE.match(cleaned):
        raise ValueError(
            f"Invalid {label} {value!r}: must contain only letters, digits, '.', '_', or '-'."
        )
    return cleaned


def validate_workday_host(host: str) -> str:
    cleaned = host.strip().lower()
    if not WORKDAY_HOST_RE.match(cleaned):
        raise ValueError(
            f"Invalid Workday host {host!r}: expected '<tenant>.wd<N>.myworkdayjobs.com' "
            "or '*.myworkdaysite.com'."
        )
    return cleaned


def matches_filters(
    job: JobPosting,
    query: str,
    locations: list[str],
    excluded_reqs: set[str],
    extra_searchable: str = "",
) -> bool:
    req_norm = job.req_id.strip().lower()
    src_norm = job.source_id.strip().lower()
    if (req_norm and req_norm in excluded_reqs) or (src_norm and src_norm in excluded_reqs):
        return False

    if locations:
        loc_lower = job.location.lower()
        if not any(loc.lower() in loc_lower for loc in locations):
            return False

    if query:
        haystack = " ".join(
            [job.title, job.department, job.location, job.req_id, extra_searchable]
        ).lower()
        tokens = [tok for tok in re.split(r"\s+", query.strip().lower()) if tok]
        if not all(tok in haystack for tok in tokens):
            return False

    return True


def parse_facets(raw_facets: list[str]) -> dict[str, list[str]]:
    facets: dict[str, list[str]] = {}
    for item in raw_facets:
        if "=" not in item:
            raise ValueError(f"Invalid --facet {item!r}: expected KEY=VALUE.")
        key, value = item.split("=", 1)
        key = key.strip()
        value = value.strip()
        if not key or not value:
            raise ValueError(f"Invalid --facet {item!r}: key and value must be non-empty.")
        facets.setdefault(key, []).append(value)
    return facets


def query_workday(
    client: HTTPClient,
    host: str,
    tenant: str,
    site: str,
    query: str,
    locations: list[str],
    excluded_reqs: set[str],
    limit: int,
    detail: bool,
    facets: dict[str, list[str]],
) -> list[JobPosting]:
    host = validate_workday_host(host)
    tenant = validate_segment(tenant, "tenant")
    site = validate_segment(site, "site")

    jobs_url = f"https://{host}/wday/cxs/{tenant}/{site}/jobs"
    results: list[JobPosting] = []
    offset = 0
    total: int | None = None
    max_scan = max(limit * 8, 200)

    while len(results) < limit and offset < max_scan:
        if total is not None and offset >= total:
            break
        payload = {
            "appliedFacets": facets,
            "limit": WORKDAY_MAX_PAGE_SIZE,
            "offset": offset,
            "searchText": query,
        }
        data = client.request_json("POST", jobs_url, payload=payload)
        if total is None:
            total = int(data.get("total", 0))
        postings = data.get("jobPostings") or []
        if not postings:
            break

        for item in postings:
            external_path = str(item.get("externalPath") or "").strip()
            bullet_fields = item.get("bulletFields") or []
            req_id = str(bullet_fields[0]).strip() if bullet_fields else ""
            if not req_id and external_path:
                req_id = external_path.rstrip("/").split("_")[-1]
            full_url = f"https://{host}/{site}{external_path}" if external_path else f"https://{host}/{site}"
            job = JobPosting(
                provider="workday",
                req_id=req_id,
                title=str(item.get("title") or "").strip(),
                location=str(item.get("locationsText") or "").strip(),
                url=full_url,
                posted_at=str(item.get("postedOn") or "").strip(),
                source_id=external_path,
            )
            # Server-side searchText already filters Workday results; apply location & exclusion checks.
            if not matches_filters(job, "", locations, excluded_reqs):
                continue

            if detail and external_path:
                slug = external_path.lstrip("/")
                if slug.startswith("job/"):
                    slug = slug[4:]
                detail_url = f"https://{host}/wday/cxs/{tenant}/{site}/job/{urllib.parse.quote(slug, safe='/')}"
                detail_data = client.request_json("GET", detail_url)
                info = detail_data.get("jobPostingInfo") or {}
                if info.get("jobReqId"):
                    job.req_id = str(info["jobReqId"]).strip()
                    if job.req_id.lower() in excluded_reqs:
                        continue
                if info.get("location"):
                    job.location = str(info["location"]).strip()
                if info.get("externalUrl"):
                    job.url = str(info["externalUrl"]).strip()
                if info.get("startDate"):
                    job.posted_at = str(info["startDate"]).strip()
                job.description = html_to_text(info.get("jobDescription"))

            results.append(job)
            if len(results) >= limit:
                break

        offset += len(postings)
        if len(postings) < WORKDAY_MAX_PAGE_SIZE:
            break

    return results


def query_greenhouse(
    client: HTTPClient,
    slug: str,
    query: str,
    locations: list[str],
    excluded_reqs: set[str],
    limit: int,
    detail: bool,
) -> list[JobPosting]:
    slug = validate_segment(slug, "slug")
    url = f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true"
    data = client.request_json("GET", url)
    results: list[JobPosting] = []

    for item in data.get("jobs") or []:
        job_id = str(item.get("id") or "").strip()
        req_id = str(item.get("requisition_id") or job_id).strip()
        loc_obj = item.get("location") or {}
        location = str(loc_obj.get("name") or "").strip() if isinstance(loc_obj, dict) else ""
        departments = [
            str(d.get("name")).strip()
            for d in (item.get("departments") or [])
            if isinstance(d, dict) and d.get("name")
        ]
        description_text = html_to_text(item.get("content")) if detail else ""
        job = JobPosting(
            provider="greenhouse",
            req_id=req_id,
            title=str(item.get("title") or "").strip(),
            location=location,
            url=str(item.get("absolute_url") or "").strip(),
            department=", ".join(departments),
            posted_at=str(item.get("updated_at") or "").strip(),
            source_id=job_id,
            description=description_text,
        )
        searchable = html_to_text(item.get("content")) if query and not detail else description_text
        if matches_filters(job, query, locations, excluded_reqs, extra_searchable=searchable):
            results.append(job)
            if len(results) >= limit:
                break
    return results


def load_exclusions(raw_reqs: list[str], exclude_file: str | None) -> set[str]:
    excluded: set[str] = set()
    for item in raw_reqs:
        for token in re.split(r"[\s,]+", item.strip()):
            if token:
                excluded.add(token.lower())
    if exclude_file:
        text = Path(exclude_file).read_text(encoding="utf-8")
        for line in text.splitlines():
            clean = line.split("#", 1)[0].strip()
            for token in re.split(r"[\s,]+", clean):
                if token:
                    excluded.add(token.lower())
    return excluded


def format_table(jobs: list[JobPosting], include_detail: bool) -> str:
    if not jobs:
        return "No matching job postings found."
    lines = [
        "| # | Req ID | Title | Location | Department | Posted | URL |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for idx, job in enumerate(jobs, start=1):
        cells = [
            str(idx),
            job.req_id,
            job.title,
            job.location,
            job.department,
            job.posted_at,
            job.url,
        ]
        escaped = [c.replace("|", "\\|").replace("\n", " ").strip() for c in cells]
        lines.append("| " + " | ".join(escaped) + " |")

    if include_detail:
        lines.append("")
        for idx, job in enumerate(jobs, start=1):
            lines.append(f"### {idx}. {job.title} ({job.req_id})")
            lines.append(f"- Location: {job.location or 'Unspecified'}")
            lines.append(f"- URL: {job.url}")
            if job.description:
                lines.append("")
                lines.append(job.description)
            lines.append("")

    return "\n".join(lines).rstrip()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Query public, read-only Workday CXS and Greenhouse ATS job boards."
    )
    parser.add_argument(
        "--provider",
        required=True,
        choices=["workday", "greenhouse"],
        help="ATS provider to query.",
    )
    parser.add_argument(
        "--slug",
        default="",
        help="Greenhouse board slug (required for greenhouse).",
    )
    parser.add_argument(
        "--host",
        default="",
        help="Workday host, e.g. 'company.wd5.myworkdayjobs.com' (required for workday).",
    )
    parser.add_argument(
        "--tenant",
        default="",
        help="Workday tenant segment in /wday/cxs/<tenant>/<site>/jobs (required for workday).",
    )
    parser.add_argument(
        "--site",
        default="",
        help="Workday career site segment in /wday/cxs/<tenant>/<site>/jobs (required for workday).",
    )
    parser.add_argument(
        "--facet",
        action="append",
        default=[],
        help="Repeatable Workday appliedFacets entry in KEY=VALUE form.",
    )
    parser.add_argument(
        "--query",
        default="",
        help="Keyword or phrase to search for.",
    )
    parser.add_argument(
        "--location",
        action="append",
        default=[],
        help="Repeatable case-insensitive location substring filter (OR semantics).",
    )
    parser.add_argument(
        "--exclude-req",
        action="append",
        default=[],
        help="Repeatable (or comma-separated) Req IDs to exclude.",
    )
    parser.add_argument(
        "--exclude-file",
        default=None,
        help="Path to a text file of Req IDs to exclude (newline or comma separated; '#' comments ignored).",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=25,
        help="Maximum number of matching postings to return (default: 25).",
    )
    parser.add_argument(
        "--detail",
        action="store_true",
        help="Include full plain-text job descriptions (fetches per-job detail on Workday).",
    )
    parser.add_argument(
        "--format",
        choices=["table", "json"],
        default="table",
        help="Output format (default: table).",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=20.0,
        help="Per-request HTTP timeout in seconds (default: 20).",
    )
    parser.add_argument(
        "--max-retries",
        type=int,
        default=4,
        help="Maximum retries on HTTP 429/503 or transient network errors (default: 4).",
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=0.25,
        help="Polite delay in seconds between consecutive API calls (default: 0.25).",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.limit < 1:
        parser.error("--limit must be at least 1.")

    excluded = load_exclusions(args.exclude_req, args.exclude_file)
    client = HTTPClient(
        timeout=args.timeout,
        max_retries=args.max_retries,
        delay=args.delay,
    )

    try:
        if args.provider == "workday":
            if not (args.host and args.tenant and args.site):
                parser.error("--provider workday requires --host, --tenant, and --site.")
            facets = parse_facets(args.facet)
            jobs = query_workday(
                client=client,
                host=args.host,
                tenant=args.tenant,
                site=args.site,
                query=args.query,
                locations=args.location,
                excluded_reqs=excluded,
                limit=args.limit,
                detail=args.detail,
                facets=facets,
            )
        else:
            if not args.slug:
                parser.error("--provider greenhouse requires --slug.")
            jobs = query_greenhouse(
                client, args.slug, args.query, args.location, excluded, args.limit, args.detail
            )
    except (ValueError, RuntimeError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    if args.format == "json":
        print(json.dumps([asdict(j) for j in jobs], indent=2, ensure_ascii=False))
    else:
        print(format_table(jobs, include_detail=args.detail))
    return 0


if __name__ == "__main__":
    sys.exit(main())
