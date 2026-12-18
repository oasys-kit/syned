"""
syned.util.json_tools: class discovery, exec_commands, extra_packages, error handling.
"""
import types
import sys

import pytest

import syned
from syned.util import json_tools
from syned.util.json_tools import (get_exec_commands_for_package, load_from_json_text,
                                   load_from_json_dictionary_recurrent)
from syned.beamline.shape import Rectangle
from syned.syned_object import SynedObject


def test_exec_commands_for_syned():
    cmds = get_exec_commands_for_package(syned)
    assert "from syned.beamline.shape import" in cmds
    assert "Rectangle" in cmds
    ns = {}
    exec(cmds, ns)
    assert ns["Rectangle"] is Rectangle


def test_exec_commands_skip_test_modules():
    # test/private modules must not be imported by the discovery (side effects such as prints)
    cmds = get_exec_commands_for_package(syned)
    assert "__test" not in cmds and ".tests" not in cmds


def test_load_from_text():
    obj = load_from_json_text(Rectangle(-1.0, 2.0, -3.0, 4.0).to_json())
    assert isinstance(obj, Rectangle)
    assert obj.get_boundaries() == (-1.0, 2.0, -3.0, 4.0)


def test_unknown_class_raises():
    with pytest.raises(RuntimeError, match="NotAClass"):
        load_from_json_text('{"CLASS_NAME": "NotAClass"}')


def test_dictionary_without_class_name_returns_none():
    # current behaviour (documented here): a dict without CLASS_NAME is not an object
    assert load_from_json_dictionary_recurrent({"a": 1}) is None


def test_unknown_keys_are_ignored_with_warning():
    # keys not declared by the class are ignored, with a warning
    with pytest.warns(UserWarning, match="not_a_key"):
        obj = load_from_json_text('{"CLASS_NAME": "Rectangle", "x_left": -5.0, "not_a_key": 1}')
    assert obj.get_boundaries()[0] == -5.0
    assert not hasattr(obj, "_not_a_key")


def test_missing_keys_keep_defaults():
    obj = load_from_json_text('{"CLASS_NAME": "Rectangle", "x_left": -5.0}')
    assert obj.get_boundaries() == (-5.0, 0.01, -0.02, 0.02)


# --- external package (simulates shadow4/wofry classes) --------------------------------------------------------

class ExternalShape(SynedObject):
    def __init__(self, value=0.0):
        self._value = value
        self._set_support_text([("value", "a value", "")])


def test_exec_commands_for_external_class():
    # file without CLASS_MODULE (as written by previous versions): the class must be given with exec_commands
    text = ExternalShape(3.5).to_json().replace('"CLASS_MODULE": "%s",' % __name__, "")
    assert "CLASS_MODULE" not in text
    with pytest.raises(RuntimeError):
        load_from_json_text(text)
    obj = load_from_json_text(text, exec_commands="from %s import ExternalShape" % __name__)
    assert isinstance(obj, ExternalShape) and obj.get_value_from_key_name("value") == 3.5


def test_extra_packages(tmp_path, monkeypatch):
    # build a tiny package on disk and load a json that uses one of its classes
    pkg = tmp_path / "fake_syned_ext"
    pkg.mkdir()
    (pkg / "__init__.py").write_text("")
    (pkg / "elements.py").write_text(
        "from syned.syned_object import SynedObject\n"
        "class FakeElement(SynedObject):\n"
        "    def __init__(self, a=1):\n"
        "        self._a = a\n"
        "        self._set_support_text([('a', 'a', '')])\n")
    (pkg / "tests").mkdir()
    (pkg / "tests" / "__init__.py").write_text("")
    (pkg / "tests" / "test_side_effect.py").write_text("raise RuntimeError('test module must not be imported')\n"
                                                       "class ShouldNotBeFound: pass\n")
    (pkg / "_private.py").write_text("class PrivateClass: pass\n")
    monkeypatch.syspath_prepend(str(tmp_path))
    import fake_syned_ext
    from fake_syned_ext.elements import FakeElement
    cmds = get_exec_commands_for_package(fake_syned_ext)
    assert "FakeElement" in cmds and "ShouldNotBeFound" not in cmds and "PrivateClass" not in cmds
    text = FakeElement(a=7).to_json()
    obj = load_from_json_text(text, extra_packages=[fake_syned_ext])
    assert type(obj).__name__ == "FakeElement" and obj.get_value_from_key_name("a") == 7

    file_name = tmp_path / "f.json"
    file_name.write_text(text)
    obj = json_tools.load_from_json_file(str(file_name), extra_packages=[fake_syned_ext])
    assert obj.get_value_from_key_name("a") == 7


class ExternalWithLists(SynedObject):
    def __init__(self, numbers=None, nested=None, mixed=None, mapping=None):
        self._numbers = numbers
        self._nested = nested
        self._mixed = mixed
        self._mapping = mapping
        self._set_support_text([("numbers", "", ""), ("nested", "", ""), ("mixed", "", ""), ("mapping", "", "")])


def test_lists_of_plain_values():
    from conftest import assert_same_value
    obj = ExternalWithLists(numbers=[1.0, 2.5, 3.0], nested=[[1, 2], [3, [4, 5]]],
                            mixed=[Rectangle(-1.0, 1.0, -2.0, 2.0), 7.0, "text", None, [Rectangle()]],
                            mapping={"a": 1, "b": [1, 2]})
    obj2 = load_from_json_text(obj.to_json(), exec_commands="from %s import ExternalWithLists" % __name__)
    assert_same_value(obj, obj2)
