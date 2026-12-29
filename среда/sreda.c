#define _CRT_SECURE_NO_WARNINGS
#include "sreda.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <math.h>
#include <ctype.h>
#include <inttypes.h>

#ifdef _WIN32
#include <windows.h>
#include <io.h>
#endif

#ifdef _DEBUG
#include <crtdbg.h>
#endif

static char** g_args = NULL;
static int64_t g_args_count = 0;

#ifdef _WIN32
static wchar_t* miyur_wide(const char* path);
#endif

void* miyur_alloc(size_t size) {
    void* p = malloc(size ? size : 1);
    if (!p) {
        fputs("миюр: не хватило памяти\n", stderr);
        exit(70);
    }
    return p;
}

void* miyur_zero_alloc(size_t count, size_t size) {
    void* p = calloc(count ? count : 1, size ? size : 1);
    if (!p) {
        fputs("миюр: не хватило памяти\n", stderr);
        exit(70);
    }
    return p;
}

int64_t miyur_i64_from_float(double value) {
    /* Верхняя граница исключающая: 2^63. Нижняя включающая: -2^63. */
    if (!isfinite(value) || value < -9223372036854775808.0 ||
        value >= 9223372036854775808.0) {
        miyur_panic("вещественное значение вне диапазона целого числа");
    }
    return (int64_t)value;
}

void miyur_start(void) {
#ifdef _DEBUG
    _CrtSetReportMode(_CRT_ERROR, _CRTDBG_MODE_FILE);
    _CrtSetReportFile(_CRT_ERROR, _CRTDBG_FILE_STDERR);
    _CrtSetReportMode(_CRT_WARN, _CRTDBG_MODE_FILE);
    _CrtSetReportFile(_CRT_WARN, _CRTDBG_FILE_STDERR);
    _CrtSetDbgFlag(_CRTDBG_ALLOC_MEM_DF | _CRTDBG_LEAK_CHECK_DF);
#endif
#ifdef _WIN32
    SetConsoleOutputCP(65001);
    SetConsoleCP(65001);
#endif
}

#ifdef _WIN32
void miyur_init_wide(int argc, wchar_t** wargv) {
    g_args = (char**)miyur_alloc(sizeof(char*) * (size_t)(argc > 0 ? argc : 1));
    g_args_count = argc > 0 ? argc - 1 : 0;
    for (int i = 1; i < argc; i++) {
        int need = WideCharToMultiByte(CP_UTF8, 0, wargv[i], -1, NULL, 0, NULL, NULL);
        char* tmp = (char*)miyur_alloc((size_t)need);
        WideCharToMultiByte(CP_UTF8, 0, wargv[i], -1, tmp, need, NULL, NULL);
        g_args[i - 1] = miyur_string_dup(tmp);
        free(tmp);
    }
}
/* Разбор командной строки Windows по правилам CommandLineToArgvW (без shell32):
   так программа получает аргументы в UTF-8 и собирается любым Windows-компилятором
   как обычная функция main, без wmain и флага -municode. */
void miyur_init_command_line(void) {
    const wchar_t* cmd = GetCommandLineW();
    size_t n = wcslen(cmd);
    wchar_t* buf = (wchar_t*)miyur_alloc(sizeof(wchar_t) * (n + 2));
    wchar_t** argv = (wchar_t**)miyur_alloc(sizeof(wchar_t*) * (n / 2 + 2));
    int argc = 0;
    wchar_t* out = buf;
    const wchar_t* p = cmd;
    while (*p) {
        while (*p == L' ' || *p == L'\t') p++;
        if (!*p) break;
        argv[argc++] = out;
        if (argc == 1) {
            /* имя программы: до закрывающей кавычки или до пробела, без обработки обратных косых */
            if (*p == L'"') {
                p++;
                while (*p && *p != L'"') *out++ = *p++;
                if (*p == L'"') p++;
            } else {
                while (*p && *p != L' ' && *p != L'\t') *out++ = *p++;
            }
        } else {
            int in_quotes = 0;
            while (*p && (in_quotes || (*p != L' ' && *p != L'\t'))) {
                size_t slashes = 0;
                while (*p == L'\\') { slashes++; p++; }
                if (*p == L'"') {
                    for (size_t i = 0; i < slashes / 2; i++) *out++ = L'\\';
                    if (slashes % 2) { *out++ = L'"'; p++; }
                    else { in_quotes = !in_quotes; p++; }
                } else {
                    for (size_t i = 0; i < slashes; i++) *out++ = L'\\';
                    if (*p) *out++ = *p++;
                }
            }
        }
        *out++ = L'\0';
    }
    miyur_init_wide(argc, argv);
    free(argv);
    free(buf);
}
#endif

