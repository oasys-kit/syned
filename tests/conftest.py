"""
Shared helpers and fixtures for the syned test suite.
"""
import inspect

import numpy
import pytest

import syned
from syned.syned_object import SynedObject
from syned.util.json_tools import get_exec_commands_for_package, load_from_json_text


def all_syned_classes():
    """Return {name: class} for every SynedObject subclass defined in the syned package."""
    ns = {}
    exec(get_exec_commands_for_package(syned), ns)
    return {name: obj for name, obj in sorted(ns.items())
            if inspect.isclass(obj) and issubclass(obj, SynedObject) and obj.__module__.startswith("syned.")}


def json_roundtrip(obj):
    """obj -> json text -> new object. Returns (json_text, new_object)."""
    text = obj.to_json()
    return text, load_from_json_text(text)


def assert_same_value(a, b, path="obj"):
    """Recursive comparison by value of syned objects, lists, dicts, numpy arrays and scalars."""
    if isinstance(a, SynedObject):
        assert type(a) is type(b), "%s: type %s != %s" % (path, type(a).__name__, type(b).__name__)
        keys_a = list(a.keys()) if a.keys() is not None else []
        keys_b = list(b.keys()) if b.keys() is not None else []
        assert keys_a == keys_b, "%s: keys %s != %s" % (path, keys_a, keys_b)
        for key in keys_a:
            assert_same_value(a.get_value_from_key_name(key), b.get_value_from_key_name(key), path + "." + key)
        # compare also the full internal state: catches attributes that are not declared as keys (and are therefore
        # not written to json), or keys that do not correspond to attributes.
        state_a = {k: v for k, v in vars(a).items() if k != "_support_dictionary"}
        state_b = {k: v for k, v in vars(b).items() if k != "_support_dictionary"}
        assert sorted(state_a) == sorted(state_b), "%s: attributes %s != %s" % (path, sorted(state_a), sorted(state_b))
        for key in state_a:
            assert_same_value(state_a[key], state_b[key], path + "." + key)
    elif isinstance(a, (list, tuple)):
        assert isinstance(b, (list, tuple)), "%s: %r is not a list" % (path, b)
        assert len(a) == len(b), "%s: length %d != %d" % (path, len(a), len(b))
        for i, (ea, eb) in enumerate(zip(a, b)):
            assert_same_value(ea, eb, "%s[%d]" % (path, i))
    elif isinstance(a, dict):
        assert isinstance(b, dict) and list(a.keys()) == list(b.keys()), "%s: dict keys differ" % path
        for key in a:
            assert_same_value(a[key], b[key], "%s[%r]" % (path, key))
    elif isinstance(a, numpy.ndarray):
        assert numpy.array_equal(a, numpy.asarray(b)), "%s: arrays differ" % path
    else:
        assert a == b, "%s: %r != %r" % (path, a, b)


def assert_json_roundtrip(obj):
    """Full round trip check: same values, same type, idempotent json text."""
    text1, obj2 = json_roundtrip(obj)
    assert_same_value(obj, obj2)
    assert obj2.to_json() == text1, "json text changed after reload"
    return obj2


@pytest.fixture
def roundtrip():
    return assert_json_roundtrip
