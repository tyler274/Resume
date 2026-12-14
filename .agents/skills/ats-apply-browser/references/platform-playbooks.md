# ATS Platform Playbooks

Platform-specific notes for drafting job applications safely with a browser subagent.

## Workday (`*.myworkdayjobs.com`, `*.myworkdaysite.com`)

- **Candidate Home deduplication**: Open `Candidate Home` first and check both **Active** and **Inactive** tables. Workday blocks duplicate applications to the same Req ID and many employers enforce a rolling cap on concurrent active applications (commonly 3 to 5 per 60–90 days).
- **Preferred entry button**: Choose **"Use My Last Application"** over `"Autofill with Resume"` when a prior application exists. It preserves verified contact details, education, work history, and previously confirmed disclosures while avoiding PDF parser re-scrambling.
- **Resume swap**: On the **My Experience** page, Workday retains the previous application's resume in the `Resume/CV` list. Click the trash/delete icon on the old file **before** uploading the newly staged tailored PDF; otherwise both files remain attached.
- **Draft persistence**: Workday saves server-side drafts step by step (`Save and Continue`), so drafts remain accessible under Candidate Home (`Draft` status) even after closing a tab.
- **Session timeouts**: Idle Workday sessions typically expire after 20 to 30 minutes. If redirected to sign-in, pause and hand off to the user.
- **Review step**: Advance to the final `Review` step, confirm all sections and the single attached resume filename, and stop before clicking `Submit`.

## Greenhouse (`boards.greenhouse.io`, `job-boards.greenhouse.io`)

- **Draft persistence**: Greenhouse forms are single-page and generally do **not** save server-side drafts. Keep the browser tab open until the user reviews and submits.
- **Resume upload**: Locate the `Resume/CV` `Attach` button or `<input type="file">`. Confirm the displayed filename matches the staged tailored PDF and ensure no secondary file is uploaded into `Cover Letter` by mistake.
- **Auto-fill verification**: Check parsed phone, LinkedIn/GitHub URLs, and location autocomplete dropdowns (Greenhouse location fields often require selecting a suggestion from the dropdown list).
- **Screening & verification**: Pause on custom required questions (sponsorship, relocation, compensation, essays). Note that many Greenhouse boards trigger a 6-character email security code right at submission—let the user complete submission directly.

## Lever (`jobs.lever.co`)

- **Draft persistence**: Single-page form with no server-side draft storage; keep the tab open for user review.
- **Resume upload & auto-parse**: Uploading a PDF triggers Lever's resume parser, which may overwrite `Full name`, `Email`, `Phone`, `Current company`, and `Links`. Always inspect and correct every top-level field after upload.
- **Human verification**: Many Lever postings include an anti-bot verification widget above `Submit application`. Stop cleanly above submission and let the user finish verification and submit.

## Ashby (`jobs.ashbyhq.com`)

- **Draft persistence**: Single-page SPA form without account-backed drafts; keep the tab open until the user reviews it.
- **Resume upload**: Upload the staged PDF via the resume file input or dropzone and confirm the attached file chip displays the clean recruiter-facing filename.
- **Custom questions**: Ashby postings frequently include structured radio/multi-select screening prompts and engineering short-answer questions. Follow the strict no-guessing rule: confirm every blank required prompt with the user rather than drafting unapproved answers.

## SmartRecruiters (`jobs.smartrecruiters.com`)

- **Candidate portal / SmartProfile**: If signed into SmartProfile, check existing applications first to avoid duplicates.
- **Resume swap**: SmartProfile often pre-attaches a default profile resume on `Easy Apply`. Remove or replace the pre-attached file with the staged tailored PDF and verify the filename before proceeding.
- **Multi-step review**: Walk through screening questions, pause for any unanswered required disclosures, and stop on the final Review page before clicking `Submit`.

## Multi-Application Etiquette

- Prioritize quality over volume: tailor resumes by role track and focus on strong, well-matched openings rather than spraying identical applications across every Req ID.
- Respect employer-stated limits on simultaneous active applications.
- Keep a clean log of drafted Req IDs, tailored PDF filenames, and statuses so follow-up runs never double-apply.
