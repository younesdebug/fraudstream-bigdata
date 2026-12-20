import unittest
from src.fraudspark.decision import metrics, select


class ThresholdTests(unittest.TestCase):
    def test_reference(self):
        row = metrics(.87, 1725, 410, 2145)
        self.assertEqual(row['cout'], 4610)
        self.assertAlmostEqual(row['f1'], .806, places=3)

    def test_arbitrage(self):
        rows = [metrics(.6, 18, 12, 20), metrics(.8, 15, 2, 20)]
        self.assertEqual(select(rows)['seuil'], .8)
        self.assertEqual(select(rows, 'cout')['seuil'], .6)

    def test_zero_alerts(self):
        self.assertEqual(metrics(1, 0, 0, 20)['precision'], 0)

    def test_no_fraud(self):
        with self.assertRaises(ValueError):
            select([metrics(.5, 0, 5, 0)])

    def test_invalid(self):
        for cost in (0, -1, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                metrics(.5, 1, 0, 2, cost)

    def test_tie(self):
        self.assertEqual(select([metrics(t, 2, 0, 2) for t in (.9, .8)])['seuil'], .8)
