"""
Every SynedObject class built with its default constructor must survive to_json -> load -> to_json.
"""
import pytest

from conftest import all_syned_classes, assert_json_roundtrip

CLASSES = all_syned_classes()

# Known failures today (to be fixed in step 2 of the plan). strict=True: the test turns red when fixed,
# so the marker must then be removed.
KNOWN_FAILURES = {
}

# Classes that cannot be built without arguments (abstract-like bases).
NO_DEFAULT_CONSTRUCTOR = {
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
    shared = []
    for k, v in vars(a).items():
        w = vars(b).get(k)
        if isinstance(v, (SynedObject, list)) and v is w:
            shared.append(k)
        elif isinstance(v, list) and isinstance(w, list):  # e.g. surface_shapes: [SurfaceShape()]
            shared += ["%s[%d]" % (k, i) for i, (x, y) in enumerate(zip(v, w)) if isinstance(x, SynedObject) and x is y]
    return shared


# Known classes with mutable default arguments (to be fixed in step 2).
MUTABLE_DEFAULTS = {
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
