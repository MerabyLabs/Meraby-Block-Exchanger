# Release Notes

**Meraby Block Exchanger** (MBX) — Offline blueprint toolkit

Renamed from SE Tactical Command / former SEBX title branding; same toolkit. No Keen marks in title.

Works with local Space Engineers blueprint (`.sbc`) files. Not affiliated with or endorsed by Keen Software House. Space Engineers is a trademark of Keen Software House.

Portable build: `Meraby_Block_Exchanger_v{semver}.exe`, with `Meraby_Block_Exchanger_v{semver}.exe.sha256` and `SHA256SUMS.txt` (lines use that exe basename). GitHub Release title: `Meraby Block Exchanger v{semver}`.

Settings and user profiles stay in `%APPDATA%\SEBlockExchanger` (or `~/.se_block_exchanger` when AppData is not set). The `.sebx-profile` extension is also unchanged. Existing installs keep their settings and profiles.

## v4.1.0 (2026-12-30)

### New
- **Blueprint library filters:** combine ordinary name search with `block:`, `grid:large` or `grid:small`, `category:`, `minblocks:` and `maxblocks:`. For example, `grid:large block:reactor minblocks:100` finds large ships with a reactor and at least 100 blocks, without reparsing files. The reactor alias includes the eight known vanilla generator-named reactor subtypes.
- **Original build BOM CSV:** in Analytics, export the selected blueprint's scanned component, ingot and estimated ore quantities, block counts, PCU, mass, and catalog coverage, with unknown costs clearly identified and no conversion applied.

### Fixed
- Stage-for-spawn refuses a destination that already exists or aliases the source, including the original folder itself.
- Save As refuses a destination inside the original blueprint folder.
- Save As stages its work away from the destination; copy or edit failure no longer publishes partial blueprints.
- A gridless ambiguous block identity cannot delete blocks in several grids. An explicit Min-only repair in the same grid retains its duplicate-occupant cleanup behavior.
- Nudging an origin block whose XML omits Min now persists the new position.
- A corrupt scan-cache count map is ignored and the blueprint is re-read, rather than preventing library startup.
- Nonfinite assembler-efficiency settings cannot produce false zero or invalid material estimates.
- Invalid cache-hour preferences no longer reset unrelated settings.
- Cancelled blueprint inspection cannot return an already-cached stale result.
- Namespaced block XML is recognized by the shared block, subtype and position readers.
- The CLI refuses --stage-for-spawn combined with --dry-run (or report/output), rather than writing during a promised preview.
- The CLI refuses an ambiguous parent containing multiple blueprints instead of selecting one silently.
- An explicit output path pointing back to the same source honors the backup request.
- Confirmed in-place edits stage XML first and retain the exact original binary cache until XML publication succeeds. Failed writes restore the cache only alongside unchanged XML and never overwrite a replacement cache; a locked cache leaves original XML unchanged.

All source-copy regression checks use disposable fixtures. Actual release acceptance and publication remain separate.

## v4.0.2 (2026-12-07)

Fixes for two problems found in the Windows live test.

- **DLC-free copies no longer list the DLC packs they stopped using.** Every copy MBX writes now rewrites the blueprint's `<DLC>` list to the packs its blocks still need, so a ship whose DLC blocks were all replaced shows no DLC in the game's blueprint screen. A pack the block catalog does not know is kept while the ship has blocks the catalog does not know.
- **One click on X closes the app.** Closing used to tear down every window part one by one, which could keep the window open for several seconds; the app now hides at once and exits.

## v4.0.1 (2026-12-07)

First public build of the v4 line. Same as v4.0.0, which was tagged but never published: its release build stopped at the frozen self-test because GitHub's Windows build machine has no OpenGL 3.3 driver. The self-test now checks the packaged shaders on such machines, and every pull request builds the exe and runs that self-test.

v4 replaces the v3 conversion engine. Every swap is now checked against the Space Engineers 1 block catalog before it is written, so a conversion can no longer write a block the game drops or one that overlaps its neighbours. It keeps all of 3.2.2 and 3.2.3 (Meraby branding, block identity, locked `bp.sbcB5` failing closed, honest SE2 export labels) and the 3.2.x GUI fixes.

