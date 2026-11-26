import unittest
from gridshift import simulate,week
class SchedulerTest(unittest.TestCase):
    def test_week(self):
        result=simulate(week(),7)
        plan=result['optimized']
        self.assertLessEqual(plan['cost_cents'],result['baseline']['cost_cents'])
        self.assertLessEqual(plan['peak_kw'],7)
        self.assertEqual(plan['deadline_misses'],0)
    def test_conflict(self):
        self.assertIn('batch-3',simulate(week(),2)['conflict'])
    def test_delay(self):
        self.assertIn('conflict',simulate(week(),7,24))

