import unittest

from playwright_apply import identify_field, norm


class FieldMappingTests(unittest.TestCase):
    def setUp(self):
        self.profile = {
            "first_name": "Ahmad",
            "last_name": "Zarei",
            "email": "ahmad@example.com",
            "phone": "+37400000000",
            "linkedin": "https://linkedin.example/ahmad",
            "portfolio": "https://portfolio.example",
            "cover_letter": "Approved letter",
        }

    def test_maps_first_and_last_name(self):
        self.assertEqual(identify_field("First name", self.profile), ("first_name", "Ahmad"))
        self.assertEqual(identify_field("Surname", self.profile), ("last_name", "Zarei"))

    def test_maps_contact_and_links(self):
        self.assertEqual(identify_field("Email address", self.profile)[0], "email")
        self.assertEqual(identify_field("Mobile phone", self.profile)[0], "phone")
        self.assertEqual(identify_field("LinkedIn profile", self.profile)[0], "linkedin")
        self.assertEqual(identify_field("Personal website", self.profile)[0], "portfolio")

    def test_does_not_guess_legal_or_location_fields(self):
        for label in ("Work authorization", "Are you legally eligible to work?",
                      "Salary expectation", "City / location", "EEO declaration"):
            self.assertIsNone(identify_field(label, self.profile)[0])

    def test_does_not_fill_unknown_fields(self):
        self.assertEqual(identify_field("What motivates you?", self.profile), (None, None))

    def test_normalizes_labels(self):
        self.assertEqual(norm("First_Name / E-mail"), "first name e mail")


if __name__ == "__main__":
    unittest.main()
