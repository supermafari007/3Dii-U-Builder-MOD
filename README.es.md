<p align="center">
  <img src="docs/images/logo-banner.png" alt="Banner Logo 3Dii-U Builder MOD" width="100%" />
</p>

<p align="center">
  <a href="README.md">English</a> &nbsp;|&nbsp; <strong>Español</strong>
</p>

<p align="center">
  <a href="https://github.com/supermafari007/3Dii-U-Builder-MOD/releases/latest">
    <img src="https://img.shields.io/badge/Lanzamiento-v2.4.0-00BCEB?style=for-the-badge" alt="Release v2.4.0" />
  </a>
  <a href="LICENSE">
    <img src="https://img.shields.io/badge/Licencia-EUPL--1.2-10B981?style=for-the-badge" alt="Licencia EUPL-1.2" />
  </a>
  <img src="https://img.shields.io/badge/Plataformas-Windows%20%7C%20macOS%20%7C%20Linux-1E293B?style=for-the-badge" alt="Plataformas" />
</p>

> **Proyecto en pleno desarrollo:** Esta herramienta se encuentra en desarrollo activo y es propensa aún a fallos, errores gráficos, problemas de rendimiento o incompatibilidades según el juego.

**3Dii-U Builder MOD** es un fork multiplataforma modificado de **[3Dii U Builder](https://github.com/J-Glitch2502/3dii-u)** (`J-Glitch2502` y colaboradores), basado en **[3dsrecomp](https://github.com/nathsou/3dsrecomp)** (EUPL-1.2). Recompila volcados propios de Nintendo 3DS a código nativo PowerPC, traduce los gráficos PICA200 a shaders GX2 de Wii U y empaqueta el resultado como un título WUP instalable en Wii U.

- **Compatibilidad probada en Wii U real:** [`builder/compat.json`](builder/compat.json)
- **Descarga de instaladores (Windows, macOS y Linux):** [GitHub Releases](https://github.com/supermafari007/3Dii-U-Builder-MOD/releases)

---

## Descargas

| Plataforma | Versión | Arquitectura | Instalador | Portable / Auto-Updater |
|---|---|---|---|---|
| **Windows 10 / 11** | **`v2.4.0`** | `x86_64` | [Setup.exe](https://github.com/supermafari007/3Dii-U-Builder-MOD/releases/download/v2.4.0/3Dii-U.Builder.MOD.2.4.0.Setup.exe) *(341 MB)* | [Windows .zip](https://github.com/supermafari007/3Dii-U-Builder-MOD/releases/download/v2.4.0/3Dii-U.Builder.MOD.2.4.0.zip) *(407 MB)* |
| **Windows Legacy** *(7 SP1 / 8 / 8.1 / 10)* | **`v2.4.0`** | `x86_64` *(Py 3.8 + Qt 5.15)* | [Legacy Setup.exe](https://github.com/supermafari007/3Dii-U-Builder-MOD/releases/download/v2.4.0/3Dii-U.Builder.MOD.2.4.0.Windows-Legacy.Setup.exe) | [Windows Legacy .zip](https://github.com/supermafari007/3Dii-U-Builder-MOD/releases/download/v2.4.0/3Dii-U.Builder.MOD.2.4.0.Windows-Legacy.zip) |
| **macOS 14 Sonoma+** | **`v2.4.0`** | **Intel (`x86_64`) y Apple Silicon** *(última versión conjunta; dividida nativa `arm64`/`x86_64` desde `v2.5.0+`)* | [macOS .dmg](https://github.com/supermafari007/3Dii-U-Builder-MOD/releases/download/v2.4.0/3Dii-U.Builder.MOD.2.4.0.macOS.dmg) *(222 MB)* | [macOS .zip](https://github.com/supermafari007/3Dii-U-Builder-MOD/releases/download/v2.4.0/3Dii-U-Builder-MOD-2.4.0-macOS.zip) *(227 MB)* |
| **Linux** *(Ubuntu / Zorin / Debian y derivados)* | **`v2.3.0`** | `x86_64` (`amd64`) | [Linux .deb](https://github.com/supermafari007/3Dii-U-Builder-MOD/releases/download/v2.3.0/3Dii-U-Builder-MOD-2.3.0-amd64.deb) *(276 MB)* | [Linux .zip](https://github.com/supermafari007/3Dii-U-Builder-MOD/releases/download/v2.3.0/3Dii-U-Builder-MOD-2.3.0-Linux.zip) *(540 MB)* |
| **Nintendo 3DS (Complemento Luma3DS)** | **`v1.1.0`** *(Exp.)* | `ARM11` *(3DS / New 3DS)* | [3Dii-U LAN Bridge .zip](https://github.com/supermafari007/3Dii-U-Builder-MOD/releases/download/luma-lan-plugin-v1.1.0/3Dii-U-LAN-Bridge-3DS-Plugin.zip) | [Release del Plugin](https://github.com/supermafari007/3Dii-U-Builder-MOD/releases/tag/luma-lan-plugin-v1.1.0) *(para Builder `v2.4.0+`)* |
| **Wii U Aroma (Plugin Log Relay)** | **`v1.0.0`** | `WUPS` *(Aroma)* | [3DiiU_LogRelay.wps](https://github.com/supermafari007/3Dii-U-Builder-MOD/releases/download/aroma-log-relay-v1.0.0/3DiiU_LogRelay.wps) | [Release del Plugin](https://github.com/supermafari007/3Dii-U-Builder-MOD/releases/tag/aroma-log-relay-v1.0.0) *(solo Menú Wii U)* |

> **Paquetes todo en uno:** Todos los instaladores incluyen `devkitPPC`, `wut`, `CafeGLSL` (`v0.2.0` + `v1.0.0-rc1`), `makerom` y `shadergen` listos para usar, sin necesidad de instalar Python ni SDKs externos. Consulta el detalle completo en [Release v2.4.0](https://github.com/supermafari007/3Dii-U-Builder-MOD/releases/tag/v2.4.0).

---

## Vista previa por plataforma

### Windows 10 / 11 (`x64`)
<p align="center">
  <img src="docs/images/preview-windows.png" alt="3Dii-U Builder MOD en Windows" width="92%" />
  <br />
  <em>Imagen de referencia de 3Dii-U Builder MOD en Windows 10/11 (interfaz mostrada con fines ilustrativos).</em>
</p>

### macOS 14+ — Intel y Apple Silicon
<p align="center">
  <img src="docs/images/preview-macos.png" alt="3Dii-U Builder MOD en macOS Intel y Apple Silicon" width="92%" />
  <br />
  <em>Imagen de referencia de 3Dii-U Builder MOD en macOS para equipos Intel y Apple Silicon (interfaz mostrada con fines ilustrativos).</em>
</p>

### Linux (`x86_64` — `.deb` nativo y `.zip` portable)
<p align="center">
  <img src="docs/images/preview-linux.png" alt="3Dii-U Builder MOD en Linux" width="92%" />
  <br />
  <em>Imagen de referencia de 3Dii-U Builder MOD ejecutándose de forma nativa en Linux sin Wine ni Proton (interfaz mostrada con fines ilustrativos).</em>
</p>

---

## Aportes propios de 3Dii-U Builder MOD

Partiendo de la base creada por el proyecto original **3Dii U Builder (`v2.4.0`)**, esta edición (`supermafari007`) incorpora soporte multiplataforma completo, optimizaciones de compilación, mejoras nativas en hardware real y herramientas integradas de transferencia y reportes:

- **Multijugador Local en Red (Wii U ↔ Wii U / 1+ 3DS reales) y Puente Luma3DS (`v2.4.0`):** Protocolo ligero `3DIIU-LAN v1` (`UDP 24873`) que convive sin conflictos con las salas de Citra/Azahar (`UDP 24872`) desde el menú de red **`L3`** en Wii U, acompañado del plugin compilado **[3Dii-U LAN Bridge v1.1.0](https://github.com/supermafari007/3Dii-U-Builder-MOD/releases/tag/luma-lan-plugin-v1.1.0)** (`.3gx` para Luma3DS con guías en 8 idiomas y descarga directa desde el Builder) para jugar en red local entre consolas Wii U y Nintendo 3DS reales sin PC.
- **Suite Completa de Mandos, Remapeo de Botones por Juego y Plugin Aroma Log Relay (`v2.4.0`):** Presiona **`R3`** para alternar entre **Wii U GamePad**, **Pro Controller**, **Classic Controller**, **Wii Remote + Nunchuk** (con fallback seguro de giroscopio MotionPlus y puntero IR suavizado), **Wii Remote (Horizontal)** y **Adaptador USB GameCube** (con fix de endianness USB), y presiona **`X`** dentro del menú **`R3`** para **remapear cualquier botón por juego y mando** en los 8 idiomas. Incluye el plugin opcional **[3Dii-U Log Relay](https://github.com/supermafari007/3Dii-U-Builder-MOD/releases/tag/aroma-log-relay-v1.0.0)** para Aroma (solo corre en el Menú Wii U, 0 % impacto en juegos), recuperación avanzada de memoria OOM, cierre de juego con tiempo límite (sin congelamientos en el Menú Wii U) y nuestro **Teclado Overlay MOD** en 8 idiomas (evitando los congelamientos del teclado nativo `swkbd.rpl`).
- **Lista de Compatibilidad OTA en Vivo (193 Títulos) y Mods HD (`v2.4.0`):** Sincronización automática con caché ETag sin reinstalar el programa, **Mods HD en 1 clic**, parches `.zip`/`.7z`/`.rar`/`.xdelta`, Texture Packs `tex1_*` de Citra/Azahar, instalación **WUP separado**, buscador **GameBanana** en modo oscuro, autodetección legal de `sysdata/boot9.bin` en Azahar/Citra y cambio rápido de tema **Claro/Oscuro**.
- **Soporte nativo de Amiibos vía NFC del GamePad de Wii U (`nfc:u` y `nfc:m`):** Conecta los servicios NFC de 3DS directamente al lector del GamePad mediante `nn_nfp.rpl` (`OSDynLoad_Acquire`), con soporte de eventos de detección, `Mount`/`MountRom`, datos de etiqueta, registro (con conversión de Mii Wii U → 3DS) y lectura/escritura/guardado de AppData.
- **Cámara libre nativa en *The Legend of Zelda: Ocarina of Time 3D*:** Port nativo en C++ basado en *Roberto-Nessy/OoT3D_Standalone_Free_Cam* (USA, EUR, JP y TW) con colisiones reales de cámara (`Camera_BGCheckInfo`), distorsión de agua/calor, temblores, desactivación automática en cinemáticas/Z-Target/primera persona/tiendas/Epona y ajustes en vivo (`L + R + Cruceta`), acompañado del servicio nativo `ir:rst` de New 3DS.
- **Suite 100 % nativa multiplataforma:** Compilaciones nativas para **Windows** (`.exe`/`.zip`), **macOS** (Intel y Apple Silicon con instalador `.dmg` Retina con flecha hacia `Applications`) y **Linux (`x86_64`)** (`.deb`/`.zip`) sin depender de Wine ni Proton. Detección automática del idioma del sistema (8 idiomas, respetando el cambio manual del usuario), inicio maximizado y actualizador automático multiplataforma.
- **Motor de compilación acelerado:** Preprocesado GCC en una sola pasada (`objcache`), caché persistente de recompilación (`gencache`), ordenamiento LPT (archivos grandes primero), lotes de 32 shaders, caché persistente de shaders de 512 MB (`shadercache`) y selector de **Rendimiento del Compilador** (*Conservador / Balanceado / Máximo*) en Ajustes.
- **Wii U Transfer Tools integrado:** Envía tus juegos WUP compilados directamente a tu Wii U mediante **Modo Red (servidor Wi-Fi NFSA)**, **Memoria USB**, **Tarjeta SD** (con instalador de `WiiU_Transfer.wuhb` para Aroma) y **Android USB MTP** (Windows MTP Shell y Linux GVfs MTP nativo).
- **Menús In-Game, Save States y Controles en Wii U:**
  - **Menú In-Game MOD mejorado (`L3` — Click del stick izquierdo):** Interfaz vectorial estilo MOD (dark-slate + cian), sincronizada automáticamente con el idioma del Builder en los 8 idiomas, con **Save States persistentes en disco**, diseño de GamePad **Inferior 16:9** (táctil borde a borde), **Menú de Red / Multijugador** y **Selector de Mii**.
  - **Selector de Mandos integrado (`R3` — Click del stick derecho):** Presiona el stick derecho durante la partida para abrir el **Menú de Mandos** y alternar al instante entre Wii U GamePad, Wii U Pro Controller y Classic Controller.
  - Plantilla Virtual Console MOD con encuadre exacto de carátulas (solo recorta la aleta lateral `Nintendo 3DS`, igual a la vista previa), sonido de arranque personalizado (`bootSound.btsnd`), **Circle Pad Pro (`ir:USER`)**, **New 3DS `ir:rst`**, apuntado con giroscopio por stick derecho en Pro Controller y salida limpia `ProcUI`.
- **Sistema integrado de Reportes y Catálogo de Compatibilidad (103 Verificados en Wii U, 8 idiomas):** Envía reportes de compatibilidad, fallos o sugerencias directamente desde la app (sin cuenta de GitHub) con extracto sanitizado de logs, y consulta una lista de compatibilidad deduplicada en 8 idiomas con **103 juegos verificados en Wii U real** y **41 diagnósticos reales en Limitados** sin duplicados frente al catálogo 3DS.
- **Estabilidad y compatibilidad:** Módulos `.cro.p` comprimidos (`NDCF + zlib`), respaldos automáticos de partidas y crecimiento seguro de cuota, límite seguro de observaciones de shaders (corrige *Luigi's Mansion 2* `#1`), validación de `seeddb.bin` con padding, bloqueo limpio de StreetPass, mejoras de audio/DSP anti-bucle y rampa suave, mejoras de video (`y2r`), logs reales de shaders de hardware y límite seguro de registros GPU (`48/200`).

---

## Requisitos y uso

### En tu Wii U
Necesitas **[Aroma](https://aroma.foryour.cafe/)** con el módulo **sigpatches** (`01_sigpatches.rpn`); sin él, los títulos generados se detienen con el error `199-9999`. Para instalar los paquetes WUP puedes usar **Wii U Transfer Tools** (integrado en la app) o **[WUP Installer GX2](https://github.com/Fangal-Airbag/wup-installer-gx2)**.

#### Atajos In-Game (Wii U)
| Botón | Acción |
|---|---|
| **`L3`** *(Click del stick izquierdo)* | Abre el **Menú In-Game MOD mejorado** (diseños de pantalla, GamePad Inferior 16:9, Save States, opciones visuales, Red/Multijugador y Selector de Mii) |
| **`R3`** *(Click del stick derecho)* | Abre el **Selector de Mandos integrado** (alterna al instante entre Wii U GamePad, Wii U Pro Controller y Classic Controller) |
| **`L + R + Cruceta`** | Ajusta sensibilidad e inversión de ejes para la **Cámara libre nativa** en *Ocarina of Time 3D* |

### Archivos que debes aportar desde tus consolas
Descarga el instalador para tu sistema desde [GitHub Releases](https://github.com/supermafari007/3Dii-U-Builder-MOD/releases) (o consulta [`builder/README.md`](builder/README.md) para ejecutarlo desde código fuente). Deberás aportar tus propios archivos extraídos legalmente:

| Archivo | Propósito | Cómo obtenerlo |
|---|---|---|
| Volcado del juego (`.3ds`, `.cci`, `.cia`) | Juego de 3DS de tu propiedad (y su actualización o DLC, si aplica) | Desde tu propia 3DS con [GodMode9](https://3ds.hacks.guide/) |
| `otp.bin` | Clave necesaria para empaquetar el título WUP | Respaldo de NAND de tu propia Wii U ([Wii U Hacks Guide](https://wiiu.hacks.guide/)) |
| `boot9.bin` | Requerido únicamente para volcados cifrados | Desde tu propia 3DS con GodMode9 |
| `seeddb.bin` | Requerido por algunos títulos digitales cifrados | Desde tu propia 3DS con GodMode9 |
| Archivos del sistema 3DS (`0004009b`, `000400db`) | Fuente compartida, datos Mii y listas del sistema | Desde tu propia 3DS con GodMode9 o «Set Up System Files» en Azahar |

Builder verifica estos archivos de forma estrictamente local antes de compilar: nunca sube su contenido y rechaza empaquetar la aplicación si detecta claves o volcados en su directorio.

---

## Créditos y proyectos base

Todo el reconocimiento al proyecto original **[3Dii U Builder](https://github.com/J-Glitch2502/3dii-u)** (`J-Glitch2502` y colaboradores) y a los proyectos de código abierto sobre los que se apoya esta herramienta (textos legales completos en [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md)):

- **[3dsrecomp](https://github.com/nathsou/3dsrecomp)** (Nathan Soufflet / `nathsou`, EUPL-1.2): recompilador y runtime de 3DS.
- **[devkitPro](https://devkitpro.org/)**: `devkitPPC`, [wut](https://github.com/devkitPro/wut) y [wut-tools](https://github.com/devkitPro/wut-tools).
- **[CafeGLSL](https://github.com/Exzap/CafeGLSL)** (Exzap, basado en Mesa, MIT): compilador de shaders para Wii U.
- **[FFmpeg](https://ffmpeg.org/)** (LGPL-2.1+): decodificador de audio AAC.
- **[makerom](https://github.com/3DSGuy/Project_CTR)** (Project_CTR, MIT) y **[pyctr](https://github.com/ihaveamac/pyctr)** (Ian Burgwin, MIT).
- **[Qt / PySide6](https://www.qt.io/)** (LGPL-3.0), **[Python](https://www.python.org/)**, **[PyCryptodome](https://www.pycryptodome.org/)**, **[cryptography](https://cryptography.io/)** y **[PyInstaller](https://pyinstaller.org/)**.
- **[woomïnstaller](https://github.com/shinyquagsire23/woominstaller)** (shinyquagsire23, LGPL-2.1): referencia de secuencia de arranque.
- **[OoT3D_Standalone_Free_Cam](https://github.com/Roberto-Nessy/OoT3D_Standalone_Free_Cam)** (Roberto-Nessy): referencia de lógica de cámara para el port nativo de cámara libre en *Ocarina of Time 3D*.
- **[3Dii U FE Edition](https://github.com/Coolguy5001/3dii-u_rpg_focus)** (Coolguy5001, EUPL-1.2): observaciones reales de shaders para *Fire Emblem Awakening* y *Fire Emblem Fates* y descubrimiento de shaders LZ13.

Documentación de referencia: [3dbrew](https://www.3dbrew.org/), [WiiUBrew](https://wiiubrew.org/) y el estudio de formato WUP basado en [NUSPacker](https://github.com/Maschell/NUSPacker) (sin reutilizar su código).

---

## Desarrollo

Consulta [ARCHITECTURE.md](ARCHITECTURE.md) para entender el proceso de recompilación y [CONTRIBUTING.md](CONTRIBUTING.md) para configurar el entorno de desarrollo.

| Carpeta | Contenido |
|---|---|
| `third_party/3dsrecomp/` | Recompilador y runtime de 3DS adaptado a Wii U |
| `port/wiiu/` | Implementación de Wii U (hilos, GX2, shaders, audio, guardados, controles y UI MOD) |
| `port/pc/` | Compilación de PC sin interfaz para descubrimiento de código y registro de shaders |
| `tools/` | Scripts de compilación (`tools/win/build3ds.py`), generación de títulos y utilidades |
| `builder/` | Aplicación de escritorio multiplataforma (UI Qt/QML, pipeline, descifrado y Transfer Tools) |
| `phase0/` | Empaquetador WUP y plantillas base de títulos |
| `docs/images/` | Banner del logo e imágenes de referencia por plataforma |

---

## Licencia

Software **100 % gratuito y de código abierto** distribuido bajo la **[Licencia Pública de la Unión Europea v. 1.2 (EUPL-1.2)](LICENSE)**. No existen versiones de pago ni funciones restringidas.

- Proyecto original **3Dii U**: Copyright © 2026 `josiahg2502-glitch` y colaboradores (bajo EUPL-1.2).
- Modificaciones derivadas de **3Dii-U Builder MOD**: Copyright © 2026 `supermafari007` (bajo la misma licencia EUPL-1.2, con disponibilidad completa del código fuente conforme a la EUPL-1.2).
- `third_party/3dsrecomp`: bajo EUPL-1.2 ([`third_party/3dsrecomp/LICENSE`](third_party/3dsrecomp/LICENSE)).
- Licencias de terceros: [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md).

---

## Política de contenido y descargo de responsabilidad

- **Solo software:** Este repositorio y sus lanzamientos contienen únicamente el código fuente y el programa compilador. **No se incluyen ni proporcionan juegos, ROMs, claves ni archivos propietarios.**
- **Sin soporte a la piratería:** No se admite, promueve ni fomenta la piratería. Utiliza esta herramienta exclusivamente con volcados legítimos extraídos de tus propias consolas y juegos, o con software *homebrew*. No compartas los títulos compilados ni solicites juegos o claves en este repositorio.
- **Sin afiliación con Nintendo:** Proyecto independiente no afiliado, respaldado ni patrocinado por Nintendo. *Nintendo 3DS*, *Wii U* y los nombres de juegos citados son marcas registradas de sus respectivos propietarios y se mencionan solo con fines descriptivos.
- **Sin garantía («tal cual»):** Conforme a la EUPL-1.2, el software se entrega **«tal cual» (*AS IS*)**, sin garantías de ningún tipo. Su uso y el de los títulos generados corren bajo la exclusiva responsabilidad del usuario; ni los autores originales ni el mantenedor de este fork se hacen responsables por fallos, pérdida de datos o mal uso.
