"""Decision fixtures verify discrimination without looking at performance outcomes."""
from dataclasses import replace
import threading
import unittest
from unittest.mock import patch

from csc.branches import MultiBranchScheduler
from csc.executor import BoundedExecutor
from experiments.architecture_study import ordered_plan
from tests.test_async import AsyncTests


def admission_decision(policy, order):
    fixture = AsyncTests()
    fixture.setUp()
    fixture.config = replace(fixture.config, admission_policy=policy, max_pending_shadow_tasks=1)
    fixture.ledger.config = fixture.config
    fixture.ledger.comparator.config = fixture.config
    with patch.object(MultiBranchScheduler, "plan", ordered_plan(MultiBranchScheduler.plan, order)):
        fixture.package()
    roles = [r["branch"]["role"] for r in fixture.manager.requests]
    return roles


def executor_decision(order):
    executor = BoundedExecutor(1, 4, order=order)
    entered, release = threading.Event(), threading.Event()
    observed = []
    def blocking():
        entered.set()
        if not release.wait(5):
            raise TimeoutError("fixture release")
    try:
        first = executor.submit(blocking, _deadline=1)
        if not entered.wait(5):
            raise TimeoutError("fixture entry")
        slow = executor.submit(observed.append, "long", _deadline=30)
        urgent = executor.submit(observed.append, "urgent", _deadline=10)
        release.set()
        for future in (first, slow, urgent):
            future.result(timeout=5)
    finally:
        release.set()
        executor.shutdown(timeout=5)
    assert executor.state()["physical_inflight_tasks"] == 0
    return observed


class SchedulerDiscriminationTests(unittest.TestCase):
    def test_legacy_order_is_non_discriminating(self):
        self.assertEqual(admission_decision("mirror_first", "mirror_first"), ["MIRROR"])
        self.assertEqual(admission_decision("fifo", "mirror_first"), ["MIRROR"])

    def test_successor_order_discriminates_at_matched_capacity(self):
        self.assertEqual(admission_decision("mirror_first", "alternatives_first"), ["MIRROR"])
        self.assertEqual(admission_decision("fifo", "alternatives_first"), ["SHADOW"])
        self.assertEqual(admission_decision("complete_set", "alternatives_first"), [])

    def test_edf_dispatches_shorter_absolute_deadline_first(self):
        self.assertEqual(executor_decision("fifo"), ["long", "urgent"])
        self.assertEqual(executor_decision("edf"), ["urgent", "long"])
