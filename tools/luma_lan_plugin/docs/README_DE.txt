====================================================================
3Dii-U LAN Bridge — Luma3DS-Plugin (v1.0.0 · Experimentelle Funktion)
Lokales Netzwerk: Echte Nintendo 3DS <-> Wii U (3Dii-U Builder MOD)
====================================================================

ÜBERSICHT
---------
Verbindet eine echte Nintendo 3DS (mit Luma3DS) direkt über das lokale
WLAN/LAN mit einer oder mehreren Wii U-Konsolen (3Dii-U Builder MOD v2.3.1+),
ohne PC oder externen Raum-Server (Protokoll 3DIIU-LAN v1, UDP 24873,
konfliktfrei neben Citra-Räumen).

INSTALLATION & NUTZUNG
----------------------
1. Kompilieren (devkitARM + libctru: dkp-pacman -S 3ds-dev):
   cd luma_lan_plugin && make
2. Plugin auf die 3DS-SD-Karte kopieren:
   sd:/luma/plugins/<TitleID>/3diiu_lan_bridge.3gx (oder default.3gx).
3. Im Rosalina-Menü (L + Unten + Select) "Enable plugin loader" aktivieren.
4. Auf Wii U das Spiel mit aktiviertem "Lokaler LAN-Mehrspieler" bauen und
   im Spiel L3 -> Netzwerk -> Netzwerkmodus (Exp.) -> Lokales LAN wählen.
5. Die 3DS erscheint als [3DS LAN] im selben WLAN.
