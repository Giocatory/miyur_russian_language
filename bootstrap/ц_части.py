# Формирование общих частей C-кода: типы, списки, владение, память.
from общее import (
    ТЦ_ЦЕЛ, ТЦ_ВЕЩ, ТЦ_ЛОГ, ТЦ_СТРОКА, ТЦ_НИЧТО, ТЦ_ДИАПАЗОН,
    ТЦ_СПИСОК, ТЦ_СТРУКТУРА, ТЦ_ССЫЛКА, ТЦ_ССЫЛКА_ИЗМ, ТЦ_ПЕРЕЧИСЛЕНИЕ, ТЦ_СЛОВАРЬ,
)
from типы import ТаблицаТипов
from разбор import Программа


def c_строка(s: str) -> str:
    """Строковый литерал C с октальными escape-последовательностями UTF-8."""
    данные = s.encode("utf-8")
    части = ['"']
    for b in данные:
        if b == 0x22: части.append('\\"')
        elif b == 0x5C: части.append("\\\\")
        elif b == 0x0A: части.append("\\n")
        elif b == 0x0D: части.append("\\r")
        elif b == 0x09: части.append("\\t")
        elif 32 <= b < 127: части.append(chr(b))
        else: части.append("\\%03o" % b)
    части.append('"')
    return "".join(части)


