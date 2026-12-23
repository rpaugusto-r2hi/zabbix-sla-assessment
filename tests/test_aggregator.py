import unittest

from modules.aggregator import Aggregator


class TestAggregator(unittest.TestCase):

    # ========================================
    # WEIGHTED AVAILABILITY
    # ========================================

    def test_weighted(self):

        rows = [
            {
                "sli": 100,
                "uptime_seconds": 900,
                "downtime_seconds": 0,
                "error_budget_seconds": 1
            },
            {
                "sli": 0,
                "uptime_seconds": 0,
                "downtime_seconds": 100,
                "error_budget_seconds": -100
            }
        ]

        result = Aggregator.summarize(
            rows,
            99.9
        )

        self.assertEqual(
            result["sli"],
            90.0
        )

    # ========================================
    # SERVICES WITHOUT DATA
    # ========================================

    def test_no_data(self):

        rows = [
            {
                "sli": None
            }
        ]

        result = Aggregator.summarize(
            rows,
            99.9
        )

        self.assertIsNone(
            result["sli"]
        )

    # ========================================
    # EMPTY SERVICE LIST
    # ========================================

    def test_empty(self):

        result = Aggregator.summarize(
            [],
            99.9
        )

        self.assertIsNone(
            result["coverage_ratio"]
        )


if __name__ == "__main__":

    unittest.main()