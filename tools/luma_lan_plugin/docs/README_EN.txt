====================================================================
3Dii-U LAN Bridge — Luma3DS Plugin (v1.0.0 · Experimental Feature)
Local Network Play: Real Nintendo 3DS <-> Wii U (3Dii-U Builder MOD)
====================================================================

WHAT IS THIS ADD-ON
-------------------
Connects a real Nintendo 3DS (running Luma3DS) with one or more Wii U
consoles running games built with 3Dii-U Builder MOD v2.3.1+ over your
home Wi-Fi/LAN network—no PC or external room server required.

Uses the shared 3DIIU-LAN v1 protocol on UDP port 24873 (coexists
cleanly with Citra Rooms on UDP 24872 without conflicts).

REQUIREMENTS
------------
1. Nintendo 3DS / New 3DS / 2DS with Luma3DS (New 3DS/2DS recommended
   for extra RAM headroom while soc:u stays active).
2. Wii U running a game built with 3Dii-U Builder MOD v2.3.1+ with
   "Local LAN Multiplayer (Wii U <-> Wii U / 3DS)" enabled.
3. Both consoles connected to the same local Wi-Fi router.

STEP 1: BUILD THE PLUGIN (from included source)
-----------------------------------------------
Requires devkitARM + libctru (dkp-pacman -S 3ds-dev):
  cd luma_lan_plugin
  make

STEP 2: INSTALL ON YOUR NINTENDO 3DS (LUMA3DS)
----------------------------------------------
1. Copy the built plugin to your 3DS SD card:
   sd:/luma/plugins/<Game_TitleID>/3diiu_lan_bridge.3gx
   (or globally as sd:/luma/plugins/default.3gx).
2. On your 3DS, open the Rosalina menu (L + Down + Select).
3. Enable "Enable plugin loader" -> Enabled, then save settings.
4. Launch your 3DS game.

STEP 3: CONNECT WITH YOUR WII U
-------------------------------
1. On Wii U, open the game and press L3 (Left Stick Click).
2. Go to Network -> Network Settings -> Network mode (Exp.) and switch
   to "Local LAN (Wii U <-> Wii U / 3DS)".
3. Your 3DS will appear in Players as [3DS LAN].
4. Create or join a local wireless session in-game.
   (Switch back to Citra Room anytime from L3 -> Network).

Open Source (EUPL-1.2):
https://github.com/supermafari007/3Dii-U-Builder-MOD
