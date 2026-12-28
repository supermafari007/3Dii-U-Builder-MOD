====================================================================
3Dii-U LAN Bridge — Luma3DS-plugin (v1.0.0 · Experimentele functie)
Lokaal netwerk: Echte Nintendo 3DS <-> Wii U (3Dii-U Builder MOD)
====================================================================

OVERZICHT
---------
Verbindt een echte Nintendo 3DS (met Luma3DS) rechtstreeks via je lokale
Wi-Fi-netwerk met een of meer Wii U-consoles (3Dii-U Builder MOD v2.3.1+),
zonder PC of externe server (protocol 3DIIU-LAN v1, UDP 24873, werkt
conflictvrij naast Citra-kamers).

INSTALLATIE & GEBRUIK
---------------------
1. Compileren (devkitARM + libctru: dkp-pacman -S 3ds-dev):
   cd luma_lan_plugin && make
2. Kopieer naar de 3DS SD-kaart:
   sd:/luma/plugins/<TitleID>/3diiu_lan_bridge.3gx (of default.3gx).
3. Schakel in Rosalina (L + Omlaag + Select) "Enable plugin loader" in.
4. Bouw de game op Wii U met "Lokale LAN-multiplayer" aan en kies in de
   game L3 -> Netwerk -> Netwerkmodus (Exp.) -> Lokaal LAN.
5. De 3DS verschijnt als [3DS LAN] op hetzelfde Wi-Fi-netwerk.
