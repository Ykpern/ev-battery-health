import json
import unittest
from pathlib import Path
from telemetry_energy import analyze,split_energy
from battery_report import run


class TelemetryTests(unittest.TestCase):
    def test_zero_crossing_splits_positive_and_negative_energy(self):
        self.assertEqual(split_energy(20000,-20000,30),(150000,150000))
        self.assertEqual(split_energy(-20000,20000,30),(150000,150000))
        self.assertEqual(split_energy(10000,10000,30),(300000,0))

    def test_irregular_gap_and_regeneration(self):
        data=json.loads((Path(__file__).parent/'examples/irregular-telemetry.json').read_text())
        report=run(data)['timed_energy']
        self.assertEqual(report['covered_seconds'],90)
        self.assertEqual(report['gap_seconds'],140)
        self.assertEqual(report['covered_distance_km'],1.5)
        self.assertEqual(report['gaps'],1)
        self.assertAlmostEqual(report['draw_kwh'],.25,places=7)
        self.assertAlmostEqual(report['regenerated_kwh'],1/24,places=7)
        self.assertAlmostEqual(report['net_kwh'],5/24,places=7)

    def test_bad_time_and_missing_distance(self):
        first={'time':0,'voltage':400,'current':10,'odometer_km':1}
        with self.assertRaises(ValueError):analyze([first,first])
        with self.assertRaises(ValueError):analyze([first,{**first,'time':1,'odometer_km':0}])
        self.assertIsNone(analyze([first,{**first,'time':2}])['net_kwh_per_100km'])
        self.assertEqual(analyze([first,{**first,'time':1000}],60)['coverage_ratio'],0)


if __name__=='__main__':unittest.main()
