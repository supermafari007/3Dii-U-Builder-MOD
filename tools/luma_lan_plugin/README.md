# 3Dii-U LAN Bridge — Plugin Luma3DS (Experimental)

Puente de red local (**protocolo `3DIIU-LAN v1`**, `UDP 24873`) para conectar una **Nintendo 3DS real** con consolas **Wii U** ejecutando **3Dii-U Builder MOD `v2.3.1+`** en la misma red Wi-Fi doméstica, sin necesidad de PC ni servidores externos.

## Cómo funciona
- En una 3DS real, el servicio `nwm::UDS` apaga el Wi-Fi del router para pasar a ad-hoc.
- Este plugin mantiene activa la conexión Wi-Fi normal al router (`soc:u`, 128 KB de buffer) y encapsula las tramas UDS (`Beacon`, `Data`, `Authentication`, `AssociationResponse`, `Deauthentication`, `NodeMap`) en el formato **`3DIIU-LAN v1`** (`UDP 24873`) con la bandera `D3IIU_FLAG_FROM_3DS (0x04)` para que el Menú de Red `L3` de la Wii U identifique a tu consola como **`[3DS LAN]`**.
- **Nota de memoria:** Recomendado en **New Nintendo 3DS / New 2DS XL** (algunos juegos pesados de Old 3DS van justos de RAM al mantener `soc:u` abierto).

## Compilación (requiere `devkitARM` + `libctru`)
```bash
dkp-pacman -S 3ds-dev
cd tools/luma_lan_plugin
make
```

## Uso con 3Dii-U Builder MOD `v2.3.1+`
1. Al compilar tu juego en **3Dii-U Builder MOD**, activa el interruptor **«Multijugador Local en Red (Wii U ↔ Wii U)»** (*Función Experimental*).
2. En tu Wii U, abre el menú **`L3` → Red → Modo de red (Exp.) → LAN Local (Wii U ↔ Wii U)** (coexiste con Salas Citra sin conflictos).
3. En tu 3DS con **Luma3DS**, activa **Plugin Loader** en el menú Rosalina (`L + Abajo + Select`) y coloca el plugin compilado en `sd:/luma/plugins/<TitleID>/` (o `default.3gx`).
4. Ambas consolas deben estar conectadas a la **misma red Wi-Fi local** (puerto `UDP 24873` libre en el router).
