#!/usr/bin/env python3
"""Human-supervised Playwright helper for job application forms.

This is deliberately a local interactive tool, not a GitHub Actions job:
authenticated browser profiles and personal data must stay on the candidate's
machine. It fills recognisable fields, uploads the supplied CV, and pauses for
review. It never submits unless --allow-submit is supplied AND the operator
types the exact confirmation phrase.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    raise SystemExit(
        "Playwright is not installed. Run: pip install playwright && "
        "playwright install chromium"
    )

FIELD_RULES = [
    (("first name", "given name", "firstname", "first_name"), "first_name"),
    (("last name", "surname", "family name", "lastname", "last_name"), "last_name"),
    (("email", "e-mail"), "email"),
    (("phone", "mobile", "telephone"), "phone"),
    (("linkedin", "linked in"), "linkedin"),
    (("portfolio", "website", "personal site"), "portfolio"),
    (("cover letter", "coverletter", "motivation"), "cover_letter"),
]

def norm(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (value or "").lower()).strip()

def identify_field(label: str, profile: dict[str, Any]) -> tuple[str | None, str | None]:
    key = norm(label)
    for phrases, profile_key in FIELD_RULES:
        if profile_key in profile and any(norm(p) in key for p in phrases):
            return profile_key, str(profile[profile_key])
    return None, None

def load_json(path: str) -> dict[str, Any]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path} must contain a JSON object")
    return data

def fill_application_form(page, profile: dict[str, Any], resume: Path):
    """Fill only clearly identified fields; never answer legal/screening questions."""
    filled, skipped, uploaded = [], [], False
    controls = page.locator("input:not([type=hidden]), textarea, select")
    for i in range(controls.count()):
        field = controls.nth(i)
        try:
            if not field.is_visible() or not field.is_enabled():
                continue
            typ = (field.get_attribute("type") or "").lower()
            if typ in {"submit", "button", "reset", "checkbox", "radio", "password"}:
                continue
            if typ == "file":
                file_bits = " ".join([
                    field.get_attribute("aria-label") or "",
                    field.get_attribute("name") or "",
                    field.get_attribute("id") or "",
                    field.get_attribute("accept") or "",
                ]).lower()
                fid = field.get_attribute("id")
                if fid:
                    label = page.locator(f'label[for="{fid}"]')
                    if label.count():
                        file_bits += " " + label.first.inner_text().lower()
                if not uploaded and any(term in file_bits for term in
                                         ("resume", "cv", "curriculum", "application/pdf")):
                    field.set_input_files(str(resume))
                    uploaded = True
                    filled.append("CV upload")
                else:
                    skipped.append("unidentified file upload (not auto-filled)")
                continue

            bits = [
                field.get_attribute("aria-label") or "",
                field.get_attribute("placeholder") or "",
                field.get_attribute("name") or "",
                field.get_attribute("id") or "",
            ]
            fid = field.get_attribute("id")
            if fid:
                label = page.locator(f'label[for="{fid}"]')
                if label.count():
                    bits.append(label.first.inner_text())
            key, value = identify_field(" ".join(bits), profile)
            if not key:
                skipped.append(" / ".join(x for x in bits if x)[:90] or f"field {i+1}")
                continue
            if field.evaluate("(el) => el.tagName.toLowerCase()") == "select":
                try:
                    field.select_option(label=value)
                except Exception:
                    field.select_option(value=value)
            else:
                field.fill(value)
            filled.append(key)
        except Exception as exc:
            skipped.append(f"field {i+1}: {type(exc).__name__}")
    return filled, skipped, uploaded


def main() -> int:
    parser = argparse.ArgumentParser(description="Fill a job application for review.")
    parser.add_argument("--job", required=True, help="JSON file containing title/company/url")
    parser.add_argument("--profile", required=True, help="Private JSON profile with verified personal details")
    parser.add_argument("--resume", required=True, help="Path to the CV PDF")
    parser.add_argument("--profile-dir", default=str(Path.home() / ".qa-job-radar" / "browser"),
                        help="Local persistent browser profile; never commit this directory")
    parser.add_argument("--allow-submit", action="store_true",
                        help="Permit submission only after a second exact terminal confirmation")
    args = parser.parse_args()

    job, profile = load_json(args.job), load_json(args.profile)
    url = str(job.get("apply_url") or job.get("url") or "").strip()
    if not url.startswith(("https://", "http://")):
        raise SystemExit("Job JSON must contain a valid http(s) url or apply_url.")
    resume = Path(args.resume).expanduser().resolve()
    if not resume.is_file():
        raise SystemExit(f"CV file not found: {resume}")

    profile_dir = Path(args.profile_dir).expanduser()
    profile_dir.mkdir(parents=True, exist_ok=True)
    try:
        profile_dir.chmod(0o700)
    except OSError:
        pass
    filled, skipped, uploaded = [], [], False

    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            user_data_dir=str(profile_dir),
            headless=False,
            accept_downloads=False,
        )
        page = context.pages[0] if context.pages else context.new_page()
        page.goto(url, wait_until="domcontentloaded", timeout=60000)
        print("\nIf sign-in is required, sign in manually in the opened browser.")
        print("Do not bypass CAPTCHA or anti-bot checks. If one appears, stop and complete it yourself.")
        input("When the application form is visible, press Enter here to inspect and fill it... ")

        page_text = (page.locator("body").inner_text(timeout=10000) or "").lower()
        if any(term in page_text for term in ("captcha", "verify you are human", "unusual traffic")):
            print("Anti-bot challenge detected. No fields were changed; handle it manually.")
            context.close()
            return 2

        filled, skipped, uploaded = fill_application_form(page, profile, resume)

        print("\nFilled: " + (", ".join(filled) if filled else "none"))
        print("CV uploaded: " + ("yes" if uploaded else "no matching CV upload field found"))
        print("Needs manual review: " + (", ".join(skipped[:20]) if skipped else "none detected"))
        print("Review every field, especially work authorisation, salary, declarations and screening questions.")
        print("No submit button has been clicked.")

        if args.allow_submit:
            phrase = input("\nTo submit this application, type exactly SUBMIT APPLICATION: ")
            if phrase == "SUBMIT APPLICATION":
                buttons = page.locator('button[type="submit"], input[type="submit"]')
                if buttons.count() != 1:
                    print(f"Found {buttons.count()} submit controls; refusing ambiguous submission.")
                else:
                    buttons.first.click()
                    page.wait_for_load_state("domcontentloaded", timeout=30000)
                    print("Submit control clicked. Verify the employer's confirmation page manually.")
            else:
                print("Submission cancelled.")
        else:
            print("Review-only mode. Re-run with --allow-submit only after you are ready to submit.")
        input("Press Enter to close the browser...")
        context.close()
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
