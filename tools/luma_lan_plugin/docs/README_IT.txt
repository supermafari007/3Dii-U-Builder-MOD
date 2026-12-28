====================================================================
3Dii-U LAN Bridge — Plugin Luma3DS (v1.0.0 · Funzione Sperimentale)
Rete Locale: Nintendo 3DS reale <-> Wii U (3Dii-U Builder MOD)
====================================================================

DESCRIZIONE
-----------
Collega una Nintendo 3DS reale (con Luma3DS) a una o più console Wii U
con giochi compilati in 3Dii-U Builder MOD v2.3.1+ sulla stessa rete
Wi-Fi domestica, senza PC né server esterni (protocollo 3DIIU-LAN v1,
UDP 24873, senza conflitti con le Stanze Citra).

INSTALLAZIONE E USO
-------------------
1. Compilazione (devkitARM + libctru: dkp-pacman -S 3ds-dev):
   cd luma_lan_plugin && make
2. Copia su SD della 3DS:
   sd:/luma/plugins/<TitleID>/3diiu_lan_bridge.3gx (o default.3gx).
3. Nel menu Rosalina (L + Giù + Select) attiva "Enable plugin loader".
4. Su Wii U compila il gioco con "Multigiocatore Locale in Rete" attivo,
   poi premi L3 -> Rete -> Modalità rete (Exp.) -> LAN Locale.
5. La 3DS apparirà come [3DS LAN] sulla stessa rete Wi-Fi.
