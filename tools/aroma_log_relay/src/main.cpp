/*
 * 3Dii-U Log Relay — Aroma Plugin (.wps) for 3Dii-U Builder MOD v2.4.0+
 * License: EUPL-1.2
 *
 * Runs strictly while in the Wii U Menu (0% CPU / 0% network during gameplay).
 * Collects new, non-empty crash reports (sd:/wiiu/3dii-u/reports/ .bin) and
 * fatal game tail logs (sd:/wiiu/3dii-u/logs/<TitleID>/log.txt) and relays a
 * sanitized JSON summary directly to the 3Dii-U Builder MOD report endpoint.
 */
#include <wups.h>
#include <wups/config/WUPSConfigItemBoolean.h>
#include <wups/config_api.h>
#include <wups/storage.h>

#include <coreinit/debug.h>
#include <coreinit/thread.h>
#include <coreinit/time.h>
#include <coreinit/title.h>
#include <curl/curl.h>
#include <dirent.h>
#include <sys/stat.h>

#include <atomic>
#include <cstdio>
#include <cstring>
#include <set>
#include <string>
#include <vector>

WUPS_PLUGIN_NAME("3Dii-U Log Relay");
WUPS_PLUGIN_DESCRIPTION("Sends 3Dii-U crash logs automatically while in Wii U Menu");
WUPS_PLUGIN_VERSION("v1.0.0");
WUPS_PLUGIN_AUTHOR("supermafari007");
WUPS_PLUGIN_LICENSE("EUPL-1.2");

WUPS_USE_WUT_DEVOPTAB();
WUPS_USE_STORAGE("3diiu_log_relay");

