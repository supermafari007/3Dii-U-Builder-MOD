====================================================================
3Dii-U LAN Bridge — Luma3DS プラグイン (v1.0.0 · 実験的機能)
ローカル通信: 実機 Nintendo 3DS <-> Wii U (3Dii-U Builder MOD)
====================================================================

概要
----
Luma3DS導入済みの実機ニンテンドー3DSと、3Dii-U Builder MOD v2.3.1+ で
ビルドしたWii Uゲームを同一Wi-Fiルーター内で直接ローカル通信プレイさせる
ためのプラグインです（3DIIU-LAN v1 / UDP 24873、Citraルームと競合なし）。

ビルド・導入手順
----------------
1. ビルド (devkitARM + libctru: dkp-pacman -S 3ds-dev):
   cd luma_lan_plugin && make
2. 3DSのSDカードへ配置:
   sd:/luma/plugins/<TitleID>/3diiu_lan_bridge.3gx (または default.3gx)
3. Rosalinaメニュー (L + 下 + Select) で「Enable plugin loader」を有効化。
4. Wii U側で「ローカルLANマルチプレイ」を有効にしてビルドし、ゲーム内で
   L3 -> ネットワーク -> 通信モード (実験的) -> ローカルLAN に切替。
5. 同一Wi-Fi内の3DSが [3DS LAN] として認識されます。
