/* сгенерировано компилятором миюр */
#define _CRT_SECURE_NO_WARNINGS
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdlib.h>
#include <string.h>
#include "sreda.h"

typedef struct MiyurStruct_8 MiyurStruct_8;
typedef struct MiyurStruct_15 MiyurStruct_15;
typedef struct MiyurList_7 MiyurList_7;
typedef struct MiyurList_11 MiyurList_11;
typedef struct MiyurList_16 MiyurList_16;

struct MiyurList_7 {
    char** data;
    int64_t len;
    int64_t cap;
};
struct MiyurList_11 {
    int64_t* data;
    int64_t len;
    int64_t cap;
};
struct MiyurList_16 {
    MiyurStruct_15** data;
    int64_t len;
    int64_t cap;
};

struct MiyurStruct_8 {
    int64_t f0;
    int64_t f1;
};
struct MiyurStruct_15 {
    char* f0;
    int64_t f1;
    MiyurList_7* f2;
};

#define MIYUR_CONST_0 ((int64_t)(5))
#define MIYUR_CONST_1 ((double)(3.5))
#define MIYUR_CONST_2 ((bool)(true))

static void miyur_rel_4(char** value);
static char* miyur_cpy_4(char* const* value);
static void miyur_rel_7(MiyurList_7** value);
static MiyurList_7* miyur_cpy_7(MiyurList_7* const* value);
static void miyur_rel_8(MiyurStruct_8** value);
static MiyurStruct_8* miyur_cpy_8(MiyurStruct_8* const* value);
static void miyur_rel_11(MiyurList_11** value);
static MiyurList_11* miyur_cpy_11(MiyurList_11* const* value);
static void miyur_rel_15(MiyurStruct_15** value);
static MiyurStruct_15* miyur_cpy_15(MiyurStruct_15* const* value);
static void miyur_rel_16(MiyurList_16** value);
static MiyurList_16* miyur_cpy_16(MiyurList_16* const* value);

static MiyurList_7* miyur_list_7_new(void) {
    MiyurList_7* l = (MiyurList_7*)miyur_zero_alloc(1, sizeof(MiyurList_7));
    return l;
}
static void miyur_list_7_free(MiyurList_7* l) {
    if (!l) return;
    for (int64_t i = 0; i < l->len; i++) {
        miyur_rel_4(&l->data[i]);
    }
    free(l->data);
    free(l);
}
static void miyur_list_7_clear(MiyurList_7* l) {
    if (!l) return;
    for (int64_t i = 0; i < l->len; i++) {
        miyur_rel_4(&l->data[i]);
    }
    l->len = 0;
}
static void miyur_list_7_add(MiyurList_7* l, char* value) {
    if (!l) miyur_panic("список не создан");
    if (l->len == l->cap) {
        int64_t next = l->cap == 0 ? 8 : l->cap * 2;
        char** data = (char**)realloc(l->data, (size_t)next * sizeof(char*));
        if (!data) miyur_panic("не хватило памяти для списка");
        l->data = data;
        l->cap = next;
    }
    l->data[l->len++] = value;
}
static char* miyur_list_7_pop(MiyurList_7* l) {
    if (!l || l->len == 0) miyur_panic("удаление из пустого списка");
    return l->data[--l->len];
}
static char** miyur_list_7_at(MiyurList_7* l, int64_t index) {
    if (!l || index < 0 || index >= l->len) miyur_panic("индекс за границей списка");
    return &l->data[index];
}
static int64_t miyur_list_7_len(MiyurList_7* l) {
    return l ? l->len : 0;
}
static MiyurList_7* miyur_list_7_copy(MiyurList_7* l) {
    MiyurList_7* r = miyur_list_7_new();
    if (!l) return r;
    for (int64_t i = 0; i < l->len; i++) {
        char* v = miyur_cpy_4(&l->data[i]);
        miyur_list_7_add(r, v);
    }
    return r;
}
static void miyur_rel_7(MiyurList_7** value) {
    if (!value || !*value) return;
    miyur_list_7_free(*value);
    *value = NULL;
}
static MiyurList_7* miyur_cpy_7(MiyurList_7* const* value) {
    if (!value || !*value) return NULL;
    return miyur_list_7_copy(*value);
}

