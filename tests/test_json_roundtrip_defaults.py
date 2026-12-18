"""
Every SynedObject class built with its default constructor must survive to_json -> load -> to_json.
"""
import pytest

from conftest import all_syned_classes, assert_json_roundtrip

CLASSES = all_syned_classes()

# Known failures today (to be fixed in step 2 of the plan). strict=True: the test turns red when fixed,
# so the marker must then be removed.
KNOWN_FAILURES = {
    "CRL":  "list of SurfaceShape (surface_shapes) is not encoded by SynedObject.to_dictionary()",
    "Lens": "list of SurfaceShape (surface_shapes) is not encoded by SynedObject.to_dictionary()",
    "DoubleRectangle": "support keys (x_left1...) are not attributes: values lost on reload",
    "DoubleEllipse":   "support keys (a_axis_min1...) are not attributes: values lost on reload",
    "DoubleCircle":    "support keys (radius1...) are not attributes: values lost on reload",
}

# Classes that cannot be built without arguments (abstract-like bases).
NO_DEFAULT_CONSTRUCTOR = {
    "OpticalElementsWithSurfaceShape": "__init__ requires 'name'",
}


def _params():
    for name, cls in CLASSES.items():
        marks = []
        if name in KNOWN_FAILURES:
            marks.append(pytest.mark.xfail(reason=KNOWN_FAILURES[name], strict=True))
        if name in NO_DEFAULT_CONSTRUCTOR:
            marks.append(pytest.mark.skip(reason=NO_DEFAULT_CONSTRUCTOR[name]))
        yield pytest.param(cls, id=name, marks=marks)


def test_classes_found():
    # sanity check of the discovery mechanism
    assert len(CLASSES) > 50
    for name in ["Beamline", "BeamlineElement", "LightSource", "ElectronBeam", "Mirror", "Rectangle"]:
        assert name in CLASSES


@pytest.mark.parametrize("cls", list(_params()))
def test_default_roundtrip(cls):
    assert_json_roundtrip(cls())


def _shared_default_attributes(cls):
    """Names of attributes that are the very same SynedObject in two default instances."""
    from syned.syned_object import SynedObject
    a, b = cls(), cls()
    return [k for k, v in vars(a).items() if isinstance(v, (SynedObject, list)) and v is vars(b).get(k)]


# Known classes with mutable default arguments (to be fixed in step 2).
MUTABLE_DEFAULTS = {
    "Beamline":        "light_source=LightSource()",
    "BeamlineElement": "optical_element=OpticalElement(), coordinates=ElementCoordinates()",
    "Grating":         "boundary_shape=BoundaryShape()",
    "GratingVLS":      "boundary_shape=BoundaryShape()",
    "GratingBlaze":    "boundary_shape=BoundaryShape()",
    "GratingLamellar": "boundary_shape=BoundaryShape()",
}


def _params_shared():
    for name, cls in CLASSES.items():
        if name in NO_DEFAULT_CONSTRUCTOR: continue
        marks = []
        if name in MUTABLE_DEFAULTS:
            marks.append(pytest.mark.xfail(reason="mutable default argument: " + MUTABLE_DEFAULTS[name], strict=True))
        yield pytest.param(cls, id=name, marks=marks)


@pytest.mark.parametrize("cls", list(_params_shared()))
def test_default_instances_do_not_share_objects(cls):
    # Two instances created with defaults must not share mutable sub-objects (mutable default arguments).
    assert _shared_default_attributes(cls) == []
