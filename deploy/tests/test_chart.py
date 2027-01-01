"""Render contracts of the chart; no cluster access is required."""
import json
import unittest

from helm_render import assert_no_credential_sentinels, object_by_name, render, synthetic_values

SECRET = 'keycloak-internal-secret'
CONFIG_MAP = 'keycloak-internal-configmap'
DEPLOYMENT = 'keycloak-internal-deployment'


class ExternalSecrets(unittest.TestCase):
    def test_existing_secret_cannot_reuse_the_chart_managed_name(self):
        # Reusing a generated name would remove that resource during Helm upgrade.
        values = synthetic_values()
        values['existingSecret'] = SECRET
        with self.assertRaisesRegex(AssertionError, 'chart-managed'):
            render(values)

    def test_existing_secret_preserves_seven_keys(self):
        values = synthetic_values()
        values['existingSecret'] = 'external-keycloak-credentials'
        objects = render(values)
        self.assertNotIn(SECRET, [obj['metadata']['name'] for obj in objects if obj['kind'] == 'Secret'])
        spec = object_by_name(objects, 'Deployment', DEPLOYMENT)['spec']['template']['spec']
        entries = [entry for container in spec['containers'] for entry in container.get('env', [])]
        for env, key in [('KEYCLOAK_ADMIN', 'username'), ('KEYCLOAK_ADMIN_PASSWORD', 'password'),
                         ('KC_DB_USERNAME', 'database_user'), ('KC_DB_PASSWORD', 'database_password'),
                         ('PGHOST', 'database_host'), ('PGPORT', 'database_port'),
                         ('PGDATABASE', 'database_name'), ('PGUSER', 'database_user'),
                         ('PGPASSWORD', 'database_password')]:
            with self.subTest(env=env):
                self.assertEqual([entry for entry in entries if entry['name'] == env], [
                    {'name': env, 'valueFrom': {'secretKeyRef': {'name': 'external-keycloak-credentials', 'key': key}}}])

    def test_realm_secret_keeps_schema_script(self):
        values = synthetic_values()
        values['realmImport'] = {'existingSecret': 'external-realm'}
        for schema in (True, False):
            with self.subTest(schema=schema):
                values['createDbSchema'] = schema
                objects = render(values)
                config = object_by_name(objects, 'ConfigMap', CONFIG_MAP)
                self.assertEqual(set(config['data']), {'create_schema.sh'})
                assert_no_credential_sentinels(self, [config], ['SYNTHETIC_REALM_PASSWORD', 'SYNTHETIC_OAUTH_SECRET'])
                container = object_by_name(objects, 'Deployment', DEPLOYMENT)['spec']['template']['spec']['containers'][0]
                self.assertEqual('lifecycle' in container, schema)
                self.assertIn({'name': 'keycloak-internal-configmap-volume',
                               'mountPath': '/opt/keycloak/create_schema.sh', 'subPath': 'create_schema.sh'},
                              container['volumeMounts'])

    def test_custom_realm_key_maps_to_fixed_import_path(self):
        values = synthetic_values()
        values['realmImport'] = {'existingSecret': 'external-realm', 'key': 'saved-realm.json'}
        spec = object_by_name(render(values), 'Deployment', DEPLOYMENT)['spec']['template']['spec']
        self.assertIn({'name': 'keycloak-internal-realm-volume', 'secret': {
            'secretName': 'external-realm', 'items': [{'key': 'saved-realm.json', 'path': 'ilm_realm.json'}]}},
                      spec['volumes'])
        self.assertIn({'name': 'keycloak-internal-realm-volume', 'mountPath': '/opt/keycloak/data/import/ilm_realm.json',
                       'subPath': 'ilm_realm.json', 'readOnly': True}, spec['containers'][0]['volumeMounts'])

    def test_oauth_reference_requires_external_realm_input(self):
        values = synthetic_values()
        values['global']['keycloak']['clientSecretRef'] = {'name': 'external-oauth', 'key': 'client-secret'}
        with self.assertRaisesRegex(AssertionError, 'realmImport.existingSecret'):
            render(values)


class PostLogoutAddress(unittest.TestCase):
    def test_realm_allows_the_address_after_sign_out(self):
        address = 'https://ui.example.com/'
        for ui, local, expected in [(None, None, '/administrator/'),
                                    ({'postLogoutUrl': ''}, '/local/', '/local/'),
                                    ({'postLogoutUrl': address}, '/local/', address)]:
            with self.subTest(ui=ui, local=local):
                values = synthetic_values()
                if ui is not None:
                    values['global']['feAdministrator'] = ui
                if local:
                    values['ilm'] = {'redirectUri': {'postLogout': local}}
                realm = json.loads(object_by_name(render(values), 'ConfigMap', CONFIG_MAP)['data']['ilm_realm.json'])
                client = next(client for client in realm['clients'] if client['clientId'] == 'ilm')
                self.assertEqual(client['attributes']['post.logout.redirect.uris'], expected)


class TestPod(unittest.TestCase):
    def test_no_service_selects_the_test_pod(self):
        objects = render(synthetic_values())
        pods = [obj for obj in objects if obj['kind'] == 'Pod'
                and obj['metadata'].get('annotations', {}).get('helm.sh/hook') == 'test']
        selectors = [obj['spec']['selector'] for obj in objects
                     if obj['kind'] == 'Service' and obj['spec'].get('selector')]
        self.assertTrue(pods)
        self.assertTrue(selectors)
        for pod in pods:
            labels = pod['metadata']['labels'].items()
            for selector in selectors:
                self.assertFalse(selector.items() <= labels, f"{pod['metadata']['name']}: {selector}")


if __name__ == '__main__':
    unittest.main()
