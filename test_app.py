import unittest

from app import all_selected_apps_closed, filter_processes, inactivity_reached, internet_failure_reached, newly_closed_apps


class ShutdownRulesTest(unittest.TestCase):
    def test_shutdown_only_when_every_selected_app_is_closed(self):
        self.assertFalse(all_selected_apps_closed({10, 20}, {10}, armed=True))
        self.assertTrue(all_selected_apps_closed({10, 20}, {30}, armed=True))
        self.assertFalse(all_selected_apps_closed({10, 20}, set(), armed=False))

    def test_newly_closed_apps_are_reported_once(self):
        self.assertEqual(newly_closed_apps({10, 20}, {10}, set()), {20})
        self.assertEqual(newly_closed_apps({10, 20}, {10}, {20}), set())

    def test_process_search_is_case_insensitive(self):
        processes = [("Chrome.exe", 10), ("notepad.exe", 20), ("Calculator.exe", 30)]
        self.assertEqual(filter_processes(processes, "NOTE"), [("notepad.exe", 20)])
        self.assertEqual(filter_processes(processes, ""), processes)

    def test_activity_timeout_defaults_to_ten_minutes(self):
        self.assertFalse(inactivity_reached(599))
        self.assertTrue(inactivity_reached(600))

    def test_internet_needs_three_consecutive_failures(self):
        self.assertFalse(internet_failure_reached(2, limit=3))
        self.assertTrue(internet_failure_reached(3, limit=3))


if __name__ == "__main__":
    unittest.main()
