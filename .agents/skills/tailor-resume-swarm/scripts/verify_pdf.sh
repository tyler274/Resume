#!/usr/bin/env bash
# Verify tailored resume PDFs:
#   - Strictly 1 page (US Letter: 612 x 792 pts)
#   - Clean pdftotext extraction (non-empty, no replacement/broken CID glyphs, no line-end hyphenation)
#   - Base resume.tex and resume.pdf remain unmodified in Git
set -euo pipefail

usage() {
  cat <<'EOF'
Usage: verify_pdf.sh [--skip-git-check] <file.pdf> [file2.pdf ...]

Checks each PDF for:
  1. Exactly 1 page (pdfinfo)
  2. US Letter dimensions: 612 x 792 pts (pdfinfo)
  3. Clean pdftotext extraction (non-empty, no U+FFFD/(cid:...) glyphs, no line-end hyphen breaks)
  4. Base resume.tex and resume.pdf unmodified in git (unless --skip-git-check is passed)
EOF
}

skip_git_check=0
pdfs=()
while (($# > 0)); do
  case "$1" in
    -h|--help)
      usage
      exit 0
      ;;
    --skip-git-check)
      skip_git_check=1
      shift
      ;;
    --)
      shift
      while (($# > 0)); do
        pdfs+=("$1")
        shift
      done
      ;;
    -*)
      printf 'Error: unknown option: %s\n' "$1" >&2
      usage >&2
      exit 2
      ;;
    *)
      pdfs+=("$1")
      shift
      ;;
  esac
done

if ((${#pdfs[@]} == 0)); then
  printf 'Error: at least one PDF path is required.\n' >&2
  usage >&2
  exit 2
fi

for tool in pdfinfo pdftotext; do
  if ! command -v "$tool" >/dev/null 2>&1; then
    printf 'Error: required tool %q not found on PATH.\n' "$tool" >&2
    printf 'Hint: install poppler-utils or run under: nix shell nixpkgs#poppler-utils --command bash %s ...\n' "$0" >&2
    exit 2
  fi
done

failures=0

if ((skip_git_check == 0)) && command -v git >/dev/null 2>&1; then
  repo_root=$(git rev-parse --show-toplevel 2>/dev/null || true)
  if [[ -n "$repo_root" ]]; then
    for base_file in resume.tex resume.pdf; do
      if [[ -e "$repo_root/$base_file" ]]; then
        if ! git -C "$repo_root" diff --quiet -- "$base_file"; then
          printf 'FAIL [git]: base %s has unstaged modifications.\n' "$base_file" >&2
          failures=$((failures + 1))
        fi
        if ! git -C "$repo_root" diff --cached --quiet -- "$base_file"; then
          printf 'FAIL [git]: base %s has staged modifications.\n' "$base_file" >&2
          failures=$((failures + 1))
        fi
      fi
    done
    if ((failures == 0)); then
      printf 'OK   [git]: base resume.tex and resume.pdf are unmodified.\n'
    fi
  fi
fi

for pdf in "${pdfs[@]}"; do
  file_fail=0
  if [[ ! -f "$pdf" || ! -r "$pdf" ]]; then
    printf 'FAIL [%s]: file does not exist or is not readable.\n' "$pdf" >&2
    failures=$((failures + 1))
    continue
  fi
  if [[ ! -s "$pdf" ]]; then
    printf 'FAIL [%s]: file is empty.\n' "$pdf" >&2
    failures=$((failures + 1))
    continue
  fi

  info=$(pdfinfo "$pdf" 2>&1) || {
    printf 'FAIL [%s]: pdfinfo failed:\n%s\n' "$pdf" "$info" >&2
    failures=$((failures + 1))
    continue
  }

  pages=$(printf '%s\n' "$info" | awk -F: '/^Pages:/ {gsub(/^[ \t]+|[ \t]+$/, "", $2); print $2; exit}')
  if [[ "$pages" != "1" ]]; then
    printf 'FAIL [%s]: expected 1 page, found %q.\n' "$pdf" "${pages:-unknown}" >&2
    file_fail=1
  fi

  page_size=$(printf '%s\n' "$info" | awk -F: '/^Page size:/ {gsub(/^[ \t]+|[ \t]+$/, "", $2); print $2; exit}')
  if [[ "$page_size" != *"612 x 792 pts"* ]]; then
    printf 'FAIL [%s]: expected US Letter (612 x 792 pts), found %q.\n' "$pdf" "${page_size:-unknown}" >&2
    file_fail=1
  fi

  extracted=$(pdftotext "$pdf" - 2>&1) || {
    printf 'FAIL [%s]: pdftotext failed:\n%s\n' "$pdf" "$extracted" >&2
    failures=$((failures + 1))
    continue
  }

  trimmed=$(printf '%s' "$extracted" | tr -d '[:space:]')
  char_count=${#extracted}
  if ((${#trimmed} < 200)); then
    printf 'FAIL [%s]: extracted text too short (%d non-whitespace chars); text layer may be missing.\n' "$pdf" "${#trimmed}" >&2
    file_fail=1
  fi

  if printf '%s\n' "$extracted" | grep -q $'\xef\xbf\xbd'; then
    printf 'FAIL [%s]: extracted text contains Unicode replacement glyph (U+FFFD).\n' "$pdf" >&2
    file_fail=1
  fi

  if printf '%s\n' "$extracted" | grep -Eq '\(cid:[0-9]+\)'; then
    printf 'FAIL [%s]: extracted text contains unresolved (cid:...) glyph markers.\n' "$pdf" >&2
    file_fail=1
  fi

  if printf '%s\n' "$extracted" | grep -q $'\xc2\xad'; then
    printf 'FAIL [%s]: extracted text contains soft hyphens (U+00AD).\n' "$pdf" >&2
    file_fail=1
  fi

  hyphen_lines=$(printf '%s\n' "$extracted" | grep -nE '[a-z]-$' || true)
  if [[ -n "$hyphen_lines" ]]; then
    printf 'FAIL [%s]: detected line-end hyphenated word breaks:\n%s\n' "$pdf" "$hyphen_lines" >&2
    file_fail=1
  fi

  if ((file_fail == 0)); then
    printf 'PASS [%s]: 1 page, US Letter (%s), %d chars extracted, clean text layer.\n' "$pdf" "$page_size" "$char_count"
  else
    failures=$((failures + 1))
  fi
done

if ((failures > 0)); then
  printf 'Summary: %d check(s) failed.\n' "$failures" >&2
  exit 1
fi

printf 'Summary: all checks passed (%d PDF(s) verified).\n' "${#pdfs[@]}"
