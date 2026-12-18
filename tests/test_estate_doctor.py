import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import estate_doctor as e

class TestEstate(unittest.TestCase):
    def test_demo_data_all_ok(self):
        self.assertTrue(all(r["ok"] for r in e.DEMO_RESULTS))
        self.assertEqual({r["kind"] for r in e.DEMO_RESULTS},
                         {"tcp", "http", "tls", "ip"})
    def test_empty_config_runs_nothing(self):
        self.assertEqual(e.run({"tcp": [], "http": [], "tls": [],
                                "exit_ip": False}), [])

if __name__ == "__main__":
    unittest.main()
