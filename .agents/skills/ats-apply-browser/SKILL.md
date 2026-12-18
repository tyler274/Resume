---
name: ats-apply-browser
description: Guides safe browser-subagent job application drafting and high-velocity batching across Workday, Greenhouse, Ashby, Lever, SmartRecruiters, Rippling, iCIMS, Oracle Cloud, and Indeed with single-origin batching, per-turn upload staging, 8-char email code fast-path, strict no-guessing pauses, bot-check safety, and post-batch tracker/HuntOS sync.
---

# ATS Apply Browser Playbook

Use this skill when driving a browser subagent to draft or submit job applications across Workday, Greenhouse, Ashby, Lever, SmartRecruiters, Rippling, iCIMS, Oracle Cloud, and Indeed. It enforces human-in-the-loop checkpoints for authentication, personal disclosures, anti-bot gates, and final submission.

## Workflow

### 1. Open Candidate Home First and Respect Auth Gates

Before opening any individual application form:

1. Navigate to the company's Candidate Home or ATS portal first (for example, the Workday `Sign In` / `Candidate Home` page or SmartRecruiters candidate portal).
2. **Pause immediately** if the site presents a login screen, SSO redirect, MFA prompt, email verification code, or any CAPTCHA / human-verification challenge.
3. Ask the user to complete sign-in or verification directly in the visible browser window, then wait for confirmation before resuming.

### 2. Harvest Existing Applications to Prevent Duplicates

Once signed into Candidate Home (where the ATS provides one):

1. Inspect both **Active** and **Inactive / Declined / Withdrawn** application tabs.
2. Record every visible Req ID and role title.
3. Pass the full exclusion list to `ats-job-swarm` (`--exclude-req` or `--exclude-file`) before finalizing which roles to draft so you never open a duplicate application or exceed an employer's rolling application cap.

### 3. Single-Origin Batching & Per-Turn Upload Staging

Browser sandboxes clear `uploads/` on cross-domain navigation and when a browser turn ends:

1. **Single-origin batches:** Group parallel tabs on a single origin (e.g., `job-boards.greenhouse.io` or `jobs.ashbyhq.com`) and do **not** click external auth/Dropbox/Drive triggers during a batch so `uploads/` is never wiped mid-run.
2. Copy the chosen tailored PDF(s) from `tailored/` into:
   `<Artifact Directory>/browser_sandbox/uploads/<Clean_Recruiter_Filename>.pdf`
3. Verify the staged file(s) exist before invoking the browser subagent, attach directly via `<input type="file">` (`setInputFiles`), and re-stage before every subsequent upload turn.
4. Keep **Password Manager Hygiene** (`bw` / `op`): for Workday/iCIMS/portal logins, have the user authenticate and unlock Bitwarden (`bw`) or 1Password (`op`) in their own terminal—never paste master passwords in chat or log plaintext secrets.

### 4. Fill Forms Using Platform Reuse and Confirmed Standards

Consult [references/platform-playbooks.md](references/platform-playbooks.md) for ATS-specific behavior:

- **Workday**:
  - Prefer **"Use My Last Application"** whenever available so verified contact info, work history, education, and previously confirmed voluntary disclosures carry over intact.
  - On the **My Experience / Resume** step, **delete the carried-over Resume/CV attachment first**, then upload the newly staged track-specific PDF so only one clean resume is attached.
  - Ask the user once per batch for reusable standard answers (for example, `"How Did You Hear About Us?"`, referral name if any, or earliest start date) and apply those confirmed answers consistently across the batch.
- **Greenhouse / Lever / Ashby / SmartRecruiters**:
  - Verify any auto-parsed fields (name, email, links, employment dates) immediately after resume upload so parser quirks do not corrupt contact info or dates.

### 5. Strict No-Guessing Policy

**Stop and ask the user** before answering any blank required field covering:

- Personal details not already verified on the resume or carried over by the portal
- Work authorization, visa status, or current/future sponsorship
- Relocation willingness, preferred office location, or hybrid/onsite commitments
- Compensation, salary expectations, or equity targets
- Security clearance, export control, or conflict-of-interest / former-employer disclosures
- EEO, veteran status, disability self-identification, or custom long-form essay questions

Never guess, fabricate, or silently choose a default option for an unanswered required field.

### 6. Strict Submission, Verification Code, Bot-Check & Cleanup Gates

- Advance the application through validation until reaching the final **Review** screen (or final pre-submit state on single-page forms).
- Confirm on screen:
  1. Target Role Title and exact Req ID
  2. Attached Resume filename matches the intended tailored track (and no stale duplicate resume remains attached)
  3. All required sections show green/complete without validation errors
- **Stop on the Review screen and NEVER click Submit** unless the user explicitly opted into auto-submit for those exact Req IDs in the current session.
- **8-Character Greenhouse Email Security Code Fast-Path:** When a Greenhouse tab returns an HTTP 428 verification-code prompt, keep that tab open, immediately retrieve the latest 8-character code via read-only Gmail CLI before the ~10-minute expiration window closes, enter it, and verify the `/confirmation` screen (`Thank you for applying`).
- **Strict Bot-Check Refusal:** Never attempt to solve, click through, wait out, or bypass any CAPTCHA, hCaptcha, reCAPTCHA, Cloudflare Turnstile, or anti-bot gate—mark `CAPTCHA_BLOCKED` and hand off directly to the user.
- **Close Tabs As You Finish:** Close every confirmed (and recorded `NEEDS_INPUT`) browser tab immediately upon finishing it so zero orphaned ATS tabs accumulate across batches.
- **Closed or Filled Postings:** When a posting says it has been filled, is no longer accepting applications, or returns "job not found" / 404, record the row as `closed` (keep `submittedVia: pending` unless it was already submitted) and quote the page message in `notes`. Never record these as `declined`; `declined` means the employer rejected the candidate, and `closed` rows are excluded from submission and decline counts.
- **Post-Batch Tracker & HuntOS Sync:** Immediately log confirmed outcomes and `action_needed` questions into the tracker JSON, push to git, and run:
  ```sh
  hunt import /path/to/applications.json --db ~/.hunt-os/hunt.db
  hunt watchlist sync --db ~/.hunt-os/hunt.db
  ```
- Return a concise summary table to the user (Company, Req ID, Role Title, Attached Resume Filename, Status, and any pending questions).
- **Record Repeatable Manual Work in Linear:** When you do a step by hand that HuntOS could own (an email code relay, a helper script, a hand-written SQL row, arithmetic, a platform quirk), add a comment to the matching issue in the HuntOS Linear project (team Curie), or open a new issue following the `hunt-os-linear-ticket-writing` skill. Search existing issues first. Never include personal contact details, credentials or verification codes.
