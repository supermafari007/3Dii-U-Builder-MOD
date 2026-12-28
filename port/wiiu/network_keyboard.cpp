#include "network_keyboard.h"
#include "wiiu.h"
#include "rt.h"
#include "swkbd.h"
#include <mutex>
#include <optional>
#include <algorithm>
namespace wiiu::network_keyboard {
namespace {
std::mutex mutex;
bool requested,opened,fallback,finished,ok;
std::string heading,text,original;
unsigned maximum=128;
bool password,numpad;
std::optional<swkbd::Request> guest_request;
VPADStatus pad{};
}
static bool queue(const std::string &title,const std::string &value,unsigned length,bool hidden,bool digits,
                  const swkbd::Request *guest) {
    std::lock_guard lock(mutex);if(requested||opened||finished)return false;
    heading=title;original=value;maximum=std::min(512u,length);password=hidden;numpad=digits;
    if(guest)guest_request=*guest;
    else guest_request.reset();
    requested=true;fallback=false;ok=false;pad={};
    return true;
}
void request(const std::string &title,const std::string &value,unsigned length,bool hidden,bool digits) {
    queue(title,value,length,hidden,digits,nullptr);
}
bool request(const swkbd::Request &guest) {
    return queue(guest.hint,guest.initial,guest.max_len>0?guest.max_len:63,guest.password,guest.numpad,&guest);
}
void input(const VPADStatus &p){std::lock_guard lock(mutex);const auto trigger=pad.trigger;pad=p;pad.trigger|=trigger;}
bool active(){std::lock_guard lock(mutex);return requested||opened||finished;}
bool take(std::string &out,bool &accepted,bool guest){
    std::lock_guard lock(mutex);
    if(!finished || guest!=guest_request.has_value())return false;
    out=text;accepted=ok;finished=false;
    return true;
}
bool draw(void (*target)(bool)){
    (void)target;
    std::lock_guard lock(mutex);
    if(!requested&&!opened)return false;
    if(fallback)return false;
    if(requested){
        requested=false;
        // Always use the built-in 8-language MOD overlay keyboard (never loads swkbd.rpl).
        fallback=opened=true;
        return false;
    }
    return false;
}
bool fallback_pending(){std::lock_guard lock(mutex);return fallback&&opened;}
void fallback_finish(const std::string &value,bool accepted){std::lock_guard lock(mutex);text=value;ok=accepted;opened=requested=fallback=false;finished=true;}
std::string label(){std::lock_guard lock(mutex);return heading;}
std::string initial(){std::lock_guard lock(mutex);return original;}
unsigned limit(){std::lock_guard lock(mutex);return maximum;}
bool secret(){std::lock_guard lock(mutex);return password;}
bool numeric(){std::lock_guard lock(mutex);return numpad;}
}