void miyur_init_args(int argc, char** argv) {
    g_args = (char**)miyur_alloc(sizeof(char*) * (size_t)(argc > 0 ? argc : 1));
    g_args_count = argc > 0 ? argc - 1 : 0;
    for (int i = 1; i < argc; i++) {
        g_args[i - 1] = miyur_string_dup(argv[i]);
    }
}

int64_t miyur_args_count(void) { return g_args_count; }

const char* miyur_arg(int64_t index) {
    if (index < 0 || index >= g_args_count) return "";
    return g_args[index];
}

void miyur_free_args(void) {
    if (!g_args) return;
    for (int64_t i = 0; i < g_args_count; i++) miyur_string_free(g_args[i]);
    free(g_args);
    g_args = NULL;
    g_args_count = 0;
}

void miyur_print_string(const char* s) {
    if (s) fwrite(s, 1, strlen(s), stdout);
}

void miyur_print_int(int64_t v) { printf("%" PRId64, v); }

void miyur_print_float(double v) {
    char buf[64];
    snprintf(buf, sizeof(buf), "%.15g", v);
    fputs(buf, stdout);
}

void miyur_print_bool(bool v) { fputs(v ? "истина" : "ложь", stdout); }

void miyur_print_newline(void) { fputc('\n', stdout); }

void miyur_panic(const char* message) {
    fflush(stdout);
    fputs("ошибка: ", stderr);
    fputs(message ? message : "неизвестная ошибка", stderr);
    fputc('\n', stderr);
    exit(1);
}

/* Строки миюр: перед данными лежит длина (size_t), сами байты по-прежнему
   NUL-терминированы. Указатель на строку — это указатель на данные, поэтому
   C-интероп не меняется, а длина и доступ по индексу — O(1). */
static char* miyur_str_new(size_t n) {
    if (n > SIZE_MAX - sizeof(size_t) - 1) miyur_panic("слишком длинная строка");
    size_t* h = (size_t*)miyur_alloc(sizeof(size_t) + n + 1);
    h[0] = n;
    char* r = (char*)(h + 1);
    r[n] = 0;
    return r;
}
static size_t miyur_slen(const char* s) { return s ? ((const size_t*)s)[-1] : 0; }

char* miyur_string_dup(const char* s) {
    if (!s) s = "";
    size_t n = strlen(s);
    char* r = miyur_str_new(n);
    memcpy(r, s, n);
    return r;
}

void miyur_string_free(char* s) { if (s) free(((size_t*)s) - 1); }

char* miyur_string_concat(const char* a, const char* b) {
    size_t na = miyur_slen(a), nb = miyur_slen(b);
    if (na > SIZE_MAX - nb) miyur_panic("слишком длинная строка");
    char* r = miyur_str_new(na + nb);
    if (na) memcpy(r, a, na);
    if (nb) memcpy(r + na, b, nb);
    return r;
}

char* miyur_string_join(const char* const* parts, int64_t count, const char* sep) {
    size_t ns = miyur_slen(sep);
    size_t total = 0;
    if (count > 0 && parts) {
        for (int64_t i = 0; i < count; i++) {
            size_t part_len = miyur_slen(parts[i]);
            if (part_len > SIZE_MAX - total) miyur_panic("слишком длинная строка");
            total += part_len;
            if (i + 1 < count) {
                if (ns > SIZE_MAX - total) miyur_panic("слишком длинная строка");
                total += ns;
            }
        }
    }
    char* r = miyur_str_new(total);
    char* p = r;
    if (count > 0 && parts) {
        for (int64_t i = 0; i < count; i++) {
            size_t n = miyur_slen(parts[i]);
            if (n) memcpy(p, parts[i], n);
            p += n;
            if (i + 1 < count) {
                if (ns) memcpy(p, sep, ns);
                p += ns;
            }
        }
    }
    return r;
}

