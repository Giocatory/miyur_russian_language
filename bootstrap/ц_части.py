# Формирование общих частей C-кода: типы, списки, владение, память.
from общее import (
    ТЦ_ЦЕЛ, ТЦ_ВЕЩ, ТЦ_ЛОГ, ТЦ_СТРОКА, ТЦ_НИЧТО, ТЦ_ДИАПАЗОН,
    ТЦ_СПИСОК, ТЦ_СТРУКТУРА, ТЦ_ССЫЛКА, ТЦ_ССЫЛКА_ИЗМ, ТЦ_ПЕРЕЧИСЛЕНИЕ,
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
        self.собственные = set()
        self.собственные.add(self.т.строка)
        for и in self.списки:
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
        л.append("")
        for и in self.списки:
            т = self.т.получить(и)
            э = self.c_тип(т.элемент)
            л.append(f"struct MiyurList_{и} {{")
            л.append(f"    {э}* data;")
            л.append("    int64_t len;")
            л.append("    int64_t cap;")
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
        self.функции_строки(л)
        for с in self.прог.структуры:
            self.функции_структуры(л, с)
        return л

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
