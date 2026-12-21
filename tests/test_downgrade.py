"""
syned.util.downgrade: objects of a package built on syned -> plain syned objects.

The "package" is simulated with subclasses defined here (module tests.*, not syned.*).
"""
import json

import pytest

from syned.syned_object import SynedObject
from syned.beamline.beamline import Beamline
from syned.beamline.beamline_element import BeamlineElement
from syned.beamline.element_coordinates import ElementCoordinates
from syned.beamline.optical_element import OpticalElement
from syned.beamline.optical_elements.absorbers.slit import Slit
from syned.beamline.optical_elements.ideal_elements.screen import Screen
from syned.beamline.optical_elements.mirrors.mirror import Mirror
from syned.beamline.shape import Rectangle, Sphere
from syned.storage_ring.electron_beam import ElectronBeam
from syned.storage_ring.light_source import LightSource
from syned.storage_ring.magnetic_structures.undulator import Undulator
from syned.util.downgrade import downgrade, downgrade_file, syned_class_of, main
from syned.util.json_tools import load_from_json_text, load_from_json_file


class PkgSlit(Slit):
    def __init__(self, name="Undefined", boundary_shape=None, roughness=0.0):
        super().__init__(name=name, boundary_shape=boundary_shape)
        self._roughness = roughness
        self._add_support_text([("roughness", "roughness", "m")])


class PkgSource(LightSource):
    def __init__(self, name="Undefined", electron_beam=None, magnetic_structure=None, points=100):
        super().__init__(name=name, electron_beam=electron_beam, magnetic_structure=magnetic_structure)
        self._points = points
        self._add_support_text([("points", "points", "")])


class PkgToolbox(OpticalElement):  # no specific syned class
    def __init__(self, name="Undefined", shift=0.0):
        super().__init__(name=name)
        self._shift = shift
        self._add_support_text([("shift", "shift", "m")])


class PkgMirror(Mirror):  # keeps p, q inside the element and sits at p = q = 0
    def __init__(self, name="Undefined", surface_shape=None, boundary_shape=None, coating=None, coating_thickness=None,
                 distances=(0.0, 0.0)):
        super().__init__(name=name, surface_shape=surface_shape, boundary_shape=boundary_shape, coating=coating,
                         coating_thickness=coating_thickness)
        self._distances = list(distances)
        self._add_support_text([("distances", "p, q", "m")])

    def to_syned_coordinates(self, coordinates):
        return ElementCoordinates(p=self._distances[0], q=self._distances[1], angle_radial=coordinates.angle_radial(),
                                  angle_azimuthal=coordinates.angle_azimuthal())


class PkgBeamline(Beamline):
    def __init__(self, light_source=None, beamline_elements_list=None, settings=None):
        super().__init__(light_source=light_source, beamline_elements_list=beamline_elements_list)
        self._settings = [] if settings is None else settings
        self._add_support_text([("settings", "settings", "")])


def package_beamline():
    beamline = PkgBeamline(light_source=PkgSource(name="src", electron_beam=ElectronBeam(energy_in_GeV=6.0),
                                                  magnetic_structure=Undulator(K_vertical=1.2), points=55),
                           settings=[{"magnification": 2.0}])
    beamline.append_beamline_element(BeamlineElement(PkgSlit(name="s1", boundary_shape=Rectangle(-1e-3, 1e-3, -2e-3, 2e-3),
                                                             roughness=1e-9), ElementCoordinates(p=10.0, q=1.0)))
    beamline.append_beamline_element(BeamlineElement(PkgMirror(name="m1", surface_shape=Sphere(radius=500.0), coating="Pt",
                                                               distances=(2.0, 3.0)),
                                                     ElementCoordinates(p=0.0, q=0.0, angle_radial=1.5677963)))
    beamline.append_beamline_element(BeamlineElement(PkgToolbox(name="tb", shift=1e-6), ElementCoordinates(p=1.0)))
    beamline.append_beamline_element(BeamlineElement(Screen(name="plain"), ElementCoordinates(p=4.0)))
    return beamline


