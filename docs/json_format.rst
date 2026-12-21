=================
SYNED json format
=================

Any syned object (light source, optical element, shape, full beamline...) can be written to a json file
with ``to_json()`` and read back with the functions in ``syned.util.json_tools``.
Packages built on syned (e.g. shadow4, wofry) use the same format for their own classes.

Writing and reading
-------------------

.. code-block:: python

    from syned.util.json_tools import load_from_json_file

    beamline.to_json("beamline.json")            # write (returns also the json text)
    beamline2 = load_from_json_file("beamline.json")

``load_from_json_text(text)`` and ``load_from_json_url(url)`` read from a string or a URL.

Structure
---------

Every object is a json dictionary:

.. code-block:: json

    {
        "CLASS_NAME": "Mirror",
        "CLASS_MODULE": "syned.beamline.optical_elements.mirrors.mirror",
        "SYNED_JSON_VERSION": 1,
        "name": "M1",
        "boundary_shape": {
            "CLASS_NAME": "Rectangle",
            "CLASS_MODULE": "syned.beamline.shape",
            "x_left": -0.01,
            "x_right": 0.01,
            "y_bottom": -0.02,
            "y_top": 0.02
        },
        "surface_shape": {
            "CLASS_NAME": "Sphere",
            "CLASS_MODULE": "syned.beamline.shape",
            "radius": 12.5,
            "convexity": 0
        },
        "coating": "Rh",
        "coating_thickness": 5e-08
    }

* ``CLASS_NAME`` (required): the python class name.
* ``CLASS_MODULE`` (optional, since version 1): the python module of the class. It removes the ambiguity
  when two packages have classes with the same name.
* ``SYNED_JSON_VERSION`` (top-level object only, since version 1): the version of the format.
  A file without it is version 0.
* the other entries are the *keys* of the object, as given by ``obj.keys()``; their meaning and units are
  shown by ``obj.info()``. Units are SI (m, rad, eV, A...) unless written otherwise in ``info()``.

Values can be numbers, strings, ``null``, lists (of any values, objects included), dictionaries, nested
objects (a dictionary with ``CLASS_NAME``), and numpy arrays (stored by json_tricks as
``{"__ndarray__": [...], "dtype": ..., "shape": ...}``).

A beamline is a ``Beamline`` object with a ``light_source`` and a ``beamline_elements_list``; each element is a
``BeamlineElement`` with an ``optical_element`` and its ``coordinates`` (``ElementCoordinates``: ``p``, ``q``,
``angle_radial``, ``angle_radial_out``, ``angle_azimuthal``).

How a file is read
------------------

1. The class of each object is found:

   * with ``CLASS_MODULE``, if the module belongs to a package that is **already imported** (syned is always
     imported; for a shadow4 file, ``import shadow4`` before loading). A json file never triggers the import of a
     new package;
   * otherwise with ``CLASS_NAME``, among the syned classes and the classes given with the ``extra_packages``
     (list of packages) or ``exec_commands`` (import statements) keywords. This is how files of version 0 are read.

2. The object is created by the class method ``from_json_dictionary(dictionary, decode)``. The default
   (``SynedObject``) creates the object with its default constructor and sets the keys found in the file.
   Keys of the file that the class does not define are ignored with a warning; keys missing in the file keep
   their default values.

Compatibility
-------------

* Files of version 0 (previous syned versions) are read without changes.
* Files of version 1 can be read by previous syned versions (they ignore ``CLASS_MODULE`` and
  ``SYNED_JSON_VERSION``), for classes that these versions know.
* Reading a file of a newer version gives a warning.

Extending the format in other packages
--------------------------------------

A class derived from ``SynedObject`` is written and read automatically if:

* its data are declared as keys with ``_set_support_text()`` / ``_add_support_text()``, each key ``k`` being
  stored in the attribute ``self._k``;
* it can be created without arguments (``cls()``).

A class whose state cannot be rebuilt this way (e.g. the constructor computes internal data from its arguments)
overrides ``to_dictionary()`` to write additional entries and the class method ``from_json_dictionary()`` to
rebuild the object:

.. code-block:: python

    class MyElement(SynedObject):
        def __init__(self, radius=1.0):
            self._radius = radius
            self._area = numpy.pi * radius ** 2       # derived: not saved
            self._set_support_text([("radius", "radius", "m")])

        @classmethod
        def from_json_dictionary(cls, dictionary, decode):
            return cls(radius=decode(dictionary["radius"]))

``decode(value)`` converts the nested json values (objects, lists, dictionaries) into python objects.

Converting to plain syned (downgrade)
-------------------------------------

A file written by a package built on syned (wofryimpl, shadow4...) can only be read where that package is
installed. ``syned.util.downgrade`` converts it into plain syned objects, readable by any syned-based program:

.. code-block:: python

    from syned.util.downgrade import downgrade

    syned_beamline, report = downgrade(wofry_beamline)   # report: list of what was converted or dropped

or, from the command line (``--import`` names the packages needed to read the file)::

    python -m syned.util.downgrade wofry_beamline.json syned_beamline.json --import wofryimpl

Each object becomes the first syned class of its class hierarchy (e.g. ``WOSlit1D`` becomes ``Slit``) and
keeps only the keys of that class; an object whose only syned ancestor is the generic ``OpticalElement``
becomes a ``Screen`` with the same name. An optical element can define ``to_syned_coordinates(coordinates)``
when its package stores the element distances elsewhere (e.g. wofry 1D mirrors propagate p and q themselves).
An object can define ``to_syned_object()`` to give its syned equivalent itself, when it is not the first syned
class of its hierarchy (e.g. a shadow4 screen is a ``Screen``, ``Slit``, ``BeamStopper`` or ``Filter`` depending
on its flags). The extra entries that a beamline element writes in its json dictionary (e.g. the shadow4
movements) are dropped and listed in the report.

The opposite conversion (plain syned to a package, e.g. ``wofryimpl.util.json_upgrade``, ``shadow4.tools.json_upgrade``) belongs to each package,
because it needs choices that syned does not describe (1D or 2D, wavefront settings, propagators...).
