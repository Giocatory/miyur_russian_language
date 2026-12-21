/* среда выполнения языка миюр — общая для бутстрапа и самокомпиляции */
#ifndef MIYUR_SREDA_H
#define MIYUR_SREDA_H

#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <wchar.h>

#ifdef __cplusplus
extern "C" {
#endif

/* запуск и аргументы командной строки */
void miyur_start(void);
void miyur_init_args(int argc, char** argv);
#ifdef _WIN32
struct _iobuf;
void miyur_init_wide(int argc, wchar_t** wargv);
#endif
int64_t miyur_args_count(void);
const char* miyur_arg(int64_t index);
void miyur_free_args(void);

/* вывод и аварийное завершение */
void miyur_print_string(const char* s);
void miyur_print_int(int64_t v);
void miyur_print_float(double v);
void miyur_print_bool(bool v);
void miyur_print_newline(void);
#if defined(__GNUC__) || defined(__clang__)
#define MIYUR_NORETURN __attribute__((noreturn))
#define MIYUR_LIKELY(x) __builtin_expect(!!(x), 1)
#define MIYUR_UNLIKELY(x) __builtin_expect(!!(x), 0)
#elif defined(_MSC_VER)
#define MIYUR_NORETURN __declspec(noreturn)
#define MIYUR_LIKELY(x) (x)
#define MIYUR_UNLIKELY(x) (x)
#else
#define MIYUR_NORETURN
#define MIYUR_LIKELY(x) (x)
#define MIYUR_UNLIKELY(x) (x)
#endif
MIYUR_NORETURN void miyur_panic(const char* message);

/* память и проверяемая арифметика целых */
void* miyur_alloc(size_t size);
void* miyur_zero_alloc(size_t count, size_t size);
/* Проверяемая арифметика: определена в заголовке, чтобы C-компилятор встраивал её. */
#if defined(__GNUC__) || defined(__clang__)
#define MIYUR_INLINE static inline __attribute__((always_inline))
#elif defined(_MSC_VER)
#define MIYUR_INLINE static __inline
#else
#define MIYUR_INLINE static inline
#endif

MIYUR_INLINE int64_t miyur_i64_add(int64_t a, int64_t b) {
#if defined(__GNUC__) || defined(__clang__)
    int64_t r;
    if (MIYUR_UNLIKELY(__builtin_add_overflow(a, b, &r))) miyur_panic("переполнение при сложении целых чисел");
    return r;
#else
    if ((b > 0 && a > INT64_MAX - b) || (b < 0 && a < INT64_MIN - b)) miyur_panic("переполнение при сложении целых чисел");
    return a + b;
#endif
}
MIYUR_INLINE int64_t miyur_i64_sub(int64_t a, int64_t b) {
#if defined(__GNUC__) || defined(__clang__)
    int64_t r;
    if (MIYUR_UNLIKELY(__builtin_sub_overflow(a, b, &r))) miyur_panic("переполнение при вычитании целых чисел");
    return r;
#else
    if ((b < 0 && a > INT64_MAX + b) || (b > 0 && a < INT64_MIN + b)) miyur_panic("переполнение при вычитании целых чисел");
    return a - b;
#endif
}
MIYUR_INLINE int64_t miyur_i64_mul(int64_t a, int64_t b) {
#if defined(__GNUC__) || defined(__clang__)
    int64_t r;
    if (MIYUR_UNLIKELY(__builtin_mul_overflow(a, b, &r))) miyur_panic("переполнение при умножении целых чисел");
    return r;
#else
    if (a == 0 || b == 0) return 0;
    if (a > 0) {
        if ((b > 0 && a > INT64_MAX / b) || (b < 0 && b < INT64_MIN / a)) miyur_panic("переполнение при умножении целых чисел");
    } else {
        if ((b > 0 && a < INT64_MIN / b) || (b < 0 && b < INT64_MAX / a)) miyur_panic("переполнение при умножении целых чисел");
    }
    return a * b;
#endif
}
MIYUR_INLINE int64_t miyur_i64_div(int64_t a, int64_t b) {
    if (MIYUR_UNLIKELY(b == 0)) miyur_panic("деление на ноль");
    if (MIYUR_UNLIKELY(a == INT64_MIN && b == -1)) miyur_panic("переполнение при делении целых чисел");
    return a / b;
}
MIYUR_INLINE int64_t miyur_i64_rem(int64_t a, int64_t b) {
    if (MIYUR_UNLIKELY(b == 0)) miyur_panic("остаток от деления на ноль");
    if (MIYUR_UNLIKELY(a == INT64_MIN && b == -1)) miyur_panic("переполнение при вычислении остатка");
    return a % b;
}
MIYUR_INLINE int64_t miyur_i64_neg(int64_t value) {
    if (MIYUR_UNLIKELY(value == INT64_MIN)) miyur_panic("переполнение при смене знака целого числа");
    return -value;
}
int64_t miyur_i64_from_float(double value);

/* строки */
char* miyur_string_dup(const char* s);
void miyur_string_free(char* s);
char* miyur_string_concat(const char* a, const char* b);
char* miyur_string_join(const char* const* parts, int64_t count, const char* sep);
char* miyur_utf8_char(int64_t codepoint);
char* miyur_env(const char* name);
char* miyur_string_sub(const char* s, int64_t start, int64_t end);
int64_t miyur_string_find(const char* s, const char* needle);
int64_t miyur_string_len(const char* s);
int64_t miyur_string_byte(const char* s, int64_t index);
bool miyur_string_eq(const char* a, const char* b);
int64_t miyur_string_cmp(const char* a, const char* b);
char* miyur_string_from_int(int64_t v);
char* miyur_string_from_float(double v);
char* miyur_string_from_bool(bool v);
int64_t miyur_int_from_string(const char* s);
double miyur_float_from_string(const char* s);

/* файлы и процессы */
char* miyur_read_file(const char* path);
void miyur_write_file(const char* path, const char* data);
bool miyur_exists(const char* path);
int64_t miyur_system(const char* command);

#ifdef __cplusplus
}
#endif

#endif
