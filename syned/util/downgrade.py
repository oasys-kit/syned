"""
Downgrade: convert objects of a package built on syned (wofryimpl, shadow4...) into plain syned objects,
e.g. to write a json file that any syned-based program can read.

Each object becomes the first syned class in its class hierarchy (WOSlit1D -> Slit, WOLightSource ->
LightSource, WOBeamline -> Beamline) and keeps only the keys of that syned class. Objects whose only syned
ancestor is the generic OpticalElement (no specific syned class) become a Screen with the same name. What is
dropped is listed in a report.

An optical element can define to_syned_coordinates(coordinates) to give the syned coordinates of its
beamline element, when the package stores the distances elsewhere (e.g. wofry 1D mirrors propagate p and q
themselves and sit at p = q = 0 in the beamline).

An object can define to_syned_object() to give its syned equivalent itself, when it is not the first syned
class in its hierarchy (e.g. a shadow4 screen is a Slit, a BeamStopper, a Filter or a Screen depending on its
flags).

The extra entries that a beamline element writes in its json dictionary (e.g. the movements of shadow4) are
dropped and listed in the report.

Command line (the packages of the file must be imported, with --import):

    python -m syned.util.downgrade in.json out.json --import wofryimpl
"""
import argparse
import importlib
import sys

from syned.syned_object import SynedObject, JSON_RESERVED_KEYS
from syned.beamline.beamline_element import BeamlineElement
from syned.beamline.optical_element import OpticalElement
from syned.beamline.optical_elements.ideal_elements.screen import Screen
from syned.util.json_tools import load_from_json_file


def syned_class_of(obj):
    """First syned class (module syned.*) in the class hierarchy of obj."""
    for cls in type(obj).__mro__:
        if cls.__module__.split(".")[0] == "syned" and issubclass(cls, SynedObject):
            return cls
    return None


def _describe(obj):
    name = getattr(obj, "_name", None)
    return type(obj).__name__ + ("" if name in (None, "") else " '%s'" % name)


def _downgrade_value(value, report):
    if isinstance(value, SynedObject): return _downgrade_object(value, report)
    if isinstance(value, list):        return [_downgrade_value(v, report) for v in value]
    if isinstance(value, tuple):       return tuple(_downgrade_value(v, report) for v in value)
    if isinstance(value, dict):        return {k: _downgrade_value(v, report) for k, v in value.items()}
    return value


def _downgrade_object(obj, report):
    syned_class = syned_class_of(obj)

    if isinstance(obj, BeamlineElement):
        optical_element = obj.get_optical_element()
        coordinates = obj.get_coordinates()
        if hasattr(optical_element, "to_syned_coordinates"):
            coordinates = optical_element.to_syned_coordinates(coordinates)
        if type(obj) is not BeamlineElement:
            extra = [key for key, value in obj.to_dictionary().items()
                     if key not in JSON_RESERVED_KEYS and key not in BeamlineElement().keys() and value is not None]
            if extra:
                report.append("%s of %s: not kept: %s" % (type(obj).__name__, _describe(optical_element), ", ".join(extra)))
        return BeamlineElement(optical_element=_downgrade_value(optical_element, report),
                               coordinates=_downgrade_value(coordinates, report))

    if hasattr(obj, "to_syned_object"):
        new = obj.to_syned_object()
        if syned_class_of(new) is not type(new):
            raise TypeError("%s.to_syned_object() must return a syned object" % type(obj).__name__)
        report.append("%s -> %s" % (_describe(obj), type(new).__name__))
        return _downgrade_value(new, report)

    if syned_class is OpticalElement and type(obj) is not OpticalElement:
        report.append("%s: no syned equivalent, replaced by a Screen" % _describe(obj))
        return Screen(name=obj.get_name())

    keys = list(obj.keys()) if obj.keys() is not None else []
    new = syned_class()
    new_keys = list(new.keys()) if new.keys() is not None else []
    for key in new_keys:
        if key in keys:
            new.set_value_from_key_name(key, _downgrade_value(obj.get_value_from_key_name(key), report))

    if syned_class is not type(obj):
        dropped = [key for key in keys if key not in new_keys]
        report.append("%s -> %s%s" % (_describe(obj), syned_class.__name__,
                                      "" if not dropped else " (not kept: %s)" % ", ".join(dropped)))
    return new


def downgrade(obj):
    """
    Convert obj (and everything it contains) into plain syned objects.

    Parameters
    ----------
    obj : instance of SynedObject (a beamline, a beamline element, a light source, an optical element...)

    Returns
    -------
    tuple
        (syned object, report): the report is a list of strings, one per converted object.
    """
    report = []
    return _downgrade_value(obj, report), report


def downgrade_file(file_in, file_out):
    """Load a json file (its packages must be imported), downgrade it and write it. Returns the report."""
    syned_obj, report = downgrade(load_from_json_file(file_in))
    syned_obj.to_json(file_out)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m syned.util.downgrade",
                                     description="Convert a json file of a syned-based package into plain syned.")
    parser.add_argument("file_in")
    parser.add_argument("file_out")
    parser.add_argument("--import", dest="packages", action="append", default=[], metavar="PACKAGE",
                        help="package to import before loading (e.g. wofryimpl); can be repeated")
    args = parser.parse_args(argv)
    for package in args.packages: importlib.import_module(package)
    for line in downgrade_file(args.file_in, args.file_out): print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
