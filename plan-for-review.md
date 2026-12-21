# PLAN (v2): syned tests first, then json fixes, then OASYS2-SYNED loader

## 0. Environment (done)
- [x] syned installed editable: `import syned` -> /home/srio/OASYS2.0/syned (checked).
- [x] The old `syned/__test/test.py` came from a previous site-packages install, never in git: nothing to remove.
      Its content (ElectronBeam twiss/dispersion checks) is recreated as `tests/test_electron_beam.py` (step 1).

## 1. Tests: `tests/` in syned (pytest) -- DONE: 191 passed, 1 skipped, 23 xfailed (strict) in 0.5 s
- [x] `pyproject.toml`: pytest testpaths + `network` marker; `.gitignore`: `examples/tmp*.json` (deleted, copies in `tests/data`).
- [x] `conftest.py`: class discovery; `assert_same_value` compares keys AND all instance attributes (catches unsaved data).
- [x] `test_json_roundtrip_defaults.py`, `test_json_roundtrip_objects.py`, `test_json_beamline.py`,
      `test_json_legacy_files.py` (4 old files + ID20 on GitHub), `test_electron_beam.py`, `test_json_tools.py`.
- Bugs found (= xfail list for step 2):
  - CRL, Lens: list `surface_shapes` not encoded.
  - DoubleRectangle/DoubleEllipse/DoubleCircle: keys (x_left1...) are not attributes -> values lost on reload.
  - NumericalMesh: no support keys -> xx, yy, zz, file name not saved.
  - Mutable default args: Beamline, BeamlineElement, Grating, GratingVLS, GratingBlaze, GratingLamellar.
  - OpticalElementsWithSurfaceShape has no default constructor (skipped).
  - Old files: Filter used to save no name/boundary (still loads; values preserved).
- Current behaviour documented by tests (may change in step 3): unknown keys silently ignored; missing keys keep defaults.

