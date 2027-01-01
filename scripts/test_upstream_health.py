import unittest
from upstream_health import inspect_payload, compare, covers, coverage_counts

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
        self.assertEqual(compare(b, a), "Rules unchanged (file bytes changed)")

    def test_html_and_hosts_file_are_rejected(self):
        for text in (b"<html>error</html>", b"0.0.0.0 example.com"):
            self.assertEqual(inspect_payload(text, 1)["status"], "failed")

    def test_diagnostic_categories(self):
        data = b".example.com\n*.example.net\n.local\n0.0.0.0 example.net\n"
        result = inspect_payload(data, 1)
        self.assertEqual(result["invalid"], 3)
        self.assertEqual(result["invalid_reasons"]["Wildcard syntax"], 1)
        self.assertEqual(result["invalid_reasons"]["Single-label entry"], 1)
        self.assertEqual(result["invalid_reasons"]["Whitespace or hosts-file row"], 1)
        self.assertEqual(result["suffix_entries"], 1)
        self.assertEqual(result["exact_entries"], 0)

    def test_legacy_report_still_compares(self):
        result = inspect_payload(b".example.com\n", 1)
        previous = {"sha256": result["sha256"], "entries": 1}
        self.assertEqual(compare(result, previous), "Unchanged")

    def test_suffix_overlap_is_conservative(self):
        upstream = {".example.com", "exact.test.net", "leaf.example.org"}
        self.assertTrue(covers(".sub.example.com", upstream))
        self.assertTrue(covers("exact.test.net", upstream))
        self.assertFalse(covers(".exact.test.net", upstream))
        self.assertFalse(covers(".example.org", upstream))
        self.assertFalse(covers("badexample.com", upstream))
        self.assertEqual(coverage_counts({".sub.example.com", ".example.org"}, upstream),
                         {"local_unique": 2, "covered": 1})

    def test_collect_entries_excludes_invalid(self):
        entries = set()
        inspect_payload(b".example.com\n0.0.0.0 example.net\n", 1, entries)
        self.assertEqual(entries, {".example.com"})

    def test_too_short(self):
        self.assertEqual(inspect_payload(b".example.com\n", 2)["status"], "failed")

    def test_count_change_and_baseline(self):
        a = inspect_payload(b".example.com\n", 1)
        b = inspect_payload(b".example.com\n.example.net\n", 1)
        self.assertEqual(compare(a, None), "Initial baseline")
        self.assertIn("REVIEW", compare(b, a))

if __name__ == "__main__":
    unittest.main()
