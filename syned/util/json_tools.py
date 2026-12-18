"""
Functions to read/write syned objects in json files.

Notes
-----
Common syned classes are imported at module level so they are available when
loading json files.  To load objects from other packages (e.g. shadow4), pass
their import statements via the ``exec_commands`` keyword, or supply a list of
package modules via ``extra_packages`` and the import statements will be
generated automatically with :func:`get_exec_commands_for_package`.
"""

import json_tricks  # to save numpy arrays
import pkgutil, importlib, inspect, sys, warnings

from urllib.request import urlopen

import syned
from syned.syned_object import SynedObject, SYNED_JSON_VERSION


def get_exec_commands_for_package(package):
    """
    Build a string of import statements for all classes defined in a package.

    Walks every submodule of ``package`` with pkgutil (except test and private
    modules, e.g. ``tests``, ``test_*``, ``_*``) and collects classes
    whose ``__module__`` matches the submodule name (i.e. classes defined
    there, not re-exported ones).  The resulting string can be passed as
    ``exec_commands`` to the json loaders so they can instantiate objects by
    class name.

    Parameters
    ----------
    package : module
        The top-level package to inspect (e.g. ``import mypackage;
        get_exec_commands_for_package(mypackage)``).

    Returns
    -------
    str
        Newline-separated ``from <module> import <Class>, ...`` statements.
    """
    lines = []
    for _, modname, _ in pkgutil.walk_packages(
            path=package.__path__,
            prefix=package.__name__ + '.',
            onerror=lambda x: None):
        if _is_test_or_private_module(modname): continue
        try:
            module = importlib.import_module(modname)
            names = [name for name, obj in inspect.getmembers(module, inspect.isclass)
                     if obj.__module__ == modname]
            if names:
                lines.append("from {} import {}".format(modname, ", ".join(names)))
        except Exception:
            pass
    return "\n".join(lines)


def _is_test_or_private_module(modname):
    """True for modules that must not be imported by the class discovery (tests, private modules):
    importing them may have side effects (prints, calculations)."""
    for part in modname.split(".")[1:]:
        if part.startswith("_") or part in ("test", "tests") or part.startswith("test_"):
            return True
    return False


def _build_exec_commands(exec_commands, extra_packages):
    """
    Combine exec_commands string with auto-generated imports for syned and
    any extra_packages.

    syned classes are always included so that pure-syned JSON files load
    without any extra configuration.

    Parameters
    ----------
    exec_commands : str or None
    extra_packages : list of module or None

    Returns
    -------
    str
    """
    parts = [get_exec_commands_for_package(syned)]
    if exec_commands is not None:
        parts.append(exec_commands)
    if extra_packages is not None:
        for pkg in extra_packages:
            parts.append(get_exec_commands_for_package(pkg))
    return "\n".join(parts)


def load_from_json_file(file_name, exec_commands=None, extra_packages=None):
    """
    Load a syned object from a json file.

    Parameters
    ----------
    file_name : str
        Path to the JSON file.
    exec_commands : str, optional
        Import statements to execute before deserializing (e.g. for classes
        outside of syned).
    extra_packages : list of module, optional
        Additional packages whose classes should be made available during
        deserialization.  Import statements are generated automatically via
        :func:`get_exec_commands_for_package`.  Example::

            import shadow4
            obj = load_from_json_file("beamline.json", extra_packages=[shadow4])

    Returns
    -------
    instance of SynedObject
    """
    cmds = _build_exec_commands(exec_commands, extra_packages)
    with open(file_name) as f:
        text = f.read()
    return load_from_json_text(text, exec_commands=cmds)


def load_from_json_url(file_url, exec_commands=None, extra_packages=None):
    """
    Load a syned object from a remote json file.

    Parameters
    ----------
    file_url : str
        URL of the JSON file.
    exec_commands : str, optional
        Import statements to execute before deserializing.
    extra_packages : list of module, optional
        Additional packages whose classes should be made available during
        deserialization.  Import statements are generated automatically via
        :func:`get_exec_commands_for_package`.

    Returns
    -------
    instance of SynedObject
    """
    cmds = _build_exec_commands(exec_commands, extra_packages)
    u = urlopen(file_url)
    text = u.read().decode(encoding='UTF-8')
    return load_from_json_text(text, exec_commands=cmds)


def load_from_json_text(text, exec_commands=None, extra_packages=None):
    """
    Load a syned object from a JSON string.

    Parameters
    ----------
    text : str
        JSON text.
    exec_commands : str, optional
        Import statements to execute before deserializing.
    extra_packages : list of module, optional
        Additional packages whose classes should be made available during
        deserialization.  Import statements are generated automatically via
        :func:`get_exec_commands_for_package`.

    Returns
    -------
    instance of SynedObject
    """
    cmds = _build_exec_commands(exec_commands, extra_packages)
    return load_from_json_dictionary_recurrent(json_tricks.loads(text), exec_commands=cmds)


