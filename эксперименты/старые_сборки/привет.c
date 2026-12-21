/* сгенерировано компилятором миюр */
#define _CRT_SECURE_NO_WARNINGS
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdlib.h>
#include <string.h>
#include "sreda.h"





static void miyur_rel_4(char** value);
static char* miyur_cpy_4(char* const* value);

static void miyur_rel_4(char** value) {
    if (!value) return;
    miyur_string_free(*value);
    *value = NULL;
}
static char* miyur_cpy_4(char* const* value) {
    if (!value) return NULL;
    return miyur_string_dup(*value);
}

static int64_t miyur_fn_0(void);

static int64_t miyur_fn_0(void)
{
    char* t_1 = miyur_string_dup("\320\237\321\200\320\270\320\262\320\265\321\202, \320\274\320\270\321\200!");
    miyur_print_string(t_1);
    miyur_print_newline();
    char* t_2 = miyur_string_dup("\320\257\320\267\321\213\320\272 \320\274\320\270\321\216\321\200 \321\200\320\260\320\261\320\276\321\202\320\260\320\265\321\202.");
    miyur_print_string(t_2);
    miyur_print_newline();
    int64_t r_3 = (int64_t)(0);
    miyur_rel_4(&t_2);
    miyur_rel_4(&t_1);
    return r_3;
    miyur_rel_4(&t_2);
    miyur_rel_4(&t_1);
    return (int64_t)0;
}

#ifdef _WIN32
int wmain(int argc, wchar_t** wargv)
{
    miyur_start();
    miyur_init_wide(argc, wargv);
    int64_t result = miyur_fn_0();
    miyur_free_args();
    return (int)result;
}
#else
int main(int argc, char** argv)
{
    miyur_start();
    miyur_init_args(argc, argv);
    int64_t result = miyur_fn_0();
    miyur_free_args();
    return (int)result;
}
#endif

