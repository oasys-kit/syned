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

## 3. json format and extension hooks (for shadow4/wofry/AI)
- [ ] Optional `CLASS_MODULE`, `SYNED_JSON_VERSION`, registry instead of eval, `register_json_extension`.
- [ ] Keep unknown keys; document the format in `docs/`.

## 4. OASYS2-SYNED: "Load SYNED beamline from JSON file..." (unchanged from v1, section D)

