"""A spawned-but-not-ready worker occupies one physical slot, never two."""
from dataclasses import replace
import threading
import unittest
from unittest.mock import patch

from csc.branches import BranchManager
from csc.contracts import Config


class WorkerReservationTests(unittest.TestCase):
    def test_three_simultaneous_constructors_fill_exactly_three_slots(self):
        config=Config(worker_mode='cold',max_shadow_slots=3)
        manager=BranchManager(config)
        manager.config=replace(config,worker_mode='warm')
        release=threading.Event()
        first_two=threading.Event()
        third_decided=threading.Event()
        count=[0]
        lock=threading.Lock()
        failures=[]
        class PendingWorker:
            process=None
            def __init__(self,config,on_spawn):
                on_spawn(self)
                with lock:
                    count[0]+=1
                    if count[0]>=2:first_two.set()
                    if count[0]>=3:third_decided.set()
                if not release.wait(5):raise TimeoutError('fixture release')
            def close(self):pass
            def abort(self):pass
        def construct():
            try:manager._new_worker()
            except Exception as exc:
                failures.append(exc)
                third_decided.set()
        with patch('csc.warm.WarmProcess',PendingWorker):
            threads=[threading.Thread(target=construct) for _ in range(2)]
            try:
                for thread in threads:thread.start()
                self.assertTrue(first_two.wait(5))
                # Two registered workers leave one real slot, even during readiness.
                third=threading.Thread(target=construct)
                threads.append(third);third.start()
                self.assertTrue(third_decided.wait(2))
                release.set()
                for thread in threads:thread.join(5)
                self.assertEqual(failures,[])
                self.assertEqual(manager.worker_launches,3)
                self.assertEqual(manager.constructing_workers,0)
            finally:
                release.set()
                for thread in threads:thread.join(5)
                manager.close()


if __name__=='__main__':unittest.main()
