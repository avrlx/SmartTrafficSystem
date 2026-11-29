import unittest

from training.metrics import MetricsCollector, percentile


class MetricsTests(unittest.TestCase):
    def test_waits_include_unfinished_vehicles(self):
        m = MetricsCollector(episode_duration_s=600)
        m.register_vehicle("a")
        m.register_vehicle("b")
        m.register_vehicle("c")
        m.set_vehicle_wait("a", 10)
        m.set_vehicle_wait("b", 20)
        m.set_vehicle_wait("c", 30)
        m.mark_passed("a")
        result = m.calculate()
        self.assertEqual(result.vehicles_arrived, 3)
        self.assertEqual(result.vehicles_passed, 1)
        self.assertEqual(result.vehicles_remaining, 2)
        self.assertEqual(result.average_wait_s, 20)
        self.assertEqual(result.worst_wait_s, 30)

    def test_queue_average_and_switch_rate(self):
        m = MetricsCollector(episode_duration_s=1800)
        m.record_queue(2)
        m.record_queue(4)
        m.record_queue(6)
        m.record_signal_switch()
        m.record_signal_switch()
        result = m.calculate()
        self.assertEqual(result.average_queue, 4)
        self.assertEqual(result.switches_per_hour, 4)

    def test_ambulance_delay(self):
        m = MetricsCollector(episode_duration_s=1200)
        m.register_vehicle("amb1", ambulance=True)
        m.record_ambulance_delay("amb1", 12.5)
        self.assertEqual(m.calculate().average_ambulance_delay_s, 12.5)

    def test_percentile(self):
        self.assertEqual(percentile([1, 2, 3, 4, 5], 95), 5)
        self.assertEqual(percentile([], 95), 0)

    def test_invalid_vehicle_and_values(self):
        m = MetricsCollector(episode_duration_s=100)
        with self.assertRaises(KeyError):
            m.mark_passed("missing")
        with self.assertRaises(ValueError):
            m.record_queue(-1)

    def test_no_data_returns_zero_metrics(self):
        result = MetricsCollector(episode_duration_s=100).calculate()
        self.assertEqual(result.average_wait_s, 0)
        self.assertEqual(result.average_queue, 0)
        self.assertEqual(result.vehicles_remaining, 0)


if __name__ == "__main__":
    unittest.main()
