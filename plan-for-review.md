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

## 4. OASYS2-SYNED: "Load SYNED beamline from JSON file..." (unchanged from v1, section D)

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