char* miyur_utf8_char(int64_t codepoint) {
    if (codepoint <= 0 || codepoint > 0x10FFFF ||
        (codepoint >= 0xD800 && codepoint <= 0xDFFF)) {
        miyur_panic("недопустимый номер символа Unicode (U+0000 не поддерживается строками текущей версии)");
    }
    unsigned char bytes[4];
    size_t count;
    if (codepoint <= 0x7F) {
        bytes[0] = (unsigned char)codepoint;
        count = 1;
    } else if (codepoint <= 0x7FF) {
        bytes[0] = (unsigned char)(0xC0 | (codepoint >> 6));
        bytes[1] = (unsigned char)(0x80 | (codepoint & 0x3F));
        count = 2;
    } else if (codepoint <= 0xFFFF) {
        bytes[0] = (unsigned char)(0xE0 | (codepoint >> 12));
        bytes[1] = (unsigned char)(0x80 | ((codepoint >> 6) & 0x3F));
        bytes[2] = (unsigned char)(0x80 | (codepoint & 0x3F));
        count = 3;
    } else {
        bytes[0] = (unsigned char)(0xF0 | (codepoint >> 18));
        bytes[1] = (unsigned char)(0x80 | ((codepoint >> 12) & 0x3F));
        bytes[2] = (unsigned char)(0x80 | ((codepoint >> 6) & 0x3F));
        bytes[3] = (unsigned char)(0x80 | (codepoint & 0x3F));
        count = 4;
    }
    char* result = miyur_str_new(count);
    memcpy(result, bytes, count);
    return result;
}

char* miyur_env(const char* name) {
    if (!name) return miyur_string_dup("");
#ifdef _WIN32
    wchar_t* wname = miyur_wide(name);
    DWORD need = GetEnvironmentVariableW(wname, NULL, 0);
    if (need == 0) {
        free(wname);
        return miyur_string_dup("");
    }
    wchar_t* wvalue = (wchar_t*)miyur_alloc(sizeof(wchar_t) * (size_t)need);
    GetEnvironmentVariableW(wname, wvalue, need);
    free(wname);
    int bytes = WideCharToMultiByte(CP_UTF8, 0, wvalue, -1, NULL, 0, NULL, NULL);
    char* tmp = (char*)miyur_alloc((size_t)(bytes > 0 ? bytes : 1));
    WideCharToMultiByte(CP_UTF8, 0, wvalue, -1, tmp, bytes, NULL, NULL);
    free(wvalue);
    char* r = miyur_string_dup(tmp);
    free(tmp);
    return r;
#else
    const char* v = getenv(name);
    return miyur_string_dup(v ? v : "");
#endif
}

char* miyur_string_sub(const char* s, int64_t start, int64_t end) {
    size_t size = miyur_slen(s);
    if (size > (size_t)INT64_MAX) miyur_panic("строка слишком длинная для индексации");
    int64_t n = (int64_t)size;
    /* Обе границы нормализуются до вычисления указателя и длины. */
    if (start < 0) start = 0;
    if (start > n) start = n;
    if (end < 0) end = 0;
    if (end > n) end = n;
    if (start > end) start = end;
    int64_t len = end - start;
    char* r = miyur_str_new((size_t)len);
    if (len > 0) memcpy(r, s + start, (size_t)len);
    return r;
}

int64_t miyur_string_find(const char* s, const char* needle) {
    if (!s) s = "";
    if (!needle) needle = "";
    const char* p = strstr(s, needle);
    return p ? (int64_t)(p - s) : -1;
}

bool miyur_string_contains(const char* s, const char* part) {
    if (!s) s = "";
    if (!part) part = "";
    return strstr(s, part) != NULL;
}

bool miyur_string_starts_with(const char* s, const char* prefix) {
    size_t ns = miyur_slen(s), np = miyur_slen(prefix);
    if (np > ns) return false;
    return np == 0 || memcmp(s, prefix, np) == 0;
}

bool miyur_string_ends_with(const char* s, const char* suffix) {
    size_t ns = miyur_slen(s), nf = miyur_slen(suffix);
    if (nf > ns) return false;
    return nf == 0 || memcmp(s + (ns - nf), suffix, nf) == 0;
}