def _decode_value(value, verbose, _ns):
    """
    Decode a value read from json: dictionaries with "CLASS_NAME" become objects, lists and dictionaries are
    decoded recursively, any other value (numbers, strings, None, numpy arrays from json_tricks) is returned as is.
    """
    if isinstance(value, dict):
        if "CLASS_NAME" in value:
            return load_from_json_dictionary_recurrent(value, verbose=verbose, _ns=_ns)
        else:
            return {k: _decode_value(v, verbose, _ns) for k, v in value.items()}
    elif isinstance(value, list):
        return [_decode_value(v, verbose, _ns) for v in value]
    else:
        return value


def _resolve_class(jsn, _ns):
    """
    Find the class of a json object.

    1. "CLASS_MODULE" (if present): the class is taken from that module, but only if the module belongs to a
       package that is already imported (e.g. syned, or shadow4 after "import shadow4"): a json file cannot
       trigger the import of a new package.
    2. "CLASS_NAME" in the namespace built from exec_commands / extra_packages / syned (files without
       CLASS_MODULE, i.e. written by previous versions, or classes of packages not imported).
    """
    class_name = jsn["CLASS_NAME"]
    module_name = jsn.get("CLASS_MODULE", None)

    if isinstance(module_name, str) and module_name.split(".")[0] in sys.modules:
        try:
            cls = getattr(importlib.import_module(module_name), class_name)
            if inspect.isclass(cls) and issubclass(cls, SynedObject):
                return cls
        except Exception:
            pass

    cls = _ns.get(class_name, None)
    if cls is None:
        raise RuntimeError(
            "Error evaluating: " + class_name + "()" +
            ("" if module_name is None else " (module %s)" % module_name) +
            " ** import its package before loading, or use the extra_packages or exec_command keywords **")
    return cls


def load_from_json_dictionary_recurrent(jsn, verbose=False, exec_commands=None, _ns=None):
    """
    Convert a dictionary (obtained from a JSON file) into a syned object.

    This function is called recursively for every nested object in the JSON
    tree.  The ``_ns`` namespace dict is created once at the top level (where
    ``exec_commands`` are executed) and passed down unchanged so that all
    class names are resolved in the same scope.

    The class is found with "CLASS_MODULE" (if its package is imported) or "CLASS_NAME" (see _resolve_class),
    and the object is created by the class method from_json_dictionary() (see SynedObject).

    Parameters
    ----------
    jsn : dict
        Dictionary with JSON file information.
    verbose : bool, optional
        Print debug information.
    exec_commands : str or list of str, optional
        Import statements to execute before deserializing.
    _ns : dict or None
        Shared namespace with the available classes.  Created automatically on
        the first call; do not pass this from user code.

    Returns
    -------
    instance of SynedObject, or None if jsn has no "CLASS_NAME".
    """
    if _ns is None:
        _ns = {}
        if isinstance(exec_commands, list):
            for command in exec_commands:
                if verbose: print(">>>>", command)
                exec(command, _ns)
        elif isinstance(exec_commands, str):
            if verbose: print(">>>>", exec_commands)
            exec(exec_commands, _ns)

        version = jsn.get("SYNED_JSON_VERSION", 0)
        if isinstance(version, (int, float)) and version > SYNED_JSON_VERSION:
            warnings.warn("json file written with format version %s, newer than the version of this syned (%d): "
                          "some information may be lost." % (version, SYNED_JSON_VERSION))

    if "CLASS_NAME" not in jsn.keys():
        return None

    cls = _resolve_class(jsn, _ns)
    if verbose: print("FOUND CLASS: ", cls)

    try:
        return cls.from_json_dictionary(jsn, lambda value: _decode_value(value, verbose, _ns))
    except Exception as e:
        raise RuntimeError("Error creating %s from json: %s" % (jsn["CLASS_NAME"], e)) from e

'''if __name__ == "__main__":

    # ── pure syned file ───────────────────────────────────────────────────────
    file_url = "https://raw.githubusercontent.com/oasys-esrf-kit/modelling_team_scripts_and_workspaces/refs/heads/main/id20/ESRF_ID20_EBS_CPMU19_2.5m.json"
    syned_obj = load_from_json_url(file_url)
    print(syned_obj.info())

    # ── shadow4 file via extra_packages ───────────────────────────────────────
    # import shadow4
    # obj = load_from_json_file("beamline.json", extra_packages=[shadow4])
    # print(obj.info())

    # ── multiple extra packages ───────────────────────────────────────────────
    # import shadow4, wofry
    # obj = load_from_json_file("beamline.json", extra_packages=[shadow4, wofry])
    # print(obj.info())'''