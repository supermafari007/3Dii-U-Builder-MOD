<p align="center">
  <img src="docs/images/logo-banner.png" alt="3Dii-U Builder MOD Logo Banner" width="100%" />
</p>

<p align="center">
  <strong>English</strong> &nbsp;|&nbsp; <a href="README.es.md">Español</a>
</p>

<p align="center">
  <a href="https://github.com/supermafari007/3Dii-U-Builder-MOD/releases/latest">
    <img src="https://img.shields.io/badge/Release-v2.4.0-00BCEB?style=for-the-badge" alt="Release v2.4.0" />
  </a>
  <a href="LICENSE">
    <img src="https://img.shields.io/badge/License-EUPL--1.2-10B981?style=for-the-badge" alt="License EUPL-1.2" />
  </a>
  <img src="https://img.shields.io/badge/Platforms-Windows%20%7C%20macOS%20%7C%20Linux-1E293B?style=for-the-badge" alt="Platforms" />
</p>

> **Active Development Notice:** This tool is under active development. Depending on the game, you may still encounter bugs, graphical glitches, performance issues, or incompatibilities.

**3Dii-U Builder MOD** is a community-modified, cross-platform fork of **[3Dii U Builder](https://github.com/J-Glitch2502/3dii-u)** (`J-Glitch2502` & contributors) built upon **[3dsrecomp](https://github.com/nathsou/3dsrecomp)** (EUPL-1.2). It statically recompiles your own Nintendo 3DS game dumps to native PowerPC code, translates PICA200 graphics to Wii U GX2 shaders, and packages the result as an installable Wii U WUP title.

- **Tested Compatibility on Real Wii U Hardware:** [`builder/compat.json`](builder/compat.json)
- **Download Installers (Windows, macOS & Linux):** [GitHub Releases](https://github.com/supermafari007/3Dii-U-Builder-MOD/releases)

---

## Downloads

| Platform | Version | Architecture | Installer | Portable / Auto-Updater |
|---|---|---|---|---|
| **Windows 10 / 11** | **`v2.4.0`** | `x86_64` | [Setup.exe](https://github.com/supermafari007/3Dii-U-Builder-MOD/releases/download/v2.4.0/3Dii-U.Builder.MOD.2.4.0.Setup.exe) *(341 MB)* | [Windows .zip](https://github.com/supermafari007/3Dii-U-Builder-MOD/releases/download/v2.4.0/3Dii-U.Builder.MOD.2.4.0.zip) *(407 MB)* |
| **Windows Legacy** *(7 SP1 / 8 / 8.1 / 10)* | **`v2.4.0`** | `x86_64` *(Py 3.8 + Qt 5.15)* | [Legacy Setup.exe](https://github.com/supermafari007/3Dii-U-Builder-MOD/releases/download/v2.4.0/3Dii-U.Builder.MOD.2.4.0.Windows-Legacy.Setup.exe) | [Windows Legacy .zip](https://github.com/supermafari007/3Dii-U-Builder-MOD/releases/download/v2.4.0/3Dii-U.Builder.MOD.2.4.0.Windows-Legacy.zip) |
| **macOS 14 Sonoma+** | **`v2.4.0`** | **Intel (`x86_64`) & Apple Silicon** *(last combined build; split native `arm64`/`x86_64` from `v2.5.0+`)* | [macOS .dmg](https://github.com/supermafari007/3Dii-U-Builder-MOD/releases/download/v2.4.0/3Dii-U.Builder.MOD.2.4.0.macOS.dmg) *(222 MB)* | [macOS .zip](https://github.com/supermafari007/3Dii-U-Builder-MOD/releases/download/v2.4.0/3Dii-U-Builder-MOD-2.4.0-macOS.zip) *(227 MB)* |
| **Linux** *(Ubuntu / Zorin / Debian & derivatives)* | **`v2.3.0`** | `x86_64` (`amd64`) | [Linux .deb](https://github.com/supermafari007/3Dii-U-Builder-MOD/releases/download/v2.3.0/3Dii-U-Builder-MOD-2.3.0-amd64.deb) *(276 MB)* | [Linux .zip](https://github.com/supermafari007/3Dii-U-Builder-MOD/releases/download/v2.3.0/3Dii-U-Builder-MOD-2.3.0-Linux.zip) *(540 MB)* |
| **Nintendo 3DS (Luma3DS Add-on)** | **`v1.1.0`** *(Exp.)* | `ARM11` *(3DS / New 3DS)* | [3Dii-U LAN Bridge .zip](https://github.com/supermafari007/3Dii-U-Builder-MOD/releases/download/luma-lan-plugin-v1.1.0/3Dii-U-LAN-Bridge-3DS-Plugin.zip) | [Plugin Release](https://github.com/supermafari007/3Dii-U-Builder-MOD/releases/tag/luma-lan-plugin-v1.1.0) *(for Builder `v2.4.0+`)* |
| **Wii U Aroma (Log Relay Add-on)** | **`v1.0.0`** | `WUPS` *(Aroma)* | [3DiiU_LogRelay.wps](https://github.com/supermafari007/3Dii-U-Builder-MOD/releases/download/aroma-log-relay-v1.0.0/3DiiU_LogRelay.wps) | [Plugin Release](https://github.com/supermafari007/3Dii-U-Builder-MOD/releases/tag/aroma-log-relay-v1.0.0) *(Wii U Menu only)* |

> **All-in-One Standalone Packages:** Every installer bundles `devkitPPC`, `wut`, `CafeGLSL` (`v0.2.0` + `v1.0.0-rc1`), `makerom`, and `shadergen` out of the box—no external SDK or Python setup required. See the full changelog in [Release v2.4.0](https://github.com/supermafari007/3Dii-U-Builder-MOD/releases/tag/v2.4.0).

---

## Platform Showcase

### Windows 10 / 11 (`x64`)
<p align="center">
  <img src="docs/images/preview-windows.png" alt="3Dii-U Builder MOD on Windows" width="92%" />
  <br />
  <em>Reference preview of 3Dii-U Builder MOD on Windows 10/11 (interface shown for reference).</em>
</p>

### macOS 14+ — Intel & Apple Silicon
<p align="center">
  <img src="docs/images/preview-macos.png" alt="3Dii-U Builder MOD on macOS Intel and Apple Silicon" width="92%" />
  <br />
  <em>Reference preview of 3Dii-U Builder MOD on macOS for Intel and Apple Silicon Macs (interface shown for reference).</em>
</p>

### Linux (`x86_64` — Native `.deb` & Portable `.zip`)
<p align="center">
  <img src="docs/images/preview-linux.png" alt="3Dii-U Builder MOD on Linux" width="92%" />
  <br />
  <em>Reference preview of 3Dii-U Builder MOD running natively on Linux without Wine or Proton (interface shown for reference).</em>
</p>

---

## Key Features of 3Dii-U Builder MOD

Building on top of the upstream **3Dii U Builder (`v2.4.0`)** foundation, this edition (`supermafari007`) adds full cross-platform support, compiler optimizations, real-hardware enhancements, and integrated transfer & reporting tools:

- **Direct LAN Local Multiplayer (Wii U ↔ Wii U / 1+ Real 3DS) & Luma3DS Bridge (`v2.4.0`):** Lightweight `3DIIU-LAN v1` (`UDP 24873`) local-network multiplayer that coexists cleanly with Citra/Azahar rooms (`UDP 24872`) via the in-game **`L3`** Network Menu, paired with the compiled **[3Dii-U LAN Bridge v1.1.0](https://github.com/supermafari007/3Dii-U-Builder-MOD/releases/tag/luma-lan-plugin-v1.1.0)** Luma3DS `.3gx` plugin (with 8-language setup guides and one-click download in the Builder) to connect real Nintendo 3DS and Wii U consoles over local Wi-Fi without a PC.
- **Full Controller Suite, Per-Game Button Remapping & Aroma Log Relay (`v2.4.0`):** Press **`R3`** to switch between **Wii U GamePad**, **Pro Controller**, **Classic Controller**, **Wii Remote + Nunchuk** (with safe MotionPlus gyro fallback and steadied IR touch pointer), **Wii Remote (Sideways)**, and **Nintendo GameCube USB Adapter** (with USB endianness fix), and press **`X`** inside the **`R3`** menu to **remap every button per game & controller** across all 8 languages. Includes the optional **[3Dii-U Log Relay](https://github.com/supermafari007/3Dii-U-Builder-MOD/releases/tag/aroma-log-relay-v1.0.0)** Aroma plugin (runs only in Wii U Menu, 0% in-game overhead) to auto-relay fatal crash logs, plus advanced OOM surface recovery, timed process exit (no Wii U Menu hangs), and our fast 8-language **MOD Overlay Keyboard** (preventing native `swkbd.rpl` freezes).
- **Live OTA Compatibility List (193 Entries) & Next-Gen Mods (`v2.4.0`):** Automatic ETag-cached compatibility list updates without reinstalling the Builder, 1-click **HD Mod Packs**, `.zip`/`.7z`/`.rar`/`.xdelta` patches, Citra/Azahar `tex1_*` Texture Packs, **Separate WUP** installation, dark-mode **GameBanana** browser, Azahar/Citra `sysdata/boot9.bin` auto-detection, and instant **Light/Dark** theme toggle.
- **Native Wii U GamePad NFC / Amiibo Support (`nfc:u` & `nfc:m`):** Bridges the 3DS NFC services directly to the Wii U GamePad reader via `nn_nfp.rpl` (`OSDynLoad_Acquire`), supporting tag detection events, `Mount`/`MountRom`, tag info, register info (with Wii U → 3DS Mii conversion), and AppData read/write/flush.
- **Native Right-Stick Free Camera for *The Legend of Zelda: Ocarina of Time 3D*:** Built-in native C++ port of *Roberto-Nessy/OoT3D_Standalone_Free_Cam* (USA, EUR, JP, TW) with full camera collision checks (`Camera_BGCheckInfo`), water/heat distortion, quake offsets, automatic disable during cutscenes/Z-Target/first-person/shops/Epona, and live sensitivity/axis controls (`L + R + D-Pad`), paired with New 3DS `ir:rst` C-Stick service support.
- **True Cross-Platform Native Suite:** Native builds for **Windows** (`.exe`/`.zip`), **macOS** (Intel & Apple Silicon with a Retina drag-to-Applications `.dmg`), and **Linux (`x86_64`)** (`.deb`/`.zip`) with zero Wine/Proton overhead. Automatic OS language detection across 8 languages (with manual override), maximized startup, and cross-platform auto-updater.
- **Faster Compilation Engine:** Single-pass GCC preprocessing (`objcache`), persistent code-generation cache (`gencache`), LPT largest-first scheduling, 32-shader batching, persistent 512 MB LRU shader cache (`shadercache`), and a dedicated **Compiler Performance** CPU selector (*Conservative / Balanced / Maximum*) in Settings.
- **Integrated Wii U Transfer Tools:** Send compiled WUP packages directly to your Wii U via **Network (NFSA Wi-Fi Server)**, **USB Drive**, **SD Card** (including one-click Aroma `WiiU_Transfer.wuhb` installation), and **Android USB MTP** (Windows MTP Shell & native Linux GVfs MTP).
- **In-Game Wii U Menus, Save States & Controls:**
  - **Improved In-Game MOD Menu (`L3` — Left Stick Click):** Redesigned dark-slate/cyan vector interface synchronized with the Builder's UI language across all 8 languages, including **Persistent Save States**, **GamePad Bottom 16:9** full-screen touch layout, **Network / Multiplayer Menu**, and **Mii Selector**.
  - **Integrated Controller Selector (`R3` — Right Stick Click):** Press the right stick in-game to open the dedicated **Controller Menu** and switch seamlessly between Wii U GamePad, Wii U Pro Controller, and Classic Controller on the fly.
  - Virtual Console MOD banner template with exact box-art framing (crops only the right `Nintendo 3DS` spine to match the Builder preview), custom boot jingle/sound (`bootSound.btsnd`), Circle Pad Pro (`ir:USER`), New 3DS `ir:rst`, right-stick gyro aiming on Pro Controller, and clean `ProcUI` exit handling.
- **In-App Report System & 8-Language Compatibility Catalog (103 Verified on Wii U):** Submit compatibility reports, crashes, or suggestions directly from the Builder (no GitHub account required) with optional sanitized log excerpts, and browse a deduplicated, spine-cropped 8-language compatibility catalog featuring **103 verified Wii U games** and **41 Wii U Limited diagnostics** with zero catalog duplicates.
- **Stability & Compatibility:** Compressed `.cro.p` modules (`NDCF + zlib`), automatic save backups & safe quota growth, capped fragment observation budgets (fixes *Luigi's Mansion 2* `#1`), padded `seeddb.bin` validation, clean StreetPass stubbing, DSP/audio anti-loop & soft-ramp fixes, `y2r` video improvements, real-hardware shader logs, and safe GPU register partitioning (`48/200`).

---

## Requirements & Usage

### On Your Wii U
You need **[Aroma](https://aroma.foryour.cafe/)** with the **sigpatches** module (`01_sigpatches.rpn`); without it, generated titles halt with error `199-9999`. Install compiled WUP packages using the built-in **Wii U Transfer Tools** or **[WUP Installer GX2](https://github.com/Fangal-Airbag/wup-installer-gx2)**.

#### In-Game Shortcuts (Wii U)
| Input | Action |
|---|---|
| **`L3`** *(Left Stick Click)* | Open the improved **In-Game MOD Menu** (screen layouts, GamePad Bottom 16:9, Save States, display options, Network/Multiplayer, Mii Selector) |
| **`R3`** *(Right Stick Click)* | Open the integrated **Controller Selector Menu** (switch between Wii U GamePad, Wii U Pro Controller, and Classic Controller) |
| **`L + R + D-Pad`** | Adjust sensitivity and axis inversion for the native **Free Camera** in *Ocarina of Time 3D* |

### User-Supplied Files (From Your Own Consoles)
Download the installer for your OS from [GitHub Releases](https://github.com/supermafari007/3Dii-U-Builder-MOD/releases) (or see [`builder/README.md`](builder/README.md) to run from source). You must provide your own legally dumped files:

| File | Purpose | How to Obtain |
|---|---|---|
| Game dump (`.3ds`, `.cci`, `.cia`) | Your own 3DS game (plus its update or DLC, if applicable) | From your own 3DS using [GodMode9](https://3ds.hacks.guide/) |
| `otp.bin` | Wii U console key required to pack WUP titles | From your own Wii U NAND backup ([Wii U Hacks Guide](https://wiiu.hacks.guide/)) |
| `boot9.bin` | Required only for encrypted 3DS dumps | From your own 3DS using GodMode9 |
| `seeddb.bin` | Required by certain encrypted digital eShop titles | From your own 3DS using GodMode9 |
| 3DS System Archives (`0004009b`, `000400db`) | Shared font, Mii data, and system lists | From your own 3DS via GodMode9 or "Set Up System Files" in Azahar |

Builder verifies these files strictly locally before compiling: it never uploads your files and refuses to package builds if console keys or game dumps are found inside the repository.

---

## Credits & Upstream Projects

Full credit goes to the original **[3Dii U Builder](https://github.com/J-Glitch2502/3dii-u)** project (`J-Glitch2502` & contributors) and the open-source projects that power this tool (see [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md) for full license texts):

- **[3dsrecomp](https://github.com/nathsou/3dsrecomp)** (Nathan Soufflet / `nathsou`, EUPL-1.2): 3DS static recompiler and runtime.
- **[devkitPro](https://devkitpro.org/)**: `devkitPPC`, [wut](https://github.com/devkitPro/wut), and [wut-tools](https://github.com/devkitPro/wut-tools).
- **[CafeGLSL](https://github.com/Exzap/CafeGLSL)** (Exzap, Mesa-based, MIT): Wii U GX2 shader compiler.
- **[FFmpeg](https://ffmpeg.org/)** (LGPL-2.1+): AAC audio decoding.
- **[makerom](https://github.com/3DSGuy/Project_CTR)** (Project_CTR, MIT) & **[pyctr](https://github.com/ihaveamac/pyctr)** (Ian Burgwin, MIT).
- **[Qt / PySide6](https://www.qt.io/)** (LGPL-3.0), **[Python](https://www.python.org/)**, **[PyCryptodome](https://www.pycryptodome.org/)**, **[cryptography](https://cryptography.io/)**, and **[PyInstaller](https://pyinstaller.org/)**.
- **[woomïnstaller](https://github.com/shinyquagsire23/woominstaller)** (shinyquagsire23, LGPL-2.1): boot sequence reference.
- **[OoT3D_Standalone_Free_Cam](https://github.com/Roberto-Nessy/OoT3D_Standalone_Free_Cam)** (Roberto-Nessy): camera logic reference for the native *Ocarina of Time 3D* Free Camera port.
- **[3Dii U FE Edition](https://github.com/Coolguy5001/3dii-u_rpg_focus)** (Coolguy5001, EUPL-1.2): verified real-hardware shader observations for *Fire Emblem Awakening* & *Fire Emblem Fates* and LZ13 shader discovery.

Reference documentation: [3dbrew](https://www.3dbrew.org/), [WiiUBrew](https://wiiubrew.org/), and WUP format study based on [NUSPacker](https://github.com/Maschell/NUSPacker) (no code reused).

---

## Development

See [ARCHITECTURE.md](ARCHITECTURE.md) for an overview of the recompilation pipeline and [CONTRIBUTING.md](CONTRIBUTING.md) to set up a development environment.

| Directory | Contents |
|---|---|
| `third_party/3dsrecomp/` | 3DS static recompiler and runtime adapted for Wii U |
| `port/wiiu/` | Wii U backend (threads, GX2, shaders, audio, saves, input, in-game MOD UI) |
| `port/pc/` | Headless PC build for code discovery and shader logging |
| `tools/` | Build scripts (`tools/win/build3ds.py`), title generation, and test utilities |
| `builder/` | Cross-platform desktop app (Qt/QML UI, pipeline, dump decryption, Transfer Tools) |
| `phase0/` | WUP packer and base title templates |
| `docs/images/` | Logo banner and platform reference previews |

---

## License

This software is **100% Free and Open Source**, licensed under the **[European Union Public Licence v. 1.2 (EUPL-1.2)](LICENSE)**. There are no paid editions, paywalls, or restricted features.

- Original **3Dii U** project: Copyright © 2026 `josiahg2502-glitch` and contributors (licensed under EUPL-1.2).
- **3Dii-U Builder MOD** derivative modifications: Copyright © 2026 `supermafari007` (distributed under the same EUPL-1.2 licence, with full source code availability in accordance with EUPL-1.2).
- `third_party/3dsrecomp`: licensed under EUPL-1.2 ([`third_party/3dsrecomp/LICENSE`](third_party/3dsrecomp/LICENSE)).
- Third-party licences: [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md).

---

## Content Policy & Disclaimer

- **Software Only:** This repository and its releases contain only source code and compiler tools. **No games, ROMs, console keys, or copyrighted Nintendo assets are included or provided.**
- **No Piracy:** Piracy is neither supported nor encouraged. Use this tool strictly with legitimate dumps from your own consoles and games, or with homebrew software. Do not share compiled titles or request games/keys in this repository.
- **No Affiliation with Nintendo:** Independent community project not affiliated with, endorsed, or sponsored by Nintendo. *Nintendo 3DS*, *Wii U*, and mentioned game titles are trademarks of their respective owners and are used purely for descriptive purposes.
- **Provided "AS IS":** In accordance with the EUPL-1.2, this software is provided **"AS IS"** without warranty of any kind. Neither the original authors nor the fork maintainer are liable for any data loss, hardware issues, or misuse.
