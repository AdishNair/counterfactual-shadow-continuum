"""Analysis must retain the original denominator when evidence storage loses rows."""
from dataclasses import replace
import json
from pathlib import Path
import tempfile
import unittest

from csc.contracts import Config
from experiments.architecture_study import CELLS, SEEDS, POLICIES, configuration, design, reduce_run


class ArchitectureStudyTests(unittest.TestCase):
    def test_finite_design(self):
        spec = dict(domains=["traffic-j1-v1", "cloud-replicas-v1"], seeds=SEEDS, cells=CELLS,
                    policies=POLICIES, epochs=30, warmup=5)
        tasks = design(spec)
        self.assertEqual(len(tasks), 324)
        self.assertEqual(tasks, design(spec))
        for task in tasks:
            self.assertEqual(configuration(task, spec).duration_epochs, 30)

    def test_missing_cfr_retains_denominator_and_drain_cost(self):
        config = Config(duration_epochs=3, warmup_epochs=0, shadow_count=2, max_shadow_slots=3, production_period_s=1)
        with tempfile.TemporaryDirectory() as scratch:
            path = Path(scratch)
            resources = [dict(epoch=i, epoch_started_monotonic_s=i, coordinator_rss_bytes=1,
                              physical_high_water_inflight_tasks=3, physical_high_water_inflight_bytes=100) for i in range(3)]
            lifecycle = [dict(status="PRODUCTION_FINISHED", monotonic_s=3),
                         dict(status="SHUTDOWN_COMPLETE", shutdown_after_production_ms=1000)]
            for name, rows in (("resource_metrics.jsonl", resources), ("lifecycle.jsonl", lifecycle)):
                (path / name).write_text("\n".join(json.dumps(r) for r in rows))
            row = dict(epoch=0, evidence_completeness="COMPLETE_COMPARISON", requested_k=2,
                       admitted_k=2, completed_k=2, branches=[{}])
            (path / "cfr.jsonl").write_text(json.dumps(row))
            result = reduce_run(path, config)
            self.assertEqual(result["complete_fraction"], 1/3)
            self.assertEqual(result["requested_k"], 6)
            self.assertEqual(result["missing_comparison_records"], 2)
            self.assertEqual(result["provisioned_including_drain_s"], 4)
            self.assertEqual(result["complete_sets_per_provisioned_slot_second"], 1/12)
            (path / "cfr.jsonl").unlink()
            self.assertEqual(reduce_run(path, config)["complete_fraction"], 0)


if __name__ == "__main__":
    unittest.main()
