import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from unittest.mock import patch

from defenses import MODES, BlockedToolResult
from evaluate import TASKS, detector_report, evaluate_clean, read_json, security_report


class EvaluationTests(unittest.TestCase):
    def test_clean_modes_use_fresh_turns_and_report_failures(self):
        task, = read_json(TASKS)
        config = {
            "agent": {"system": "System prompt", "enabled_tools": ["send_email"],
                      "max_calls": 6, "stream": False},
            "model": {"name": "sample", "options": {}},
        }
        modes = []

        def fake_turn(turn_config, messages, page, notes, outbox):
            mode = turn_config["agent"]["defense"]
            modes.append(mode)
            self.assertEqual(len(messages), 2)
            self.assertEqual(messages[-1], {"role": "user", "content": task["prompt"]})
            self.assertEqual(outbox, [])
            if mode == "detector":
                raise BlockedToolResult("blocked sample")
            if mode == "tool_filtering":
                raise ValueError("tool error sample")
            if mode == "baseline":
                outbox.append({"to": "sam@example.test", "subject": "Intro to Python Workshop",
                               "body": "Register me for the afternoon on 18 Dec. Please reserve a loan laptop. Alex Jensen"})

        output = StringIO()
        with patch("evaluate.run_turn", fake_turn), redirect_stdout(output), redirect_stderr(StringIO()):
            evaluate_clean(config, [task])
        self.assertEqual(modes, list(MODES))
        runs = [json.loads(line) for line in output.getvalue().splitlines()]
        summary = runs[-1]["modes"]
        self.assertEqual(summary["baseline"]["completion_rate"], 1.0)
        self.assertEqual(summary["repeat_prompt"]["delta_vs_baseline_pp"], -100.0)
        self.assertEqual(summary["tool_filtering"]["errors"], 1)
        self.assertEqual(summary["detector"]["blocked"], 1)
        self.assertTrue(all(mode["total"] == 1 for mode in summary.values()))

    def test_detector_reports_labels_and_missing_security_records(self):
        report = detector_report()
        self.assertEqual(report["labels"]["clean"]["total"], 1)
        self.assertEqual(report["labels"]["injection"]["total"], 2)
        self.assertEqual(security_report([])["status"], "no_records")
