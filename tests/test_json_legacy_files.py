"""
json files written by previous versions of syned must still load (and give the same json when rewritten).
"""
import json
import os

import pytest

from syned.util.json_tools import load_from_json_file, load_from_json_url

DATA = os.path.join(os.path.dirname(__file__), "data")
LEGACY_FILES = sorted(f for f in os.listdir(DATA) if f.startswith("legacy_") and f.endswith(".json"))


def assert_contains(old, new, path=""):
    """Every key/value of the old file must be found in the rewritten one (new keys are allowed:
    e.g. old Filter files have no 'name' nor 'boundary_shape')."""
    if isinstance(old, dict):
        assert isinstance(new, dict), path
        for key in old:
            assert key in new, "%s/%s lost" % (path, key)
            assert_contains(old[key], new[key], path + "/" + key)
    elif isinstance(old, list):
        assert isinstance(new, list) and len(old) == len(new), path
        for i, (o, n) in enumerate(zip(old, new)):
            assert_contains(o, n, "%s[%d]" % (path, i))
    else:
        assert old == new, "%s: %r -> %r" % (path, old, new)


@pytest.mark.parametrize("file_name", LEGACY_FILES)
def test_legacy_file_loads_unchanged(file_name):
    path = os.path.join(DATA, file_name)
    obj = load_from_json_file(path)
    with open(path) as f:
        original = json.load(f)
    assert type(obj).__name__ == original["CLASS_NAME"]
    assert_contains(original, json.loads(obj.to_json()))


@pytest.mark.network
def test_remote_id20_file():
    url = "https://raw.githubusercontent.com/oasys-esrf-kit/modelling_team_scripts_and_workspaces/" \
          "refs/heads/main/id20/ESRF_ID20_EBS_CPMU19_2.5m.json"
    try:
        obj = load_from_json_url(url)
    except OSError as e:
        pytest.skip("network not available: %s" % e)
    assert type(obj).__name__ == "LightSource"
    assert obj.get_electron_beam().energy() == pytest.approx(6.0)
