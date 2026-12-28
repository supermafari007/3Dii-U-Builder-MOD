====================================================================
3Dii-U LAN Bridge — Plugin Luma3DS (v1.0.0 · Função Experimental)
Conexão em Rede Local: Nintendo 3DS Real <-> Wii U (3Dii-U Builder MOD)
====================================================================

O QUE É ESTE COMPLEMENTO
------------------------
Permite conectar um Nintendo 3DS real (com Luma3DS) a um ou mais consoles
Wii U rodando jogos compilados com o 3Dii-U Builder MOD v2.3.1+ na mesma
rede Wi-Fi local, sem PC nem servidor externo (protocolo 3DIIU-LAN v1,
porta UDP 24873, sem conflito com Salas Citra).

REQUISITOS
----------
1. Nintendo 3DS / New 3DS / 2DS com Luma3DS (New 3DS/2DS recomendado).
2. Jogo compilado no 3Dii-U Builder MOD v2.3.1+ com a opção
   "Multijogador Local em Rede (Wii U <-> Wii U / 3DS)" ativada.
3. Ambos os consoles na mesma rede Wi-Fi local.

PASSO 1: COMPILAR (devkitARM + libctru: dkp-pacman -S 3ds-dev)
  cd luma_lan_plugin && make

PASSO 2: INSTALAR NO 3DS (LUMA3DS)
1. Copie para sd:/luma/plugins/<TitleID>/3diiu_lan_bridge.3gx (ou default.3gx).
2. Abra o menu Rosalina (L + Baixo + Select) e ative "Enable plugin loader".
3. Salve e abra o jogo no 3DS.

PASSO 3: CONECTAR NO WII U
1. No Wii U, pressione L3 -> Rede -> Modo de rede (Exp.) -> LAN Local.
2. Seu 3DS aparecerá como [3DS LAN]. Entre no modo local do jogo.
