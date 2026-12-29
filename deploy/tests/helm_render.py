"""Render the chart with synthetic inputs; its dependencies are pulled from the registry without credentials."""
import atexit
import base64
from functools import lru_cache
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

import yaml

CHART = Path(__file__).resolve().parents[1] / 'charts' / 'keycloak-internal'
HELM = os.environ.get('HELM_BIN', 'helm')


def synthetic_values():
    return {
        'global': {
            'database': {'host': 'db.example.invalid', 'port': 5432, 'name': 'testdb',
                         'username': 'testuser', 'password': 'SYNTHETIC_DB_PASSWORD'},
            'keycloak': {'enabled': True, 'clientSecret': 'SYNTHETIC_OAUTH_SECRET'},
            'admin': {'username': 'testadmin', 'password': 'SYNTHETIC_REALM_PASSWORD'},
        },
        'keycloak': {'admin': {'username': 'masteradmin', 'password': 'SYNTHETIC_MASTER_PASSWORD'}},
    }


def _helm(*args):
    result = subprocess.run([HELM, *args], capture_output=True, text=True)
    if result.returncode:
        raise AssertionError(result.stderr)
    return result.stdout


@lru_cache(maxsize=None)
def _built_chart():
    """A temporary copy of the chart with the dependencies that Chart.lock pins."""
    tmp = tempfile.TemporaryDirectory(prefix='keycloak-internal-render-')
    atexit.register(tmp.cleanup)
    path = Path(tmp.name) / CHART.name
    shutil.copytree(CHART, path, ignore=shutil.ignore_patterns('*.tgz'))
    _helm('dependency', 'build', str(path), '--skip-refresh')
    return path


def render(values):
    with tempfile.TemporaryDirectory(prefix='keycloak-internal-values-') as tmp:
        inputs = Path(tmp) / 'values.yaml'
        inputs.write_text(yaml.safe_dump(values))
        output = _helm('template', 'ilm', str(_built_chart()), '--namespace', 'ilm',
                       '--kube-version', '1.30.14', '-f', str(inputs))
    return [obj for obj in yaml.safe_load_all(output) if obj]


def object_by_name(objects, kind, name):
    matching = [obj for obj in objects if obj['kind'] == kind and obj['metadata']['name'] == name]
    if len(matching) != 1:
        raise AssertionError(f'Expected one {kind}/{name}, found {len(matching)}')
    return matching[0]


def assert_no_credential_sentinels(testcase, objects, sentinels):
    text = json.dumps(objects, sort_keys=True)
    decoded = [base64.b64decode(value).decode(errors='replace')
               for obj in objects if obj['kind'] == 'Secret' for value in obj.get('data', {}).values()]
    for sentinel in sentinels:
        testcase.assertNotIn(sentinel, text)
        for value in decoded:
            testcase.assertNotIn(sentinel, value)
