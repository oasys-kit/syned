**Subject:** SYNED json: save, load and convert beamlines in syned, wofry and shadow4 (branches syned-ai)

Hi,

A short summary of the work on SYNED json files. Everything is on the `syned-ai` branches, pushed but not merged:
- syned
- syned-gui-2
- OASYS2-SYNED
- wofryimpl
- OASYS2-WOFRY
- shadow4
- OASYS2-SHADOW4
- shadow4tests

**What's new**
- **syned:**
  - a pytest suite for json reading and writing;
  - fixes to saving and reloading;
  - a "downgrade" tool that turns a beamline from syned-based packages into a plain syned file.
- **wofryimpl and shadow4:**
  - json files now keep every parameter, so a beamline reloads and runs with identical results (checked by tests);
  - an "upgrade" tool turns a plain syned file into a wofry or shadow4 beamline. In shadow4 the optical constants
    come from DABAX, so xraylib is not needed.
- **syned-gui-2:** a shared loader that builds a linked chain of widgets on the OASYS canvas from a json file.
  - Each widget fills its own fields (`populate_from_syned`).
  - Add-ons declare their widget folders in `config_from_json`, so there is no list to maintain.
- **OASYS:**
  - The Syned, Wofry and Shadow4 menus can load one or more json files or a URL, one canvas row per beamline.
  - New writer widgets save a beamline as json, either in the package format or as plain syned.
  - OASYS2-WOFRY no longer depends on OASYS2-SYNED.
- **Fixed along the way:** several shadow4 bugs unrelated to json (hyperboloid mirror coating, grid sources,
  multilayer with no DABAX given), and two failing wofryimpl tests. `set_qt()` is now a no-op in sr-xraylib master.

**Still to do**
- Release: set versions and merge, in the order syned → wofry → wofryimpl → syned-gui-2 → the OASYS add-ons
  and shadow4.
- Several beamlines in one json file.
- Menu order (Syned before Shadow4).
- Saving the whole canvas as json.
- Some elements that can't be loaded yet; the plan in each repo (`plan-for-review.md`) lists them.
- Next: the same work for wofrysrw and OASYS2-SRW (plan ready).

Best regards,
Manuel