def classes_in(dictionary):
    """All CLASS_MODULE values of a json dictionary."""
    found = set()
    def walk(value):
        if isinstance(value, dict):
            if "CLASS_MODULE" in value: found.add(value["CLASS_MODULE"])
            for v in value.values(): walk(v)
        elif isinstance(value, list):
            for v in value: walk(v)
    walk(dictionary)
    return found


def test_syned_class_of():
    assert syned_class_of(PkgSlit()) is Slit
    assert syned_class_of(PkgToolbox()) is OpticalElement
    assert syned_class_of(Slit()) is Slit


def test_beamline_becomes_plain_syned():
    syned_beamline, report = downgrade(package_beamline())
    dictionary = json.loads(syned_beamline.to_json())
    assert all(module.startswith("syned.") for module in classes_in(dictionary))
    assert type(syned_beamline) is Beamline
    assert [type(e.get_optical_element()) for e in syned_beamline.get_beamline_elements()] == [Slit, Mirror, Screen, Screen]
    assert type(load_from_json_text(syned_beamline.to_json())) is Beamline  # readable without the package

    joined = "\n".join(report)
    assert "PkgBeamline -> Beamline (not kept: settings)" in joined
    assert "PkgSource 'src' -> LightSource (not kept: points)" in joined
    assert "PkgSlit 's1' -> Slit (not kept: roughness)" in joined
    assert "PkgToolbox 'tb': no syned equivalent, replaced by a Screen" in joined
    assert "Screen 'plain'" not in joined  # already syned: nothing to report


def test_syned_keys_are_kept():
    syned_beamline, _ = downgrade(package_beamline())
    source = syned_beamline.get_light_source()
    assert (type(source), source.get_name()) == (LightSource, "src")
    assert source.get_electron_beam().energy() == 6.0 and source.get_magnetic_structure().K_vertical() == 1.2
    slit = syned_beamline.get_beamline_element_at(0)
    assert slit.get_optical_element().get_boundary_shape().get_boundaries() == (-1e-3, 1e-3, -2e-3, 2e-3)
    assert slit.get_coordinates().p() == 10.0
    mirror = syned_beamline.get_beamline_element_at(1).get_optical_element()
    assert (mirror.get_surface_shape().get_radius(), mirror._coating, mirror.get_name()) == (500.0, "Pt", "m1")
    assert syned_beamline.get_beamline_element_at(2).get_optical_element().get_name() == "tb"


def test_to_syned_coordinates_hook():
    syned_beamline, _ = downgrade(package_beamline())
    coordinates = syned_beamline.get_beamline_element_at(1).get_coordinates()
    assert (coordinates.p(), coordinates.q(), coordinates.angle_radial()) == (2.0, 3.0, 1.5677963)


def test_original_not_modified():
    beamline = package_beamline()
    before = beamline.to_json()
    downgrade(beamline)
    assert beamline.to_json() == before


def test_plain_syned_unchanged():
    beamline = Beamline(light_source=LightSource(name="ls"))
    beamline.append_beamline_element(BeamlineElement(Slit(name="s", boundary_shape=Rectangle()), ElementCoordinates(p=3.0)))
    syned_beamline, report = downgrade(beamline)
    assert report == []
    assert syned_beamline.to_json() == beamline.to_json()


def test_downgrade_file_and_command_line(tmp_path):
    file_in, file_out = str(tmp_path / "in.json"), str(tmp_path / "out.json")
    package_beamline().to_json(file_in)
    report = downgrade_file(file_in, file_out)
    assert any("PkgSlit" in line for line in report)
    assert type(load_from_json_file(file_out)) is Beamline
    assert main([file_in, str(tmp_path / "out2.json"), "--import", "json"]) == 0
    assert json.load(open(tmp_path / "out2.json")) == json.load(open(file_out))
