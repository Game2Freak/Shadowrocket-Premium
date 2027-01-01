import unittest
from upstream_health import inspect_payload, compare

class HealthTests(unittest.TestCase):
    def test_valid_comments_exact_suffix_and_idn(self):
        data = "# header\n; comment\n// comment\n! comment\n.example.com\napi.example.net\n.bücher.de\n".encode()
        result = inspect_payload(data, 3)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["entries"], 3)

    def test_duplicates_and_order_do_not_change_digest(self):
        a = inspect_payload(b".example.com\n.example.net\n", 2)
        b = inspect_payload(b".example.net\n.example.com\n.example.net\n", 2)
        self.assertEqual(a["sha256"], b["sha256"])
        self.assertEqual(b["duplicates"], 1)
        self.assertEqual(compare(b, a), "Unchanged")

    def test_html_and_hosts_file_are_rejected(self):
        for text in (b"<html>error</html>", b"0.0.0.0 example.com"):
            self.assertEqual(inspect_payload(text, 1)["status"], "failed")

    def test_too_short(self):
        self.assertEqual(inspect_payload(b".example.com\n", 2)["status"], "failed")

    def test_count_change_and_baseline(self):
        a = inspect_payload(b".example.com\n", 1)
        b = inspect_payload(b".example.com\n.example.net\n", 1)
        self.assertEqual(compare(a, None), "Initial baseline")
        self.assertIn("REVIEW", compare(b, a))

if __name__ == "__main__":
    unittest.main()
