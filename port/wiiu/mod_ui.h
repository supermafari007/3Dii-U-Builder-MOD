#pragma once
#include <atomic>
#include <cstdint>

namespace wiiu::mod_ui {

enum class CtrlMode : int {
    GamePad = 0,
    Pro = 1,
    Classic = 2,
    Nunchuk = 3,
    Wiimote = 4,
    GameCube = 5,
    Count = 6
};

// Active controller mode & live connection bitmask (bit i = CtrlMode(i) connected)
inline std::atomic<int> active_ctrl{0};
inline std::atomic<uint32_t> connected_ctrls{1u};  // bit 0 = GamePad
inline std::atomic<uint64_t> running_title_id{0};
inline std::atomic<int> builder_lang{-1};  // -1 = follow console language; 0..7 = Builder UI language from /vol/content/mod_lang.txt

inline void set_builder_lang(const char *code) {
    if (!code || !code[0] || !code[1]) return;
    const char a = (code[0] >= 'A' && code[0] <= 'Z') ? (char)(code[0] + 32) : code[0];
    const char b = (code[1] >= 'A' && code[1] <= 'Z') ? (char)(code[1] + 32) : code[1];
    int idx = -1;
    if (a == 'e' && b == 's') idx = 0;
    else if (a == 'e' && b == 'n') idx = 1;
    else if (a == 'p' && b == 't') idx = 2;
    else if (a == 'f' && b == 'r') idx = 3;
    else if (a == 'd' && b == 'e') idx = 4;
    else if (a == 'i' && b == 't') idx = 5;
    else if (a == 'n' && b == 'l') idx = 6;
    else if (a == 'j' && b == 'a') idx = 7;
    if (idx >= 0) builder_lang.store(idx, std::memory_order_relaxed);
}

// Map 3DS/Wii U console language ID (0=JA,1=EN,2=FR,3=DE,4=IT,5=ES,8=NL,9=PT) -> 0..7 index (fallback EN=1)
inline int lang_index(int console_lang) {
    switch (console_lang) {
    case 0: return 7;  // JA
    case 1: return 1;  // EN
    case 2: return 3;  // FR
    case 3: return 4;  // DE
    case 4: return 5;  // IT
    case 5: return 0;  // ES
    case 8: return 6;  // NL
    case 9: return 2;  // PT
    default: return 1; // EN fallback
    }
}

inline int active_lang(int console_lang) {
    const int b = builder_lang.load(std::memory_order_relaxed);
    return (b >= 0 && b < 8) ? b : lang_index(console_lang);
}

struct Strings {
    const char *menu_title;
    const char *menu_hint_top;
    const char *tabs[4];  // Game, Display, System, Network
    // Tab 0: Game
    const char *back_to_game;
    const char *save_state;
    const char *load_state;
    const char *load_state_empty;
    const char *game_speed;
    const char *restart_game;
    const char *confirm_restart;
    const char *quit_to_wiiu;
    const char *confirm_quit;
    // Tab 1: Display
    const char *tv_display;
    const char *pad_display;
    const char *resolution;
    const char *screen_filter;
    const char *filter_smooth;
    const char *filter_sharp;
    const char *fps_counter;
    const char *frame_limit;
    const char *render_mode;
    const char *on_txt;
    const char *off_txt;
    // Tab 2: System
    const char *volume;
    const char *language;
    const char *backup_sd;
    const char *restore_sd;
    const char *confirm_restore;
    // Tab 3: Network
    const char *open_network;
    // Footer
    const char *foot_close;
    const char *foot_choose;
    const char *foot_tab;
    const char *foot_change;
    // TV/Pad layouts
    const char *tv_layouts[9];
    const char *pad_layouts[10];
    // R3 Controller Switcher
    const char *ctrl_title;
    const char *ctrl_sub;
    const char *ctrl_names[6];
    const char *ctrl_active;
    const char *ctrl_connected;
    const char *ctrl_available;
    const char *ctrl_not_rec;
    const char *ctrl_footer;
    // Keyboard
    const char *kb_title;
    const char *kb_sub;
    const char *kb_prompt;
    const char *kb_space;
    const char *kb_cancel;
    const char *kb_accept;
    const char *kb_accents;
    const char *kb_abc;
    const char *kb_footer;
};

inline const Strings kStrings[8] = {
    // 0: ES (Español)
    {
        "Menú de Ajustes · 3Dii-U Builder MOD",
        "L3 · Menú   |   R3 · Controles",
        {"Juego", "Pantalla", "Sistema", "Red"},
        "Volver al juego", "Guardar estado", "Cargar estado", "Cargar estado (Vacío)",
        "Velocidad del juego", "Reiniciar juego", "Confirmar reinicio", "Salir al Menú Wii U", "Confirmar salida al Menú Wii U",
        "Pantalla TV", "Pantalla GamePad", "Resolución interna", "Filtro de pantalla", "Suave", "Nítido",
        "Contador de FPS", "Límite de FPS", "Modo de renderizado", "Sí", "No",
        "Volumen", "Idioma del juego", "Respaldar partida en SD", "Restaurar respaldo SD", "Confirmar restauración",
        "Abrir Salas / Red Multijugador",
        "Cerrar", "Elegir", "Pestaña", "Cambiar",
        {"Superior", "Lado a lado", "Apiladas", "Superior grande", "Inferior", "Inferior grande", "Superior 16:9", "Libro (Der.)", "Libro (Izq.)"},
        {"Inferior", "Superior", "Apiladas", "Lado a lado", "Superior 16:9", "Inferior 16:9", "Libro (Der.)", "Libro (Izq.)", "Inferior grande", "Superior grande"},
        "Control Activo (R3) · 3Dii-U Builder MOD",
        "Selecciona el mando · Micrófono físico siempre en GamePad",
        {"Wii U GamePad", "Wii U Pro Controller", "Wii Classic Controller / Pro", "Wii Remote + Nunchuk", "Wii Remote (Horizontal)", "Nintendo GameCube (Adaptador USB)"},
        "ACTIVO", "Conectado · Completo", "Disponible vía Wii Remote", "No recomendado en este juego 3D",
        "A · Seleccionar     X · Botones     B / R3 · Cerrar",
        "Teclado · 3Dii-U Builder MOD", "Táctil en GamePad o D-Pad", "Escribe aquí",
        "Espacio", "Cancelar", "Aceptar", "ÁÉ / #+=", "ABC",
        "A · Escribir    B · Borrar    Y · Mayús    X · Espacio    + · Aceptar"
    },
    // 1: EN (English)
    {
        "Settings Menu · 3Dii-U Builder MOD",
        "L3 · Menu   |   R3 · Controllers",
        {"Game", "Display", "System", "Network"},
        "Back to Game", "Save State", "Load State", "Load State (Empty)",
        "Game Speed", "Restart Game", "Confirm Restart", "Return to Wii U Menu", "Confirm Return to Wii U Menu",
        "TV Display", "GamePad Display", "Internal Resolution", "Screen Filter", "Smooth", "Sharp",
        "FPS Counter", "Frame Limit", "Rendering Mode", "On", "Off",
        "Volume", "Game Language", "Back Up Save to SD", "Restore SD Backup", "Confirm Restore",
        "Open Multiplayer / Network Rooms",
        "Close", "Choose", "Tab", "Change",
        {"Top Screen", "Side by Side", "Stacked", "Big Top + Small", "Bottom Screen", "Big Bottom", "Top 16:9", "Book (Right)", "Book (Left)"},
        {"Bottom Screen", "Top Screen", "Stacked", "Side by Side", "Top 16:9", "Bottom 16:9", "Book (Right)", "Book (Left)", "Big Bottom", "Big Top"},
        "Active Controller (R3) · 3Dii-U Builder MOD",
        "Choose active controller · Physical mic always on GamePad",
        {"Wii U GamePad", "Wii U Pro Controller", "Wii Classic Controller / Pro", "Wii Remote + Nunchuk", "Wii Remote (Sideways)", "Nintendo GameCube (USB Adapter)"},
        "ACTIVE", "Connected · Full controls", "Available via Wii Remote", "Not recommended for this 3D game",
        "A · Select     X · Buttons     B / R3 · Close",
        "Keyboard · 3Dii-U Builder MOD", "GamePad Touch or D-Pad", "Enter text",
        "Space", "Cancel", "OK", "Sym / #+=", "ABC",
        "A · Type    B · Delete    Y · Shift    X · Space    + · OK"
    },
    // 2: PT (Português)
    {
        "Menu de Ajustes · 3Dii-U Builder MOD",
        "L3 · Menu   |   R3 · Controles",
        {"Jogo", "Tela", "Sistema", "Rede"},
        "Voltar ao jogo", "Salvar estado", "Carregar estado", "Carregar estado (Vazio)",
        "Velocidade do jogo", "Reiniciar jogo", "Confirmar reinício", "Voltar ao Menu Wii U", "Confirmar saída ao Menu Wii U",
        "Tela da TV", "Tela do GamePad", "Resolução interna", "Filtro de tela", "Suave", "Nítido",
        "Contador de FPS", "Limite de FPS", "Modo de renderização", "Sim", "Não",
        "Volume", "Idioma do jogo", "Backup de save no SD", "Restaurar backup SD", "Confirmar restauração",
        "Abrir Salas / Rede Multiplayer",
        "Fechar", "Escolher", "Aba", "Mudar",
        {"Superior", "Lado a lado", "Empilhadas", "Superior grande", "Inferior", "Inferior grande", "Superior 16:9", "Livro (Dir.)", "Livro (Esq.)"},
        {"Inferior", "Superior", "Empilhadas", "Lado a lado", "Superior 16:9", "Inferior 16:9", "Livro (Dir.)", "Livro (Esq.)", "Inferior grande", "Superior grande"},
        "Controle Ativo (R3) · 3Dii-U Builder MOD",
        "Escolha o controle · Microfone físico sempre no GamePad",
        {"Wii U GamePad", "Wii U Pro Controller", "Wii Classic Controller / Pro", "Wii Remote + Nunchuk", "Wii Remote (Horizontal)", "Nintendo GameCube (Adaptador USB)"},
        "ATIVO", "Conectado · Completo", "Disponível via Wii Remote", "Não recomendado neste jogo 3D",
        "A · Selecionar     X · Botões     B / R3 · Fechar",
        "Teclado · 3Dii-U Builder MOD", "Toque no GamePad ou D-Pad", "Digite aqui",
        "Espaço", "Cancelar", "Confirmar", "ÁÃ / #+=", "ABC",
        "A · Digitar    B · Apagar    Y · Maiús    X · Espaço    + · Confirmar"
    },
    // 3: FR (Français)
    {
        "Menu Paramètres · 3Dii-U Builder MOD",
        "L3 · Menu   |   R3 · Manettes",
        {"Jeu", "Écran", "Système", "Réseau"},
        "Reprendre le jeu", "Sauvegarder l'état", "Charger l'état", "Charger l'état (Vide)",
        "Vitesse du jeu", "Redémarrer le jeu", "Confirmer redémarrage", "Menu Wii U", "Confirmer retour Menu Wii U",
        "Écran TV", "Écran GamePad", "Résolution interne", "Filtre d'écran", "Lisse", "Net",
        "Compteur FPS", "Limite FPS", "Mode de rendu", "Oui", "Non",
        "Volume", "Langue du jeu", "Sauvegarder sur SD", "Restaurer depuis SD", "Confirmer restauration",
        "Ouvrir Salles / Multijoueur",
        "Fermer", "Choisir", "Onglet", "Changer",
        {"Haut", "Côte à côte", "Empilés", "Grand haut", "Bas", "Grand bas", "Haut 16:9", "Livre (Droite)", "Livre (Gauche)"},
        {"Bas", "Haut", "Empilés", "Côte à côte", "Haut 16:9", "Bas 16:9", "Livre (Droite)", "Livre (Gauche)", "Grand bas", "Grand haut"},
        "Manette Active (R3) · 3Dii-U Builder MOD",
        "Choisir la manette · Micro physique toujours sur GamePad",
        {"Wii U GamePad", "Wii U Pro Controller", "Manette Classique / Pro", "Wii Remote + Nunchuk", "Wii Remote (Horizontal)", "Nintendo GameCube (Adaptateur USB)"},
        "ACTIF", "Connectée · Complète", "Disponible via Wii Remote", "Non recommandé pour ce jeu 3D",
        "A · Choisir     X · Boutons     B / R3 · Fermer",
        "Clavier · 3Dii-U Builder MOD", "Tactile GamePad ou Croix", "Saisir le texte",
        "Espace", "Annuler", "Valider", "ÉÈ / #+=", "ABC",
        "A · Écrire    B · Effacer    Y · Maj    X · Espace    + · Valider"
    },
    // 4: DE (Deutsch)
    {
        "Einstellungen · 3Dii-U Builder MOD",
        "L3 · Menü   |   R3 · Controller",
        {"Spiel", "Anzeige", "System", "Netzwerk"},
        "Zurück zum Spiel", "Spielstand speichern", "Spielstand laden", "Spielstand laden (Leer)",
        "Spielgeschwindigkeit", "Spiel neu starten", "Neustart bestätigen", "Zum Wii U-Menü", "Beenden bestätigen",
        "TV-Anzeige", "GamePad-Anzeige", "Interne Auflösung", "Bildschirmfilter", "Weich", "Scharf",
        "FPS-Zähler", "FPS-Limit", "Rendermodus", "Ein", "Aus",
        "Lautstärke", "Spielsprache", "Spielstand auf SD sichern", "SD-Backup wiederherstellen", "Wiederherstellen bestätigen",
        "Multiplayer / Räume öffnen",
        "Schließen", "Wählen", "Reiter", "Ändern",
        {"Oben", "Nebeneinander", "Übereinander", "Groß oben", "Unten", "Groß unten", "Oben 16:9", "Buch (Rechts)", "Buch (Links)"},
        {"Unten", "Oben", "Übereinander", "Nebeneinander", "Oben 16:9", "Unten 16:9", "Buch (Rechts)", "Buch (Links)", "Groß unten", "Groß oben"},
        "Aktiver Controller (R3) · 3Dii-U Builder MOD",
        "Controller wählen · Physikalisches Mikrofon immer am GamePad",
        {"Wii U GamePad", "Wii U Pro Controller", "Wii Classic Controller / Pro", "Wii-Fernbedienung + Nunchuk", "Wii-Fernbedienung (Quer)", "Nintendo GameCube (USB-Adapter)"},
        "AKTIV", "Verbunden · Vollständig", "Über Wii-Fernbedienung", "Für dieses 3D-Spiel nicht empfohlen",
        "A · Auswählen     X · Tasten     B / R3 · Schließen",
        "Tastatur · 3Dii-U Builder MOD", "GamePad-Touch oder Steuerkreuz", "Text eingeben",
        "Leertaste", "Abbrechen", "OK", "ÄÖ / #+=", "ABC",
        "A · Tippen    B · Löschen    Y · Umschalt    X · Leer    + · OK"
    },
    // 5: IT (Italiano)
    {
        "Menu Impostazioni · 3Dii-U Builder MOD",
        "L3 · Menu   |   R3 · Controller",
        {"Gioco", "Schermo", "Sistema", "Rete"},
        "Torna al gioco", "Salva stato", "Carica stato", "Carica stato (Vuoto)",
        "Velocità di gioco", "Riavvia gioco", "Conferma riavvio", "Torna al Menu Wii U", "Conferma uscita al Menu Wii U",
        "Schermo TV", "Schermo GamePad", "Risoluzione interna", "Filtro schermo", "Morbido", "Nitido",
        "Contatore FPS", "Limite FPS", "Modalità rendering", "Sì", "No",
        "Volume", "Lingua del gioco", "Backup salvataggio su SD", "Ripristina backup SD", "Conferma ripristino",
        "Apri Stanze / Multigiocatore",
        "Chiudi", "Scegli", "Scheda", "Cambia",
        {"Superiore", "Affiancati", "Impilati", "Superiore grande", "Inferiore", "Inferiore grande", "Superiore 16:9", "Libro (Destra)", "Libro (Sinistra)"},
        {"Inferiore", "Superiore", "Impilati", "Affiancati", "Superiore 16:9", "Inferiore 16:9", "Libro (Destra)", "Libro (Sinistra)", "Inferiore grande", "Superiore grande"},
        "Controller Attivo (R3) · 3Dii-U Builder MOD",
        "Scegli controller · Microfono fisico sempre sul GamePad",
        {"Wii U GamePad", "Wii U Pro Controller", "Wii Classic Controller / Pro", "Telecomando Wii + Nunchuk", "Telecomando Wii (Orizz.)", "Nintendo GameCube (Adattatore USB)"},
        "ATTIVO", "Connesso · Completo", "Disponibile via Telecomando Wii", "Non consigliato per questo gioco 3D",
        "A · Seleziona     X · Tasti     B / R3 · Chiudi",
        "Tastiera · 3Dii-U Builder MOD", "Touch GamePad o D-Pad", "Inserisci testo",
        "Spazio", "Annulla", "Conferma", "ÀÈ / #+=", "ABC",
        "A · Scrivi    B · Cancella    Y · Maiusc    X · Spazio    + · OK"
    },
    // 6: NL (Nederlands)
    {
        "Instellingen · 3Dii-U Builder MOD",
        "L3 · Menu   |   R3 · Controllers",
        {"Spel", "Scherm", "Systeem", "Netwerk"},
        "Terug naar spel", "Status opslaan", "Status laden", "Status laden (Leeg)",
        "Spelsnelheid", "Spel herstarten", "Herstart bevestigen", "Naar Wii U-menu", "Afsluiten bevestigen",
        "TV-scherm", "GamePad-scherm", "Interne resolutie", "Schermfilter", "Zacht", "Scherp",
        "FPS-teller", "FPS-limiet", "Rendermodus", "Aan", "Uit",
        "Volume", "Speltaal", "Save back-up naar SD", "SD back-up herstellen", "Herstel bevestigen",
        "Open Multiplayer / Kamers",
        "Sluiten", "Kiezen", "Tab", "Wijzigen",
        {"Boven", "Naast elkaar", "Onder elkaar", "Groot boven", "Onder", "Groot onder", "Boven 16:9", "Boek (Rechts)", "Boek (Links)"},
        {"Onder", "Boven", "Onder elkaar", "Naast elkaar", "Boven 16:9", "Onder 16:9", "Boek (Rechts)", "Boek (Links)", "Groot onder", "Groot boven"},
        "Actieve Controller (R3) · 3Dii-U Builder MOD",
        "Kies controller · Fysieke microfoon altijd op GamePad",
        {"Wii U GamePad", "Wii U Pro Controller", "Wii Classic Controller / Pro", "Wii-afstandsbediening + Nunchuk", "Wii-afstandsbediening (Kantel)", "Nintendo GameCube (USB-adapter)"},
        "ACTIEF", "Verbonden · Volledig", "Beschikbaar via Wii Remote", "Niet aanbevolen voor dit 3D-spel",
        "A · Kiezen     X · Knoppen     B / R3 · Sluiten",
        "Toetsenbord · 3Dii-U Builder MOD", "GamePad-touch of D-Pad", "Voer tekst in",
        "Spatie", "Annuleren", "OK", "ÉË / #+=", "ABC",
        "A · Typen    B · Wissen    Y · Shift    X · Spatie    + · OK"
    },
    // 7: JA (English/Romaji-safe labels + clean Japanese via ui_font::prepare)
    {
        "Settings Menu · 3Dii-U Builder MOD",
        "L3 · Menu   |   R3 · Controller",
        {"Game", "Display", "System", "Network"},
        "Back to Game", "Save State", "Load State", "Load State (Empty)",
        "Game Speed", "Restart Game", "Confirm Restart", "Return to Wii U Menu", "Confirm Return to Wii U Menu",
        "TV Display", "GamePad Display", "Internal Resolution", "Screen Filter", "Smooth", "Sharp",
        "FPS Counter", "Frame Limit", "Rendering Mode", "On", "Off",
        "Volume", "Game Language", "Back Up Save to SD", "Restore SD Backup", "Confirm Restore",
        "Open Multiplayer / Network Rooms",
        "Close", "Choose", "Tab", "Change",
        {"Top Screen", "Side by Side", "Stacked", "Big Top + Small", "Bottom Screen", "Big Bottom", "Top 16:9", "Book (Right)", "Book (Left)"},
        {"Bottom Screen", "Top Screen", "Stacked", "Side by Side", "Top 16:9", "Bottom 16:9", "Book (Right)", "Book (Left)", "Big Bottom", "Big Top"},
        "Active Controller (R3) · 3Dii-U Builder MOD",
        "Choose controller · Physical mic always on GamePad",
        {"Wii U GamePad", "Wii U Pro Controller", "Wii Classic Controller / Pro", "Wii Remote + Nunchuk", "Wii Remote (Sideways)", "Nintendo GameCube (USB Adapter)"},
        "ACTIVE", "Connected · Full controls", "Available via Wii Remote", "Not recommended for this 3D game",
        "A · Select     X · Buttons     B / R3 · Close",
        "Keyboard · 3Dii-U Builder MOD", "GamePad Touch or D-Pad", "Enter text",
        "Space", "Cancel", "OK", "Sym / #+=", "ABC",
        "A · Type    B · Delete    Y · Shift    X · Space    + · OK"
    },
};

// Per-controller button remapping strings (8 languages)
struct RemapStrings {
    const char *title_prefix;
    const char *sub;
    const char *none_txt;
    const char *footer;
};

inline const RemapStrings kRemapStrings[8] = {
    {"Botones · ", "Asigna qué botón de 3DS activa cada botón físico (por juego)", "Ninguno", "A / < > · Cambiar    Y · Restablecer    B · Guardar y volver"},
    {"Buttons · ", "Choose which 3DS button each physical button triggers (per game)", "Off", "A / < > · Change    Y · Reset Defaults    B · Save & Back"},
    {"Botões · ", "Escolha qual botão do 3DS cada botão físico ativa (por jogo)", "Nenhum", "A / < > · Mudar    Y · Padrão    B · Salvar e voltar"},
    {"Boutons · ", "Choisissez le bouton 3DS associé à chaque touche (par jeu)", "Aucun", "A / < > · Changer    Y · Réinitialiser    B · Retour"},
    {"Tasten · ", "Wähle für jede Taste die 3DS-Funktion (pro Spiel gespeichert)", "Aus", "A / < > · Ändern    Y · Standard    B · Speichern & Zurück"},
    {"Tasti · ", "Scegli quale tasto 3DS attiva ogni pulsante fisico (per gioco)", "Nessuno", "A / < > · Cambia    Y · Ripristina    B · Salva e torna"},
    {"Knoppen · ", "Kies welke 3DS-knop elke fysieke knop activeert (per spel)", "Uit", "A / < > · Wijzig    Y · Standaard    B · Opslaan & Terug"},
    {"Buttons · ", "Choose which 3DS button each physical button triggers (per game)", "Off", "A / < > · Change    Y · Reset Defaults    B · Save & Back"},
};

// Keyboard 11-column x 4-row layouts per language: [page: 0=lower, 1=upper, 2=accents/symbols][row 0..3][col 0..10]
// Special tokens: "\x01" = DEL, "\x02" = OK, "\x03" = SHIFT/MAY
struct KbLayout {
    const char *keys[3][4][11];
};

inline const KbLayout kKbLayouts[8] = {
    // 0: ES (QWERTY + Ñ + Spanish accents)
    {{
        {
            {"1","2","3","4","5","6","7","8","9","0","-"},
            {"q","w","e","r","t","y","u","i","o","p","\x01"},
            {"a","s","d","f","g","h","j","k","l","\xC3\xB1","\x02"},
            {"\x03","z","x","c","v","b","n","m",",",".","?"}
        },
        {
            {"1","2","3","4","5","6","7","8","9","0","_"},
            {"Q","W","E","R","T","Y","U","I","O","P","\x01"},
            {"A","S","D","F","G","H","J","K","L","\xC3\x91","\x02"},
            {"\x03","Z","X","C","V","B","N","M",";",":","!"}
        },
        {
            {"\xC3\xA1","\xC3\xA9","\xC3\xAD","\xC3\xB3","\xC3\xBA","\xC3\xBC","\xC3\xB1","\xC2\xBF","\xC2\xA1","@","#"},
            {"\xC3\x81","\xC3\x89","\xC3\x8D","\xC3\x93","\xC3\x9A","\xC3\x9C","\xC3\x91","(",")","/","\x01"},
            {"+","=","*","&","$","%","'","\"","[","]","\x02"},
            {"\x03","<",">","{","}","~","^","\\","_","-","!"}
        }
    }},
    // 1: EN (QWERTY)
    {{
        {
            {"1","2","3","4","5","6","7","8","9","0","-"},
            {"q","w","e","r","t","y","u","i","o","p","\x01"},
            {"a","s","d","f","g","h","j","k","l","'","\x02"},
            {"\x03","z","x","c","v","b","n","m",",",".","?"}
        },
        {
            {"1","2","3","4","5","6","7","8","9","0","_"},
            {"Q","W","E","R","T","Y","U","I","O","P","\x01"},
            {"A","S","D","F","G","H","J","K","L","\"","\x02"},
            {"\x03","Z","X","C","V","B","N","M",";",":","!"}
        },
        {
            {"!","@","#","$","%","^","&","*","(",")","_"},
            {"+","=","-","/","\\","|","~","`","[","]","\x01"},
            {"{","}","<",">",":",";","'","\"","?",",","\x02"},
            {"\x03",".","!","@","#","$","%","&","*","-","+"}
        }
    }},
    // 2: PT (QWERTY + Ç + Portuguese accents)
    {{
        {
            {"1","2","3","4","5","6","7","8","9","0","-"},
            {"q","w","e","r","t","y","u","i","o","p","\x01"},
            {"a","s","d","f","g","h","j","k","l","\xC3\xA7","\x02"},
            {"\x03","z","x","c","v","b","n","m",",",".","?"}
        },
        {
            {"1","2","3","4","5","6","7","8","9","0","_"},
            {"Q","W","E","R","T","Y","U","I","O","P","\x01"},
            {"A","S","D","F","G","H","J","K","L","\xC3\x87","\x02"},
            {"\x03","Z","X","C","V","B","N","M",";",":","!"}
        },
        {
            {"\xC3\xA1","\xC3\xA0","\xC3\xA2","\xC3\xA3","\xC3\xA9","\xC3\xAA","\xC3\xAD","\xC3\xB3","\xC3\xB4","\xC3\xB5","\xC3\xBA"},
            {"\xC3\x81","\xC3\x80","\xC3\x82","\xC3\x83","\xC3\x89","\xC3\x8A","\xC3\x8D","\xC3\x93","\xC3\x94","\xC3\x95","\x01"},
            {"\xC3\x9A","\xC3\xA7","\xC3\x87","@","#","$","%","&","(",")","\x02"},
            {"\x03","+","=","*","/","'","\"","[","]","-","!"}
        }
    }},
    // 3: FR (AZERTY + French accents)
    {{
        {
            {"1","2","3","4","5","6","7","8","9","0","-"},
            {"a","z","e","r","t","y","u","i","o","p","\x01"},
            {"q","s","d","f","g","h","j","k","l","m","\x02"},
            {"\x03","w","x","c","v","b","n",",",".","'","?"}
        },
        {
            {"1","2","3","4","5","6","7","8","9","0","_"},
            {"A","Z","E","R","T","Y","U","I","O","P","\x01"},
            {"Q","S","D","F","G","H","J","K","L","M","\x02"},
            {"\x03","W","X","C","V","B","N",";",":","\"","!"}
        },
        {
            {"\xC3\xA9","\xC3\xA8","\xC3\xAA","\xC3\xAB","\xC3\xA0","\xC3\xA2","\xC3\xA7","\xC3\xB9","\xC3\xBB","\xC3\xB4","\xC3\xAE"},
            {"\xC3\x89","\xC3\x88","\xC3\x8A","\xC3\x80","\xC3\x87","\xC3\x99","\xC3\x94","(",")","/","\x01"},
            {"+","=","*","&","@","#","$","%","[","]","\x02"},
            {"\x03","<",">","{","}","'","\"","_","-",".","!"}
        }
    }},
    // 4: DE (QWERTZ + German umlauts & ß)
    {{
        {
            {"1","2","3","4","5","6","7","8","9","0","\xC3\x9F"},
            {"q","w","e","r","t","z","u","i","o","p","\x01"},
            {"a","s","d","f","g","h","j","k","l","\xC3\xB6","\x02"},
            {"\x03","y","x","c","v","b","n","m","\xC3\xA4","\xC3\xBC","?"}
        },
        {
            {"1","2","3","4","5","6","7","8","9","0","-"},
            {"Q","W","E","R","T","Z","U","I","O","P","\x01"},
            {"A","S","D","F","G","H","J","K","L","\xC3\x96","\x02"},
            {"\x03","Y","X","C","V","B","N","M","\xC3\x84","\xC3\x9C","!"}
        },
        {
            {"\xC3\xA4","\xC3\xB6","\xC3\xBC","\xC3\x84","\xC3\x96","\xC3\x9C","\xC3\x9F","@","#","$","%"},
            {"+","=","-","*","/","&","(",")","[","]","\x01"},
            {",",".",";",":","'","\"","<",">","{","}","\x02"},
            {"\x03","_","~","^","\\","|","!","?","-","+","="}
        }
    }},
    // 5: IT (QWERTY + Italian accents)
    {{
        {
            {"1","2","3","4","5","6","7","8","9","0","-"},
            {"q","w","e","r","t","y","u","i","o","p","\x01"},
            {"a","s","d","f","g","h","j","k","l","'","\x02"},
            {"\x03","z","x","c","v","b","n","m",",",".","?"}
        },
        {
            {"1","2","3","4","5","6","7","8","9","0","_"},
            {"Q","W","E","R","T","Y","U","I","O","P","\x01"},
            {"A","S","D","F","G","H","J","K","L","\"","\x02"},
            {"\x03","Z","X","C","V","B","N","M",";",":","!"}
        },
        {
            {"\xC3\xA0","\xC3\xA8","\xC3\xA9","\xC3\xAC","\xC3\xB2","\xC3\xB9","\xC3\x80","\xC3\x88","\xC3\x89","@","#"},
            {"+","=","-","*","/","&","$","%","(",")","\x01"},
            {"[","]","{","}","<",">","'","\"",";",":","\x02"},
            {"\x03","_","~","^","\\","|","!","?",",",".","-"}
        }
    }},
    // 6: NL (QWERTY + Dutch accents)
    {{
        {
            {"1","2","3","4","5","6","7","8","9","0","-"},
            {"q","w","e","r","t","y","u","i","o","p","\x01"},
            {"a","s","d","f","g","h","j","k","l","'","\x02"},
            {"\x03","z","x","c","v","b","n","m",",",".","?"}
        },
        {
            {"1","2","3","4","5","6","7","8","9","0","_"},
            {"Q","W","E","R","T","Y","U","I","O","P","\x01"},
            {"A","S","D","F","G","H","J","K","L","\"","\x02"},
            {"\x03","Z","X","C","V","B","N","M",";",":","!"}
        },
        {
            {"\xC3\xA9","\xC3\xA8","\xC3\xAB","\xC3\xAF","\xC3\xB6","\xC3\xBC","\xC3\xA1","\xC3\xB3","@","#","$"},
            {"+","=","-","*","/","&","%","(",")","[","\x01"},
            {"]","{","}","<",">","'","\"",";",":","_","\x02"},
            {"\x03","~","^","\\","|","!","?",",",".","-","+"}
        }
    }},
    // 7: JA (QWERTY English/Romaji)
    {{
        {
            {"1","2","3","4","5","6","7","8","9","0","-"},
            {"q","w","e","r","t","y","u","i","o","p","\x01"},
            {"a","s","d","f","g","h","j","k","l","'","\x02"},
            {"\x03","z","x","c","v","b","n","m",",",".","?"}
        },
        {
            {"1","2","3","4","5","6","7","8","9","0","_"},
            {"Q","W","E","R","T","Y","U","I","O","P","\x01"},
            {"A","S","D","F","G","H","J","K","L","\"","\x02"},
            {"\x03","Z","X","C","V","B","N","M",";",":","!"}
        },
        {
            {"!","@","#","$","%","^","&","*","(",")","_"},
            {"+","=","-","/","\\","|","~","`","[","]","\x01"},
            {"{","}","<",">",":",";","'","\"","?",",","\x02"},
            {"\x03",".","!","@","#","$","%","&","*","-","+"}
        }
    }},
};

struct NetStrings {
    const char *header_title;
    const char *page_settings;
    const char *page_rooms;
    const char *page_filters;
    const char *page_current;
    const char *page_players;
    const char *page_chat;
    // Settings rows
    const char *wireless;
    const char *server_addr;
    const char *server_port;
    const char *connect_srv;
    const char *connect_hint;
    const char *browse_rooms;
    const char *current_room;
    const char *nickname;
    const char *use_mii;
    const char *web_api_url;
    const char *web_api_user;
    const char *net_token;
    const char *gamepad_chat;
    const char *not_set;
    const char *side_left;
    const char *side_right;
    // Rooms / Filters / Connected / Chat
    const char *filters_row;
    const char *refresh_rooms;
    const char *search_row;
    const char *only_game;
    const char *hide_full;
    const char *hide_empty;
    const char *min_players;
    const char *max_players;
    const char *any_txt;
    const char *sort_by;
    const char *sort_name;
    const char *sort_players;
    const char *sort_ping;
    const char *reset_filters;
    const char *players_in_room;
    const char *room_chat;
    const char *send_msg;
    const char *disconnect;
    const char *not_in_room;
    const char *hint_default;
    const char *hint_rooms;
    const char *footer;
};

inline const NetStrings kNetStrings[8] = {
    // 0: ES
    {
        "Red y Multijugador · 3Dii-U Builder MOD",
        "Ajustes de red", "Salas públicas", "Filtros de salas", "Sala actual", "Jugadores", "Chat de sala",
        "Comunicación inalámbrica", "Dirección del servidor", "Puerto del servidor", "Conectar al servidor", "A: unir / reconectar",
        "Explorar salas públicas", "Sala actual / jugadores / chat", "Apodo en sala", "Usar Mii activo",
        "URL de Web API", "Usuario de Web API", "Token de red", "Chat en GamePad",
        "Sin configurar", "Izquierda", "Derecha",
        "Filtros / buscar / ordenar", "Actualizar lista de salas", "Buscar", "Solo este juego",
        "Ocultar salas llenas", "Ocultar salas vacías", "Mínimo de jugadores", "Máximo de jugadores", "Cualquiera",
        "Ordenar por", "Nombre", "Más jugadores", "Ping medido", "Restablecer filtros",
        "Jugadores en la sala", "Chat de la sala", "Enviar mensaje al chat", "Desconectar de la sala",
        "No estás en ninguna sala.",
        "A · Elegir   |   B · Volver   |   Stick Der. / Táctil · Desplazar",
        "A · Unirse   |   Derecha · Ping   |   B · Volver   |   Táctil · Desplazar",
        "B · Volver     A · Elegir     Stick Der. / Táctil · Desplazar"
    },
    // 1: EN
    {
        "Network & Multiplayer · 3Dii-U Builder MOD",
        "Network Settings", "Public Rooms", "Room Filters", "Current Room", "Players", "Room Chat",
        "Wireless communication", "Server address", "Server port", "Connect to server", "A: join / reconnect",
        "Browse public rooms", "Current room / players / chat", "Room nickname", "Use active Mii",
        "Network Web API URL", "Web API username", "Network token", "GamePad chat",
        "Not set", "Left", "Right",
        "Filters / search / sort", "Refresh room list", "Search", "Only this game",
        "Hide full rooms", "Hide empty rooms", "Minimum players", "Maximum players", "Any",
        "Sort by", "Room name", "Most players", "Measured ping", "Reset filters",
        "Players in room", "Room chat", "Send chat message", "Disconnect from room",
        "You are not in a room.",
        "A · Choose   |   B · Back   |   Right Stick / Touch · Scroll",
        "A · Join   |   Right · Ping   |   B · Back   |   Touch · Scroll",
        "B · Back     A · Choose     Right Stick / Touch · Scroll"
    },
    // 2: PT
    {
        "Rede e Multiplayer · 3Dii-U Builder MOD",
        "Ajustes de rede", "Salas públicas", "Filtros de salas", "Sala atual", "Jogadores", "Chat da sala",
        "Comunicação sem fio", "Endereço do servidor", "Porta do servidor", "Conectar ao servidor", "A: entrar / reconectar",
        "Explorar salas públicas", "Sala atual / jogadores / chat", "Apelido na sala", "Usar Mii ativo",
        "URL da Web API", "Usuário da Web API", "Token de rede", "Chat no GamePad",
        "Não definido", "Esquerda", "Direita",
        "Filtros / buscar / ordenar", "Atualizar lista de salas", "Buscar", "Apenas este jogo",
        "Ocultar salas cheias", "Ocultar salas vazias", "Mínimo de jogadores", "Máximo de jogadores", "Qualquer",
        "Ordenar por", "Nome", "Mais jogadores", "Ping medido", "Redefinir filtros",
        "Jogadores na sala", "Chat da sala", "Enviar mensagem", "Desconectar da sala",
        "Você não está em nenhuma sala.",
        "A · Escolher   |   B · Voltar   |   Analógico Dir. / Toque · Rolar",
        "A · Entrar   |   Direita · Ping   |   B · Voltar   |   Toque · Rolar",
        "B · Voltar     A · Escolher     Analógico Dir. / Toque · Rolar"
    },
    // 3: FR
    {
        "Réseau et Multijoueur · 3Dii-U Builder MOD",
        "Paramètres réseau", "Salles publiques", "Filtres des salles", "Salle actuelle", "Joueurs", "Chat de salle",
        "Communication sans fil", "Adresse du serveur", "Port du serveur", "Se connecter au serveur", "A : rejoindre / reconnecter",
        "Parcourir les salles", "Salle / joueurs / chat", "Pseudo en salle", "Utiliser le Mii actif",
        "URL Web API réseau", "Utilisateur Web API", "Jeton réseau", "Chat GamePad",
        "Non défini", "Gauche", "Droite",
        "Filtres / recherche / tri", "Actualiser la liste", "Rechercher", "Ce jeu uniquement",
        "Masquer salles pleines", "Masquer salles vides", "Joueurs minimum", "Joueurs maximum", "Tous",
        "Trier par", "Nom", "Plus de joueurs", "Ping mesuré", "Réinitialiser filtres",
        "Joueurs dans la salle", "Chat de la salle", "Envoyer un message", "Quitter la salle",
        "Vous n'êtes dans aucune salle.",
        "A · Choisir   |   B · Retour   |   Stick droit / Tactile · Défiler",
        "A · Rejoindre   |   Droite · Ping   |   B · Retour   |   Tactile · Défiler",
        "B · Retour     A · Choisir     Stick droit / Tactile · Défiler"
    },
    // 4: DE
    {
        "Netzwerk & Multiplayer · 3Dii-U Builder MOD",
        "Netzwerkeinstellungen", "Öffentliche Räume", "Raumfilter", "Aktueller Raum", "Spieler", "Raum-Chat",
        "Drahtlose Kommunikation", "Serveradresse", "Serverport", "Mit Server verbinden", "A: verbinden",
        "Öffentliche Räume suchen", "Aktueller Raum / Spieler / Chat", "Raum-Spitzname", "Aktives Mii nutzen",
        "Netzwerk Web-API-URL", "Web-API-Benutzername", "Netzwerk-Token", "GamePad-Chat",
        "Nicht festgelegt", "Links", "Rechts",
        "Filter / Suche / Sortierung", "Raumliste aktualisieren", "Suchen", "Nur dieses Spiel",
        "Volle Räume ausblenden", "Leere Räume ausblenden", "Min. Spieler", "Max. Spieler", "Beliebig",
        "Sortieren nach", "Raumname", "Meiste Spieler", "Ping", "Filter zurücksetzen",
        "Spieler im Raum", "Raum-Chat", "Nachricht senden", "Raum verlassen",
        "Du bist in keinem Raum.",
        "A · Wählen   |   B · Zurück   |   Rechter Stick / Touch · Scrollen",
        "A · Beitreten   |   Rechts · Ping   |   B · Zurück   |   Touch · Scrollen",
        "B · Zurück     A · Wählen     Rechter Stick / Touch · Scrollen"
    },
    // 5: IT
    {
        "Rete e Multigiocatore · 3Dii-U Builder MOD",
        "Impostazioni rete", "Stanze pubbliche", "Filtri stanze", "Stanza attuale", "Giocatori", "Chat stanza",
        "Comunicazione wireless", "Indirizzo server", "Porta server", "Connetti al server", "A: entra / riconnetti",
        "Esplora stanze pubbliche", "Stanza / giocatori / chat", "Nickname stanza", "Usa Mii attivo",
        "URL Web API rete", "Utente Web API", "Token di rete", "Chat su GamePad",
        "Non impostato", "Sinistra", "Destra",
        "Filtri / cerca / ordina", "Aggiorna lista stanze", "Cerca", "Solo questo gioco",
        "Nascondi stanze piene", "Nascondi stanze vuote", "Minimo giocatori", "Massimo giocatori", "Qualsiasi",
        "Ordina per", "Nome stanza", "Più giocatori", "Ping", "Ripristina filtri",
        "Giocatori nella stanza", "Chat della stanza", "Invia messaggio", "Disconnetti dalla stanza",
        "Non sei in nessuna stanza.",
        "A · Scegli   |   B · Indietro   |   Stick Dx / Touch · Scorri",
        "A · Entra   |   Destra · Ping   |   B · Indietro   |   Touch · Scorri",
        "B · Indietro     A · Scegli     Stick Dx / Touch · Scorri"
    },
    // 6: NL
    {
        "Netwerk & Multiplayer · 3Dii-U Builder MOD",
        "Netwerkinstellingen", "Openbare kamers", "Kamerfilters", "Huidige kamer", "Spelers", "Kamerchat",
        "Draadloze communicatie", "Serveradres", "Serverpoort", "Verbinden met server", "A: verbinden",
        "Openbare kamers bekijken", "Huidige kamer / spelers / chat", "Kamer-bijnaam", "Actieve Mii gebruiken",
        "Netwerk Web API URL", "Web API gebruikersnaam", "Netwerktoken", "GamePad-chat",
        "Niet ingesteld", "Links", "Rechts",
        "Filters / zoeken / sorteren", "Kamerlijst vernieuwen", "Zoeken", "Alleen dit spel",
        "Volle kamers verbergen", "Lege kamers verbergen", "Min. spelers", "Max. spelers", "Alle",
        "Sorteren op", "Kamernaam", "Meeste spelers", "Ping", "Filters resetten",
        "Spelers in kamer", "Kamerchat", "Bericht versturen", "Kamer verlaten",
        "Je zit niet in een kamer.",
        "A · Kiezen   |   B · Terug   |   Rechter Stick / Touch · Scrollen",
        "A · Deelnemen   |   Rechts · Ping   |   B · Terug   |   Touch · Scrollen",
        "B · Terug     A · Kiezen     Rechter Stick / Touch · Scrollen"
    },
    // 7: JA (clean ASCII/English fallback)
    {
        "Network & Multiplayer · 3Dii-U Builder MOD",
        "Network Settings", "Public Rooms", "Room Filters", "Current Room", "Players", "Room Chat",
        "Wireless communication", "Server address", "Server port", "Connect to server", "A: join / reconnect",
        "Browse public rooms", "Current room / players / chat", "Room nickname", "Use active Mii",
        "Network Web API URL", "Web API username", "Network token", "GamePad chat",
        "Not set", "Left", "Right",
        "Filters / search / sort", "Refresh room list", "Search", "Only this game",
        "Hide full rooms", "Hide empty rooms", "Minimum players", "Maximum players", "Any",
        "Sort by", "Room name", "Most players", "Measured ping", "Reset filters",
        "Players in room", "Room chat", "Send chat message", "Disconnect from room",
        "You are not in a room.",
        "A · Choose   |   B · Back   |   Right Stick / Touch · Scroll",
        "A · Join   |   Right · Ping   |   B · Back   |   Touch · Scroll",
        "B · Back     A · Choose     Right Stick / Touch · Scroll"
    },
};

struct MiiStrings {
    const char *default_title;
    const char *unnamed_mii;
    const char *page_fmt;
    const char *sort_txt;
    const char *reset_txt;
    const char *back_txt;
    const char *choose_txt;
};

inline const MiiStrings kMiiStrings[8] = {
    // 0: ES
    {"Selector de Mii · 3Dii-U Builder MOD", "Mii sin nombre", "Página %d / %d", "Ordenar", "Normal", "Volver", "Elegir"},
    // 1: EN
    {"Mii Selector · 3Dii-U Builder MOD", "Unnamed Mii", "Page %d / %d", "Sort", "Reset", "Back", "Choose"},
    // 2: PT
    {"Seletor de Mii · 3Dii-U Builder MOD", "Mii sem nome", "Página %d / %d", "Ordenar", "Normal", "Voltar", "Escolher"},
    // 3: FR
    {"Sélecteur Mii · 3Dii-U Builder MOD", "Mii sans nom", "Page %d / %d", "Trier", "Normal", "Retour", "Choisir"},
    // 4: DE
    {"Mii-Auswahl · 3Dii-U Builder MOD", "Unbenannter Mii", "Seite %d / %d", "Sortieren", "Normal", "Zurück", "Wählen"},
    // 5: IT
    {"Selettore Mii · 3Dii-U Builder MOD", "Mii senza nome", "Pagina %d / %d", "Ordina", "Normale", "Indietro", "Scegli"},
    // 6: NL
    {"Mii-kiezer · 3Dii-U Builder MOD", "Naamloze Mii", "Pagina %d / %d", "Sorteren", "Normaal", "Terug", "Kiezen"},
    // 7: JA (clean Latin fallback)
    {"Mii Selector · 3Dii-U Builder MOD", "Unnamed Mii", "Page %d / %d", "Sort", "Reset", "Back", "Choose"},
};

inline bool is_oot3d(uint64_t tid) {
    return tid == 0x0004000000033500ULL || tid == 0x0004000000033600ULL || tid == 0x0004000000033400ULL;
}

// Games where horizontal Wii Remote (2D/simple controls) is comfortable & viable
inline bool wiimote_sideways_viable(uint64_t tid) {
    switch (tid) {
    case 0x000400000007AE00ULL: case 0x000400000007AF00ULL: case 0x000400000007AD00ULL: // NSMB2
    case 0x0004000000030800ULL: case 0x0004000000030700ULL: case 0x0004000000030600ULL: // Mario Kart 7
    case 0x0004000000154500ULL: // BOXBOY!
    case 0x00040000001A4100ULL: // Poochy & Yoshi's Woolly World
    case 0x00040000000EC300ULL: case 0x00040000000EC400ULL: case 0x00040000000EC200ULL: // ALBW
        return true;
    default:
        return false;
    }
}

}  // namespace wiiu::mod_ui
