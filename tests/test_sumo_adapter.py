import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import Mock

from csc.contracts import ACTIONS, Branch, State, StateCaptureEngine
from csc.safety import ActuatorGateway, TokenIssuer
from csc.sumo_adapter import SumoProductionWorld, demand_file, predict, restore_simulator, safe_plan, seed_for, signal
from experiments.sumo_o5 import MODES, choose, verify_archive


class SumoAdapterTests(unittest.TestCase):
    def anchor(self):
        return StateCaptureEngine().capture(State(queue_ns=12, queue_ew=7, recent_arrivals=[.3, .2],
                 input_sequence_watermark=99, policy_context={"observed_at": 100}), "unit", 0)

    def test_signal_transition_contract(self):
        for current in ACTIONS[:2]:
            for action in ACTIONS:
                for horizon in (20, 40):
                    plan = safe_plan(action, current, horizon)
                    self.assertEqual(len(plan), horizon)
                    for i, (colour, phase) in enumerate(plan):
                        if colour == "all_red":
                            self.assertEqual(plan[i - 3:i], [("yellow", phase)] * 3)
                            if i + 1 < horizon:
                                self.assertNotEqual(plan[i + 1][1], phase)
                    green_runs = []
                    for colour, _ in plan:
                        if colour == "green":
                            if not green_runs or green_runs[-1] == -1:
                                green_runs.append(1)
                            else:
                                green_runs[-1] += 1
                        elif green_runs and green_runs[-1] != -1:
                            self.assertGreaterEqual(green_runs[-1], 5)
                            green_runs.append(-1)
        for action, phase, horizon in (("bad", "NS_GREEN", 20), ("NS_GREEN", "BALANCED", 20), ("EW_GREEN", "NS_GREEN", 3)):
            with self.assertRaises(ValueError):
                safe_plan(action, phase, horizon)

    def test_no_conflicting_greens(self):
        connection = Mock()
        connection.trafficlight.getControlledLinks.return_value = [[("N_in_0",)], [("S_in_0",)], [("E_in_0",)], [("W_in_0",)]]
        connection.trafficlight.getRedYellowGreenState.side_effect = ["GGrr", "rryy", "rrrr"]
        self.assertEqual(signal(connection, "green", "NS_GREEN"), "GGrr")
        connection.trafficlight.setPhase.assert_called_with("J1", 0)
        self.assertEqual(signal(connection, "yellow", "EW_GREEN"), "rryy")
        connection.trafficlight.setPhase.assert_called_with("J1", 4)
        self.assertEqual(signal(connection, "all_red", "NS_GREEN"), "rrrr")
        connection.trafficlight.getControlledLinks.return_value = []
        with self.assertRaises(RuntimeError):
            signal(connection, "green", "NS_GREEN")

    def test_authority_gateway_and_duplicate_denial(self):
        capability = object()
        world = SumoProductionWorld(Mock(), capability)
        with self.assertRaises(PermissionError):
            world.apply_plan("NS_GREEN", object(), "bad")
        with self.assertRaises(PermissionError):
            world.execute(object(), 20)
        issuer = TokenIssuer()
        gateway = ActuatorGateway(issuer, world, capability, "unit")
        gateway.open_epoch(0, "production")
        for role in ("MIRROR", "SHADOW"):
            branch = Branch("production", "unit", 0, role, "NS_GREEN", "anchor", 100, 119)
            with self.assertRaises(PermissionError):
                gateway.actuate(issuer.issue(branch, time.time() + 10), "NS_GREEN")
        branch = Branch("production", "unit", 0, "PRODUCTION", "NS_GREEN", "anchor", 100, 119)
        token = issuer.issue(branch, time.time() + 10)
        gateway.actuate(token, "NS_GREEN")
        self.assertEqual(world.action, "NS_GREEN")
        with self.assertRaises(PermissionError):
            gateway.actuate(token, "NS_GREEN")

    def test_prediction_deterministic_forecast_and_virtual_only(self):
        envelope = self.anchor().envelope()
        before = json.dumps(envelope, sort_keys=True)
        a = predict(envelope, "EW_GREEN", "SHADOW", .8, 20)
        b = predict(envelope, "EW_GREEN", "SHADOW", .8, 20)
        self.assertEqual(a, b)
        self.assertEqual(a["forecast_per_second"], (.3, .2))
        self.assertTrue(all(e["result"] == "VIRTUAL_ONLY" for e in a["virtual_actuation"]))
        self.assertEqual(before, json.dumps(envelope, sort_keys=True))
        bad = dict(envelope, snapshot_id="0" * 64)
        with self.assertRaises(ValueError):
            predict(bad, "NS_GREEN", "MIRROR", .8, 20)
        with self.assertRaises(PermissionError):
            predict(envelope, "NS_GREEN", "PRODUCTION", .8, 20)

    def test_future_demand_not_a_predictor_argument(self):
        with tempfile.TemporaryDirectory() as directory:
            a, b = Path(directory) / "a.xml", Path(directory) / "b.xml"
            demand_file(a, seed_for("evaluation", 0), "change")
            demand_file(b, seed_for("evaluation", 0), "low")
            self.assertNotEqual(a.read_bytes(), b.read_bytes())
            prediction = predict(self.anchor().envelope(), "BALANCED", "SHADOW", .8, 20)
            demand_file(a, seed_for("evaluation", 1), "high")
            self.assertEqual(prediction, predict(self.anchor().envelope(), "BALANCED", "SHADOW", .8, 20))

    def test_split_policy_and_tamper_checks(self):
        self.assertFalse({seed_for("development", i) for i in range(2)} & {seed_for("evaluation", i) for i in range(6)})
        self.assertEqual(choose(self.anchor(), "queue"), "NS_GREEN")
        self.assertEqual(len(MODES), 6)
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory)
            (p / "data").write_text("tampered")
            (p / "manifest.json").write_text(json.dumps({"status": "passed", "sha256": {"data": "0" * 64}}))
            with self.assertRaises(RuntimeError):
                verify_archive(p)

    def test_analysis_ties_regret_and_seed_interval(self):
        from experiments.sumo_o5_analyze import interval, score
        refs = {a: {"metrics": {"mean_queue": q}} for a, q in zip(ACTIONS, (2, 4, 3))}
        predictions = [{"action": a, "metrics": {"mean_queue": 1}} for a in ACTIONS]
        result = score(predictions, refs, "NS_GREEN")
        self.assertEqual(result["ranking_agreement"], 1)
        self.assertEqual(result["simulated_regret"], 0)
        self.assertEqual(result["alternative_mae"], 2.5)
        self.assertNotIn("ranking_agreement", score(predictions[:1], refs, "NS_GREEN"))
        self.assertEqual(interval([2] * 6)["lower95"], 2)
        self.assertEqual(interval([1, 2, 3]), interval([1, 2, 3]))

    def test_predictor_bounds_and_host_resource_sample(self):
        from experiments.sumo_o5 import peak_rss
        self.assertGreater(peak_rss(), 0)
        for rate in (-1, float("nan"), float("inf"), 11):
            with self.assertRaises(ValueError):
                predict(self.anchor().envelope(), "NS_GREEN", "MIRROR", rate, 20)
        with self.assertRaises(ValueError):
            predict(self.anchor().envelope(), "NS_GREEN", "MIRROR", .8, 100000)

    def test_full_restore_records_command_without_changing_original(self):
        connection = Mock()
        command = ["sumo", "--net-file", "network.xml", "--log", "startup.log"]
        with tempfile.TemporaryDirectory() as directory:
            log = Path(directory) / "branch.log"
            restore_simulator(connection, command, "state.xml", log)
            args = connection.load.call_args.args[0]
            self.assertEqual(args[-2:], ["--load-state", "state.xml"])
            self.assertEqual(args[args.index("--log") + 1], str(log))
            self.assertEqual(command[-1], "startup.log")
            self.assertEqual(json.loads(log.with_suffix(".command.json").read_text())["arguments"], args)
            with self.assertRaises(FileExistsError):
                restore_simulator(connection, command, "state.xml", log)


if __name__ == "__main__":
    unittest.main()
