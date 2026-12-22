/* Стресс-тест MiyurDictRaw (среда/sreda.c): запускается тестом проверить_словарь.py под ASAN/UBSAN. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "sreda.h"
#define KEYS 700
static void check(int cond, const char* msg) { if (!cond) { fprintf(stderr, "FAIL: %s\n", msg); exit(1); } }

static void run(int kind, unsigned seed, int ops) {
    MiyurDictRaw r; miyur_dict_init(&r, kind == MIYUR_KEY_INT ? sizeof(int64_t) : sizeof(char*), sizeof(int64_t), kind);
    int present[KEYS] = {0}; int64_t val[KEYS] = {0}; long seq[KEYS] = {0}; long clock = 0; int live = 0;
    srand(seed);
    for (int op = 0; op < ops; op++) {
        int k = rand() % KEYS, action = rand() % 10;
        char name[32]; snprintf(name, sizeof name, "ключ-%d", k);
        int64_t ik = (int64_t)k * 1000003; char* sk = miyur_string_dup(name);
        const void* key = kind == MIYUR_KEY_INT ? (const void*)&ik : (const void*)&sk;
        int64_t e = miyur_dict_find(&r, key);
        check((e >= 0) == present[k], "find согласован с моделью");
        if (action < 6) { /* вставка/перезапись */
            int64_t v = (int64_t)op;
            if (e >= 0) { ((int64_t*)r.vals)[e] = v; miyur_string_free(sk); }
            else { miyur_dict_append(&r, key, &v); if (kind == MIYUR_KEY_INT) {} seq[k] = ++clock; live++; present[k] = 1; if (kind == MIYUR_KEY_STRING) sk = NULL; else miyur_string_free(sk); }
            val[k] = v;
        } else if (action < 9) { /* удаление */
            if (e >= 0) { if (kind == MIYUR_KEY_STRING) miyur_string_free(*(char**)(r.keys + (size_t)e * r.key_size)); miyur_dict_kill(&r, e); present[k] = 0; live--; }
            miyur_string_free(sk);
        } else { /* чтение */
            if (e >= 0) check(((int64_t*)r.vals)[e] == val[k], "значение");
            miyur_string_free(sk);
        }
        if (op % 997 == 0) {
            check(r.count == live, "count");
            long last = 0; int seen = 0;
            for (int64_t i = 0; i < r.used; i++) {
                if (!r.live[i]) continue;
                int kk; if (kind == MIYUR_KEY_INT) kk = (int)(*(int64_t*)(r.keys + i * r.key_size) / 1000003);
                else kk = atoi(*(char**)(r.keys + i * r.key_size) + strlen("ключ-"));
                check(present[kk], "живая запись есть в модели");
                check(seq[kk] > last, "порядок вставки сохраняется"); last = seq[kk]; seen++;
            }
            check(seen == live, "обход видит все живые");
        }
    }
    if (kind == MIYUR_KEY_STRING)
        for (int64_t i = 0; i < r.used; i++) if (r.live[i]) miyur_string_free(*(char**)(r.keys + i * r.key_size));
    miyur_dict_release(&r);
}
int main(void) {
    for (unsigned s = 1; s <= 6; s++) { run(MIYUR_KEY_INT, s, 60000); run(MIYUR_KEY_STRING, s * 7, 60000); }
    /* только вставки до роста и полное удаление */
    MiyurDictRaw r; miyur_dict_init(&r, sizeof(int64_t), sizeof(int64_t), MIYUR_KEY_INT);
    for (int64_t i = 0; i < 100000; i++) { int64_t v = i * 2; miyur_dict_append(&r, &i, &v); }
    check(r.count == 100000, "рост");
    for (int64_t i = 0; i < 100000; i++) { int64_t e = miyur_dict_find(&r, &i); check(e >= 0 && ((int64_t*)r.vals)[e] == i * 2, "поиск после роста"); }
    for (int64_t i = 0; i < 100000; i++) miyur_dict_kill(&r, miyur_dict_find(&r, &i));
    check(r.count == 0 && r.used == 0, "полное удаление сбрасывает таблицу");
    miyur_dict_release(&r);
    puts("словарь: ок");
    return 0;
}
