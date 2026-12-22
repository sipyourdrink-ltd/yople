"""Aggregate reports must accept their own representable answers."""
import math
import unittest
from decimal import localcontext

from static.verification_checks.measure import (
    annual_window, conversion_precision, pooled_mean, scaled_variance,
)


class Reporting(unittest.TestCase):
    def test_transfer_year_and_mean(self):
        for checker, data, expected in [
            (annual_window, dict(same_basis=True, year_a=[60]*12, year_b=[60]*11+[120]), 25/3),
            (pooled_mean, dict(scope_agrees=True, batches=[[1, 1], [2, 0]]), 1/3),
        ]:
            with self.subTest(checker=checker.__name__):
                answer = checker(dict(data, reported=0))
                self.assertEqual(answer["status"], "review")
                self.assertEqual(answer["computed"], expected)
                self.assertEqual(checker(dict(data, reported=expected))["status"], "match")
                other = math.nextafter(expected, math.inf)
                self.assertEqual(checker(dict(data, reported=other))["status"], "review")
                self.assertEqual(checker(dict(data, reported=True))["status"], "hold")

    def test_unrepresentable_scale_never_certifies_zero(self):
        data = dict(variance=1, factor=1e-200, conversion_exact=True, offset=0, reported=0)
        self.assertEqual(scaled_variance(data), {"status": "hold"})

    def test_declared_increment_uses_only_one_rounding(self):
        for value, display in [(0.125, "0.12"), (0.135, "0.14"), (0.12501, "0.13"),
                               (-0.135, "-0.14"), (12, "12.00")]:
            with self.subTest(value=value), localcontext() as ctx:
                ctx.prec = 2
                data = dict(value=value, factor=1, target_increment=0.01,
                            target_increment_str="0.01", reported=display)
                self.assertEqual(conversion_precision(data), {"status": "match", "display": display})
                self.assertEqual(conversion_precision(dict(data, target_increment_str=1))["status"], "hold")
