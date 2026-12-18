"""
json format version 1: CLASS_MODULE, SYNED_JSON_VERSION, class resolution, from_json_dictionary hook.
"""
import json
import sys
import warnings

import pytest

from syned.syned_object import SynedObject, SYNED_JSON_VERSION
from syned.beamline.shape import Rectangle, Sphere
from syned.beamline.shape import Rectangle as SynedRectangle
from syned.beamline.optical_elements.mirrors.mirror import Mirror
from syned.util.json_tools import load_from_json_text


def test_written_keys():
    d = json.loads(Mirror(name="m", surface_shape=Sphere(2.0)).to_json())
    assert list(d)[:3] == ["CLASS_NAME", "CLASS_MODULE", "SYNED_JSON_VERSION"]
    assert d["CLASS_MODULE"] == "syned.beamline.optical_elements.mirrors.mirror"
    assert d["SYNED_JSON_VERSION"] == SYNED_JSON_VERSION == 1
    # nested objects: CLASS_MODULE, but no version
    assert d["surface_shape"]["CLASS_MODULE"] == "syned.beamline.shape"
    assert "SYNED_JSON_VERSION" not in d["surface_shape"]


def test_no_warning_for_reserved_keys():
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        load_from_json_text(Mirror(surface_shape=Sphere(2.0), boundary_shape=Rectangle()).to_json())


def test_file_without_new_keys():
    # format version 0 (previous syned versions)
    obj = load_from_json_text('{"CLASS_NAME": "Rectangle", "x_left": -5.0}')
    assert type(obj) is SynedRectangle and obj.get_boundaries()[0] == -5.0


def test_newer_version_warns():
    with pytest.warns(UserWarning, match="newer"):
        load_from_json_text('{"CLASS_NAME": "Rectangle", "SYNED_JSON_VERSION": 99}')


# --- class resolution -------------------------------------------------------------------------------------------

class Rectangle(Rectangle):  # same name as the syned class, different module (name collision)
    pass


def test_class_module_resolves_name_collisions():
    obj = load_from_json_text(Rectangle(-1.0, 1.0, -2.0, 2.0).to_json())
    assert type(obj) is Rectangle and Rectangle is not SynedRectangle  # this module's class, not syned's
    assert obj.get_boundaries() == (-1.0, 1.0, -2.0, 2.0)


def test_class_module_of_not_imported_package_is_not_imported():
    text = '{"CLASS_NAME": "Something", "CLASS_MODULE": "package_that_is_not_imported_xyz.module"}'
    with pytest.raises(RuntimeError, match="package_that_is_not_imported_xyz"):
        load_from_json_text(text)
    assert "package_that_is_not_imported_xyz" not in sys.modules


def test_class_module_must_give_a_syned_object():
    # CLASS_MODULE pointing to a non-SynedObject class is ignored (falls back to CLASS_NAME)
    text = '{"CLASS_NAME": "OrderedDict", "CLASS_MODULE": "collections"}'
    with pytest.raises(RuntimeError):
        load_from_json_text(text)


def test_wrong_class_module_falls_back_to_class_name():
    obj = load_from_json_text('{"CLASS_NAME": "Sphere", "CLASS_MODULE": "syned.wrong.module", "radius": 3.0}')
    assert isinstance(obj, Sphere) and obj.get_radius() == 3.0


# --- from_json_dictionary hook ----------------------------------------------------------------------------------

class ComputedElement(SynedObject):
    """Example of a class that overrides the hook: the json stores constructor inputs ("radius") plus
    an extra item ("history") that is not a key."""
    def __init__(self, radius=1.0):
        self._radius = radius
        self._area = 3.14159 * radius ** 2   # derived data, not saved
        self._history = []
        self._set_support_text([("radius", "radius", "m")])

    def to_dictionary(self):
        d = super().to_dictionary()
        d["history"] = self._history
        return d

    @classmethod
    def from_json_dictionary(cls, dictionary, decode):
        obj = cls(radius=dictionary["radius"])     # constructor recomputes derived data
        obj._history = decode(dictionary.get("history", []))
        return obj


def test_hook_override():
    obj = ComputedElement(radius=2.0)
    obj._history = ["created", Rectangle(-1.0, 1.0, -1.0, 1.0)]
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        obj2 = load_from_json_text(obj.to_json())
    assert type(obj2) is ComputedElement
    assert obj2._area == pytest.approx(3.14159 * 4.0)
    assert obj2._history[0] == "created" and type(obj2._history[1]) is Rectangle


def test_hook_used_for_nested_objects():
    from syned.beamline.optical_elements.absorbers.slit import Slit
    slit = Slit(name="s")
    slit._boundary_shape = ComputedElement(radius=3.0)   # any SynedObject as a nested value
    obj = load_from_json_text(slit.to_json())
    assert type(obj.get_boundary_shape()) is ComputedElement
    assert obj.get_boundary_shape()._area == pytest.approx(3.14159 * 9.0)
