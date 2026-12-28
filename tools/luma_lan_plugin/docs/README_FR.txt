====================================================================
3Dii-U LAN Bridge — Plugin Luma3DS (v1.0.0 · Fonction Expérimentale)
Réseau Local : Nintendo 3DS réelle <-> Wii U (3Dii-U Builder MOD)
====================================================================

PRÉSENTATION
------------
Connecte une Nintendo 3DS réelle (sous Luma3DS) avec une ou plusieurs
Wii U exécutant des jeux compilés avec 3Dii-U Builder MOD v2.3.1+ sur
le même réseau Wi-Fi local (protocole 3DIIU-LAN v1, UDP 24873, compatible
sans conflit avec les Salons Citra).

INSTALLATION & UTILISATION
--------------------------
1. Compilation (devkitARM + libctru : dkp-pacman -S 3ds-dev) :
   cd luma_lan_plugin && make
2. Copiez le plugin sur la carte SD 3DS :
   sd:/luma/plugins/<TitleID>/3diiu_lan_bridge.3gx (ou default.3gx).
3. Dans le menu Rosalina (L + Bas + Select), activez "Enable plugin loader".
4. Sur Wii U, compilez le jeu avec "Multijoueur Local en Réseau" activé,
   puis ouvrez L3 -> Réseau -> Mode réseau (Exp.) -> LAN Local.
5. Votre 3DS apparaît sous [3DS LAN] sur le même routeur Wi-Fi.
