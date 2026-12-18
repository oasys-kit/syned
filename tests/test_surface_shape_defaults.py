"""
Optical elements with a surface shape: omitted or None surface_shape gives a new SurfaceShape() for each element.
"""
import pytest

from conftest import assert_json_roundtrip
from syned.beamline.shape import SurfaceShape, Sphere, Convexity
from syned.beamline.optical_element_with_surface_shape import OpticalElementsWithSurfaceShape
from syned.beamline.optical_elements.mirrors.mirror import Mirror
from syned.beamline.optical_elements.crystals.crystal import Crystal
from syned.beamline.optical_elements.gratings.grating import Grating, GratingVLS, GratingBlaze, GratingLamellar
from syned.beamline.optical_elements.multilayers.multilayer import Multilayer
from syned.beamline.optical_elements.refractors.interface import Interface
from syned.util.json_tools import load_from_json_text

CLASSES = [OpticalElementsWithSurfaceShape, Mirror, Crystal, Grating, GratingVLS, GratingBlaze, GratingLamellar,
           Multilayer, Interface]
IDS = [c.__name__ for c in CLASSES]


@pytest.mark.parametrize("cls", CLASSES, ids=IDS)
def test_omitted_surface_shape(cls):
    a, b = cls(), cls()
    assert type(a.get_surface_shape()) is SurfaceShape
    assert a.get_surface_shape() is not b.get_surface_shape()
    a.get_surface_shape()._convexity = Convexity.DOWNWARD
    assert b.get_surface_shape().get_convexity() == Convexity.UPWARD
    assert cls().get_surface_shape().get_convexity() == Convexity.UPWARD


@pytest.mark.parametrize("cls", CLASSES, ids=IDS)
def test_none_surface_shape(cls):
    assert type(cls(surface_shape=None).get_surface_shape()) is SurfaceShape


@pytest.mark.parametrize("cls", CLASSES, ids=IDS)
def test_given_surface_shape_is_kept(cls):
    shape = Sphere(radius=3.0)
    oe = cls(surface_shape=shape)
    assert oe.get_surface_shape() is shape
    if cls is not OpticalElementsWithSurfaceShape:  # abstract base: declares no surface_shape key
        assert_json_roundtrip(oe)


def test_json_with_null_surface_shape():
    # files with "surface_shape": null load as SurfaceShape() (set_surface_shape(None) behaviour)
    obj = load_from_json_text('{"CLASS_NAME": "Mirror", "name": "m", "surface_shape": null, "boundary_shape": null}')
    assert type(obj.get_surface_shape()) is SurfaceShape
