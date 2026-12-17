# Playwright application helper (local, supervised)

The radar currently discovers and scores jobs, sends alerts to Telegram, and can
generate tailored CV/cover-letter PDFs. It does **not** submit job applications.
This helper adds a first, deliberately supervised step for supported application
forms.

## Why this runs locally

GitHub Actions is suitable for scheduled discovery, but it is not a safe place to
keep a signed-in browser session or personal application data. Run the browser on
your own computer. The persistent browser profile is stored under
`~/.qa-job-radar/browser`, outside this repository. Never commit that folder,
your profile JSON, a CV, cookies, or browser state.

## Install

```bash
python -m venv .venv
# activate the environment, then:
pip install -r requirements-playwright.txt
playwright install chromium
```

## Prepare private input files

Create `profile.json` locally (do not commit it), using only verified details:

```json
{
  "first_name": "YOUR_FIRST_NAME",
  "last_name": "YOUR_LAST_NAME",
  "email": "YOUR_EMAIL",
  "phone": "YOUR_PHONE",
  "linkedin": "YOUR_LINKEDIN_URL",
  "portfolio": "YOUR_PORTFOLIO_URL",
  "cover_letter": "YOUR_APPROVED_COVER_LETTER"
}
```

Create `job.json` from a selected radar posting:

```json
{
  "title": "QA Engineer",
  "company": "Example Company",
  "url": "https://employer.example/careers/qa-engineer",
  "apply_url": "https://employer.example/apply/123"
}
```

Use the real application URL where available. The helper prefers `apply_url`.

## Run

```bash
python playwright_apply.py --job job.json --profile profile.json --resume /path/to/CV.pdf
```

It opens a visible Chromium window, lets you sign in manually, fills only fields
it can identify confidently, uploads the CV when a file input exists, and pauses
for review. It does not select legal declarations, work-authorisation answers,
salary expectations, screening answers, or checkboxes.

To allow a final submit action, add `--allow-submit`. You must then type the exact
phrase `SUBMIT APPLICATION` in the terminal. Review the completed form first.
Do not use this for an application until every field is verified. CAPTCHA and
anti-bot challenges are not bypassed.

## Test status

The helper has automated unit tests for field mapping and a GitHub Actions check
that compiles the script and runs those tests on pull requests. The check is
green for the current branch.

## Current boundary

This is a generic first-pass form filler, not a universal integration for every
ATS. Some sites use multi-step forms, custom widgets, file-upload flows or
anti-automation protections and will require manual handling or a site-specific
adapter. The radar's scheduled Telegram scan is unchanged; this helper is not
yet wired to a Telegram button or a ChatGPT command, and it cannot run on your
computer from a GitHub commit alone.
