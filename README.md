<p align="center">
  <img src="docs/images/logo-banner.png" alt="3Dii-U Builder MOD Logo Banner" width="100%" />
</p>

<p align="center">
  <strong>English</strong> &nbsp;|&nbsp; <a href="README.es.md">Español</a>
</p>

<p align="center">
  <a href="https://github.com/supermafari007/3Dii-U-Builder-MOD/releases/latest">
    <img src="https://img.shields.io/badge/Release-v2.2.1%20(Win%20%7C%20Mac%20%7C%20Linux)-00BCEB?style=for-the-badge" alt="Release v2.2.1" />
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
| **Windows 10 / 11** | **`v2.2.1`** | `x86_64` | [Setup.exe](https://github.com/supermafari007/3Dii-U-Builder-MOD/releases/download/v2.2.1/3Dii-U.Builder.MOD.2.2.1.Setup.exe) | [Windows .zip](https://github.com/supermafari007/3Dii-U-Builder-MOD/releases/download/v2.2.1/3Dii-U.Builder.MOD.2.2.1.zip) |
| **macOS 14 Sonoma+** | **`v2.2.1`** | **Intel (`x86_64`) & Apple Silicon** *(via Rosetta 2)* | [macOS .dmg](https://github.com/supermafari007/3Dii-U-Builder-MOD/releases/download/v2.2.1/3Dii-U.Builder.MOD.2.2.1.macOS.dmg) | [macOS .zip](https://github.com/supermafari007/3Dii-U-Builder-MOD/releases/download/v2.2.1/3Dii-U-Builder-MOD-2.2.1-macOS.zip) |
| **Linux** *(Ubuntu / Zorin / Debian & derivatives)* | **`v2.2.1`** | `x86_64` (`amd64`) | [Linux .deb](https://github.com/supermafari007/3Dii-U-Builder-MOD/releases/download/v2.2.1/3Dii-U-Builder-MOD-2.2.1-amd64.deb) | [Linux .zip](https://github.com/supermafari007/3Dii-U-Builder-MOD/releases/download/v2.2.1/3Dii-U-Builder-MOD-2.2.1-Linux.zip) |

> **Windows, macOS & Linux `v2.2.1`:** Full cross-platform feature parity! Adds native Wii U GamePad NFC Amiibo reader support (`nfc:u`/`nfc:m` bridged to `nn_nfp.rpl`), real-hardware shader logs for 7 Wii U titles + *Chibi-Robo! Zip Lash* missing function fix, polished 8-language Compatibility catalog with clean cover thumbnails (no 3DS right spine) and zero duplicates against Unverified titles, plus all `v2.2.0` features (*Ocarina of Time 3D* native Free Camera, `ir:rst`, VC cover framing, dark-mode Report modal, and `3Dii-U v2.1.0` improvements). All installers bundle `devkitPPC`, `wut`, `CafeGLSL` (`v0.2.0` + `v1.0.0-rc1`), `makerom`, and `shadergen` out of the box.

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

## Key Features of 3Dii-U Builder MOD (v2.2.1)

Building on top of the upstream **3Dii U Builder (`v2.1.0`)** foundation, this edition (`supermafari007`) adds cross-platform support, compiler optimizations, real-hardware refinements, native game enhancements, and integrated transfer & reporting tools:

- **Native Right-Stick Free Camera for *The Legend of Zelda: Ocarina of Time 3D* (`v2.2.0`):** Built-in native C++ port of *Roberto-Nessy/OoT3D_Standalone_Free_Cam* (USA, EUR, JP, TW) with full camera collision checks (`Camera_BGCheckInfo`), water/heat distortion, quake offsets, automatic disable during cutscenes/Z-Target/first-person/shops/Epona, and live sensitivity/axis controls (`L + R + D-Pad`), plus New 3DS `ir:rst` C-Stick service support.
- **Integrated In-App Report System (`v2.2.0`):** Submit compatibility reports, build issues, crashes, or suggestions directly from the Builder (no GitHub account required) with optional sanitized log excerpts, high-contrast dark mode, and full 8-language localization.
- **True Cross-Platform Native Suite (`v2.2.1`):** Native builds for **Windows** (`.exe`/`.zip`), **macOS** (Intel & Apple Silicon with a Retina drag-to-Applications `.dmg`), and **Linux (`x86_64`)** (`.deb`/`.zip`) with zero Wine/Proton overhead. Automatic OS language detection (8 languages, with manual user override), maximized startup, and cross-platform auto-updater.
- **Faster Compilation Engine:** Single-pass GCC preprocessing (`objcache`), persistent code-generation cache (`gencache`), LPT largest-first scheduling, 32-shader batching, persistent 512 MB LRU shader cache (`shadercache`), and a dedicated **Compiler Performance** CPU selector (*Conservative / Balanced / Maximum*) in Settings.
- **Integrated Wii U Transfer Tools:** Send compiled WUP packages directly to your Wii U via **Network (NFSA Wi-Fi Server)**, **USB Drive**, **SD Card** (including one-click Aroma `WiiU_Transfer.wuhb` installation), and **Android USB MTP** (Windows MTP Shell & native Linux GVfs MTP).
- **In-Game Wii U Menus, Save States & Controls:**
  - **Improved In-Game MOD Menu (`L3` — Left Stick Click):** Redesigned dark-slate/cyan vector interface synchronized with the Builder's UI language across all 8 languages, including **Persistent Save States**, **GamePad Bottom 16:9** full-screen touch layout, **Network / Multiplayer Menu**, and **Mii Selector**.
  - **Integrated Controller Selector (`R3` — Right Stick Click):** Press the right stick in-game to open the dedicated **Controller Menu** and switch seamlessly between Wii U GamePad, Wii U Pro Controller, and Classic Controller on the fly.
  - Virtual Console MOD banner template with exact box-art framing (crops only the right `Nintendo 3DS` spine to match the Builder preview), custom boot jingle/sound (`bootSound.btsnd`), Circle Pad Pro (`ir:USER`), New 3DS `ir:rst`, right-stick gyro aiming on Pro Controller, and clean `ProcUI` exit handling.
- **Stability & Compatibility:** Compressed `.cro.p` modules (`NDCF + zlib`), automatic save backups & safe quota growth, capped fragment observation budgets (fixes *Luigi's Mansion 2* `#1`), padded `seeddb.bin` validation, clean StreetPass stubbing, DSP/audio anti-loop & soft-ramp fixes, `y2r` video improvements, `+444` additional hardware shaders, and safe GPU register partitioning (`48/200`).

---

## Requirements & Usage

### On Your Wii U
You need **[Aroma](https://aroma.foryour.cafe/)** with the **sigpatches** module (`01_sigpatches.rpn`); without it, generated titles halt with error `199-9999`. Install compiled WUP packages using the built-in **Wii U Transfer Tools** or **[WUP Installer GX2](https://github.com/Fangal-Airbag/wup-installer-gx2)**.

#### In-Game Shortcuts (Wii U)
| Input | Action |
|---|---|
| **`L3`** *(Left Stick Click)* | Open the improved **In-Game MOD Menu** (screen layouts, GamePad Bottom 16:9, display options, Network/Multiplayer, Mii Selector) |
| **`R3`** *(Right Stick Click)* | Open the integrated **Controller Selector Menu** (switch between Wii U GamePad, Wii U Pro Controller, and Classic Controller) |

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