namespace {

constexpr const char *kEndpointUrl =
    "https://script.google.com/macros/s/"
    "AKfycbwE_qUr_-wkrO04l4kwgLj74XEsVctR6I1I6am3R5uPUuZjSOthfo6G_8_hUhIT7JS_/exec";

constexpr const char *kReportsDir = "fs:/vol/external01/wiiu/3dii-u/reports";
constexpr const char *kLogsDir    = "fs:/vol/external01/wiiu/3dii-u/logs";
constexpr const char *kSentIdx    = "fs:/vol/external01/wiiu/3dii-u/sent.idx";
constexpr const char *kCfgEnabled = "enabled";
constexpr size_t kMaxExcerptBytes = 3400;

bool g_enabled = true;
std::atomic<bool> g_worker_running{false};
std::atomic<bool> g_stop_requested{false};

OSThread g_worker_thread;
alignas(16) uint8_t g_worker_stack[64 * 1024];

bool is_wiiu_menu(uint64_t tid) {
    return tid == 0x0005001010040000ULL ||  // JPN
           tid == 0x0005001010040100ULL ||  // USA
           tid == 0x0005001010040200ULL;    // EUR
}

std::string json_escape(const std::string &in) {
    std::string out;
    out.reserve(in.size() + 32);
    for (unsigned char c : in) {
        switch (c) {
        case '"':  out += "\\\""; break;
        case '\\': out += "\\\\"; break;
        case '\n': out += "\\n"; break;
        case '\r': break;
        case '\t': out += "\\t"; break;
        default:
            if (c >= 0x20 && c < 0x7f) {
                out.push_back((char)c);
            } else if (c >= 0x80) {
                out.push_back((char)c);
            }
            break;
        }
    }
    return out;
}

std::set<std::string> load_sent_index() {
    std::set<std::string> sent;
    FILE *f = std::fopen(kSentIdx, "rb");
    if (!f) return sent;
    char line[256];
    while (std::fgets(line, sizeof line, f)) {
        size_t n = std::strlen(line);
        while (n > 0 && (line[n - 1] == '\n' || line[n - 1] == '\r')) line[--n] = '\0';
        if (n > 0) sent.insert(std::string(line, n));
    }
    std::fclose(f);
    return sent;
}

void mark_sent(const std::string &key) {
    FILE *f = std::fopen(kSentIdx, "ab");
    if (!f) return;
    std::fwrite(key.data(), 1, key.size(), f);
    std::fputc('\n', f);
    std::fclose(f);
}

std::string read_tail_text(const std::string &path, size_t max_bytes) {
    FILE *f = std::fopen(path.c_str(), "rb");
    if (!f) return {};
    std::fseek(f, 0, SEEK_END);
    long sz = std::ftell(f);
    if (sz <= 0) { std::fclose(f); return {}; }
    long start = (sz > (long)max_bytes) ? (sz - (long)max_bytes) : 0;
    std::fseek(f, start, SEEK_SET);
    std::string buf((size_t)(sz - start), '\0');
    size_t got = std::fread(buf.data(), 1, buf.size(), f);
    std::fclose(f);
    buf.resize(got);
    return buf;
}

size_t curl_sink(void *ptr, size_t size, size_t nmemb, void *) {
    (void)ptr;
    return size * nmemb;
}

bool post_report_json(const std::string &game_title, const std::string &description, const std::string &excerpt) {
    std::string payload = "{";
    payload += "\"version\":\"2.4.0 MOD (Aroma)\",";
    payload += "\"os\":\"Wii U (Aroma Log Relay)\",";
    payload += "\"game_title\":\"" + json_escape(game_title) + "\",";
    payload += "\"region_format\":\"Wii U WUP\",";
    payload += "\"category\":\"Wii U Crash Log (Aroma)\",";
    payload += "\"description\":\"" + json_escape(description) + "\",";
    payload += "\"contact\":\"\",";
    payload += "\"log_excerpt\":\"" + json_escape(excerpt) + "\"";
    payload += "}";

    CURL *curl = curl_easy_init();
    if (!curl) return false;

    struct curl_slist *hdrs = nullptr;
    hdrs = curl_slist_append(hdrs, "Content-Type: application/json; charset=utf-8");

    curl_easy_setopt(curl, CURLOPT_URL, kEndpointUrl);
    curl_easy_setopt(curl, CURLOPT_HTTPHEADER, hdrs);
    curl_easy_setopt(curl, CURLOPT_POST, 1L);
    curl_easy_setopt(curl, CURLOPT_POSTFIELDS, payload.c_str());
    curl_easy_setopt(curl, CURLOPT_POSTFIELDSIZE, (long)payload.size());
    curl_easy_setopt(curl, CURLOPT_FOLLOWLOCATION, 1L);
    curl_easy_setopt(curl, CURLOPT_MAXREDIRS, 5L);
    curl_easy_setopt(curl, CURLOPT_TIMEOUT, 15L);
    curl_easy_setopt(curl, CURLOPT_CONNECTTIMEOUT, 8L);
    curl_easy_setopt(curl, CURLOPT_WRITEFUNCTION, curl_sink);
    // Wii U Aroma environment may lack an updated CA bundle for Google Apps Script redirects
    curl_easy_setopt(curl, CURLOPT_SSL_VERIFYPEER, 0L);
    curl_easy_setopt(curl, CURLOPT_SSL_VERIFYHOST, 0L);

    CURLcode res = curl_easy_perform(curl);
    long code = 0;
    curl_easy_getinfo(curl, CURLINFO_RESPONSE_CODE, &code);
    curl_slist_free_all(hdrs);
    curl_easy_cleanup(curl);

    return (res == CURLE_OK) && (code >= 200 && code < 400);
}

int relay_worker_main(int, void *) {
    // Wait briefly so Wii U Menu Wi-Fi finishes settling
    for (int i = 0; i < 30 && !g_stop_requested.load(); i++) {
        OSSleepTicks(OSMillisecondsToTicks(100));
    }
    if (g_stop_requested.load() || !g_enabled) {
        g_worker_running.store(false);
        return 0;
    }

    auto sent = load_sent_index();
    int sent_count = 0;

    // 1. Scan non-empty crash reports in sd:/wiiu/3dii-u/reports/*.bin
    if (DIR *d = opendir(kReportsDir)) {
        struct dirent *ent;
        while ((ent = readdir(d)) != nullptr && !g_stop_requested.load() && sent_count < 3) {
            const std::string name = ent->d_name;
            if (name.size() < 5 || name.substr(name.size() - 4) != ".bin") continue;
            const std::string full = std::string(kReportsDir) + "/" + name;
            struct stat st{};
            if (stat(full.c_str(), &st) != 0 || st.st_size <= 0) continue;
            const std::string key = "rep:" + name + "|" + std::to_string((long long)st.st_size);
            if (sent.count(key)) continue;

            const std::string title_id = name.substr(0, std::min<size_t>(16, name.size()));
            const std::string excerpt = read_tail_text(full, kMaxExcerptBytes);
            const std::string desc = "Automatic Wii U crash report (" + name + ", " +
                                     std::to_string((long long)st.st_size) + " bytes) relayed from Wii U Menu.";
            if (post_report_json(title_id, desc, excerpt)) {
                mark_sent(key);
                sent.insert(key);
                sent_count++;
            }
        }
        closedir(d);
    }

    // 2. Scan fatal tail logs mirrored by 3Dii-U Builder MOD v2.4.0+ in sd:/wiiu/3dii-u/logs/<TID>/log.txt
    if (DIR *d = opendir(kLogsDir)) {
        struct dirent *ent;
        while ((ent = readdir(d)) != nullptr && !g_stop_requested.load() && sent_count < 3) {
            const std::string tid = ent->d_name;
            if (tid.size() < 8 || tid[0] == '.') continue;
            const std::string full = std::string(kLogsDir) + "/" + tid + "/log.txt";
            struct stat st{};
            if (stat(full.c_str(), &st) != 0 || st.st_size <= 0) continue;
            const std::string key = "log:" + tid + "|" + std::to_string((long long)st.st_size) +
                                    "|" + std::to_string((long long)st.st_mtime);
            if (sent.count(key)) continue;

            // Only auto-relay logs tagged as fatal/crash (skip normal clean exits)
            FILE *probe = std::fopen(full.c_str(), "rb");
            char head[128] = {};
            if (probe) {
                std::fread(head, 1, sizeof(head) - 1, probe);
                std::fclose(probe);
            }
            if (std::strstr(head, "reason=fatal") == nullptr) continue;

            const std::string excerpt = read_tail_text(full, kMaxExcerptBytes);
            const std::string desc = "Automatic fatal game log relayed from Wii U Menu for Title ID " + tid + ".";
            if (post_report_json(tid, desc, excerpt)) {
                mark_sent(key);
                sent.insert(key);
                sent_count++;
            }
        }
        closedir(d);
    }

    g_worker_running.store(false);
    return 0;
}

void enabled_changed(ConfigItemBoolean *, bool new_val) {
    g_enabled = new_val;
    WUPSStorageAPI::Store(kCfgEnabled, g_enabled);
}

WUPSConfigAPICallbackStatus config_opened(WUPSConfigCategoryHandle rootHandle) {
    WUPSConfigCategory root(rootHandle);
    root.add(WUPSConfigItemBoolean::Create(kCfgEnabled, "Auto-send crash logs (Wii U Menu)", true, g_enabled, enabled_changed));
    return WUPSCONFIG_API_CALLBACK_RESULT_SUCCESS;
}

void config_closed() {
    WUPSStorageAPI::SaveStorage();
}

}  // namespace

INITIALIZE_PLUGIN() {
    WUPSStorageAPI::GetOrStoreDefault(kCfgEnabled, g_enabled, true);
    WUPSConfigAPIOptionsV1 cfg_opts = {.name = "3Dii-U Log Relay"};
    WUPSConfigAPI_Init(cfg_opts, config_opened, config_closed);
}

ON_APPLICATION_START() {
    if (!g_enabled || !is_wiiu_menu(OSGetTitleID())) {
        return;  // 0% CPU / 0% network during any game
    }
    if (g_worker_running.exchange(true)) return;
    g_stop_requested.store(false);
    if (!OSCreateThread(&g_worker_thread, relay_worker_main, 0, nullptr,
                        g_worker_stack + sizeof(g_worker_stack), sizeof(g_worker_stack),
                        24, OS_THREAD_ATTRIB_AFFINITY_CPU0)) {
        g_worker_running.store(false);
        return;
    }
    OSResumeThread(&g_worker_thread);
}

ON_APPLICATION_ENDS() {
    g_stop_requested.store(true);
    if (g_worker_running.load()) {
        int ret = 0;
        OSJoinThread(&g_worker_thread, &ret);
    }
}
