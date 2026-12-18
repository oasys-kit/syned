"""
Round trip of light sources and full beamlines (the objects exchanged with shadow4, wofry, OASYS).
"""
import pytest

from conftest import assert_json_roundtrip, json_roundtrip

from syned.storage_ring.electron_beam import ElectronBeam
from syned.storage_ring.light_source import LightSource
from syned.storage_ring.empty_light_source import EmptyLightSource
from syned.storage_ring.magnetic_structures.bending_magnet import BendingMagnet
from syned.storage_ring.magnetic_structures.undulator import Undulator
from syned.storage_ring.magnetic_structures.wiggler import Wiggler
from syned.beamline.beamline import Beamline
from syned.beamline.beamline_element import BeamlineElement
from syned.beamline.element_coordinates import ElementCoordinates
from syned.beamline.shape import Rectangle, Circle, Plane, Sphere, Ellipsoid, Toroid, Convexity
from syned.beamline.optical_elements.ideal_elements.screen import Screen
from syned.beamline.optical_elements.ideal_elements.ideal_lens import IdealLens
from syned.beamline.optical_elements.absorbers.filter import Filter
from syned.beamline.optical_elements.absorbers.slit import Slit
from syned.beamline.optical_elements.absorbers.beam_stopper import BeamStopper
from syned.beamline.optical_elements.mirrors.mirror import Mirror
from syned.beamline.optical_elements.crystals.crystal import Crystal
from syned.beamline.optical_elements.gratings.grating import GratingVLS
from syned.beamline.optical_elements.multilayers.multilayer import Multilayer


def ebs_electron_beam():
    eb = ElectronBeam(energy_in_GeV=6.0, energy_spread=9.3e-4, current=0.2, number_of_bunches=1)
    eb.set_sigmas_all(sigma_x=30.2e-6, sigma_xp=4.4e-6, sigma_y=3.6e-6, sigma_yp=1.4e-6)
    eb.set_dispersion_all(eta_x=0.01, etap_x=0.002, eta_y=0.0, etap_y=0.0)
    return eb


LIGHT_SOURCES = {
    "BendingMagnet": LightSource("BM", ebs_electron_beam(), BendingMagnet(radius=23.5, magnetic_field=0.86, length=0.1)),
    "Undulator":     LightSource("U18", ebs_electron_beam(),
                                 Undulator(K_vertical=1.5, K_horizontal=0.2, period_length=0.018, number_of_periods=111)),
    "Wiggler":       LightSource("W150", ebs_electron_beam(),
                                 Wiggler(K_vertical=20.0, K_horizontal=0.0, period_length=0.15, number_of_periods=10)),
    "Empty":         EmptyLightSource(name="nothing"),
}


@pytest.mark.parametrize("light_source", list(LIGHT_SOURCES.values()), ids=list(LIGHT_SOURCES))
def test_light_source(light_source):
    assert_json_roundtrip(light_source)


def full_beamline():
    oes = [
        (Screen("screen"),                                                   ElementCoordinates(p=10.0)),
        (Slit("slit", boundary_shape=Rectangle(-1e-4, 2e-4, -3e-4, 4e-4)),   ElementCoordinates(p=1.0)),
        (BeamStopper("stopper", boundary_shape=Circle(1e-5)),                ElementCoordinates(p=0.5)),
        (Filter("filter", material="Be", thickness=5e-4),                    ElementCoordinates(p=0.5)),
        (IdealLens("lens", focal_x=10.0, focal_y=5.0),                       ElementCoordinates(p=1.0, q=2.0)),
        (Mirror("m1", surface_shape=Ellipsoid(0.1, 20.0, 15.0), boundary_shape=Rectangle(),
                coating="Rh", coating_thickness=5e-8),
         ElementCoordinates(p=15.0, q=5.0, angle_radial=1.5677, angle_azimuthal=1.5708)),
        (Mirror("m2", surface_shape=Toroid(0.05, 100.0), boundary_shape=Rectangle()),
         ElementCoordinates(p=1.0, q=1.0, angle_radial=1.5677, angle_radial_out=1.5680, angle_azimuthal=3.1416)),
        (Crystal("dcm", surface_shape=Plane(), material="Si", miller_index_h=1, miller_index_k=1, miller_index_l=1),
         ElementCoordinates(p=2.0, q=0.0, angle_radial=1.2, angle_azimuthal=0.0)),
        (Multilayer("ml", surface_shape=Sphere(50.0, convexity=Convexity.DOWNWARD), structure="[W/B4C]x100",
                    period=25.0, Gamma=0.45),
         ElementCoordinates(p=1.0, q=1.0, angle_radial=1.56)),
        (GratingVLS("grating", surface_shape=Plane(), boundary_shape=Rectangle(), ruling=1.2e6,
                    ruling_coeff_linear=0.1), ElementCoordinates(p=3.0, q=4.0, angle_radial=1.55)),
    ]
    beamline = Beamline(light_source=LIGHT_SOURCES["Undulator"])
    for oe, coordinates in oes:
        beamline.append_beamline_element(BeamlineElement(optical_element=oe, coordinates=coordinates))
    return beamline


def test_beamline_full():
    beamline = full_beamline()
    beamline2 = assert_json_roundtrip(beamline)
    assert beamline2.get_beamline_elements_number() == beamline.get_beamline_elements_number()
    for i in range(beamline.get_beamline_elements_number()):
        assert beamline2.get_beamline_element_at(i).get_optical_element().get_name() == \
               beamline.get_beamline_element_at(i).get_optical_element().get_name()


def test_beamline_empty():
    assert_json_roundtrip(Beamline(light_source=LIGHT_SOURCES["BendingMagnet"]))


def test_beamline_json_to_file(tmp_path):
    from syned.util.json_tools import load_from_json_file
    from conftest import assert_same_value
    beamline = full_beamline()
    file_name = str(tmp_path / "beamline.json")
    beamline.to_json(file_name)
    assert_same_value(beamline, load_from_json_file(file_name))


MUTABLE_DEFAULT = "mutable default argument in __init__: instances share the same default object"


@pytest.mark.xfail(reason=MUTABLE_DEFAULT, strict=True)
def test_beamline_does_not_share_default_light_source():
    # Beamline(light_source=LightSource()) is a mutable default argument
    b1, b2 = Beamline(), Beamline()
    assert b1.get_light_source() is not b2.get_light_source()


@pytest.mark.xfail(reason=MUTABLE_DEFAULT, strict=True)
def test_beamline_element_does_not_share_defaults():
    # BeamlineElement(optical_element=OpticalElement(), coordinates=ElementCoordinates()) are mutable defaults
    e1, e2 = BeamlineElement(), BeamlineElement()
    assert e1.get_coordinates() is not e2.get_coordinates()
    assert e1.get_optical_element() is not e2.get_optical_element()


def test_reloaded_objects_are_independent():
    _, beamline2 = json_roundtrip(full_beamline())
    _, beamline3 = json_roundtrip(full_beamline())
    beamline2.get_beamline_element_at(0).get_coordinates().set_p_and_q(p=99.0, q=99.0)
    assert beamline3.get_beamline_element_at(0).get_coordinates().p() == 10.0
