<p align="center">
  <img src="logo.png" width="100" alt="Meraby Labs emblem">
</p>

<h1 align="center">Meraby Block Exchanger</h1>

<p align="center"><strong>Blueprint editing, ship analysis and block conversion for Space Engineers.</strong></p>

<p align="center">
  <a href="https://github.com/MerabyLabs/Meraby-Block-Exchanger/releases/latest"><img alt="Download latest Windows release" src="https://img.shields.io/badge/Download-Windows-2563EB?style=for-the-badge"></a>
  <a href="https://github.com/MerabyLabs/Meraby-Block-Exchanger/releases/latest"><img alt="Latest release" src="https://img.shields.io/github/v/release/MerabyLabs/Meraby-Block-Exchanger?style=for-the-badge"></a>
</p>

<p align="center">Windows 10/11 · Portable · Offline · Free for personal, non-commercial use</p>

---

## Make more of the ships you already built

Meraby Block Exchanger (MBX) is a desktop utility for Space Engineers 1 blueprints (`bp.sbc`). Convert armor, replace DLC blocks with compatible base-game equivalents, inspect subgrids and calculate material costs before you build or paste a ship.

The desktop app writes a **new blueprint copy**, leaving your original untouched. MBX checks block identities and footprints against the game catalog and reports unsupported swaps rather than guessing.

| Tool | What you can do |
| --- | --- |
| **Armor conversion** | Swap compatible light and heavy armor, or select individual blocks. |
| **DLC-free copies** | Replace supported DLC blocks with same-footprint base-game equivalents. See which DLC requirements remain. |
| **Survival planning** | Inspect PCU, mass, components, ingots and estimated ore; check server block and PCU limits. In v4.1.0, export the original build's material list as CSV without applying a conversion. |
| **Blueprint library filters (v4.1.0)** | Find ships using combined name, block subtype, grid size, category and block-count filters; e.g. `grid:large block:reactor minblocks:100`. |
| **3D blueprint viewer** | Inspect ships, stations and mechanical subgrids, isolate sections and navigate the model. A 2D view is available when accelerated 3D is unavailable. |
| **Programmable Block Doctor** | Inspect common C# script issues before returning to the game. Static checks are advisory, not a game compiler. |
| **Projector and grid tools** | Split mechanical subgrids for projectors and rescale supported single armor grids. |

## Download & get started

1. Open the [latest Windows release](https://github.com/MerabyLabs/Meraby-Block-Exchanger/releases/latest).
2. Download the portable executable or portable ZIP and verify its SHA-256 using the included checksum file. Extract the ZIP before launching. Choose the EXE or Portable ZIP, not the GitHub-generated Source code archives. No Python installation is required for the executable.
3. Launch MBX and select your local blueprint folder (normally `%APPDATA%\SpaceEngineers\Blueprints\local`).
4. Select a blueprint, preview a conversion or inspect its analytics, and save a new copy.

[Installation guide](INSTALL.md) · [Release notes](RELEASE_NOTES.md) · [Compatibility and limits](COMPATIBILITY.md)

## Built for Space Engineers builders

- **Survival engineers:** plan materials and server limits before committing resources.
- **Creative builders:** change armor weight, inspect large builds and prepare DLC-free variants.
- **Workshop creators:** assess required DLC and mod blocks before sharing a blueprint.
- **Mechanical builders:** inspect rotor and piston subgrids, or prepare separate projector blueprints.

### Compatibility

The v4 line uses a Space Engineers 1.211 catalog baseline. Check the latest release link above for the published version. Use **Tools → Refresh block data from game** after a game update. MBX only offers validated swaps; unknown/modded blocks and unsupported conversions are reported, and resource estimates depend on catalog coverage. Accelerated 3D requires an OpenGL 3.3-capable driver.

**Space Engineers 2:** native export is experimental and limited to supported single armor grids. In-game open/save/reopen is not verified for the current SE2 build. For whole ships, use Keen's Grid Exporter. See [compatibility](COMPATIBILITY.md) and the [release acceptance evidence](release_acceptance.json).

<details>
<summary>Advanced features and command-line usage</summary>

### Desktop tools

- Overview, live before/after preview, XML, analytics, subgrids and experimental SE2 export.
- Selective block exchange, catalog-safe armor, DLC, weapon and opt-in Prototech mappings; Survival Sanity, armor hardening and outer-hull lightening.
- The SE1 1.211 baseline has 116 armor pairs, 178 DLC pairs, one weapon pair and one opt-in Prototech pair. Incompatible footprint-changing swaps are not offered.
- **Make DLC-free copy** lists supported substitutions and any requirements that remain.
- Blueprint conversion stages a new folder and publishes by rename; existing destination folders are refused. Undo removes only an unchanged copy created by MBX.
- Profiles and settings remain in `%APPDATA%\SEBlockExchanger`.

### CLI

From a source checkout with Python 3.11 or 3.12 and dependencies installed:

```powershell
python se_armor_replacer.py path\to\bp.sbc --dry-run
python se_armor_replacer.py path\to\bp.sbc -o path\to\out.sbc
python se_armor_replacer.py path\to\bp.sbc --reverse -o path\to\out.sbc
python se_armor_replacer.py path\to\bp.sbc --categories armor,dlc_substitution -o path\to\out.sbc
python se_armor_replacer.py path\to\bp.sbc --dlc-free -o path\to\out.sbc
python se_armor_replacer.py path\to\blueprint --report --pcu-limit 50000 --assembler-efficiency 3
python se_armor_replacer.py --list-categories
python se_armor_replacer.py path\to\blueprint --stage-for-spawn path\to\QA_folder
```

**Important:** unlike the desktop app, the CLI's default is an in-place light-to-heavy armor conversion, with a backup unless `--no-backup` is specified. Use `--dry-run` or an explicit output path first. See the [installation guide](INSTALL.md) for source setup and diagnostics. A stale locked binary blueprint cache is reported as an error rather than silently left behind. A report exits 3 if a limit is exceeded. The stage-for-spawn command copies a folder without changing blocks, removes the stale binary cache in that copy, and exits 2 if non-vanilla subtypes are present.

</details>

## Support & feedback

Have a reproducible bug or a missing block mapping? [Open an issue](https://github.com/MerabyLabs/Meraby-Block-Exchanger/issues) with your game version, MBX version and the relevant steps. For security issues, contact Meraby Labs privately.

[Product website](https://merabylabs.com/products/meraby-block-exchanger) · [Meraby Labs support](https://merabylabs.com/support)

## License

Proprietary software, free for personal, non-commercial use under the [EULA](LICENSE). Public source access does not make MBX open source. Redistribution, repackaging and commercial use are not authorized by the personal license. A commercial license is not currently for sale; inquiries may be sent to legal@merabylabs.com. Forks and pull requests are not solicited.

Meraby Block Exchanger is an independent Meraby Labs product. Space Engineers is a trademark of Keen Software House. Not affiliated with or endorsed by Keen Software House.

© 2025–2026 Meraby Labs. All rights reserved.