char* miyur_string_trim(const char* s) {
    size_t n = miyur_slen(s), a = 0, b = n;
    while (a < b && (s[a] == ' ' || s[a] == '\t' || s[a] == '\r' || s[a] == '\n')) a++;
    while (b > a && (s[b - 1] == ' ' || s[b - 1] == '\t' || s[b - 1] == '\r' || s[b - 1] == '\n')) b--;
    char* r = miyur_str_new(b - a);
    if (b > a) memcpy(r, s + a, b - a);
    return r;
}

char* miyur_string_replace(const char* s, const char* from, const char* to) {
    size_t ns = miyur_slen(s), nf = miyur_slen(from), nt = miyur_slen(to);
    if (nf == 0 || ns < nf) return miyur_string_dup(s);
    size_t count = 0;
    for (const char* p = strstr(s, from); p; p = strstr(p + nf, from)) count++;
    if (count == 0) return miyur_string_dup(s);
    if (nt > nf && count > (SIZE_MAX - ns) / (nt - nf)) miyur_panic("слишком длинная строка");
    size_t total = nt >= nf ? ns + count * (nt - nf) : ns - count * (nf - nt);
    char* r = miyur_str_new(total);
    char* out = r;
    const char* cur = s;
    for (const char* p = strstr(cur, from); p; p = strstr(cur, from)) {
        size_t chunk = (size_t)(p - cur);
        memcpy(out, cur, chunk); out += chunk;
        if (nt) memcpy(out, to, nt);
        out += nt;
        cur = p + nf;
    }
    size_t rest = ns - (size_t)(cur - s);
    if (rest) memcpy(out, cur, rest);
    return r;
}

int64_t miyur_string_split(const char* s, const char* sep, char*** out) {
    size_t ns = miyur_slen(s), nsep = miyur_slen(sep);
    if (nsep == 0) miyur_panic("пустой разделитель в разделить");
    size_t count = 1;
    for (const char* p = strstr(s ? s : "", sep); p; p = strstr(p + nsep, sep)) count++;
    char** parts = (char**)miyur_alloc(sizeof(char*) * count);
    size_t i = 0;
    const char* cur = s ? s : "";
    for (const char* p = strstr(cur, sep); p; p = strstr(cur, sep)) {
        char* part = miyur_str_new((size_t)(p - cur));
        if (p > cur) memcpy(part, cur, (size_t)(p - cur));
        parts[i++] = part;
        cur = p + nsep;
    }
    size_t rest = ns - (size_t)(cur - (s ? s : ""));
    char* last = miyur_str_new(rest);
    if (rest) memcpy(last, cur, rest);
    parts[i++] = last;
    *out = parts;
    return (int64_t)count;
}

/* ---------- словарь ---------- */
static uint64_t miyur_hash_bytes(const unsigned char* p, size_t n) {
    uint64_t x = 1469598103934665603ULL;
    for (size_t i = 0; i < n; i++) { x ^= p[i]; x *= 1099511628211ULL; }
    return x;
}

static uint64_t miyur_hash_key(const MiyurDictRaw* r, const void* key) {
    if (r->key_kind == MIYUR_KEY_INT) {
        uint64_t x = (uint64_t)(*(const int64_t*)key) + 0x9e3779b97f4a7c15ULL;
        x = (x ^ (x >> 30)) * 0xbf58476d1ce4e5b9ULL;
        x = (x ^ (x >> 27)) * 0x94d049bb133111ebULL;
        return x ^ (x >> 31);
    }
    const char* s = *(const char* const*)key;
    return miyur_hash_bytes((const unsigned char*)(s ? s : ""), miyur_slen(s));
}

static bool miyur_key_equal(const MiyurDictRaw* r, int64_t e, const void* key) {
    const char* stored = r->keys + (size_t)e * r->key_size;
    if (r->key_kind == MIYUR_KEY_INT) return *(const int64_t*)stored == *(const int64_t*)key;
    const char* a = *(const char* const*)stored;
    const char* b = *(const char* const*)key;
    size_t na = miyur_slen(a), nb = miyur_slen(b);
    return na == nb && (na == 0 || memcmp(a, b, na) == 0);
}