class ЦТипы:
    def __init__(self, прог: Программа):
        self.прог = прог
        self.т: ТаблицаТипов = прог.типы
        self.структуры = {с.тип: с for с in прог.структуры}
        self.списки = [и for и, т in enumerate(self.т.типы) if т.вид == ТЦ_СПИСОК]
        self.словари = [и for и, т in enumerate(self.т.типы) if т.вид == ТЦ_СЛОВАРЬ]
        self.собственные = set()
        self.собственные.add(self.т.строка)
        for и in self.списки:
            self.собственные.add(и)
        for и in self.словари:
            self.собственные.add(и)
        for с in прог.структуры:
            self.собственные.add(с.тип)

    def c_тип(self, ид: int, для_поля: bool = False) -> str:
        т = self.т.получить(ид)
        if т.вид == ТЦ_ЦЕЛ or т.вид == ТЦ_ПЕРЕЧИСЛЕНИЕ: return "int64_t"
        if т.вид == ТЦ_ВЕЩ: return "double"
        if т.вид == ТЦ_ЛОГ: return "bool"
        if т.вид == ТЦ_СТРОКА: return "char*"
        if т.вид == ТЦ_НИЧТО: return "void"
        if т.вид == ТЦ_ДИАПАЗОН: return "void"
        if т.вид == ТЦ_СПИСОК: return f"MiyurList_{ид}*"
        if т.вид == ТЦ_СЛОВАРЬ: return f"MiyurDict_{ид}*"
        if т.вид == ТЦ_СТРУКТУРА: return f"MiyurStruct_{ид}*"
        if т.вид in (ТЦ_ССЫЛКА, ТЦ_ССЫЛКА_ИЗМ):
            баз = self.c_тип(т.элемент)
            return баз + "*"
        return "void*"

    def c_база(self, ид: int) -> str:
        return self.c_тип(ид)

    def собственный(self, ид: int) -> bool:
        return ид in self.собственные

    def rel(self, ид: int) -> str:
        return f"miyur_rel_{ид}"

    def cpy(self, ид: int) -> str:
        return f"miyur_cpy_{ид}"

    def c_поле(self, ид: int, индекс: int) -> str:
        return f"f{индекс}"

    # ---- объявления типов ----
    def объявления(self) -> list[str]:
        л: list[str] = []
        л.append("/* сгенерировано компилятором миюр */")
        л.append("#define _CRT_SECURE_NO_WARNINGS")
        л.append("#include <stdint.h>")
        л.append("#include <stdbool.h>")
        л.append("#include <stddef.h>")
        л.append("#include <stdlib.h>")
        л.append("#include <string.h>")
        л.append('#include "sreda.h"')
        л.append("")
        for с in self.прог.структуры:
            л.append(f"typedef struct MiyurStruct_{с.тип} MiyurStruct_{с.тип};")
        for и in self.списки:
            л.append(f"typedef struct MiyurList_{и} MiyurList_{и};")
        for и in self.словари:
            л.append(f"typedef struct MiyurDict_{и} MiyurDict_{и};")
        л.append("")
        for и in self.списки:
            т = self.т.получить(и)
            э = self.c_тип(т.элемент)
            л.append(f"struct MiyurList_{и} {{")
            л.append(f"    {э}* data;")
            л.append("    int64_t len;")
            л.append("    int64_t cap;")
            л.append("};")
        for и in self.словари:
            л.append(f"struct MiyurDict_{и} {{")
            л.append("    MiyurDictRaw raw;")
            л.append("};")
        л.append("")
        for с in self.прог.структуры:
            л.append(f"struct MiyurStruct_{с.тип} {{")
            for и, тип in enumerate(с.типы_полей):
                л.append(f"    {self.c_тип(тип)} f{и};")
            л.append("};")
        л.append("")
        # Имена вариантов для печати и строка(...); без перечислений вывод не меняется.
        for п in self.прог.перечисления:
            имена = ", ".join(c_строка(в) for в in п.варианты)
            л.append(f"static const char* const miyur_enum_names_{п.тип}[] = {{ {имена} }};")
        if self.прог.перечисления:
            л.append("")
        return л

    # ---- функции памяти ----
    def функции_памяти(self) -> list[str]:
        л: list[str] = []
        for ид in sorted(self.собственные):
            л.append(f"static void {self.rel(ид)}({self.c_тип(ид)}* value);")
            л.append(f"static {self.c_тип(ид)} {self.cpy(ид)}({self.c_тип(ид)} const* value);")
        л.append("")
        for и in self.списки:
            self.функции_списка(л, и)
        for и in self.словари:
            self.функции_словаря(л, и)
        self.функции_строки(л)
        for с in self.прог.структуры:
            self.функции_структуры(л, с)
        return л

    def функции_словаря(self, л: list[str], ид: int):
        """Типизированные обёртки над MiyurDictRaw: владение ключами и значениями."""
        т = self.т.получить(ид)
        к = self.т.ключ_словаря(ид)
        з = т.элемент
        кц, зц = self.c_тип(к), self.c_тип(з)
        н = ид
        имя = f"MiyurDict_{н}"
        вид_ключа = "MIYUR_KEY_STRING" if к == self.т.строка else "MIYUR_KEY_INT"
        собств_к = к in self.собственные
        собств_з = з in self.собственные
        список_ключей = self.т.список(к)
        ключи = f"(({кц}*)d->raw.keys)"
        значения = f"(({зц}*)d->raw.vals)"

        def освободить(пустой: str = ""):
            строки = []
            if собств_к:
                строки.append(f"{self.rel(к)}(&{ключи}[{{e}}]);")
            if собств_з:
                строки.append(f"{self.rel(з)}(&{значения}[{{e}}]);")
            return строки

        л.append(f"static {имя}* miyur_dict_{н}_new(void) {{")
        л.append(f"    {имя}* d = ({имя}*)miyur_zero_alloc(1, sizeof({имя}));")
        л.append(f"    miyur_dict_init(&d->raw, sizeof({кц}), sizeof({зц}), {вид_ключа});")
        л.append("    return d;")
        л.append("}")
        л.append(f"static void miyur_dict_{н}_clear({имя}* d) {{")
        л.append("    if (!d) return;")
        л.append("    for (int64_t i = 0; i < d->raw.used; i++) {")
        л.append("        if (!d->raw.live[i]) continue;")
        for с in освободить():
            л.append("        " + с.replace("{e}", "i"))
        л.append("    }")
        л.append("    miyur_dict_reset(&d->raw);")
        л.append("}")
        л.append(f"static void miyur_dict_{н}_free({имя}* d) {{")
        л.append("    if (!d) return;")
        л.append(f"    miyur_dict_{н}_clear(d);")
        л.append("    miyur_dict_release(&d->raw);")
        л.append("    free(d);")
        л.append("}")
        л.append(f"static void miyur_dict_{н}_put({имя}* d, {кц} key, {зц} value) {{")
        л.append('    if (!d) miyur_panic("словарь не создан");')
        л.append("    int64_t e = miyur_dict_find(&d->raw, &key);")
        л.append("    if (e >= 0) {")
        if собств_к:
            л.append(f"        {self.rel(к)}(&key);")
        if собств_з:
            л.append(f"        {self.rel(з)}(&{значения}[e]);")
        л.append(f"        {значения}[e] = value;")
        л.append("        return;")
        л.append("    }")
        л.append("    miyur_dict_append(&d->raw, &key, &value);")
        л.append("}")
        л.append(f"static {зц}* miyur_dict_{н}_at({имя}* d, {кц} key) {{")
        л.append('    if (!d) miyur_panic("словарь не создан");')
        л.append("    int64_t e = miyur_dict_find(&d->raw, &key);")
        л.append('    if (e < 0) miyur_panic("ключ не найден в словаре");')
        л.append(f"    return &{значения}[e];")
        л.append("}")
        л.append(f"static bool miyur_dict_{н}_has({имя}* d, {кц} key) {{")
        л.append("    return d && miyur_dict_find(&d->raw, &key) >= 0;")
        л.append("}")
        л.append(f"static bool miyur_dict_{н}_remove({имя}* d, {кц} key) {{")
        л.append("    if (!d) return false;")
        л.append("    int64_t e = miyur_dict_find(&d->raw, &key);")
        л.append("    if (e < 0) return false;")
        for с in освободить():
            л.append("    " + с.replace("{e}", "e"))
        л.append("    miyur_dict_kill(&d->raw, e);")
        л.append("    return true;")
        л.append("}")
        л.append(f"static int64_t miyur_dict_{н}_len({имя}* d) {{")
        л.append("    return d ? d->raw.count : 0;")
        л.append("}")
        л.append(f"static MiyurList_{список_ключей}* miyur_dict_{н}_keys({имя}* d) {{")
        л.append(f"    MiyurList_{список_ключей}* r = miyur_list_{список_ключей}_new();")
        л.append("    if (!d) return r;")
        л.append("    for (int64_t i = 0; i < d->raw.used; i++) {")
        л.append("        if (!d->raw.live[i]) continue;")
        if собств_к:
            л.append(f"        {кц} k = {self.cpy(к)}(&{ключи}[i]);")
        else:
            л.append(f"        {кц} k = {ключи}[i];")
        л.append(f"        miyur_list_{список_ключей}_add(r, k);")
        л.append("    }")
        л.append("    return r;")
        л.append("}")
        л.append(f"static {имя}* miyur_dict_{н}_copy({имя}* d) {{")
        л.append(f"    {имя}* r = miyur_dict_{н}_new();")
        л.append("    if (!d) return r;")
        л.append("    for (int64_t i = 0; i < d->raw.used; i++) {")
        л.append("        if (!d->raw.live[i]) continue;")
        if собств_к:
            л.append(f"        {кц} k = {self.cpy(к)}(&{ключи}[i]);")
        else:
            л.append(f"        {кц} k = {ключи}[i];")
        if собств_з:
            л.append(f"        {зц} v = {self.cpy(з)}(&{значения}[i]);")
        else:
            л.append(f"        {зц} v = {значения}[i];")
        л.append("        miyur_dict_append(&r->raw, &k, &v);")
        л.append("    }")
        л.append("    return r;")
        л.append("}")
        л.append(f"static void {self.rel(ид)}({имя}** value) {{")
        л.append("    if (!value || !*value) return;")
        л.append(f"    miyur_dict_{н}_free(*value);")
        л.append("    *value = NULL;")
        л.append("}")
        л.append(f"static {имя}* {self.cpy(ид)}({имя}* const* value) {{")
        л.append("    if (!value || !*value) return NULL;")
        л.append(f"    return miyur_dict_{н}_copy(*value);")
        л.append("}")
        л.append("")

    def функции_строки(self, л: list[str]):
        л.append("static void miyur_rel_4(char** value) {")
        л.append("    if (!value) return;")
        л.append("    miyur_string_free(*value);")
        л.append("    *value = NULL;")
        л.append("}")
        л.append("static char* miyur_cpy_4(char* const* value) {")
        л.append("    if (!value) return NULL;")
        л.append("    return miyur_string_dup(*value);")
        л.append("}")
        л.append("")

    def функции_списка(self, л: list[str], ид: int):
        т = self.т.получить(ид)
        э = т.элемент
        эц = self.c_тип(э)
        имя = f"MiyurList_{ид}"
        л.append(f"static {имя}* miyur_list_{ид}_new(void) {{")
        л.append(f"    {имя}* l = ({имя}*)miyur_zero_alloc(1, sizeof({имя}));")
        л.append("    return l;")
        л.append("}")
        л.append(f"static void miyur_list_{ид}_free({имя}* l) {{")
        л.append("    if (!l) return;")
        л.append("    for (int64_t i = 0; i < l->len; i++) {")
        if self.собственный(э):
            л.append(f"        {self.rel(э)}(&l->data[i]);")
        л.append("    }")
        л.append("    free(l->data);")
        л.append("    free(l);")
        л.append("}")
        л.append(f"static void miyur_list_{ид}_clear({имя}* l) {{")
        л.append("    if (!l) return;")
        л.append("    for (int64_t i = 0; i < l->len; i++) {")
        if self.собственный(э):
            л.append(f"        {self.rel(э)}(&l->data[i]);")
        л.append("    }")
        л.append("    l->len = 0;")
        л.append("}")
        л.append(f"static void miyur_list_{ид}_add({имя}* l, {эц} value) {{")
        л.append("    if (!l) miyur_panic(\"список не создан\");")
        л.append("    if (l->len == l->cap) {")
        л.append("        if (l->cap > INT64_MAX / 2) miyur_panic(\"слишком большой список\");")
        л.append("        int64_t next = l->cap == 0 ? 8 : l->cap * 2;")
        л.append(f"        if ((uint64_t)next > SIZE_MAX / sizeof({эц})) miyur_panic(\"слишком большой список\");")
        л.append(f"        {эц}* data = ({эц}*)realloc(l->data, (size_t)next * sizeof({эц}));")
        л.append("        if (!data) miyur_panic(\"не хватило памяти для списка\");")
        л.append("        l->data = data;")
        л.append("        l->cap = next;")
        л.append("    }")
        л.append("    l->data[l->len++] = value;")
        л.append("}")
        л.append(f"static {эц} miyur_list_{ид}_pop({имя}* l) {{")
        л.append("    if (!l || l->len == 0) miyur_panic(\"удаление из пустого списка\");")
        л.append("    return l->data[--l->len];")
        л.append("}")
        л.append(f"static {эц}* miyur_list_{ид}_at({имя}* l, int64_t index) {{")
        л.append("    if (!l || index < 0 || index >= l->len) miyur_panic(\"индекс за границей списка\");")
        л.append("    return &l->data[index];")
        л.append("}")
        л.append(f"static int64_t miyur_list_{ид}_len({имя}* l) {{")
        л.append("    return l ? l->len : 0;")
        л.append("}")
        л.append(f"static {имя}* miyur_list_{ид}_copy({имя}* l) {{")
        л.append(f"    {имя}* r = miyur_list_{ид}_new();")
        л.append("    if (!l) return r;")
        л.append("    for (int64_t i = 0; i < l->len; i++) {")
        if self.собственный(э):
            л.append(f"        {эц} v = {self.cpy(э)}(&l->data[i]);")
        else:
            л.append(f"        {эц} v = l->data[i];")
        л.append(f"        miyur_list_{ид}_add(r, v);")
        л.append("    }")
        л.append("    return r;")
        л.append("}")
        л.append(f"static void miyur_rel_{ид}({имя}** value) {{")
        л.append("    if (!value || !*value) return;")
        л.append(f"    miyur_list_{ид}_free(*value);")
        л.append("    *value = NULL;")
        л.append("}")
        л.append(f"static {имя}* miyur_cpy_{ид}({имя}* const* value) {{")
        л.append("    if (!value || !*value) return NULL;")
        л.append(f"    return miyur_list_{ид}_copy(*value);")
        л.append("}")
        л.append("")

    def функции_структуры(self, л: list[str], с):
        ид = с.тип
        имя = f"MiyurStruct_{ид}"
        л.append(f"static void miyur_rel_{ид}({имя}** value) {{")
        л.append("    if (!value || !*value) return;")
        л.append(f"    {имя}* s = *value;")
        for и, тип in enumerate(с.типы_полей):
            if self.собственный(тип):
                л.append(f"    {self.rel(тип)}(&s->f{и});")
        л.append("    free(s);")
        л.append("    *value = NULL;")
        л.append("}")
        л.append(f"static {имя}* miyur_cpy_{ид}({имя}* const* value) {{")
        л.append("    if (!value || !*value) return NULL;")
        л.append(f"    {имя}* s = *value;")
        л.append(f"    {имя}* r = ({имя}*)miyur_zero_alloc(1, sizeof({имя}));")
        for и, тип in enumerate(с.типы_полей):
            if self.собственный(тип):
                л.append(f"    r->f{и} = {self.cpy(тип)}(&s->f{и});")
            else:
                л.append(f"    r->f{и} = s->f{и};")
        л.append("    return r;")
        л.append("}")
        л.append("")