static MiyurList_11* miyur_list_11_new(void) {
    MiyurList_11* l = (MiyurList_11*)miyur_zero_alloc(1, sizeof(MiyurList_11));
    return l;
}
static void miyur_list_11_free(MiyurList_11* l) {
    if (!l) return;
    for (int64_t i = 0; i < l->len; i++) {
    }
    free(l->data);
    free(l);
}
static void miyur_list_11_clear(MiyurList_11* l) {
    if (!l) return;
    for (int64_t i = 0; i < l->len; i++) {
    }
    l->len = 0;
}
static void miyur_list_11_add(MiyurList_11* l, int64_t value) {
    if (!l) miyur_panic("список не создан");
    if (l->len == l->cap) {
        int64_t next = l->cap == 0 ? 8 : l->cap * 2;
        int64_t* data = (int64_t*)realloc(l->data, (size_t)next * sizeof(int64_t));
        if (!data) miyur_panic("не хватило памяти для списка");
        l->data = data;
        l->cap = next;
    }
    l->data[l->len++] = value;
}
static int64_t miyur_list_11_pop(MiyurList_11* l) {
    if (!l || l->len == 0) miyur_panic("удаление из пустого списка");
    return l->data[--l->len];
}
static int64_t* miyur_list_11_at(MiyurList_11* l, int64_t index) {
    if (!l || index < 0 || index >= l->len) miyur_panic("индекс за границей списка");
    return &l->data[index];
}
static int64_t miyur_list_11_len(MiyurList_11* l) {
    return l ? l->len : 0;
}
static MiyurList_11* miyur_list_11_copy(MiyurList_11* l) {
    MiyurList_11* r = miyur_list_11_new();
    if (!l) return r;
    for (int64_t i = 0; i < l->len; i++) {
        int64_t v = l->data[i];
        miyur_list_11_add(r, v);
    }
    return r;
}
static void miyur_rel_11(MiyurList_11** value) {
    if (!value || !*value) return;
    miyur_list_11_free(*value);
    *value = NULL;
}
static MiyurList_11* miyur_cpy_11(MiyurList_11* const* value) {
    if (!value || !*value) return NULL;
    return miyur_list_11_copy(*value);
}

static MiyurList_16* miyur_list_16_new(void) {
    MiyurList_16* l = (MiyurList_16*)miyur_zero_alloc(1, sizeof(MiyurList_16));
    return l;
}
static void miyur_list_16_free(MiyurList_16* l) {
    if (!l) return;
    for (int64_t i = 0; i < l->len; i++) {
        miyur_rel_15(&l->data[i]);
    }
    free(l->data);
    free(l);
}
static void miyur_list_16_clear(MiyurList_16* l) {
    if (!l) return;
    for (int64_t i = 0; i < l->len; i++) {
        miyur_rel_15(&l->data[i]);
    }
    l->len = 0;
}
static void miyur_list_16_add(MiyurList_16* l, MiyurStruct_15* value) {
    if (!l) miyur_panic("список не создан");
    if (l->len == l->cap) {
        int64_t next = l->cap == 0 ? 8 : l->cap * 2;
        MiyurStruct_15** data = (MiyurStruct_15**)realloc(l->data, (size_t)next * sizeof(MiyurStruct_15*));
        if (!data) miyur_panic("не хватило памяти для списка");
        l->data = data;
        l->cap = next;
    }
    l->data[l->len++] = value;
}
static MiyurStruct_15* miyur_list_16_pop(MiyurList_16* l) {
    if (!l || l->len == 0) miyur_panic("удаление из пустого списка");
    return l->data[--l->len];
}
static MiyurStruct_15** miyur_list_16_at(MiyurList_16* l, int64_t index) {
    if (!l || index < 0 || index >= l->len) miyur_panic("индекс за границей списка");
    return &l->data[index];
}
static int64_t miyur_list_16_len(MiyurList_16* l) {
    return l ? l->len : 0;
}
static MiyurList_16* miyur_list_16_copy(MiyurList_16* l) {
    MiyurList_16* r = miyur_list_16_new();
    if (!l) return r;
    for (int64_t i = 0; i < l->len; i++) {
        MiyurStruct_15* v = miyur_cpy_15(&l->data[i]);
        miyur_list_16_add(r, v);
    }
    return r;
}
static void miyur_rel_16(MiyurList_16** value) {
    if (!value || !*value) return;
    miyur_list_16_free(*value);
    *value = NULL;
}
static MiyurList_16* miyur_cpy_16(MiyurList_16* const* value) {
    if (!value || !*value) return NULL;
    return miyur_list_16_copy(*value);
}

