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

int64_t miyur_i64_add(int64_t a, int64_t b) {
    if ((b > 0 && a > INT64_MAX - b) || (b < 0 && a < INT64_MIN - b)) {
        miyur_panic("переполнение при сложении целых чисел");
    }
    return a + b;
}

int64_t miyur_i64_sub(int64_t a, int64_t b) {
    if ((b < 0 && a > INT64_MAX + b) || (b > 0 && a < INT64_MIN + b)) {
        miyur_panic("переполнение при вычитании целых чисел");
    }
    return a - b;
}

int64_t miyur_i64_mul(int64_t a, int64_t b) {
    if (a == 0 || b == 0) return 0;
    if (a > 0) {
        if ((b > 0 && a > INT64_MAX / b) || (b < 0 && b < INT64_MIN / a)) {
            miyur_panic("переполнение при умножении целых чисел");
        }
    } else {
        if ((b > 0 && a < INT64_MIN / b) || (b < 0 && b < INT64_MAX / a)) {
            miyur_panic("переполнение при умножении целых чисел");
        }
    }
    return a * b;
}

int64_t miyur_i64_div(int64_t a, int64_t b) {
    if (b == 0) miyur_panic("деление на ноль");
    if (a == INT64_MIN && b == -1) miyur_panic("переполнение при делении целых чисел");
    return a / b;
}

int64_t miyur_i64_rem(int64_t a, int64_t b) {
    if (b == 0) miyur_panic("остаток от деления на ноль");
    if (a == INT64_MIN && b == -1) miyur_panic("переполнение при вычислении остатка");
    return a % b;
}

int64_t miyur_i64_neg(int64_t value) {
    if (value == INT64_MIN) miyur_panic("переполнение при смене знака целого числа");
    return -value;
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
        char* s = (char*)miyur_alloc((size_t)need);
        WideCharToMultiByte(CP_UTF8, 0, wargv[i], -1, s, need, NULL, NULL);
        g_args[i - 1] = s;
    }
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
    for (int64_t i = 0; i < g_args_count; i++) free(g_args[i]);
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

char* miyur_string_dup(const char* s) {
    if (!s) s = "";
    size_t n = strlen(s);
    char* r = (char*)miyur_alloc(n + 1);
    memcpy(r, s, n + 1);
    return r;
}

void miyur_string_free(char* s) { free(s); }

char* miyur_string_concat(const char* a, const char* b) {
    if (!a) a = "";
    if (!b) b = "";
    size_t na = strlen(a), nb = strlen(b);
    if (nb == SIZE_MAX || na > SIZE_MAX - nb - 1) miyur_panic("слишком длинная строка");
    char* r = (char*)miyur_alloc(na + nb + 1);
    memcpy(r, a, na);
    memcpy(r + na, b, nb + 1);
    return r;
}

char* miyur_string_join(const char* const* parts, int64_t count, const char* sep) {
    if (!sep) sep = "";
    size_t ns = strlen(sep);
    size_t total = 0;
    if (count > 0 && parts) {
        for (int64_t i = 0; i < count; i++) {
            size_t part_len = parts[i] ? strlen(parts[i]) : 0;
            if (part_len > SIZE_MAX - total) miyur_panic("слишком длинная строка");
            total += part_len;
            if (i + 1 < count) {
                if (ns > SIZE_MAX - total) miyur_panic("слишком длинная строка");
                total += ns;
            }
        }
    }
    if (total == SIZE_MAX) miyur_panic("слишком длинная строка");
    char* r = (char*)miyur_alloc(total + 1);
    char* p = r;
    if (count > 0 && parts) {
        for (int64_t i = 0; i < count; i++) {
            const char* s = parts[i] ? parts[i] : "";
            size_t n = strlen(s);
            memcpy(p, s, n);
            p += n;
            if (i + 1 < count) {
                memcpy(p, sep, ns);
                p += ns;
            }
        }
    }
    *p = 0;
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
    char* result = (char*)miyur_alloc(count + 1);
    memcpy(result, bytes, count);
    result[count] = '\0';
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
    char* r = (char*)miyur_alloc((size_t)(bytes > 0 ? bytes : 1));
    WideCharToMultiByte(CP_UTF8, 0, wvalue, -1, r, bytes, NULL, NULL);
    free(wvalue);
    return r;
#else
    const char* v = getenv(name);
    return miyur_string_dup(v ? v : "");
#endif
}

char* miyur_string_sub(const char* s, int64_t start, int64_t end) {
    if (!s) s = "";
    size_t size = strlen(s);
    if (size > (size_t)INT64_MAX) miyur_panic("строка слишком длинная для индексации");
    int64_t n = (int64_t)size;
    /* Обе границы нормализуются до вычисления указателя и длины. */
    if (start < 0) start = 0;
    if (start > n) start = n;
    if (end < 0) end = 0;
    if (end > n) end = n;
    if (start > end) start = end;
    int64_t len = end - start;
    char* r = (char*)miyur_alloc((size_t)len + 1);
    if (len > 0) memcpy(r, s + start, (size_t)len);
    r[len] = 0;
    return r;
}

int64_t miyur_string_find(const char* s, const char* needle) {
    if (!s) s = "";
    if (!needle) needle = "";
    const char* p = strstr(s, needle);
    return p ? (int64_t)(p - s) : -1;
}

int64_t miyur_string_len(const char* s) { return s ? (int64_t)strlen(s) : 0; }

int64_t miyur_string_byte(const char* s, int64_t index) {
    if (!s) return 0;
    int64_t n = (int64_t)strlen(s);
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
    char* data = (char*)miyur_alloc((size_t)size + 1);
    size_t got = fread(data, 1, (size_t)size, f);
    bool read_error = ferror(f) != 0;
    fclose(f);
    if (read_error) {
        free(data);
        miyur_panic("ошибка при чтении файла");
    }
    if (memchr(data, 0, got) != NULL) {
        free(data);
        miyur_panic("файл содержит нулевой байт и не может быть представлен типом строка");
    }
    if (!miyur_utf8_valid((const unsigned char*)data, got)) {
        free(data);
        miyur_panic("файл содержит некорректную последовательность UTF-8");
    }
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
