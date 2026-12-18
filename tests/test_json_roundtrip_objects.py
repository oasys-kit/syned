"""
Round trip of syned objects built with NON-default values (defaults can hide lost keys).
"""
import numpy
import pytest

from conftest import assert_json_roundtrip

from syned.beamline.shape import (Convexity, Direction, Plane, Conic, Sphere, SphericalCylinder,
                                  Ellipsoid, EllipticalCylinder, Hyperboloid, HyperbolicCylinder,
                                  Paraboloid, ParabolicCylinder, Toroid, NumericalMesh,
                                  Rectangle, Ellipse, TwoEllipses, Circle, Polygon, MultiplePatch,
                                  DoubleRectangle, DoubleEllipse, DoubleCircle)
from syned.beamline.optical_elements.mirrors.mirror import Mirror
from syned.beamline.optical_elements.crystals.crystal import Crystal, DiffractionGeometry
from syned.beamline.optical_elements.gratings.grating import Grating, GratingVLS, GratingBlaze, GratingLamellar
from syned.beamline.optical_elements.multilayers.multilayer import Multilayer
from syned.beamline.optical_elements.absorbers.filter import Filter
from syned.beamline.optical_elements.absorbers.filter_with_density import FilterWithDensity
from syned.beamline.optical_elements.absorbers.filter_block import FilterBlock
from syned.beamline.optical_elements.absorbers.filter_box import FilterBox
from syned.beamline.optical_elements.absorbers.holed_filter import HoledFilter
from syned.beamline.optical_elements.absorbers.slit import Slit
from syned.beamline.optical_elements.absorbers.beam_stopper import BeamStopper
from syned.beamline.optical_elements.refractors.lens import Lens
from syned.beamline.optical_elements.refractors.crl import CRL
from syned.beamline.optical_elements.refractors.interface import Interface
from syned.beamline.optical_elements.ideal_elements.screen import Screen
from syned.beamline.optical_elements.ideal_elements.ideal_lens import IdealLens
from syned.beamline.optical_elements.ideal_elements.ideal_fzp import IdealFZP

LIST_NOT_ENCODED = "list of SynedObjects not encoded by SynedObject.to_dictionary()"
DOUBLE_PATCH = "support keys are not attributes: values lost on reload"
NO_KEYS = "NumericalMesh declares no support keys: xx, yy, zz, surface_data_file are not saved"

def xfail(obj, reason):
    return pytest.param(obj, marks=pytest.mark.xfail(reason=reason, strict=True))

#
# shapes
#
SURFACE_SHAPES = {
    "Plane":              Plane(),
    "Conic":              Conic(conic_coefficients=[1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0]),
    "Sphere":             Sphere(radius=12.5, convexity=Convexity.DOWNWARD),
    "SphericalCylinder":  SphericalCylinder(radius=3.3, convexity=Convexity.DOWNWARD, cylinder_direction=Direction.SAGITTAL),
    "Ellipsoid":          Ellipsoid(min_axis=0.1, maj_axis=20.0, p_focus=15.0, convexity=Convexity.DOWNWARD),
    "EllipticalCylinder": EllipticalCylinder(min_axis=0.1, maj_axis=20.0, p_focus=15.0, convexity=Convexity.DOWNWARD,
                                             cylinder_direction=Direction.SAGITTAL),
    "Hyperboloid":        Hyperboloid(min_axis=0.2, maj_axis=10.0, p_focus=5.0, convexity=Convexity.DOWNWARD),
    "HyperbolicCylinder": HyperbolicCylinder(min_axis=0.2, maj_axis=10.0, p_focus=5.0, convexity=Convexity.DOWNWARD,
                                             cylinder_direction=Direction.SAGITTAL),
    "Paraboloid":         Paraboloid(parabola_parameter=0.3, at_infinity=1, pole_to_focus=7.0, convexity=Convexity.DOWNWARD),
    "ParabolicCylinder":  ParabolicCylinder(parabola_parameter=0.3, at_infinity=1, pole_to_focus=7.0,
                                            convexity=Convexity.DOWNWARD, cylinder_direction=Direction.SAGITTAL),
    "Toroid":             Toroid(min_radius=0.05, maj_radius=100.0),
    "NumericalMesh":      NumericalMesh(xx=numpy.linspace(-1, 1, 5), yy=numpy.linspace(-2, 2, 7),
                                        zz=numpy.arange(35.0).reshape(5, 7), surface_data_file="mesh.h5"),
}