static void miyur_rel_4(char** value) {
    if (!value) return;
    miyur_string_free(*value);
    *value = NULL;
}
static char* miyur_cpy_4(char* const* value) {
    if (!value) return NULL;
    return miyur_string_dup(*value);
}

static void miyur_rel_8(MiyurStruct_8** value) {
    if (!value || !*value) return;
    MiyurStruct_8* s = *value;
    free(s);
    *value = NULL;
}
static MiyurStruct_8* miyur_cpy_8(MiyurStruct_8* const* value) {
    if (!value || !*value) return NULL;
    MiyurStruct_8* s = *value;
    MiyurStruct_8* r = (MiyurStruct_8*)miyur_zero_alloc(1, sizeof(MiyurStruct_8));
    r->f0 = s->f0;
    r->f1 = s->f1;
    return r;
}

static void miyur_rel_15(MiyurStruct_15** value) {
    if (!value || !*value) return;
    MiyurStruct_15* s = *value;
    miyur_rel_4(&s->f0);
    miyur_rel_7(&s->f2);
    free(s);
    *value = NULL;
}
static MiyurStruct_15* miyur_cpy_15(MiyurStruct_15* const* value) {
    if (!value || !*value) return NULL;
    MiyurStruct_15* s = *value;
    MiyurStruct_15* r = (MiyurStruct_15*)miyur_zero_alloc(1, sizeof(MiyurStruct_15));
    r->f0 = miyur_cpy_4(&s->f0);
    r->f1 = s->f1;
    r->f2 = miyur_cpy_7(&s->f2);
    return r;
}

static int64_t miyur_fn_0(int64_t v_0, int64_t v_1);
static int64_t miyur_fn_1(int64_t v_2);
static char* miyur_fn_2(char* v_3);
static void miyur_fn_3(MiyurStruct_8** v_4, int64_t v_5, int64_t v_6);
static int64_t miyur_fn_4(MiyurStruct_8** v_7, MiyurStruct_8** v_8);
static void miyur_fn_5(MiyurList_11** v_9);
static int64_t miyur_fn_6(MiyurList_11** v_11);
static int64_t miyur_fn_7(MiyurList_7** v_14);
static int64_t miyur_fn_8(void);

static int64_t miyur_fn_0(int64_t v_0, int64_t v_1)
{
    int64_t r_1 = (v_0 + v_1);
    return r_1;
    return (int64_t)0;
}

static int64_t miyur_fn_1(int64_t v_2)
{
    bool c_2 = (v_2 <= (int64_t)(1));
    if (c_2)
    {
        int64_t r_3 = (int64_t)(1);
        return r_3;
    }
    int64_t r_4 = (v_2 * miyur_fn_1((v_2 - (int64_t)(1))));
    return r_4;
    return (int64_t)0;
}

static char* miyur_fn_2(char* v_3)
{
    char* ret_5 = NULL;
    char* t_6 = miyur_string_dup("\320\237\321\200\320\270\320\262\320\265\321\202, ");
    char* t_7 = miyur_string_concat(t_6, v_3);
    char* t_8 = miyur_string_dup("!");
    char* t_9 = miyur_string_concat(t_7, t_8);
    ret_5 = t_9;
    t_9 = NULL;
    miyur_rel_4(&t_9);
    miyur_rel_4(&t_8);
    miyur_rel_4(&t_7);
    miyur_rel_4(&t_6);
    miyur_rel_4(&v_3);
    return ret_5;
    miyur_rel_4(&t_9);
    miyur_rel_4(&t_8);
    miyur_rel_4(&t_7);
    miyur_rel_4(&t_6);
    miyur_rel_4(&v_3);
    return ret_5;
}

static void miyur_fn_3(MiyurStruct_8** v_4, int64_t v_5, int64_t v_6)
{
    ((*v_4))->f0 = ((*v_4))->f0 + v_5;
    ((*v_4))->f1 = ((*v_4))->f1 + v_6;
    return;
}

static int64_t miyur_fn_4(MiyurStruct_8** v_7, MiyurStruct_8** v_8)
{
    int64_t r_10 = (((((*v_7))->f0 + ((*v_7))->f1) + ((*v_8))->f0) + ((*v_8))->f1);
    return r_10;
    return (int64_t)0;
}

