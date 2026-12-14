---
name: ats-apply-browser
description: Guides safe browser-subagent job application drafting across Workday, Greenhouse, Lever, Ashby, and SmartRecruiters with Candidate Home deduplication, per-turn upload staging, strict no-guessing pauses, and mandatory stops before Submit.
---

# ATS Apply Browser Playbook

Use this skill when driving a browser subagent to prepare one or more job applications across Workday, Greenhouse, Lever, Ashby, or SmartRecruiters. It enforces human-in-the-loop checkpoints for authentication, personal disclosures, and final submission.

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

### 3. Stage Tailored PDFs Before Every Upload Turn

Browser sandboxes clear the uploads folder when a browser turn ends. Follow this rule on **every** turn that uploads a resume:

1. Copy the chosen tailored PDF from `tailored/<company>-<track>.pdf` into:
   `<Artifact Directory>/browser_sandbox/uploads/<Clean_Recruiter_Filename>.pdf`
   (for example, `FirstName_LastName_Resume_GPU_Systems.pdf`).
2. Verify the staged file exists and matches the intended track before invoking the browser subagent.
3. Re-stage the file before each subsequent upload turn; never assume a file staged in an earlier turn is still present.
4. Stage only the single intended PDF for that application—never copy unrelated files or credentials into `uploads/`.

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

### 6. Strict Submission Gate

- Advance the application through validation until reaching the final **Review** screen (or final pre-submit state on single-page forms).
- Confirm on screen:
  1. Target Role Title and exact Req ID
  2. Attached Resume filename matches the intended tailored track (and no stale duplicate resume remains attached)
  3. All required sections show green/complete without validation errors
- **Stop on the Review screen and NEVER click Submit** unless the user explicitly opted into auto-submit for those exact Req IDs in the current session.
- Return a concise summary table to the user (Req ID, Role Title, Attached Resume Filename, Draft/Tab Status, and any pending questions) so the user can review and submit directly.