### Conversions

- Each pair is checked by object-builder type plus subtype against the SE1 catalog (1,576 definitions from 1.211 Warfare 3, shipped as derived identifiers only). A pair whose target is missing, or whose footprint differs, is left out and reported. The built-in categories after that check: armor 116 light ↔ heavy pairs, DLC → vanilla 31, weapons 1, opt-in Prototech 1.
- The v3 tables wrote 46 pairs that SE1 does not define, which deleted those blocks from converted ships. They are fixed or removed: the heavy versions of 22 extended armor shapes now use the real `LargeBlockHeavyArmor…` / `SmallBlockHeavyArmor…` IDs, Interior Turret → Large Calibre Turret and Large Refinery → `BasicRefinery` are gone, the Buggy Cockpit becomes the Rover Cockpit, and Prototech pairs to blocks the game lacks are removed. Open Cockpit and Rover Cockpit are base-game blocks and are no longer rewritten.
- **Make DLC-free copy** (Tools menu, the Analytics fix button, or `--dlc-free`): DLC → vanilla now covers 178 blocks, up from 21. Pairs come from the game's own block variant groups wherever a group holds exactly one base-game block of the same type, size, footprint and topology; the hand-written table still wins where both exist. Blocks without a twin stay and are listed. A test checks that every DLC pair turns a DLC block into a base-game one.
- A swap that changes a block's type now rewrites its `xsi:type` too.
- Survival Sanity and Upgrade to Prototech apply the safe pairs and list the skipped ones instead of failing the whole ship.
- Converted copies are staged and then published, never overwrite an existing folder, and keep their own blueprint name. Undo will not delete a copy you edited after converting.
- Grid-size scaling is limited to single armor grids and keeps cell coordinates.

### Analysis and tools

- Analytics show block coverage and partial totals instead of counting unknown blocks as zero.
- Ingot totals use the game's own assembler recipes (a steel plate is 21 iron at 1x), divided by your world's assembler efficiency; ore uses the base refinery yields. The bill of materials now fills in the ingot column, which was always zero before.
- **Server limits…** in Analytics (and `--report --pcu-limit/--block-limit`) flags a blueprint over your server's PCU or block limit and names the biggest PCU users.
- **Refresh block data from game** re-reads block data from your install after a game update; MBX warns when your game has blocks its data does not list.
- A 3D viewer renders the blueprint from the catalog's block sizes. Ships saved far from the world origin no longer break into slices, rotor and piston subgrids sit on their bases, and the caption says how many interior blocks are hidden inside the hull.
- The left panel grows with the window and rewraps its text, so nothing is cut off at 125% or 150% Windows display scaling; long ship names wrap and the Convert button shortens its label when space is tight.
- PB Doctor refuses `using` directives, which in-game scripts cannot compile.

### Space Engineers 2 (experimental)

- A native SE2 EntityBundle writer covers 16 armor variants on one grid. Anything else fails with a named reason. It has not passed an in-game open, place, save and reopen check, so treat it as experimental. The menu items say "experimental", and Help → Move a whole ship to SE2 explains Keen's route. For whole ships, Keen's own Grid Exporter mod is the supported path (`GridExport.txt` into `%APPDATA%\SpaceEngineers2\SE1GridsToImport`).

### Build

- CustomTkinter 6.x. NumPy, ModernGL, Pillow, shaders, catalogs and the renderer are packaged through one PyInstaller spec.
- CI on Python 3.11 and 3.12 runs ruff, mypy, the catalog check, a clean package check and a frozen runtime probe.

## v3.2.3 (2026-09-29)

Conversion copies keep Space Engineers block identity. Only the mapped subtype text changes. `scale_grid_size` swaps a leading Large/Small prefix and leaves Large or Small later in the name alone. A locked `bp.sbcB5` fails closed (`BinaryCacheError`; the CLI exits non-zero) so a stale binary cache is not reported as a successful write.

SE2 export writes an honesty label and `translation_status` `unverified_internal_placeholders`. Unmapped blocks pass through the original SE1 subtype. The export does not fabricate `VR3_Legacy_*` ids.

