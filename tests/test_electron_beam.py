"""
ElectronBeam: twiss <-> moments, sigmas, dispersion, deprecated API (replaces the old syned/__test/test.py).
"""
import numpy
import pytest

from conftest import assert_json_roundtrip
from syned.storage_ring.electron_beam import ElectronBeam


def test_pencil_beam():
    eb = ElectronBeam.initialize_as_pencil_beam(energy_in_GeV=6.0, current=0.2)
    assert eb.energy() == 6.0 and eb.current() == 0.2
    assert eb.get_sigmas_all() == (0.0, 0.0, 0.0, 0.0)
    assert not eb.has_dispersion()
    with pytest.warns(UserWarning):
        assert eb.get_twiss_all() == (0.0, 0.0, 0.0, 0.0, 0.0, 0.0)


@pytest.mark.parametrize("twiss", [(130e-12, 0.0, 6.9, 5e-12, 0.0, 2.6),
                                   (150e-12, 1.2, 6.0, 10e-12, -0.5, 3.0)])
def test_twiss_moments_roundtrip(twiss):
    eb = ElectronBeam(energy_in_GeV=6.0)
    eb.set_twiss_all(*twiss)
    numpy.testing.assert_allclose(eb.get_twiss_all(), twiss, rtol=1e-12, atol=1e-20)
    numpy.testing.assert_allclose(eb.emittance(dispersion=False), (twiss[0], twiss[3]), rtol=1e-12)


def test_sigmas():
    eb = ElectronBeam(energy_in_GeV=6.0)
    sigmas = (30e-6, 4e-6, 3e-6, 1.5e-6)
    eb.set_sigmas_all(*sigmas)
    numpy.testing.assert_allclose(eb.get_sigmas_all(dispersion=False), sigmas, rtol=1e-12)
    ex, ey = eb.emittance(dispersion=False)
    assert ex == pytest.approx(sigmas[0] * sigmas[1]) and ey == pytest.approx(sigmas[2] * sigmas[3])


def test_dispersion_enlarges_beam():
    eb = ElectronBeam(energy_in_GeV=6.0, energy_spread=1e-3)
    eb.set_sigmas_all(30e-6, 4e-6, 3e-6, 1.5e-6)
    eb.set_dispersion_all(eta_x=0.02, etap_x=0.001, eta_y=0.0, etap_y=0.0)
    assert eb.has_dispersion()
    assert eb.get_dispersion_all() == (0.02, 0.001, 0.0, 0.0)
    sx, sxp, sy, syp = eb.get_sigmas_all(dispersion=True)
    assert sx == pytest.approx(numpy.sqrt(30e-6 ** 2 + (0.02 * 1e-3) ** 2))
    assert sxp == pytest.approx(numpy.sqrt(4e-6 ** 2 + (0.001 * 1e-3) ** 2))
    assert (sy, syp) == pytest.approx((3e-6, 1.5e-6))


def test_deprecated_twiss_with_dispersion():
    eb = ElectronBeam.initialize_as_pencil_beam(energy_in_GeV=6.0, current=0.2)
    with pytest.warns(DeprecationWarning):
        eb.set_twiss_horizontal(1e-10, 0.0, 1.0, eta_x=1.0, etap_x=1.0)
    with pytest.warns(DeprecationWarning):
        eb.set_twiss_vertical(1e-11, 0.0, 1.0, eta_y=2.0, etap_y=3.0)
    assert eb.get_dispersion_all() == (1.0, 1.0, 2.0, 3.0)
    with pytest.warns(DeprecationWarning):
        assert eb.get_twiss_no_dispersion_all() == eb.get_twiss_all()


def test_relativistic_factors():
    eb = ElectronBeam(energy_in_GeV=6.0)
    assert eb.gamma() == pytest.approx(6.0 / 0.51099895e-3, rel=1e-6)
    assert 0.9999999 < eb.electron_speed() < 1.0


def test_json_roundtrip_with_dispersion():
    eb = ElectronBeam(energy_in_GeV=6.0, energy_spread=1e-3, current=0.2, number_of_bunches=1)
    eb.set_twiss_all(130e-12, 0.1, 6.9, 5e-12, -0.2, 2.6)
    eb.set_dispersion_all(0.02, 0.001, 0.003, 0.0004)
    assert_json_roundtrip(eb)
