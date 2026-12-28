#include "network_menu.h"
#include "network_menu_model.h"
#include "network_settings.h"
#include "network_keyboard.h"
#include "lan_uds.h"
#include "mod_ui.h"
#include "wiiu.h"
#include "../../third_party/3dsrecomp/runtime/loader.h"
#include "../../third_party/3dsrecomp/runtime/services/services.h"
#include "azl/room_proto.hpp"
#include <vpad/input.h>
#include <mutex>
#include <atomic>
#include <cctype>
#include <functional>
namespace wiiu::network_menu {
namespace {
std::mutex mutex;
std::atomic<bool> shown{false};
enum class Page{Settings,Rooms,Filters,Connected,Members,Chat};
enum class Edit{None,Host,Port,Api,BrowseApi,Username,Token,Nickname,Search,Password,Chat};
Page page=Page::Settings;Edit edit=Edit::None;
network::Room password_room;
network::ListGesture list;
int selected=0,minimum=0,maximum=0,sort=0;
bool only_game=false,hide_full=false,hide_empty=false;
std::string search;
std::string lower(std::string s){for(char &c:s)c=std::tolower(static_cast<unsigned char>(c));return s;}
std::vector<network::Room> filtered(const network::View &v){
    std::vector<network::Room> rooms;
    for(auto r:v.rooms){
        if(only_game&&r.game_id!=g_game.program_id)continue;
        if((hide_empty&&!r.players)||(hide_full&&r.players>=r.capacity)||r.players<unsigned(minimum)||(maximum&&r.players>unsigned(maximum)))continue;
        if(!search.empty()&&lower(r.name+" "+r.game).find(lower(search))==std::string::npos)continue;
        rooms.push_back(std::move(r));
    }
    std::stable_sort(rooms.begin(),rooms.end(),[](const auto&a,const auto&b){
        if(sort==1)return a.players>b.players;
        if(sort==2)return (a.ping_ms<0?999999:a.ping_ms)<(b.ping_ms<0?999999:b.ping_ms);
        return lower(a.name)<lower(b.name);
    });return rooms;
}
void navigate(Page next){page=next;selected=0;list={};}
void request(Edit e,const char *label,const std::string &text,unsigned max,bool secret=false,bool numeric=false){
    if(wiiu::keyboard_open()){network::report("Close the game keyboard before editing network settings.");return;}
    edit=e;network_keyboard::request(label,text,max,secret,numeric);
}
void completed(){
    std::string text;bool accepted=false;
    if(!network_keyboard::take(text,accepted))return;
    Edit which=edit;edit=Edit::None;if(!accepted)return;
    auto c=network::view().config;
    switch(which){
    case Edit::Host:c.host=text;break;
    case Edit::Port:if(!network::port_number(text,c.port)){network::report("Port must be between 1 and 65535.");return;}break;
    case Edit::BrowseApi:
        c.web_api_url=text;
        if(auto error=network::validate(c);!error.empty()){network::report(error);return;}
        network::apply(c);navigate(Page::Rooms);network::browse();return;
    case Edit::Api:c.web_api_url=text;break;
    case Edit::Username:c.web_api_username=text;break;
    case Edit::Token:c.network_token=text;break;
    case Edit::Nickname:
        if(text.empty())text="auto";
        if(text!="auto"&&(text.size()<4||text.size()>20||text.find_first_not_of("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 ._-")!=std::string::npos)){
            network::report("Nickname needs 4-20 letters, numbers, spaces, '.', '_' or '-'. Blank uses your Mii.");return;
        }c.nickname=text;break;
    case Edit::Search:search=text;selected=0;list={};return;
    case Edit::Password:network::join(password_room,text);navigate(Page::Connected);return;
    case Edit::Chat:network::say(text);return;
    default:return;
    }
    network::apply(c);
}
View build(){
    const int li = mod_ui::active_lang(kernel::g_system_language);
    const auto &nt = mod_ui::kNetStrings[li];
    const auto &tr = mod_ui::kStrings[li];
    View out;auto v=network::view(page==Page::Rooms);out.selected=selected;out.scroll=list.offset;out.status=v.status;
    out.hint=nt.hint_default;
    const auto &c=v.config;
    switch(page){
    case Page::Settings:
        out.title=nt.page_settings;
        out.rows={{nt.wireless,c.enabled?tr.on_txt:tr.off_txt},{nt.server_addr,c.host.empty()?nt.not_set:c.host},{nt.server_port,std::to_string(c.port)},
        {nt.connect_srv,nt.connect_hint},{nt.browse_rooms,""},{nt.current_room,network::live().status},
        {nt.nickname,c.nickname.empty()||c.nickname=="auto"||c.nickname=="mii"?nt.use_mii:c.nickname},
        {nt.web_api_url,c.web_api_url.empty()?nt.not_set:c.web_api_url},
        {nt.web_api_user,c.web_api_username},{nt.net_token,c.network_token.empty()?nt.not_set:"********"},{nt.gamepad_chat,c.chat_side=="left"?nt.side_left:c.chat_side=="off"?tr.off_txt:nt.side_right}};
        if (lan_uds::feature_enabled_in_content()) {
            static const char *const kLanRow[8][3] = {
                {"Modo de red (Exp.)", "Sala Citra / Azahar", "LAN Local (Wii U ↔ Wii U / 3DS)"},
                {"Network mode (Exp.)", "Citra / Azahar Room", "Local LAN (Wii U ↔ Wii U / 3DS)"},
                {"Modo de rede (Exp.)", "Sala Citra / Azahar", "LAN Local (Wii U ↔ Wii U / 3DS)"},
                {"Mode réseau (Exp.)", "Salon Citra / Azahar", "LAN Local (Wii U ↔ Wii U / 3DS)"},
                {"Netzwerkmodus (Exp.)", "Citra-/Azahar-Raum", "Lokales LAN (Wii U ↔ Wii U / 3DS)"},
                {"Modalità rete (Exp.)", "Stanza Citra / Azahar", "LAN Locale (Wii U ↔ Wii U / 3DS)"},
                {"Netwerkmodus (Exp.)", "Citra / Azahar-kamer", "Lokaal LAN (Wii U ↔ Wii U / 3DS)"},
                {"通信モード (実験的)", "Citra / Azahar ルーム", "ローカルLAN (Wii U ↔ Wii U / 3DS)"},
            };
            out.rows.push_back({kLanRow[li][0], c.lan_mode ? kLanRow[li][2] : kLanRow[li][1]});
        }
        break;
    case Page::Rooms:{
        auto rooms=filtered(v);out.title=std::string(nt.page_rooms)+" ("+std::to_string(rooms.size())+")";
        out.rows.push_back({nt.filters_row,""});out.rows.push_back({nt.refresh_rooms,""});
        for(const auto&r:rooms){
            std::string value=std::to_string(r.players)+"/"+std::to_string(r.capacity)+(r.password?"  [password]":"");
            if(r.ping_ms>=0)value+="  "+std::to_string(r.ping_ms)+" ms";
            if(r.version!=azl::room::kNetworkVersion)value+="  [incompatible]";
            out.rows.push_back({r.name+(r.game.empty()?"":" - "+r.game),value,r.version==azl::room::kNetworkVersion});
        }out.hint=nt.hint_rooms;break;
    }
    case Page::Filters:
        out.title=nt.page_filters;
        out.rows={{nt.search_row,search},{nt.only_game,only_game?tr.on_txt:tr.off_txt},{nt.hide_full,hide_full?tr.on_txt:tr.off_txt},
        {nt.hide_empty,hide_empty?tr.on_txt:tr.off_txt},{nt.min_players,std::to_string(minimum)},
        {nt.max_players,maximum?std::to_string(maximum):nt.any_txt},{nt.sort_by,sort==1?nt.sort_players:sort==2?nt.sort_ping:nt.sort_name},{nt.reset_filters,""}};break;
    case Page::Connected:{auto live=network::live();out.title=live.name.empty()?nt.page_current:live.name;out.status=live.status;
        out.rows={{nt.players_in_room,std::to_string(live.members.size())},{nt.room_chat,""},{nt.send_msg,""},{nt.disconnect,""}};break;}
    case Page::Members:{auto live=network::live();out.title=std::string(nt.page_players)+" ("+std::to_string(live.members.size())+")";
        for(const auto &s:live.members)out.rows.push_back({s,""});if(out.rows.empty())out.status=nt.not_in_room;break;}
    case Page::Chat:{out.title=nt.page_chat;out.rows.push_back({nt.send_msg,""});for(const auto &s:network::live().chat)out.rows.push_back({s,""});break;}
    }
    return out;
}
void activate(int dir=1,bool ping=false){
    auto v=network::view(page==Page::Rooms);auto c=v.config;
    if(page==Page::Settings){switch(selected){
    case 0:c.enabled=!c.enabled;network::apply(c);break;
    case 1:if(ping){network::Room r;r.host=c.host;r.port=c.port;network::ping(r);}else request(Edit::Host,"Room hostname or IPv4 address",c.host,253);break;
    case 2:request(Edit::Port,"Room UDP port",std::to_string(c.port),5,false,true);break;
    case 3:network::apply(c,true);navigate(Page::Connected);break;
    case 4:
        if(!c.enabled){network::report("Turn wireless communication on first.");break;}
        if(c.web_api_url.empty())request(Edit::BrowseApi,"Public room Web API URL",c.web_api_url,512);
        else {navigate(Page::Rooms);network::browse();}break;
    case 5:navigate(Page::Connected);break;
    case 6:request(Edit::Nickname,"Room nickname (blank uses Mii)",c.nickname=="auto"?"":c.nickname,20);break;
    case 7:request(Edit::Api,"Community Web API URL",c.web_api_url,512);break;
    case 8:request(Edit::Username,"Web API username",c.web_api_username,64);break;
    case 9:request(Edit::Token,"Network token",c.network_token,512,true);break;
    case 10:{
        static const char *const sides[]={"off","left","right"};
        const int current=c.chat_side=="left"?1:c.chat_side=="right"?2:0;
        c.chat_side=sides[(current+(dir<0?2:1))%3];network::apply(c);break;
    }
    case 11:
        if (lan_uds::feature_enabled_in_content()) {
            c.lan_mode = !c.lan_mode;
            if (c.lan_mode) c.enabled = true;
            network::apply(c, c.enabled);
        }
        break;
    }}else if(page==Page::Rooms){
        if(selected==0){navigate(Page::Filters);return;}if(selected==1){
            if(c.web_api_url.empty())request(Edit::BrowseApi,"Public room Web API URL",c.web_api_url,512);
            else network::browse();return;}
        auto rooms=filtered(v);int i=selected-2;if(i<0||i>=int(rooms.size()))return;
        auto r=rooms[i];if(ping){network::ping(r);return;}
        if(r.version!=azl::room::kNetworkVersion){network::report("This room uses an incompatible network protocol.");return;}
        if(r.password){password_room=r;request(Edit::Password,"Room password","",128,true);}else{network::join(r,{});navigate(Page::Connected);}
    }else if(page==Page::Filters){switch(selected){
        case 0:request(Edit::Search,"Search rooms or games",search,128);break;
        case 1:only_game=!only_game;break;case 2:hide_full=!hide_full;break;case 3:hide_empty=!hide_empty;break;
        case 4:minimum=std::clamp(minimum+dir,0,100);if(maximum&&maximum<minimum)maximum=minimum;break;
        case 5:maximum=std::clamp(maximum+dir,0,100);if(maximum&&minimum>maximum)minimum=maximum;break;
        case 6:sort=(sort+3+dir)%3;break;
        case 7:search.clear();minimum=maximum=sort=0;only_game=hide_full=hide_empty=false;break;
    }}else if(page==Page::Connected){
        if(selected==0)navigate(Page::Members);else if(selected==1)navigate(Page::Chat);
        else if(selected==2)request(Edit::Chat,"Send a room chat message","",128);
        else if(selected==3)network::disconnect();
    }else if(page==Page::Chat&&selected==0)request(Edit::Chat,"Send a room chat message","",128);
}
}
void open(){std::lock_guard lock(mutex);shown=true;navigate(Page::Settings);}
void close(){std::lock_guard lock(mutex);shown=false;}
bool active(){return shown.load();}
void buttons(uint32_t pressed){
    if(!shown)return;std::lock_guard lock(mutex);completed();if(network_keyboard::active())return;
    if(pressed&VPAD_BUTTON_B){
        if(page==Page::Settings){shown=false;return;}
        navigate(page==Page::Filters?Page::Rooms:page==Page::Members||page==Page::Chat?Page::Connected:Page::Settings);return;
    }
    auto rows=build().rows;int count=rows.size();if(!count)return;
    selected=std::clamp(selected,0,count-1);
    if(pressed&VPAD_BUTTON_DOWN){selected=std::min(count-1,selected+1);list.reveal(selected,count);}
    if(pressed&VPAD_BUTTON_UP){selected=std::max(0,selected-1);list.reveal(selected,count);}
    if(pressed&VPAD_BUTTON_RIGHT){if(page==Page::Rooms||page==Page::Settings&&selected==1)activate(1,true);else if(page==Page::Filters||page==Page::Settings&&(selected==0||selected==10||selected==11))activate(1);}
    if(pressed&VPAD_BUTTON_LEFT&&(page==Page::Filters||page==Page::Settings&&(selected==0||selected==10||selected==11)))activate(-1);
    if(pressed&VPAD_BUTTON_A)activate();
}
void pointer(bool down,float x,float y,float right_y,float seconds){
    if(!shown)return;std::lock_guard lock(mutex);completed();if(network_keyboard::active())return;
    auto rows=build().rows;auto tap=list.input(down,x,y,right_y,seconds,rows.size());
    if(tap){selected=*tap;activate();}
}
View view(){std::lock_guard lock(mutex);auto out=build();if(!out.rows.empty())selected=std::clamp(selected,0,int(out.rows.size())-1);list.clamp(out.rows.size());out.selected=selected;out.scroll=list.offset;return out;}
}