BOUNDARY_SHAPES = {
    "Rectangle":       Rectangle(x_left=-1e-3, x_right=2e-3, y_bottom=-3e-3, y_top=4e-3),
    "Ellipse":         Ellipse(a_axis_min=-1e-3, a_axis_max=2e-3, b_axis_min=-3e-3, b_axis_max=4e-3),
    "TwoEllipses":     TwoEllipses(1e-3, 2e-3, 3e-3, 4e-3, 5e-3, 6e-3, 7e-3, 8e-3),
    "Circle":          Circle(radius=1e-3, x_center=2e-4, y_center=-3e-4),
    "Polygon":         Polygon(x=[0.0, 1e-3, 1e-3, 0.0], y=[0.0, 0.0, 2e-3, 2e-3]),
    "MultiplePatch":   MultiplePatch(patch_list=[Rectangle(-1, 1, -2, 2), Circle(0.5, 0.1, 0.2),
                                                 Ellipse(-1, 1, -2, 2)]),
    "DoubleRectangle": DoubleRectangle(-1.0, 0.0, -2.0, 0.0, 0.1, 1.0, 0.2, 2.0),
    "DoubleEllipse":   DoubleEllipse(-1.0, 0.0, -2.0, 0.0, 0.1, 1.0, 0.2, 2.0),
    "DoubleCircle":    DoubleCircle(1.0, 0.1, 0.2, 2.0, 0.3, 0.4),
}
BOUNDARY_FAILURES = {"DoubleRectangle", "DoubleEllipse", "DoubleCircle"}


@pytest.mark.parametrize("shape", [xfail(v, NO_KEYS) if k == "NumericalMesh" else v
                                   for k, v in SURFACE_SHAPES.items()], ids=list(SURFACE_SHAPES))
def test_surface_shape(shape):
    assert_json_roundtrip(shape)


@pytest.mark.parametrize("shape", [xfail(v, DOUBLE_PATCH) if k in BOUNDARY_FAILURES else v
                                   for k, v in BOUNDARY_SHAPES.items()], ids=list(BOUNDARY_SHAPES))
def test_boundary_shape(shape):
    assert_json_roundtrip(shape)


#
# optical elements: every surface shape in a mirror, every boundary in a slit
#
@pytest.mark.parametrize("name", [pytest.param(k, marks=pytest.mark.xfail(reason=NO_KEYS, strict=True))
                                  if k == "NumericalMesh" else k for k in SURFACE_SHAPES])
def test_mirror_with_surface_shape(name):
    assert_json_roundtrip(Mirror(name="M1", surface_shape=SURFACE_SHAPES[name],
                                 boundary_shape=BOUNDARY_SHAPES["Rectangle"], coating="Rh", coating_thickness=5e-8))


@pytest.mark.parametrize("shape", [xfail(v, DOUBLE_PATCH) if k in BOUNDARY_FAILURES else v
                                   for k, v in BOUNDARY_SHAPES.items()], ids=list(BOUNDARY_SHAPES))
def test_slit_with_boundary_shape(shape):
    assert_json_roundtrip(Slit(name="S1", boundary_shape=shape))