## 2. syned core fixes -- DONE (commit 1800a29): 217 passed, 0 xfail, 0 skipped
- [x] `to_dictionary()`: SynedObjects inside lists encoded (CRL, Lens); warning instead of silent bare `except`.
- [x] Double* shapes use `patch_list`; NumericalMesh keys declared (arrays saved by json_tricks).
- [x] Mutable defaults -> None: Beamline, BeamlineElement, gratings (boundary default now None, as Mirror), append_patch.
- [x] Loader: plain lists/dicts decoded recursively (were dropped); class lookup without eval; exec once per load.
- [x] Discovery skips test/private modules (no shadow4 module affected); caching not needed (2 ms after 1st call).
- [x] OpticalElementsWithSurfaceShape: default name; examples/*.py still run.
- [x] `surface_shape` defaults -> None, initialized to a new SurfaceShape() (Mirror, Crystal, Grating*, Multilayer,
      Interface, OpticalElementsWithSurfaceShape); explicit None also gives SurfaceShape(). 245 tests pass;
      shadow4 master smoke test OK (base S4Mirror/S4Crystal/S4Grating/S4Multilayer info() works, trace + json reload OK).
      (shadow4 branch `syned-ai` is obsolete: not adapted.)

## 3. json format and extension hooks -- DONE: 255 passed
- [x] Format version 1: `CLASS_MODULE` in every object, `SYNED_JSON_VERSION: 1` in the top-level object
      (old syned ignores both: files stay readable).
- [x] Class lookup: CLASS_MODULE if its package is already imported (no import triggered by a file), else
      CLASS_NAME (syned + extra_packages/exec_commands). Solves name collisions; shadow4 files load without
      extra_packages.
- [x] Hook: classmethod `SynedObject.from_json_dictionary(dictionary, decode)`; default = cls() + keys.
- [x] Unknown keys: ignored with a warning (were silent). Newer file version: warning.
- [x] Removed 4 redundant to_dictionary overrides (Beamline, FilterBox, FilterBlock, MultiplePatch): identical output.
- [x] `docs/json_format.rst` (linked from index): structure, reading rules, compatibility, how to extend.
- Findings for shadow4 (master): see section 5.

## 4. OASYS2-SYNED: "Load SYNED beamline from JSON file..." -- DONE (branch syned-ai, commits 53b9db8, 534b084): 62 passed
- [x] Realistic widget defaults (fields that must be > 0 no longer start at 0); energy spread 0 accepted;
      test: every widget can send data with its default values.
- [x] Menu "Syned" (entry point `oasys2.menus`): "Load SYNED beamline from JSON file..." and "...from JSON URL...".
      Accepts a Beamline, LightSource or BeamlineElement; new widgets go in a row below the existing ones.
- [x] Populate code lives in the widgets: `populate_from_syned()` in the base widgets (widgets/gui) fills name,
      coordinates, boundary, surface (optical elements) or electron beam (light sources), then the widget's own
      `populate_specific_from_syned()` (light sources: `populate_magnetic_structure()`). Each widget declares
      `syned_classes()`. Both raise NotImplementedError in the base widgets.
- [x] Discovery: each add-on lists its widget folders in `config_from_json` (package `__init__.py`, found via the
      existing `oasys2.addons` entry points); only those modules are imported (0.4 s). Import errors and widgets
      without `syned_classes()` are reported. The loader (now in syned-gui-2, `syned_gui.json_loading`) is generic (discovery, build, links, report).
- [x] After populating, each widget rebuilds its SYNED object, compared with the file: differences reported.
- [x] Mapped: BM/Undulator/Wiggler sources (+ electron beam), Mirror, Crystal, Grating/VLS/Lamellar/Blaze, Filter,
      Slit, BeamStopper, Screen, IdealLens; all surface shapes of the widget; Rectangle/Ellipse/Circle boundaries.
- [x] Report (dialog with details): unsupported elements (skipped, chain re-linked), values a widget cannot
      represent, subclasses shown with a parent widget, and each widget's own `check_data()` failures.
- [x] Loaded element widgets get "Automatic Execution" on: one Send Data on the source runs the whole chain
      (checked on a real canvas: the last widget receives the source + all previous elements).
- [x] Electron beam written exactly in the representation chosen (moments if x-x' correlation, Twiss if dispersion,
      sizes otherwise, zero emittance); the widget itself rounds (sizes to 1e-10).
- [x] Tests `tests/` (pytest, offscreen): json -> widget -> syned equals the original for every element, surface and
      source; fake-canvas build; syned tests/data files; menu discovery. Checked once on a real offscreen OASYS canvas
      (nodes, links, data received by the next widget).
- [x] Fixed existing widget bugs: OWGrating Lamellar (TypeError: ruling_coeff_quartic), Lamellar/Blaze fields were
      str and not saved; coating_flag/grating_kind/ruling_type (OWGrating) and coating_flag (OWMirror) now Settings.
- Not done / open:
  - Reverse action "Save canvas as SYNED JSON".
  - Menu order: OASYS builds add-on menus in package discovery order (Shadow4 before Syned). In oasys2
    `canvas/config.py`, sort menus by an optional `PRIORITY` in each add-on menu package; set e.g. `PRIORITY = 1`
    in `orangecontrib/syned/menu/__init__.py` so "Syned" comes before "Shadow4"; add-ons without it keep today's order.
  - Several beamlines in one json file: standard = top-level json list (syned loads a list of objects, helper
    writes one); also accept, on read only with a warning, objects appended one after another ({...}{...}).
    OASYS2-SYNED: one canvas row per beamline. Example: ~/Oasys2/tmp1.json (two appended Beamline objects).
  - Not represented by widgets: Lens, CRL, Multilayer, Interface, ...; Conic/NumericalMesh surfaces; MultiplePatch
    and Double* boundaries; Ellipsoid p_focus, Paraboloid pole_to_focus/at_infinity; angle_radial_out.
  - syned: GratingLamellar has no ruling_coeff_quartic (GratingVLS and GratingBlaze have it).
  - OWOpticalElementWithBoundaryShape "Circle" builds an Ellipse whose full axes equal the "radius" (a diameter).

## 5. Future: shadow4 (master) items found while testing syned (not done)
- [ ] SourceGeometrical declares keys "f_color " and "f_foher " with a trailing space: never saved to json
      (syned now warns "missing attribute"). Fix the key names (keep reading the old ones).
- [ ] Reloaded S4SphereMirror has the right radius but traces differently (1900/2000 good rays vs 2000/2000):
      cls() + keys does not rebuild the internal (curved) surface. Override `from_json_dictionary` in shadow4
      elements (mirrors, gratings, crystals, multilayers, lenses...) to call the constructor with the json values.
- [ ] Add a shadow4 test: for each element, build -> json -> reload -> trace, compare beams (not only json text).
- [ ] Behaviour change from syned step 2: base S4Mirror/S4Crystal/S4Grating/S4Multilayer created with
      surface_shape=None now get an empty SurfaceShape() (was None). info() now works; json of a default
      base element has {"CLASS_NAME": "SurfaceShape", ...} instead of null. Check nothing tests `is None`.
- [ ] shadow4 json files now carry CLASS_MODULE / SYNED_JSON_VERSION: reload without extra_packages
      when shadow4 is imported (verified on an S4Beamline).
- Note: shadow4 branch `syned-ai` is obsolete; start from master.
