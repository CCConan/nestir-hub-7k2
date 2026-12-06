import unittest
from usage import normalize

class QuotaTests(unittest.TestCase):
    def test_named_bucket_wins(self):
        result = normalize({"rateLimitsByLimitId": {"codex": {"primary": {
            "usedPercent": 66, "windowDurationMins": 300, "resetsAt": 123}}},
            "rateLimits": {"primary": {"usedPercent": 0}}})
        self.assertEqual(result["windows"][0]["remaining"], 34)

    def test_missing_window_is_not_full(self):
        with self.assertRaises(ValueError):
            normalize({"rateLimits": {"primary": {"usedPercent": None}}})

    def test_clamping_and_legacy(self):
        result = normalize({"rateLimits": {"primary": {"usedPercent": 110},
                                            "secondary": {"usedPercent": -2}}})
        self.assertEqual([w["remaining"] for w in result["windows"]], [0, 100])

if __name__ == "__main__":
    unittest.main()
