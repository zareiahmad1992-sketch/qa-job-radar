import tempfile
import unittest
from pathlib import Path

from playwright.sync_api import sync_playwright

from playwright_apply import fill_application_form


class BrowserFormSmokeTests(unittest.TestCase):
    def test_fills_contact_fields_and_cv_but_skips_legal_answers(self):
        html = """
        <form>
          <label for="first">First name</label><input id="first" name="first_name">
          <label for="last">Last name</label><input id="last" name="last_name">
          <label for="email">Email address</label><input id="email" name="email">
          <label for="eligibility">Are you legally eligible to work?</label>
          <input id="eligibility" name="work_authorization">
          <label for="resume">Upload resume (PDF)</label>
          <input id="resume" name="resume" type="file" accept="application/pdf">
          <label><input type="checkbox" name="declaration"> I agree</label>
          <button type="submit">Submit</button>
        </form>
        """
        profile = {
            "first_name": "Ahmad",
            "last_name": "Zarei",
            "email": "ahmad@example.com",
        }
        with tempfile.TemporaryDirectory() as tmp:
            resume = Path(tmp) / "cv.pdf"
            resume.write_bytes(b"%PDF-1.4 test")
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                page = browser.new_page()
                page.set_content(html)
                filled, skipped, uploaded = fill_application_form(page, profile, resume)
                self.assertEqual(page.locator("#first").input_value(), "Ahmad")
                self.assertEqual(page.locator("#last").input_value(), "Zarei")
                self.assertEqual(page.locator("#email").input_value(), "ahmad@example.com")
                self.assertEqual(page.locator("#eligibility").input_value(), "")
                self.assertFalse(page.locator('input[name="declaration"]').is_checked())
                self.assertEqual(page.locator("#resume").evaluate("(el) => el.files[0].name"), "cv.pdf")
                self.assertTrue(uploaded)
                self.assertIn("first_name", filled)
                self.assertTrue(any("work_authorization" in item for item in skipped))
                self.assertEqual(page.locator('button[type="submit"]').count(), 1)
                browser.close()


if __name__ == "__main__":
    unittest.main()