OPTICAL_ELEMENTS = {
    "Crystal":     Crystal(name="C1", surface_shape=Sphere(radius=2.0), boundary_shape=Rectangle(-1e-2, 1e-2, -2e-2, 2e-2),
                           material="Ge", diffraction_geometry=DiffractionGeometry.LAUE,
                           miller_index_h=3, miller_index_k=1, miller_index_l=1, asymmetry_angle=0.1, thickness=1e-4),
    "Grating":     Grating(name="G1", surface_shape=Plane(), boundary_shape=Rectangle(), ruling=1.2e6),
    "GratingVLS":  GratingVLS(name="G2", surface_shape=Sphere(30.0), boundary_shape=Rectangle(), ruling=6e5,
                              ruling_coeff_linear=1.0, ruling_coeff_quadratic=2.0, ruling_coeff_cubic=3.0,
                              ruling_coeff_quartic=4.0, coating="Au", coating_thickness=3e-8),
    "GratingBlaze": GratingBlaze(name="G3", surface_shape=Plane(), boundary_shape=Rectangle(), ruling=3e5,
                                 ruling_coeff_linear=1.0, coating="Pt", coating_thickness=2e-8,
                                 blaze_angle=0.03, antiblaze_angle=85.0),
    "GratingLamellar": GratingLamellar(name="G4", surface_shape=Plane(), boundary_shape=Rectangle(), ruling=1e6,
                                       ruling_coeff_linear=1.0, coating="Ni", coating_thickness=1e-8,
                                       height=5e-9, ratio_valley_to_period=0.6),
    "Multilayer":  Multilayer(name="ML", surface_shape=Plane(), boundary_shape=Circle(1e-2),
                              structure="[Mo/Si]x40+Si", period=70.0, Gamma=0.4),
    "Filter":      Filter(name="F1", material="Al", thickness=2e-4, boundary_shape=Rectangle()),
    "FilterWithDensity": FilterWithDensity(name="F2", material="C", thickness=1e-4, density=3.51,
                                           boundary_shape=Circle(2e-3)),
    "HoledFilter": HoledFilter(name="HF", material="Cu", thickness=5e-4, boundary_shape=Circle(1e-4)),
    "BeamStopper": BeamStopper(name="BS", boundary_shape=Circle(1e-4)),
    "Interface":   Interface(name="I1", surface_shape=Sphere(0.5), boundary_shape=Circle(1e-3),
                             material_object="Be", material_image="vacuum"),
    "Screen":      Screen(name="SC"),
    "IdealLens":   IdealLens(name="IL", focal_x=3.0, focal_y=4.0),
    "IdealFZP":    IdealFZP(name="FZP", focusing_direction=1, focal=0.5, nominal_wavelength=2e-10, diameter=2e-4),
    "Lens":        Lens(name="L1", surface_shape1=Paraboloid(parabola_parameter=1e-4),
                        surface_shape2=Paraboloid(parabola_parameter=2e-4, convexity=Convexity.DOWNWARD),
                        boundary_shape=Circle(5e-4), material="Be", thickness=3e-5),
    "CRL":         CRL(name="CRL", n_lens=10, surface_shape1=Paraboloid(parabola_parameter=1e-4),
                       surface_shape2=Paraboloid(parabola_parameter=1e-4, convexity=Convexity.DOWNWARD),
                       boundary_shape=Circle(5e-4), material="Be", thickness=3e-5, piling_thickness=1e-3),
    "FilterBox":   FilterBox(filter_blocks_list=[
                       FilterBlock(filters_list=[FilterWithDensity("a", "Al", 1e-4, 2.7),
                                                 FilterWithDensity("b", "Cu", 2e-5, 8.96)], selection=1),
                       FilterBlock(filters_list=[FilterWithDensity("c", "C", 5e-4, 3.51)], selection=None)]),
}
OE_FAILURES = {"Lens": LIST_NOT_ENCODED, "CRL": LIST_NOT_ENCODED}


@pytest.mark.parametrize("oe", [xfail(v, OE_FAILURES[k]) if k in OE_FAILURES else v
                                for k, v in OPTICAL_ELEMENTS.items()], ids=list(OPTICAL_ELEMENTS))
def test_optical_element(oe):
    assert_json_roundtrip(oe)
