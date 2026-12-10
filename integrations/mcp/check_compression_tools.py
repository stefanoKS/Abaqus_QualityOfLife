"""Run with the optional MCP environment: python integrations/mcp/check_compression_tools.py."""
import unittest
from unittest.mock import patch
from uuid import uuid4

from server import final_closing_load, open_results, submit_run


class CompressionToolsTest(unittest.TestCase):
    def setUp(self):
        self.job = uuid4()
        self.status = {"solver": "Succeeded", "extraction": "Succeeded", "result_state": "complete",
                       "result": {"available": True, "generation": 2}}
        self.index = {
            "dimension": "2D", "mode": "ABAQUS", "availability": "complete",
            "instances": [{"name": "WS-1"}, {"name": "PANEL-1"}, {"name": "BODY-1"}],
            "steps": [{"role": "body", "duration_s": 1},
                      {"role": "door", "instance": "PANEL-1", "duration_s": 1, "direction": [0, -1]}],
            "history": [{"step": "Body seating", "time": 1, "force": 432},
                        {"step": "Closing", "time": 2, "force": 0.0}],
            "frames": [{"step": "Closing", "time": 2}], "force_unit": "N/mm",
        }

    def read(self, multiplier=1):
        with patch("server.api", side_effect=[self.status, self.index]) as api:
            result = final_closing_load(self.job, multiplier)
            self.assertIn("/results/2/results.json", api.call_args.args[1])
            return result

    def test_signed_display_and_normalization(self):
        self.index["history"][-1]["force"] = -3
        result = self.read(2)
        self.assertEqual((result["archived_load"], result["display_load"], result["unit"]), (-3, -6, "N/mm"))
        self.assertEqual(result["panel_instance"], "PANEL-1")

    def test_measured_zero(self):
        self.assertEqual(self.read()["archived_load"], 0)

    def test_missing_endpoint_and_partial_results(self):
        self.index["history"][-1]["force"] = None
        with self.assertRaisesRegex(ValueError, "unavailable"):
            self.read()
        self.index["history"][-1].update(time=1.5, force=10)
        with self.assertRaisesRegex(ValueError, "end of Closing"):
            self.read()
        self.status["result_state"] = "partial"
        with self.assertRaisesRegex(ValueError, "partial"):
            self.read()

    def test_explicit_cpu_and_default(self):
        def accept(method, route, json):
            return {"id": "run", "status": "Queued", "cpus": json["cpus"]}
        with patch("server.api", side_effect=accept):
            args = dict(revision_id=uuid4(), deck_job=uuid4(), document="saved", name="test", token=uuid4())
            self.assertEqual(submit_run(**args)["cpus"], 1)
            self.assertEqual(submit_run(**args, cpus=4)["cpus"], 4)

    def test_open_results_uses_local_route_and_keeps_zero_multiplier(self):
        with patch("server.api", return_value=self.status), patch("server.webbrowser.open_new_tab") as browser:
            result = open_results(self.job, 0)
            browser.assert_called_once_with(result["url"])
            self.assertTrue(result["url"].endswith(f"/#results/{self.job}/0"))


if __name__ == "__main__":
    unittest.main()