File → Create desktop shortcut and `create_desktop_shortcut.ps1` prefer `Meraby_Block_Exchanger*.exe`. Matching for `SE_Tactical_Command*.exe` is dropped.

Settings and user profiles stay in `%APPDATA%\SEBlockExchanger` (or `~/.se_block_exchanger` when AppData is not set). The `.sebx-profile` extension is unchanged.

Works with local Space Engineers blueprint (`.sbc`) files. Not affiliated with or endorsed by Keen Software House. Space Engineers is a trademark of Keen Software House.

## v3.2.2 (2026-09-29)

Rebuilt portable with Meraby Block Exchanger product chrome (window title, About/changelog titles). Same toolkit as 3.2.1. Rename from SE Tactical Command / SEBX branding.

Works with local Space Engineers blueprint (`.sbc`) files. Not affiliated with or endorsed by Keen Software House. Space Engineers is a trademark of Keen Software House.

## v3.2.1 (2026-08-29)

Patch for the portable Windows build. **v3.2.0.exe crashes if you open it from a desktop shortcut** (or any launch whose working directory is not the folder that contains `data/`). Download this build instead.

### Fixes
- Packaged exe resolves `data/block_costs.json`, bundled profiles, changelog, and icons from the PyInstaller bundle (`_MEIPASS`), not the process working directory. Shortcut launch no longer shows `Fatal Error` / `No such file or directory: 'data\\block_costs.json'`.
- Missing cost database no longer aborts startup; analytics runs with an empty catalog.
- File → Create desktop shortcut targets the running `.exe` when frozen (and `Meraby_Block_Exchanger*.exe` from the shortcut script when that build is in the folder). Source launches still fall back to `launch.bat`. The shortcut name is `Meraby Block Exchanger.lnk`.
- Frozen profile edits write to `%APPDATA%\SEBlockExchanger\profiles` so they survive updates; bundled profiles still load.
- 64-bit Windows drag-and-drop no longer overflows `WPARAM`/`LPARAM` (`int too long to convert` / access violation).
- Selective Exchange no longer crashes on the missing `FONT_CODE_BOLD` theme font.
- Tagged builds also embed `create_desktop_shortcut.ps1`.

## v3.2.0 (2026-08-29)

Windows desktop toolkit for local `.sbc` blueprints. In the GUI, **Convert writes a new copy**; the original ship is not overwritten.

A Meraby Labs product. Free for personal, non-commercial use. Commercial use requires a license. See LICENSE.

Works with local Space Engineers blueprint (`.sbc`) files. Not affiliated with or endorsed by Keen Software House. Space Engineers is a trademark of Keen Software House.

### Desktop converter
- Converter window is a product flow: pick a ship, see a live before/after, then convert a copy. Sentence-case labels, readable 15–17pt type, grouped category names, and a Convert button that states how many blocks will change.
- Selecting a blueprint opens the live preview automatically.
- Armor before/after counts only use armor conversions. Enabling thrusters, DLC substitution, or other categories no longer inflates or goes negative on the armor totals.
- Convert stays disabled and the “Will convert” chip clears as soon as you change categories or direction, then comes back from a fresh dry-run so you cannot convert against stale scanner counts.
- Clearing the selection no longer leaves Convert stuck on “Updating conversion counts…”.
- Empty toast overlay no longer paints a solid box over Profiles, Changelog, Rescan, and the control panel. The overlay shows only while a toast is visible.
- Stays on CustomTkinter 5.x.

### Subgrids map
- Subgrids tab lists CubeGrid hierarchy as a clickable tree and draws a 2D voxel map from `Min` coordinates, including `TopGridId` parent/child links.
- Clicking a rotor, turret, or other subgrid isolates that grid; redraw and Fit use that grid’s bounds so it is not left off-center and tiny.
- The map refreshes after the tab is shown, including single-grid ships (no empty black panel). Reopening the tab does not rebuild the map if the ship has not changed.
- The main hull is chosen by block count, not XML order.
- Hierarchy painting no longer collides with CustomTkinter’s internal redraw (the Subgrids tab crashed on startup when that happened).

