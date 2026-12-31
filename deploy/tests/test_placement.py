"""The node placement of the pod comes from the values."""
import unittest

from helm_render import object_by_name, render, synthetic_values

PLACEMENT = {
    'nodeSelector': {'disktype': 'ssd'},
    'tolerations': [{'key': 'dedicated', 'operator': 'Equal', 'value': 'ilm', 'effect': 'NoSchedule'}],
    'affinity': {'nodeAffinity': {'requiredDuringSchedulingIgnoredDuringExecution': {'nodeSelectorTerms': [
        {'matchExpressions': [{'key': 'zone', 'operator': 'In', 'values': ['a', 'b']}]}]}}},
}


def pod_placement(values):
    workload = object_by_name(render({**synthetic_values(), **values}), 'Deployment', 'keycloak-internal-deployment')
    spec = workload['spec']['template']['spec']
    return {key: spec[key] for key in PLACEMENT if key in spec}


class PlacementTest(unittest.TestCase):
    def test_the_pod_has_no_placement_by_default(self):
        self.assertEqual({}, pod_placement({}))

    def test_the_pod_takes_the_placement_from_the_values(self):
        self.assertEqual(PLACEMENT, pod_placement(PLACEMENT))


if __name__ == '__main__':
    unittest.main()
