import unittest

from experiments import cloud_replica_ranking as ranking


class CloudReplicaRankingTests(unittest.TestCase):
    def test_frozen_protocol_and_workload_are_replayable(self):
        protocol = ranking.load_protocol()
        warmup, measured = ranking.workload(protocol['seed'], protocol['warmup_requests'],
                                             protocol['measured_requests'], protocol['iterations'])
        self.assertEqual((len(warmup), len(measured)), (5, 30))
        self.assertEqual((warmup, measured), ranking.workload(
            protocol['seed'], protocol['warmup_requests'], protocol['measured_requests'], protocol['iterations']))
        self.assertEqual(len({item['request_id'] for item in warmup + measured}), 35)
        self.assertTrue(all(item['payload'].isascii() for item in warmup + measured))

    def test_service_and_load_generator_are_restricted(self):
        deployment, service = ranking.service_objects('test-ns', ranking.load_protocol()['image'], 2)
        pod = deployment['spec']['template']['spec']
        container = pod['containers'][0]
        self.assertEqual(deployment['spec']['replicas'], 2)
        self.assertFalse(pod['automountServiceAccountToken'])
        self.assertTrue(container['securityContext']['readOnlyRootFilesystem'])
        self.assertFalse(container['securityContext']['allowPrivilegeEscalation'])
        self.assertEqual(container['securityContext']['capabilities']['drop'], ['ALL'])
        self.assertEqual(service['spec']['type'], 'ClusterIP')
        job = ranking.job_object('test-ns', 'load', ranking.load_protocol()['image'], [], [], 4, 3)
        load_pod = job['spec']['template']['spec']
        self.assertFalse(load_pod['automountServiceAccountToken'])
        self.assertEqual(load_pod['containers'][0]['resources']['limits'], {'cpu': '500m', 'memory': '96Mi'})

    def test_summary_preserves_errors_backend_identity_and_declared_objective(self):
        attempts = [
            {'success': True, 'elapsed_ms': 10, 'response': {'instance': 'a'}},
            {'success': False, 'elapsed_ms': 30, 'response': None},
            {'success': True, 'elapsed_ms': 20, 'response': {'instance': 'b'}},
        ]
        summary = ranking.summarize(attempts, 2, 4.0)
        self.assertEqual((summary['attempted'], summary['successful'], summary['errors']), (3, 2, 1))
        self.assertEqual(summary['backend_instances'], ['a', 'b'])
        self.assertEqual(summary['p95_ms_all_attempts'], 30)
        self.assertEqual(summary['replica_seconds'], 8.0)
        self.assertEqual(summary['measured_service_utility'], -1.8)

    def test_model_ranking_keeps_production_out_of_worker_execution(self):
        observed = ranking.model_ranking('unit-ranking')
        self.assertEqual(observed['prepared']['production']['branch']['action'], 'replicas-2')
        self.assertEqual(set(observed['utility_by_action']), {'replicas-1', 'replicas-2', 'replicas-3'})
        self.assertEqual(observed['best_action'], max(observed['utility_by_action'],
                                                       key=observed['utility_by_action'].get))


if __name__ == '__main__':
    unittest.main()
