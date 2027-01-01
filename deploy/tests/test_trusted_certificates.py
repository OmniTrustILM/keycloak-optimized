"""The Secret with the trusted certificates that Keycloak reads."""
import unittest

from helm_render import object_by_name, render, synthetic_values

VOLUME = 'trusted-certificates-volume'
GLOBAL_CHECKSUM = 'checksum/trusted-certificates-global'


def render_trust(shared=None, **local):
    values = synthetic_values()
    values['global']['trusted'] = shared or {}
    return render({**values, 'trusted': local})


def pod(objects):
    return object_by_name(objects, 'Deployment', 'keycloak-internal-deployment')['spec']['template']


def trust_volumes(objects):
    return [volume['secret'] for volume in pod(objects)['spec']['volumes'] if volume['name'] == VOLUME]


def trust_mounts(objects):
    return [mount for mount in pod(objects)['spec']['containers'][0]['volumeMounts'] if mount['name'] == VOLUME]


def trust_secrets(objects):
    return [obj['metadata']['name'] for obj in objects
            if obj['kind'] == 'Secret' and obj['metadata']['name'].startswith('trusted-certificates')]


class TrustedCertificatesTest(unittest.TestCase):
    def test_the_secret_of_the_platform_is_read_and_not_created(self):
        objects = render_trust({'platformSecret': True})
        self.assertEqual([{'defaultMode': 420, 'secretName': 'trusted-certificates'}], trust_volumes(objects))
        self.assertEqual([{'name': VOLUME, 'mountPath': '/opt/keycloak/conf/truststores/trusted_cas.pem',
                           'subPath': 'ca.crt', 'readOnly': True}], trust_mounts(objects))
        self.assertEqual([], trust_secrets(objects))
        self.assertNotIn(GLOBAL_CHECKSUM, pod(objects)['metadata']['annotations'])

    def test_certificates_in_the_values_win_over_the_secret_of_the_platform(self):
        for shared, local, name in (({'certificates': 'shared'}, {}, 'trusted-certificates'),
                                    ({}, {'certificates': 'local'}, 'trusted-certificates-keycloak-internal'),
                                    ({'certificates': 'shared'}, {'certificates': 'local'}, 'trusted-certificates')):
            with self.subTest(shared=shared, local=local):
                objects = render_trust({**shared, 'platformSecret': True}, **local)
                self.assertEqual(name, trust_volumes(objects)[0]['secretName'])
                self.assertEqual(render_trust(shared, **local), objects)

    def test_nothing_is_read_without_the_secret_of_the_platform(self):
        for shared in ({}, {'platformSecret': False}, {'platformSecret': None}):
            with self.subTest(shared=shared):
                objects = render_trust(shared)
                self.assertEqual([], trust_volumes(objects))
                self.assertEqual([], trust_mounts(objects))


if __name__ == '__main__':
    unittest.main()
