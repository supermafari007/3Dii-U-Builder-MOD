====================================================================
3Dii-U LAN Bridge — Plugin Luma3DS (v1.0.0 · Función Experimental)
Conexión en Red Local: Nintendo 3DS Real <-> Wii U (3Dii-U Builder MOD)
====================================================================

QUE ES ESTE COMPLEMENTO
-----------------------
Permite conectar una Nintendo 3DS real (con Luma3DS) con una o más
consolas Wii U ejecutando juegos compilados con 3Dii-U Builder MOD v2.3.1+
en la misma red Wi-Fi doméstica, sin PC ni servidores externos.

Usa el protocolo abierto 3DIIU-LAN v1 sobre el puerto UDP 24873
(no choca con las Salas Citra en UDP 24872).

REQUISITOS
----------
1. Nintendo 3DS / New 3DS / 2DS con Luma3DS (recomendado New 3DS/2DS
   por mayor RAM libre al mantener soc:u activo).
2. Consola Wii U con el juego compilado en 3Dii-U Builder MOD v2.3.1+
   con el botón "Multijugador Local en Red (Wii U <-> Wii U / 3DS)" activado.
3. Ambas consolas conectadas al mismo router / red Wi-Fi local.

PASO 1: COMPILAR EL PLUGIN (si no usas binario precompilado)
------------------------------------------------------------
Requiere devkitARM + libctru (dkp-pacman -S 3ds-dev):
  cd luma_lan_plugin
  make

PASO 2: INSTALAR EN TU NINTENDO 3DS (LUMA3DS)
---------------------------------------------
1. Copia el plugin compilado a tu tarjeta SD de 3DS:
   sd:/luma/plugins/<TitleID_del_Juego>/3diiu_lan_bridge.3gx
   (o como plugin general en sd:/luma/plugins/default.3gx).
2. En tu 3DS, abre el menú Rosalina (L + Abajo + Select).
3. Activa la opción "Enable plugin loader" -> Enabled.
4. Guarda los ajustes en Rosalina y abre tu juego de 3DS.

PASO 3: CONECTAR CON TU WII U
-----------------------------
1. En la Wii U, abre el juego y presiona L3 (click stick izquierdo).
2. Entra en Red -> Ajustes de red -> Modo de red (Exp.):
   cambia a "LAN Local (Wii U <-> Wii U / 3DS)".
3. En la sección "Jugadores" verás tu 3DS identificada como [3DS LAN].
4. Crea o únete a la partida en el modo multijugador local del juego.
   (Para volver a Salas Citra, solo cambia "Modo de red" en L3).

Proyecto Open Source (EUPL-1.2):
https://github.com/supermafari007/3Dii-U-Builder-MOD