### Window, tabs, and Windows desktop
- XML, analytics, SE2, and map painting wait until those tabs are shown so switching ships stays responsive.
- Preview work runs on a worker thread; results are applied on the UI thread through a queue (no Tk calls from background threads).
- Each inspect parses the blueprint XML once and reuses it for dry-run conversion, analytics, and the subgrid map.
- Failed XML loads set the XML tab status to the error instead of a normal “Source:” label.
- File → Exit. The Windows title-bar close button quits (drag-and-drop no longer swallows `WM_CLOSE`). The process exits after destroy so `python.exe` does not hang around.
- File → Create desktop shortcut (shortcut targets `launch.bat`). Launchers: `launch.bat` / `main.py` and `launch_gui.bat` / `gui_standalone.py`.
- Native Windows drag-and-drop: Explorer still gets a successful ack if a drop callback fails; the traceback is printed to stderr.

### Import and tools
- **File → Import Workshop / Mod.io blueprint** — paste a Steam Workshop URL or ID, or a Mod.io URL, and copy the ship into `%APPDATA%\SpaceEngineers\Blueprints\local`.
- Workshop folders that only have a fallback `*.sbc` (no `bp.sbc`) still import: the chosen file is copied to `bp.sbc` so the GUI scanner lists the ship. If several `.sbc` files exist, the first name in sorted order is used.
- Import refuses symlink/junction item roots, nested reparse points, and zip members with `C:/`, UNC, or absolute paths. An existing local folder is replaced only when it is a real directory inside the local blueprints root (`rmtree` will not follow a junction out of that folder).
- **Tools → Selective block exchange** — pick individual subtype swaps instead of a whole category.
- **Tools → PB Doctor** — inspect and fix programmable-block C# against the Space Engineers whitelist. Allowed `using` directives (`System`, VRage, and similar) are kept. Forbidden namespaces are stripped, including `using static`, aliases (`using IO = System.IO`), and `global::`. Brace/`#region` balance and forbidden-token scans ignore comments and string literals.
- **Tools → Split into projector subgrids** — writes projector-friendly copies of connected subgrids. Generated SBC uses a real `xsi:type` XML namespace. A successful single-grid skip is not reported as an error.
- **Tools → Survival Sanity** — Prototech → vanilla copy for survival crafting.
- **Tools → Upgrade to Prototech** — vanilla → Prototech copy.
- **Tools → Harden armor around cores** and **Lightweight outer hull**.
- **Tools → Export Space Engineers 2 JSON**.
- Armor skin / HSV palette engine: primary hex paints armor (or every matching block if secondary is omitted); secondary hex paints non-armor accents, or heavy armor when both colors are set with armor-only.

### Mappings and CLI
- Built-in categories: armor (70 light ↔ heavy pairs), thrusters, weapons, functional, DLC substitution (96 premium DLC → base-game pairs).
- Opt-in Prototech (23 vanilla ↔ Factorum Prototech pairs). Off by default; **not** included in `--all-categories` (it overlaps thrusters/functional/weapons).
- `--all-categories` enables built-in mappings only. Bundled WeaponCore and Assertive Armaments profiles stay opt-in so they cannot crash the CLI with duplicate sources.
- CLI accepts any `.sbc` path (not only a folder named with `bp.sbc`). Nested search prefers `bp.sbc`, then a sorted `*.sbc`.
- Binary cache cleanup looks for `bp.sbcB5`.
- Scanner tracks reverse-mode convertible blocks so Convert matches `--reverse`.
- Grid rescale (large ↔ small) multiplies/divides `Min` coordinates by the 5:1 ratio. Small → large truncates toward zero so negative coordinates are not shifted by floor division.
- Profile export can write to an existing extensionless file path instead of treating it as a directory.
- Bundled profiles: WeaponCore, Assertive Armaments, Build Vision.

### Reliability
- Production blueprint writes go through `safe_xml.safe_write` (unique temp names, replace). An interrupted conversion cannot leave a truncated `bp.sbc`.
- XML parse path uses `defusedxml` (XXE / entity expansion).
- Pillow >= 12.3.0 for the header logo. Tagged Windows builds embed `logo.png`, `app_icon.ico`, `README.md`, `LICENSE`, `RELEASE_NOTES.md`, `profiles/`, and `data/`.
- Official README is the 3.2.0 user guide. The public GitHub tree is the runtime app (test suite and internal planning notes are not published). GitHub Releases use this version’s notes as the release body and publish `SHA256SUMS.txt`.

