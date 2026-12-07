# Meraby Block Exchanger

## Offline blueprint toolkit

**Version 4.0.0 (released 2026-12-07) · A Meraby Labs product. Proprietary software. Free for personal, non-commercial use. A paid commercial license is not currently for sale.**

[![CI](https://github.com/MerabyLabs/Meraby-Block-Exchanger/actions/workflows/ci.yml/badge.svg)](https://github.com/MerabyLabs/Meraby-Block-Exchanger/actions/workflows/ci.yml)
[![Release](https://github.com/MerabyLabs/Meraby-Block-Exchanger/actions/workflows/release.yml/badge.svg)](https://github.com/MerabyLabs/Meraby-Block-Exchanger/actions/workflows/release.yml)

Meraby Block Exchanger (MBX) is a Windows desktop and command-line toolkit for local Space Engineers blueprint files (`bp.sbc`).

It converts blocks (light ↔ heavy armor, DLC → vanilla, weapons, Prototech), checks every swap against the Space Engineers 1 block catalog before writing, inspects programmable-block scripts, splits projector subgrids, rescales armor grids, audits PCU, mass and components, and shows the ship in a 3D subgrid view. The GUI **always writes a new copy** and never replaces an existing folder; the original ship is not changed. The CLI overwrites in place unless you pass `-o` or `--dry-run`.

Not affiliated with or endorsed by Keen Software House. Space Engineers is a trademark of Keen Software House.

---

## License at a Glance

| Use case | Allowed? |
|---|---|
| Personal use on your own blueprints | Yes, free |
| Use in private community servers (non-revenue) | Yes, free |
| Streaming / video content where MBX is a minor incidental tool | Yes, free |
| Commercial deployment, paid services, enterprise rollout | **Requires commercial license** |
| Bundling MBX into a paid product or paid mod pack | **Requires commercial license** |
| Redistributing the binaries or source | **No** |
| Forking and publishing modified versions | **No** |
| Repackaging or mirroring releases | **No** |

Full terms: see [LICENSE](LICENSE). For commercial licensing inquiries email legal@merabylabs.com. Forks and pull requests are not solicited.

---

## Download

Builds are published only at <https://github.com/MerabyLabs/Meraby-Block-Exchanger/releases>. The current build is **v4.0.0**. What was verified before release is recorded in the [acceptance manifest](release_acceptance.json); native Space Engineers 2 export is experimental.

Each release ships:

- `Meraby_Block_Exchanger_v<version>.exe` — Windows portable app (no installer)
- `Meraby_Block_Exchanger_v<version>_Portable.zip` — the same app with a file-hash manifest
- SHA-256 checksums for both

Do not trust copies obtained from any other source. See [INSTALL](INSTALL.md) for setup, shortcuts and troubleshooting.

---

## What the program does

### Convert a ship

- Pick a blueprint on the left. The Convert button states how many blocks will change.
- Every swap is checked against the SE1 block catalog: same footprint, a public block, and a known TypeId and subtype, including blocks whose subtype is empty (the default gatling gun, rocket launcher and turrets). A swap that would make the game drop or overlap a block is not offered.
- Built-in categories after that check (SE1 1.211 catalog): **armor** 116 light ↔ heavy pairs, **DLC → vanilla** 178 pairs, **weapons** 1, opt-in **Prototech** 1. The thruster and functional "upgrades" change footprint, so none of them is registered.
- **Convert** writes a new folder next to the original and refuses to replace a folder that already exists. **Undo last copy** removes that copy only if you have not changed it since.
- After converting, MBX lists blocks it left alone: mod or unknown blocks the game may hide without their mods, and tool pairs skipped because the counterpart has another footprint.

### New in 4.0.0

- Every swap is checked against the real SE1 1.211 block catalog, so a conversion can no longer write a block the game deletes or one that overlaps its neighbours.
- **Tools → Make DLC-free copy** swaps 178 DLC blocks for same-size base-game versions in one click and lists anything that still needs a DLC.
- Costs come from the game's own recipes, scaled by your world's assembler efficiency; **Server limits** flags a ship over your server's PCU or block limit.
- A 3D view with rotor and piston subgrids, and a left panel that fits at 125% and 150% Windows display scaling.
- **Tools → Refresh block data from game** re-reads your install after a game update.
- Space Engineers 2: experimental native export for single armor grids; whole ships go through Keen's Grid Exporter.

### Center tabs

| Tab | What it shows |
|---|---|
| **Overview** | Block totals, conversion readiness, file location |
| **Preview** | Live before/after of the current mapping and direction |
| **XML** | Blueprint XML (truncated if huge) |
| **Analytics** | PCU, mass and components from the catalog; ingots from the game's own recipes at your world's assembler efficiency; ore estimates. Flags blocks that need DLC (with a one-click DLC-free copy) and blueprints over your server's PCU or block limit (**Server limits…**). Fix actions write a new copy |
| **Subgrids** | 3D view of every grid with orbit, zoom, isolate, dissection, shell and reset; falls back to a 2D map without OpenGL |
| **SE2** | Experimental native Space Engineers 2 export for single armor grids. For whole ships use Keen's Grid Exporter mod (Help → Move a whole ship to SE2); see [COMPATIBILITY](COMPATIBILITY.md) |

### Tools menu

- **Make DLC-free copy** — every DLC block with a same-size base-game variant (from the game's own block variant groups) is swapped, so players without the DLC can paste the ship. Blocks without one stay and are listed
- **Refresh block data from game** — after a game update, re-reads block IDs, sizes, costs, recipes and variant groups from your install. MBX warns when your game has blocks its data does not list
- **Selective block exchange** — choose individual swaps instead of a whole category
- **PB Doctor** — static checks for programmable-block C#: forbidden namespaces, `using` directives (not allowed in a PB script), missing `Main`, brace balance. Comments and strings are ignored. It is advice, not the game's compiler
- **Split into projector subgrids**
- **Survival Sanity** (Prototech → vanilla) and **Upgrade to Prototech** — apply the catalog-safe pairs and report the rest
- **Harden armor around cores** and **Lightweight outer hull**
- **Rescale large ↔ small** — single armor grids only; block coordinates are kept and every block must have a same-shape counterpart

### Profiles and settings

Files in `profiles/` load on startup (WeaponCore, Assertive Armaments, Build Vision). Settings and profile edits stay in `%APPDATA%\SEBlockExchanger`; that folder name and the `.sebx-profile` extension are unchanged so existing installs keep their data.

---

## Command line

```powershell
python se_armor_replacer.py path\to\blueprint
python se_armor_replacer.py path\to\bp.sbc --reverse
python se_armor_replacer.py path\to\bp.sbc --dry-run
python se_armor_replacer.py path\to\bp.sbc -o path\to\out.sbc
python se_armor_replacer.py path\to\bp.sbc --categories armor,dlc_substitution
python se_armor_replacer.py path\to\blueprint --dlc-free -o path\to\out.sbc
python se_armor_replacer.py path\to\blueprint --report --pcu-limit 50000 --assembler-efficiency 3
python se_armor_replacer.py --list-categories
python se_armor_replacer.py path\to\blueprint --stage-for-spawn path\to\QA_folder
```

- Default CLI conversion is light → heavy armor, **in place**, with a `.sbc.backup` unless `--no-backup`. Use `--dry-run` first.
- After a write, a leftover `bp.sbcB5` binary cache is removed. If it stays locked, the command fails instead of leaving a stale cache the game would load.
- `--dlc-free` uses only the DLC → vanilla swaps and prints the DLC blocks left afterwards.
- `--report` prints the bill of materials, DLC needs and limit checks without writing; it exits 3 when a limit is exceeded.
- `--stage-for-spawn` copies the folder and deletes `bp.sbcB5` without changing blocks. Exit code 2 means non-vanilla subtypes are present.

---

## Run from source

Requires **Windows 10/11** and **Python 3.11 or 3.12**.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe gui_standalone.py
```

Keyboard: `Ctrl+O` browse, `Ctrl+R` convert, `Ctrl+Z` undo, `F5` refresh.

### Validation

```powershell
python tools/check_runtime.py
python -m pytest -q
python tools/check_package.py
```

`tools/build_se1_catalog.py <SpaceEngineers install>` re-exports `data/se1_catalog.json` (identifiers, footprints, PCU and component counts only) from an installed game.

---

## How files are written

Conversions are staged in a temporary folder and published with one rename, so an interrupted run leaves no half-written `bp.sbc`. XML is parsed with `defusedxml`. Report security issues privately to Meraby Labs (do not open a public issue for vulnerabilities).

---

## Trademarks and ownership

"Meraby Labs", the Meraby Labs logo, and "Meraby Block Exchanger" are trademarks of Meraby Labs. All other trademarks are the property of their respective owners.

© 2025-2026 Meraby Labs. All Rights Reserved. See [LICENSE](LICENSE) for full terms.