static void miyur_fn_5(MiyurList_11** v_9)
{
    int64_t nap_11 = (int64_t)(0);
    int64_t kon_12 = (int64_t)(3);
    for (int64_t v_10 = nap_11; v_10 < kon_12; v_10++)
    {
        {
            miyur_list_11_add((*v_9), (v_10 * (int64_t)(10)));
        }
    }
    return;
}

static int64_t miyur_fn_6(MiyurList_11** v_11)
{
    int64_t v_12 = (int64_t)(0);
    MiyurList_11* sp_13 = (*v_11);
    int64_t dl_14 = sp_13->len;
    for (int64_t i_15 = 0; i_15 < dl_14; i_15++)
    {
        int64_t v_13 = *miyur_list_11_at(sp_13, i_15);
        {
            v_12 = v_12 + v_13;
        }
    }
    int64_t r_16 = v_12;
    return r_16;
    return (int64_t)0;
}

static int64_t miyur_fn_7(MiyurList_7** v_14)
{
    int64_t r_17 = miyur_list_7_len((*v_14));
    return r_17;
    return (int64_t)0;
}

static int64_t miyur_fn_8(void)
{
    char* t_18 = miyur_string_dup("=== \321\207\320\270\321\201\320\273\320\260 ===");
    miyur_print_string(t_18);
    miyur_print_newline();
    int64_t v_15 = (int64_t)(7);
    int64_t v_16 = (int64_t)(3);
    miyur_print_int((v_15 + v_16));
    miyur_print_newline();
    miyur_print_int((v_15 - v_16));
    miyur_print_newline();
    miyur_print_int((v_15 * v_16));
    miyur_print_newline();
    miyur_print_int((v_15 / v_16));
    miyur_print_newline();
    miyur_print_int((v_15 % v_16));
    miyur_print_newline();
    miyur_print_int(miyur_fn_0((int64_t)(10), (int64_t)(20)));
    miyur_print_newline();
    miyur_print_int(miyur_fn_1((int64_t)(5)));
    miyur_print_newline();
    miyur_print_int((-v_15));
    miyur_print_newline();
    miyur_print_float(((double)(2.5) * (double)(2.0)));
    miyur_print_newline();
    miyur_print_bool(MIYUR_CONST_2);
    miyur_print_newline();
    miyur_print_bool((!MIYUR_CONST_2));
    miyur_print_newline();
    miyur_print_int((MIYUR_CONST_0 * (int64_t)(2)));
    miyur_print_newline();
    miyur_print_float(MIYUR_CONST_1);
    miyur_print_newline();
    char* t_19 = miyur_string_dup("=== \321\201\321\202\321\200\320\276\320\272\320\270 ===");
    miyur_print_string(t_19);
    miyur_print_newline();
    char* t_20 = miyur_string_dup("\320\274\320\270\321\200");
    char* v_17 = t_20;
    t_20 = NULL;
    char* t_21 = miyur_fn_2(v_17);
    v_17 = NULL;
    char* v_18 = t_21;
    t_21 = NULL;
    miyur_print_string(v_18);
    miyur_print_newline();
    char* t_22 = miyur_string_dup("abc");
    char* t_23 = miyur_string_dup("def");
    char* t_24 = miyur_string_concat(t_22, t_23);
    char* v_19 = t_24;
    t_24 = NULL;
    miyur_print_string(v_19);
    miyur_print_newline();
    miyur_print_int(miyur_string_len(v_19));
    miyur_print_newline();
    char* t_25 = miyur_string_sub(v_19, (int64_t)(1), (int64_t)(4));
    miyur_print_string(t_25);
    miyur_print_newline();
    char* t_26 = miyur_string_dup("cd");
    miyur_print_int(miyur_string_find(v_19, t_26));
    miyur_print_newline();
    char* t_27 = miyur_string_dup("zz");
    miyur_print_int(miyur_string_find(v_19, t_27));
    miyur_print_newline();
    char* t_28 = miyur_string_dup("abc");
    char* t_29 = miyur_string_dup("abc");
    miyur_print_bool(miyur_string_eq(t_28, t_29));
    miyur_print_newline();
    char* t_30 = miyur_string_dup("abc");
    char* t_31 = miyur_string_dup("abd");
    miyur_print_bool((!miyur_string_eq(t_30, t_31)));
    miyur_print_newline();
    char* t_32 = miyur_string_dup("A");
    char* t_33 = miyur_string_dup("B");
    miyur_print_bool((miyur_string_cmp(t_32, t_33) < 0));
    miyur_print_newline();
    char* t_34 = miyur_string_from_int((int64_t)(123));
    miyur_print_string(t_34);
    miyur_print_newline();
    char* t_35 = miyur_string_dup("456");
    miyur_print_int(miyur_int_from_string(t_35));
    miyur_print_newline();
    char* t_36 = miyur_string_dup("2.5");
    miyur_print_float(miyur_float_from_string(t_36));
    miyur_print_newline();
    char* t_37 = miyur_string_dup("A");
    miyur_print_int(miyur_string_byte(t_37, (int64_t)(0)));
    miyur_print_newline();
    char* t_38 = miyur_string_dup("=== \321\201\320\277\320\270\321\201\320\272\320\270 ===");
    miyur_print_string(t_38);
    miyur_print_newline();
    MiyurList_11* t_39 = miyur_list_11_new();
    miyur_list_11_add(t_39, (int64_t)(10));
    miyur_list_11_add(t_39, (int64_t)(20));
    miyur_list_11_add(t_39, (int64_t)(30));
    MiyurList_11* v_20 = t_39;
    t_39 = NULL;
    miyur_print_int(miyur_list_11_len(v_20));
    miyur_print_newline();
    miyur_print_int((*miyur_list_11_at(v_20, (int64_t)(0))));
    miyur_print_newline();
    miyur_print_int((*miyur_list_11_at(v_20, (int64_t)(2))));
    miyur_print_newline();
    miyur_list_11_add(v_20, (int64_t)(40));
    miyur_print_int((*miyur_list_11_at(v_20, (int64_t)(3))));
    miyur_print_newline();
    (*miyur_list_11_at(v_20, (int64_t)(1))) = (int64_t)(25);
    miyur_print_int((*miyur_list_11_at(v_20, (int64_t)(1))));
    miyur_print_newline();
    int64_t v_21 = miyur_list_11_pop(v_20);
    miyur_print_int(v_21);
    miyur_print_newline();
    miyur_print_int(miyur_list_11_len(v_20));
    miyur_print_newline();
    MiyurList_7* t_40 = miyur_list_7_new();
    MiyurList_7* v_22 = t_40;
    t_40 = NULL;
    miyur_print_int(miyur_list_7_len(v_22));
    miyur_print_newline();
    char* t_41 = miyur_string_dup("\321\200\320\260\320\267");
    miyur_list_7_add(v_22, t_41);
    t_41 = NULL;
    char* t_42 = miyur_string_dup("\320\264\320\262\320\260");
    miyur_list_7_add(v_22, t_42);
    t_42 = NULL;
    MiyurList_7* sp_43 = v_22;
    int64_t dl_44 = sp_43->len;
    for (int64_t i_45 = 0; i_45 < dl_44; i_45++)
    {
        char* v_23 = miyur_cpy_4(miyur_list_7_at(sp_43, i_45));
        {
            miyur_print_string(v_23);
            miyur_print_newline();
        }
        miyur_rel_4(&v_23);
    }
    miyur_print_int(miyur_fn_7(&(v_22)));
    miyur_print_newline();
    miyur_list_7_clear(v_22);
    miyur_print_int(miyur_list_7_len(v_22));
    miyur_print_newline();
    MiyurList_11* t_46 = miyur_list_11_new();
    MiyurList_11* v_24 = t_46;
    t_46 = NULL;
    miyur_fn_5(&(v_24));
    miyur_print_int(miyur_fn_6(&(v_24)));
    miyur_print_newline();
    int64_t nap_47 = 0;
    int64_t kon_48 = (int64_t)(3);
    for (int64_t v_25 = nap_47; v_25 < kon_48; v_25++)
    {
        {
            miyur_print_int(v_25);
            miyur_print_newline();
        }
    }
    char* t_49 = miyur_string_dup("=== \321\201\321\202\321\200\321\203\320\272\321\202\321\203\321\200\321\213 ===");
    miyur_print_string(t_49);
    miyur_print_newline();
    MiyurStruct_8* t_50 = (MiyurStruct_8*)miyur_zero_alloc(1, sizeof(MiyurStruct_8));
    t_50->f0 = (int64_t)(1);
    t_50->f1 = (int64_t)(2);
    MiyurStruct_8* v_26 = t_50;
    t_50 = NULL;
    MiyurStruct_8* t_51 = (MiyurStruct_8*)miyur_zero_alloc(1, sizeof(MiyurStruct_8));
    t_51->f1 = (int64_t)(10);
    t_51->f0 = (int64_t)(20);
    MiyurStruct_8* v_27 = t_51;
    t_51 = NULL;
    miyur_fn_3(&(v_26), (int64_t)(5), (-(int64_t)(1)));
    miyur_print_int((v_26)->f0);
    miyur_print_newline();
    miyur_print_int((v_26)->f1);
    miyur_print_newline();
    miyur_print_int(miyur_fn_4(&(v_26), &(v_27)));
    miyur_print_newline();
    MiyurStruct_15* t_52 = (MiyurStruct_15*)miyur_zero_alloc(1, sizeof(MiyurStruct_15));
    char* t_53 = miyur_string_dup("\320\220\320\275\321\217");
    t_52->f0 = t_53;
    t_53 = NULL;
    t_52->f1 = (int64_t)(5);
    MiyurList_7* t_54 = miyur_list_7_new();
    char* t_55 = miyur_string_dup("\320\276\321\202\320\273\320\270\321\207\320\275\320\270\320\272");
    miyur_list_7_add(t_54, t_55);
    t_55 = NULL;
    char* t_56 = miyur_string_dup("\321\201\321\202\320\260\321\200\320\276\321\201\321\202\320\260");
    miyur_list_7_add(t_54, t_56);
    t_56 = NULL;
    t_52->f2 = t_54;
    t_54 = NULL;
    MiyurStruct_15* v_28 = t_52;
    t_52 = NULL;
    miyur_print_string((v_28)->f0);
    miyur_print_newline();
    miyur_print_int((v_28)->f1);
    miyur_print_newline();
    miyur_print_int(miyur_list_7_len((v_28)->f2));
    miyur_print_newline();
    miyur_print_string((*miyur_list_7_at((v_28)->f2, (int64_t)(0))));
    miyur_print_newline();
    char* t_57 = miyur_string_dup("\320\221\320\276\321\200\321\217");
    miyur_rel_4(&((v_28)->f0));
    (v_28)->f0 = t_57;
    t_57 = NULL;
    miyur_print_string((v_28)->f0);
    miyur_print_newline();
    MiyurStruct_15* t_58 = miyur_cpy_15(&v_28);
    MiyurStruct_15* v_29 = t_58;
    t_58 = NULL;
    char* t_59 = miyur_string_dup("\320\275\320\276\320\262\321\213\320\271");
    miyur_list_7_add((v_28)->f2, t_59);
    t_59 = NULL;
    miyur_print_int(miyur_list_7_len((v_28)->f2));
    miyur_print_newline();
    miyur_print_int(miyur_list_7_len((v_29)->f2));
    miyur_print_newline();
    MiyurStruct_15* v_30 = v_28;
    v_28 = NULL;
    miyur_print_string((v_30)->f0);
    miyur_print_newline();
    MiyurList_16* t_60 = miyur_list_16_new();
    MiyurList_16* v_31 = t_60;
    t_60 = NULL;
    MiyurStruct_15* t_61 = (MiyurStruct_15*)miyur_zero_alloc(1, sizeof(MiyurStruct_15));
    char* t_62 = miyur_string_dup("\320\222\320\265\321\200\320\260");
    t_61->f0 = t_62;
    t_62 = NULL;
    t_61->f1 = (int64_t)(4);
    MiyurList_7* t_63 = miyur_list_7_new();
    t_61->f2 = t_63;
    t_63 = NULL;
    miyur_list_16_add(v_31, t_61);
    t_61 = NULL;
    MiyurStruct_15* t_64 = (MiyurStruct_15*)miyur_zero_alloc(1, sizeof(MiyurStruct_15));
    char* t_65 = miyur_string_dup("\320\223\320\273\320\265\320\261");
    t_64->f0 = t_65;
    t_65 = NULL;
    t_64->f1 = (int64_t)(3);
    MiyurList_7* t_66 = miyur_list_7_new();
    char* t_67 = miyur_string_dup("\320\275\320\276\320\262\320\270\321\207\320\276\320\272");
    miyur_list_7_add(t_66, t_67);
    t_67 = NULL;
    t_64->f2 = t_66;
    t_66 = NULL;
    miyur_list_16_add(v_31, t_64);
    t_64 = NULL;
    MiyurList_16* sp_68 = v_31;
    int64_t dl_69 = sp_68->len;
    for (int64_t i_70 = 0; i_70 < dl_69; i_70++)
    {
        MiyurStruct_15* v_32 = miyur_cpy_15(miyur_list_16_at(sp_68, i_70));
        {
            miyur_print_string((v_32)->f0);
            miyur_print_newline();
            miyur_print_int((v_32)->f1);
            miyur_print_newline();
            miyur_print_int(miyur_list_7_len((v_32)->f2));
            miyur_print_newline();
        }
        miyur_rel_15(&v_32);
    }
    char* t_71 = miyur_string_dup("=== \321\206\320\270\320\272\320\273\321\213 ===");
    miyur_print_string(t_71);
    miyur_print_newline();
    int64_t v_33 = (int64_t)(0);
    while (1)
    {
        bool c_72 = (v_33 < MIYUR_CONST_0);
        if (!c_72)
        {
            break;
        }
        {
            v_33 = v_33 + (int64_t)(1);
            bool c_73 = (v_33 == (int64_t)(3));
            if (c_73)
            {
                continue;
            }
            bool c_74 = (v_33 == (int64_t)(5));
            if (c_74)
            {
                break;
            }
            miyur_print_int(v_33);
            miyur_print_newline();
        }
    }
    miyur_print_int(v_33);
    miyur_print_newline();
    char* t_75 = miyur_string_dup("=== \321\204\320\260\320\271\320\273\321\213 ===");
    miyur_print_string(t_75);
    miyur_print_newline();
    char* t_76 = miyur_string_dup("\321\201\320\261\320\276\321\200\320\272\320\260/\320\277\321\200\320\276\320\262\320\265\321\200\320\272\320\260_\320\274\320\270\321\216\321\200.txt");
    char* v_34 = t_76;
    t_76 = NULL;
    char* t_77 = miyur_string_dup("\321\201\321\202\321\200\320\276\320\272\320\260 \320\270\320\267 \321\204\320\260\320\271\320\273\320\260");
    miyur_write_file(v_34, t_77);
    miyur_print_bool(miyur_exists(v_34));
    miyur_print_newline();
    char* t_78 = miyur_read_file(v_34);
    char* v_35 = t_78;
    t_78 = NULL;
    miyur_print_string(v_35);
    miyur_print_newline();
    miyur_print_int(miyur_string_len(v_35));
    miyur_print_newline();
    char* t_79 = miyur_string_dup("=== \320\263\320\276\321\202\320\276\320\262\320\276 ===");
    miyur_print_string(t_79);
    miyur_print_newline();
    int64_t r_80 = (int64_t)(0);
    miyur_rel_4(&t_79);
    miyur_rel_4(&v_35);
    miyur_rel_4(&t_78);
    miyur_rel_4(&t_77);
    miyur_rel_4(&v_34);
    miyur_rel_4(&t_76);
    miyur_rel_4(&t_75);
    miyur_rel_4(&t_71);
    miyur_rel_4(&t_67);
    miyur_rel_7(&t_66);
    miyur_rel_4(&t_65);
    miyur_rel_15(&t_64);
    miyur_rel_7(&t_63);
    miyur_rel_4(&t_62);
    miyur_rel_15(&t_61);
    miyur_rel_16(&v_31);
    miyur_rel_16(&t_60);
    miyur_rel_15(&v_30);
    miyur_rel_4(&t_59);
    miyur_rel_15(&v_29);
    miyur_rel_15(&t_58);
    miyur_rel_4(&t_57);
    miyur_rel_15(&v_28);
    miyur_rel_4(&t_56);
    miyur_rel_4(&t_55);
    miyur_rel_7(&t_54);
    miyur_rel_4(&t_53);
    miyur_rel_15(&t_52);
    miyur_rel_8(&v_27);
    miyur_rel_8(&t_51);
    miyur_rel_8(&v_26);
    miyur_rel_8(&t_50);
    miyur_rel_4(&t_49);
    miyur_rel_11(&v_24);
    miyur_rel_11(&t_46);
    miyur_rel_4(&t_42);
    miyur_rel_4(&t_41);
    miyur_rel_7(&v_22);
    miyur_rel_7(&t_40);
    miyur_rel_11(&v_20);
    miyur_rel_11(&t_39);
    miyur_rel_4(&t_38);
    miyur_rel_4(&t_37);
    miyur_rel_4(&t_36);
    miyur_rel_4(&t_35);
    miyur_rel_4(&t_34);
    miyur_rel_4(&t_33);
    miyur_rel_4(&t_32);
    miyur_rel_4(&t_31);
    miyur_rel_4(&t_30);
    miyur_rel_4(&t_29);
    miyur_rel_4(&t_28);
    miyur_rel_4(&t_27);
    miyur_rel_4(&t_26);
    miyur_rel_4(&t_25);
    miyur_rel_4(&v_19);
    miyur_rel_4(&t_24);
    miyur_rel_4(&t_23);
    miyur_rel_4(&t_22);
    miyur_rel_4(&v_18);
    miyur_rel_4(&t_21);
    miyur_rel_4(&v_17);
    miyur_rel_4(&t_20);
    miyur_rel_4(&t_19);
    miyur_rel_4(&t_18);
    return r_80;
    miyur_rel_4(&t_79);
    miyur_rel_4(&v_35);
    miyur_rel_4(&t_78);
    miyur_rel_4(&t_77);
    miyur_rel_4(&v_34);
    miyur_rel_4(&t_76);
    miyur_rel_4(&t_75);
    miyur_rel_4(&t_71);
    miyur_rel_4(&t_67);
    miyur_rel_7(&t_66);
    miyur_rel_4(&t_65);
    miyur_rel_15(&t_64);
    miyur_rel_7(&t_63);
    miyur_rel_4(&t_62);
    miyur_rel_15(&t_61);
    miyur_rel_16(&v_31);
    miyur_rel_16(&t_60);
    miyur_rel_15(&v_30);
    miyur_rel_4(&t_59);
    miyur_rel_15(&v_29);
    miyur_rel_15(&t_58);
    miyur_rel_4(&t_57);
    miyur_rel_15(&v_28);
    miyur_rel_4(&t_56);
    miyur_rel_4(&t_55);
    miyur_rel_7(&t_54);
    miyur_rel_4(&t_53);
    miyur_rel_15(&t_52);
    miyur_rel_8(&v_27);
    miyur_rel_8(&t_51);
    miyur_rel_8(&v_26);
    miyur_rel_8(&t_50);
    miyur_rel_4(&t_49);
    miyur_rel_11(&v_24);
    miyur_rel_11(&t_46);
    miyur_rel_4(&t_42);
    miyur_rel_4(&t_41);
    miyur_rel_7(&v_22);
    miyur_rel_7(&t_40);
    miyur_rel_11(&v_20);
    miyur_rel_11(&t_39);
    miyur_rel_4(&t_38);
    miyur_rel_4(&t_37);
    miyur_rel_4(&t_36);
    miyur_rel_4(&t_35);
    miyur_rel_4(&t_34);
    miyur_rel_4(&t_33);
    miyur_rel_4(&t_32);
    miyur_rel_4(&t_31);
    miyur_rel_4(&t_30);
    miyur_rel_4(&t_29);
    miyur_rel_4(&t_28);
    miyur_rel_4(&t_27);
    miyur_rel_4(&t_26);
    miyur_rel_4(&t_25);
    miyur_rel_4(&v_19);
    miyur_rel_4(&t_24);
    miyur_rel_4(&t_23);
    miyur_rel_4(&t_22);
    miyur_rel_4(&v_18);
    miyur_rel_4(&t_21);
    miyur_rel_4(&v_17);
    miyur_rel_4(&t_20);
    miyur_rel_4(&t_19);
    miyur_rel_4(&t_18);
    return (int64_t)0;
}

#ifdef _WIN32
int wmain(int argc, wchar_t** wargv)
{
    miyur_start();
    miyur_init_wide(argc, wargv);
    int64_t result = miyur_fn_8();
    miyur_free_args();
    return (int)result;
}
#else
int main(int argc, char** argv)
{
    miyur_start();
    miyur_init_args(argc, argv);
    int64_t result = miyur_fn_8();
    miyur_free_args();
    return (int)result;
}
#endif