void miyur_dict_init(MiyurDictRaw* r, size_t key_size, size_t val_size, int key_kind) {
    memset(r, 0, sizeof(*r));
    r->key_size = key_size;
    r->val_size = val_size;
    r->key_kind = key_kind;
}

int64_t miyur_dict_find(const MiyurDictRaw* r, const void* key) {
    if (r->count == 0 || r->index_cap == 0) return -1;
    uint64_t h = miyur_hash_key(r, key);
    uint64_t mask = (uint64_t)r->index_cap - 1;
    for (uint64_t i = h & mask;; i = (i + 1) & mask) {
        int64_t s = r->index[i];
        if (s == -1) return -1;
        if (s >= 0 && r->hashes[s] == h && miyur_key_equal(r, s, key)) return s;
    }
}

static void miyur_dict_rebuild_index(MiyurDictRaw* r, int64_t index_cap) {
    free(r->index);
    r->index = (int64_t*)miyur_alloc(sizeof(int64_t) * (size_t)index_cap);
    for (int64_t i = 0; i < index_cap; i++) r->index[i] = -1;
    r->index_cap = index_cap;
    uint64_t mask = (uint64_t)index_cap - 1;
    for (int64_t e = 0; e < r->used; e++) {
        if (!r->live[e]) continue;
        uint64_t i = r->hashes[e] & mask;
        while (r->index[i] != -1) i = (i + 1) & mask;
        r->index[i] = e;
    }
}

/* Освобождает место под новую запись: уплотняет удалённые или удваивает ёмкость. */
static void miyur_dict_make_room(MiyurDictRaw* r) {
    if (r->used < r->cap) return;
    if (r->count < r->used) {
        int64_t w = 0;
        for (int64_t e = 0; e < r->used; e++) {
            if (!r->live[e]) continue;
            if (w != e) {
                r->live[w] = 1;
                r->hashes[w] = r->hashes[e];
                memcpy(r->keys + (size_t)w * r->key_size, r->keys + (size_t)e * r->key_size, r->key_size);
                memcpy(r->vals + (size_t)w * r->val_size, r->vals + (size_t)e * r->val_size, r->val_size);
            }
            w++;
        }
        for (int64_t e = w; e < r->used; e++) r->live[e] = 0;
        r->used = w;
        miyur_dict_rebuild_index(r, r->index_cap);
        return;
    }
    if (r->cap > INT64_MAX / 4) miyur_panic("слишком большой словарь");
    int64_t next = r->cap == 0 ? 8 : r->cap * 2;
    if ((uint64_t)next > SIZE_MAX / (r->key_size > r->val_size ? r->key_size : r->val_size) ||
        (uint64_t)next > SIZE_MAX / sizeof(uint64_t)) miyur_panic("слишком большой словарь");
    unsigned char* live = (unsigned char*)realloc(r->live, (size_t)next);
    uint64_t* hashes = (uint64_t*)realloc(r->hashes, (size_t)next * sizeof(uint64_t));
    char* keys = (char*)realloc(r->keys, (size_t)next * r->key_size);
    char* vals = (char*)realloc(r->vals, (size_t)next * r->val_size);
    if (!live || !hashes || !keys || !vals) miyur_panic("не хватило памяти для словаря");
    memset(live + r->cap, 0, (size_t)(next - r->cap));
    r->live = live; r->hashes = hashes; r->keys = keys; r->vals = vals;
    r->cap = next;
    miyur_dict_rebuild_index(r, next * 2);
}

int64_t miyur_dict_append(MiyurDictRaw* r, const void* key, const void* val) {
    miyur_dict_make_room(r);
    int64_t e = r->used++;
    uint64_t h = miyur_hash_key(r, key);
    r->live[e] = 1;
    r->hashes[e] = h;
    memcpy(r->keys + (size_t)e * r->key_size, key, r->key_size);
    memcpy(r->vals + (size_t)e * r->val_size, val, r->val_size);
    uint64_t mask = (uint64_t)r->index_cap - 1;
    uint64_t i = h & mask;
    while (r->index[i] >= 0) i = (i + 1) & mask;
    r->index[i] = e;
    r->count++;
    return e;
}