## v3.1.2 (2026-05-24)

### Fixes
- Fix mypy `[type-arg]` failures on `xml.etree.ElementTree` annotations that broke CI for every Dependabot PR.
- Drop end-of-life Python 3.8 from the CI matrix; supported versions are now Python 3.11 and 3.12.

### Security
- XML parsing hardened with `defusedxml` via new `safe_xml.py` wrapper (XXE / billion-laughs protection).
- GitHub Actions pinned to commit SHAs with least-privilege `permissions:` blocks.
- Release workflow now publishes `SHA256SUMS.txt` alongside binaries.
- Added Dependabot config for `github-actions` and `pip` ecosystems.
- `UpdateChecker` now validates the `owner/repo` identifier before issuing HTTP requests.

### Project / Licensing
- Project ownership consolidated under Meraby Labs.
- License re-issued as a proprietary EULA: free for personal non-commercial use; commercial use requires a separate license. The project is not open source.
- README rewritten to reflect ownership and licensing.
- Removed `CONTRIBUTING.md` and `CODE_OF_CONDUCT.md` (external contributions are not solicited).

## v3.0.0 (2026-02-07)

### Major Architecture

- Added `version.py` as single source of truth for version/build/channel.
- Added `app_settings.py` and `update_checker.py` to centralize config and updates.
- Introduced modular mapping registry (`mappings/`) with validation:
  - duplicate targets
  - circular swaps
  - category registration and merge checks
- Refactored conversion engine to support multi-category conversion in a single pass.
- Preserved legacy armor constants and default behavior for CLI backward compatibility.

### Mapping Expansion

- Added built-in categories:
  - `armor` (existing 70 pairs)
  - `thrusters`
  - `weapons`
  - `functional`
- Added profile loading system (`mapping_profiles.py`) and `profiles/` auto-discovery.
- Shipped built-in mod profiles:
  - WeaponCore
  - Assertive Armaments
  - Build Vision

### Analytics Dashboard

- Added block cost database: `data/block_costs.json`.
- Implemented analytics engine (`blueprint_analytics.py`):
  - component totals
  - ingot and ore back-calculation
  - PCU and mass totals
  - category distribution
  - conversion delta comparison
  - CSV/TXT report export
- Added blueprint health audit:
  - missing control/power checks
  - thruster balance warnings
  - unknown block subtype detection
  - fix actions for missing control/power blocks

### UI Overhaul

- Fully migrated runtime UI to modular CustomTkinter app (`ui/app.py`).
- Replaced legacy monolithic `gui_standalone.py` with compatibility launcher.
- Added:
  - category toggles
  - animated progress ring
  - before/after diff preview
  - analytics visualization tab
  - profile editor dialog (create/edit/duplicate/import/export/share/test)
  - keyboard shortcuts (`Ctrl+O`, `Ctrl+R`, `Ctrl+Z`)
  - recent directories/blueprints
  - native Windows drag-and-drop blueprint loading
  - appearance mode selector (Light/Dark/System)
  - in-app changelog window
  - update notification checks

### Distribution and Community

- Added CI workflow (`.github/workflows/ci.yml`) with lint, mypy, tests.
- Added release workflow (`.github/workflows/release.yml`) for tagged builds.
- Updated packaging scripts/spec to embed data/profiles and versioned executable names.
- Added icon/logo generation tooling (`generate_icon.py`, `convert_icon.py`) and app icon assets.
- Updated documentation: `README.md`, `INSTALL.md`, `DEVELOPMENT_PLAN.md`.
- Added community files:
  - `CONTRIBUTING.md`
  - `CODE_OF_CONDUCT.md`
  - issue templates for bug, feature, mapping request

### Test Coverage

- Kept existing 19 compatibility tests passing.
- Added new tests for:
  - mapping registry
  - profile management
  - analytics engine/report export
  - update checker cache behavior

## v2.0.0

- Expanded armor mappings to 70 pairs.
- Added dry-run preview and batch conversion.
- Added custom directory browsing and improved branding.