void miyur_dict_kill(MiyurDictRaw* r, int64_t e) {
    uint64_t mask = (uint64_t)r->index_cap - 1;
    for (uint64_t i = r->hashes[e] & mask;; i = (i + 1) & mask) {
        if (r->index[i] == e) { r->index[i] = -2; break; }
        if (r->index[i] == -1) break; /* недостижимо при согласованной таблице */
    }
    r->live[e] = 0;
    r->count--;
    if (r->count == 0) miyur_dict_reset(r);
}

void miyur_dict_reset(MiyurDictRaw* r) {
    if (r->live) memset(r->live, 0, (size_t)r->cap);
    r->count = 0;
    r->used = 0;
    if (r->index) for (int64_t i = 0; i < r->index_cap; i++) r->index[i] = -1;
}

void miyur_dict_release(MiyurDictRaw* r) {
    free(r->live); free(r->hashes); free(r->keys); free(r->vals); free(r->index);
    memset(r, 0, sizeof(*r));
}

char* miyur_input_line(void) {
    size_t cap = 128, len = 0;
    char* buf = (char*)miyur_alloc(cap);
    int ch;
    while ((ch = getc(stdin)) != EOF && ch != '\n') {
        if (len + 1 >= cap) {
            if (cap > SIZE_MAX / 2) miyur_panic("слишком длинная строка ввода");
            cap *= 2;
            char* bigger = (char*)realloc(buf, cap);
            if (!bigger) miyur_panic("не хватило памяти");
            buf = bigger;
        }
        buf[len++] = (char)ch;
    }
    if (len > 0 && buf[len - 1] == '\r') len--;
    char* r = miyur_str_new(len);
    if (len) memcpy(r, buf, len);
    free(buf);
    return r;
}

bool miyur_input_eof(void) {
    int ch = getc(stdin);
    if (ch == EOF) return true;
    ungetc(ch, stdin);
    return false;
}

int64_t miyur_string_len(const char* s) { return (int64_t)miyur_slen(s); }

int64_t miyur_string_byte(const char* s, int64_t index) {
    if (!s) return 0;
    int64_t n = (int64_t)miyur_slen(s);
    if (index < 0 || index >= n) return 0;
    return (unsigned char)s[index];
}

bool miyur_string_eq(const char* a, const char* b) {
    if (!a) a = "";
    if (!b) b = "";
    return strcmp(a, b) == 0;
}

int64_t miyur_string_cmp(const char* a, const char* b) {
    if (!a) a = "";
    if (!b) b = "";
    int c = strcmp(a, b);
    return c < 0 ? -1 : (c > 0 ? 1 : 0);
}

char* miyur_string_from_int(int64_t v) {
    char buf[32];
    snprintf(buf, sizeof(buf), "%" PRId64, v);
    return miyur_string_dup(buf);
}

char* miyur_string_from_float(double v) {
    char buf[64];
    snprintf(buf, sizeof(buf), "%.15g", v);
    return miyur_string_dup(buf);
}

char* miyur_string_from_bool(bool v) {
    return miyur_string_dup(v ? "истина" : "ложь");
}

int64_t miyur_int_from_string(const char* s) {
    if (!s) return 0;
    errno = 0;
    char* end = NULL;
    const char* first = s;
    while (isspace((unsigned char)*first)) first++;
    if (*first == '+' || *first == '-') first++;
    int base = (first[0] == '0' && (first[1] == 'x' || first[1] == 'X')) ? 16 : 10;
    long long v = strtoll(s, &end, base);
    if (end == s || *end != '\0' || errno == ERANGE) {
        miyur_panic("не удалось разобрать целое число полностью");
    }
    return (int64_t)v;
}

double miyur_float_from_string(const char* s) {
    if (!s) return 0.0;
    errno = 0;
    char* end = NULL;
    double v = strtod(s, &end);
    if (end == s || *end != '\0' || errno == ERANGE) {
        miyur_panic("не удалось разобрать вещественное число полностью");
    }
    return v;
}

#ifdef _WIN32
static wchar_t* miyur_wide(const char* path) {
    if (!path) path = "";
    int need = MultiByteToWideChar(CP_UTF8, 0, path, -1, NULL, 0);
    wchar_t* w = (wchar_t*)miyur_alloc(sizeof(wchar_t) * (size_t)(need > 0 ? need : 1));
    MultiByteToWideChar(CP_UTF8, 0, path, -1, w, need);
    return w;
}
#endif

static bool miyur_utf8_continuation(unsigned char c) {
    return (c & 0xC0u) == 0x80u;
}

static bool miyur_utf8_valid(const unsigned char* data, size_t length) {
    size_t i = 0;
    while (i < length) {
        unsigned char a = data[i++];
        if (a <= 0x7Fu) continue;
        if (a >= 0xC2u && a <= 0xDFu) {
            if (i >= length || !miyur_utf8_continuation(data[i])) return false;
            i += 1;
            continue;
        }
        if (a >= 0xE0u && a <= 0xEFu) {
            if (i + 1 >= length) return false;
            unsigned char b = data[i], c = data[i + 1];
            if (!miyur_utf8_continuation(b) || !miyur_utf8_continuation(c)) return false;
            if (a == 0xE0u && b < 0xA0u) return false; /* overlong */
            if (a == 0xEDu && b >= 0xA0u) return false; /* surrogate */
            i += 2;
            continue;
        }
        if (a >= 0xF0u && a <= 0xF4u) {
            if (i + 2 >= length) return false;
            unsigned char b = data[i], c = data[i + 1], d = data[i + 2];
            if (!miyur_utf8_continuation(b) || !miyur_utf8_continuation(c) ||
                !miyur_utf8_continuation(d)) return false;
            if (a == 0xF0u && b < 0x90u) return false; /* overlong */
            if (a == 0xF4u && b > 0x8Fu) return false; /* > U+10FFFF */
            i += 3;
            continue;
        }
        return false;
    }
    return true;
}

char* miyur_read_file(const char* path) {
#ifdef _WIN32
    wchar_t* wpath = miyur_wide(path);
    FILE* f = _wfopen(wpath, L"rb");
    free(wpath);
#else
    FILE* f = fopen(path, "rb");
#endif
    if (!f) {
        const char* msg = "не удалось открыть файл для чтения";
        miyur_panic(msg);
    }
    if (fseek(f, 0, SEEK_END) != 0) { fclose(f); miyur_panic("не удалось прочитать файл"); }
    long size = ftell(f);
    if (size < 0) { fclose(f); miyur_panic("не удалось определить размер файла"); }
    rewind(f);
    char* data = miyur_str_new((size_t)size);
    size_t got = fread(data, 1, (size_t)size, f);
    bool read_error = ferror(f) != 0;
    fclose(f);
    if (read_error) {
        miyur_string_free(data);
        miyur_panic("ошибка при чтении файла");
    }
    if (memchr(data, 0, got) != NULL) {
        miyur_string_free(data);
        miyur_panic("файл содержит нулевой байт и не может быть представлен типом строка");
    }
    if (!miyur_utf8_valid((const unsigned char*)data, got)) {
        miyur_string_free(data);
        miyur_panic("файл содержит некорректную последовательность UTF-8");
    }
    ((size_t*)data)[-1] = got;
    data[got] = 0;
    return data;
}

void miyur_write_file(const char* path, const char* data) {
    if (!data) data = "";
#ifdef _WIN32
    wchar_t* wpath = miyur_wide(path);
    FILE* f = _wfopen(wpath, L"wb");
    free(wpath);
#else
    FILE* f = fopen(path, "wb");
#endif
    if (!f) miyur_panic("не удалось открыть файл для записи");
    size_t n = strlen(data);
    if (fwrite(data, 1, n, f) != n) { fclose(f); miyur_panic("не удалось записать файл"); }
    fclose(f);
}

bool miyur_exists(const char* path) {
#ifdef _WIN32
    wchar_t* wpath = miyur_wide(path);
    DWORD a = GetFileAttributesW(wpath);
    free(wpath);
    return a != INVALID_FILE_ATTRIBUTES;
#else
    FILE* f = fopen(path, "rb");
    if (f) { fclose(f); return true; }
    return false;
#endif
}

int64_t miyur_system(const char* command) {
#ifdef _WIN32
    wchar_t* w = miyur_wide(command);
    int rc = _wsystem(w);
    free(w);
    return (int64_t)rc;
#else
    return (int64_t)system(command);
#endif
}
