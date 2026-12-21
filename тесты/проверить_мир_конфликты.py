#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Целевые проверки path-sensitive диагностического анализатора MIR 0.29."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "bootstrap"))

from main import подготовить  # noqa: E402
from мир import построить_МИР  # noqa: E402
from мир_модель import (  # noqa: E402
    LoanId, ЗаёмМИР, МестоМИР, ПроекцияМИР, ОперандМИР, ОператорМИР,
    ВидОперацииМИР, ЗавершениеМИР, БазовыйБлокМИР,
    ЛокальМИРТипизированная, ФункцияМИРТипизированная,
    МодульМИРТипизированный, проверить_типизированную_модель,
)
from общее import ОшибкаМиюр  # noqa: E402
from проверка_конфликтов_мир import (  # noqa: E402
    анализировать_модуль, ПутьМеста, _добавить_суффикс,
)

УСПЕХОВ = 0


def require(condition: bool, message: str):
    global УСПЕХОВ
    if not condition:
        raise AssertionError(message)
    УСПЕХОВ += 1
    print("[УСПЕХ] " + message, flush=True)


def synthetic(
    borrows: list[tuple[bool, tuple[tuple[str, object], ...]]],
    access: tuple[str, int, tuple[tuple[str, object], ...]] | None = None,
    through_ref: tuple[str, int, tuple[tuple[str, object], ...]] | None = None,
) -> МодульМИРТипизированный:
    """Строит прямолинейную MIR-функцию с займовыми ссылками и последующими use."""
    локали = [ЛокальМИРТипизированная(0, 0, "владелец", "Профиль", True, False, "тест")]
    инструкции: list[ОператорМИР] = []
    loan_numbers: list[int] = []
    ref_ids: list[int] = []
    next_ssa = 0

    def place(тип: str, root: int, projections=()):
        return МестоМИР("место", тип, корень=root, проекции=tuple(projections))

    for номер, (mutable, path) in enumerate(borrows):
        ref_id = len(локали)
        ref_type = "&изм цел" if mutable else "&цел"
        root_place = place("цел", 0, tuple(
            ПроекцияМИР("поле", str(value), value if type(value) is int else None)
            if kind == "поле"
            else ПроекцияМИР("динамический_элемент", индекс=ОперандМИР("литерал", value))
            for kind, value in path
        ))
        loan_id = номер
        instructions_loan = ЗаёмМИР(LoanId(loan_id), next_ssa, root_place, mutable)
        instructions = ОператорМИР(
            ВидОперацииМИР.ЗАИМСТВОВАТЬ, ref_type, результат=next_ssa,
            место=root_place, заём=instructions_loan,
        )
        инструкции.append(instructions)
        инструкции.append(ОператорМИР(
            ВидОперацииМИР.ОБЪЯВИТЬ_ЛОКАЛЬ, ref_type,
            аргументы=(ОперандМИР("ssa", next_ssa),), локаль=ref_id,
        ))
        локали.append(ЛокальМИРТипизированная(
            ref_id, ref_id, f"ссылка_{ref_id}", ref_type, True, False, "тест"
        ))
        ref_ids.append(ref_id)
        loan_numbers.append(loan_id)
        next_ssa += 1

    if access is not None:
        kind, root, path = access
        проекции = tuple(
            ПроекцияМИР("поле", str(value), value if type(value) is int else None)
            if p_kind == "поле"
            else ПроекцияМИР("динамический_элемент", индекс=ОперандМИР("литерал", value))
            for p_kind, value in path
        )
        mode = {
            "чтение": ВидОперацииМИР.ПРОЧИТАТЬ_МЕСТО,
            "запись": ВидОперацииМИР.ЗАПИСАТЬ_МЕСТО,
            "чтение_запись": ВидОперацииМИР.СОСТАВНОЕ_ПРИСВАИВАНИЕ,
        }[kind]
        target_type = локали[root].тип if not проекции else "цел"
        место = place(target_type, root, проекции)
        args = () if kind == "чтение" else (ОперандМИР("литерал", 1),)
        instructions_result = next_ssa if kind == "чтение" else None
        инструкции.append(ОператорМИР(mode, target_type, результат=instructions_result,
                                       аргументы=args, место=место, режим="чтение" if kind == "чтение" else None))
        if instructions_result is not None:
            next_ssa += 1

    if through_ref is not None:
        kind, ref_index, path = through_ref
        ref_id = ref_ids[ref_index]
        ref_type = локали[ref_id].тип
        projections = (ПроекцияМИР("разыменование"),) + tuple(
            ПроекцияМИР("поле", str(value), value if type(value) is int else None)
            if p_kind == "поле"
            else ПроекцияМИР("динамический_элемент", индекс=ОперандМИР("литерал", value))
            for p_kind, value in path
        )
        op = ВидОперацииМИР.ПРОЧИТАТЬ_МЕСТО if kind == "чтение" else ВидОперацииМИР.ЗАПИСАТЬ_МЕСТО
        result = next_ssa if kind == "чтение" else None
        args = () if kind == "чтение" else (ОперандМИР("литерал", 2),)
        инструкции.append(ОператорМИР(
            op, "цел", результат=result, аргументы=args,
            место=place("цел", ref_id, projections), режим="чтение" if kind == "чтение" else None,
        ))
        if result is not None:
            next_ssa += 1

    # Keep all reference values live through the accesses above.
    for ref_id in ref_ids:
        инструкции.append(ОператорМИР(
            ВидОперацииМИР.ПРОЧИТАТЬ_МЕСТО, локали[ref_id].тип,
            результат=next_ssa, место=place(локали[ref_id].тип, ref_id),
            режим="чтение",
        ))
        next_ssa += 1

    block = БазовыйБлокМИР(0, tuple(инструкции), ЗавершениеМИР("возврат"), (), ())
    fn = ФункцияМИРТипизированная("проверка", "ничто", (), tuple(локали), (block,), 0)
    model = МодульМИРТипизированный("<synthetic borrow checker>", (fn,))
    проверить_типизированную_модель(model)
    return model



def synthetic_branch_loans(direct_owner_write: bool = False) -> МодульМИРТипизированный:
    """Two mutable loans to one place are created on mutually-exclusive CFG branches."""
    локали = (
        ЛокальМИРТипизированная(0, 0, "владелец", "цел", True, False, "тест"),
        ЛокальМИРТипизированная(1, 1, "условие", "лог", False, True, "параметр"),
        ЛокальМИРТипизированная(2, 2, "ссылка", "&изм цел", True, False, "тест"),
    )

    def place(тип: str, root: int, projections=()):
        return МестоМИР("место", тип, корень=root, проекции=tuple(projections))

    condition = ОператорМИР(
        ВидОперацииМИР.ПРОЧИТАТЬ_МЕСТО, "лог", результат=0,
        место=place("лог", 1), режим="чтение",
    )

    def branch_borrow(loan_id: int, result_id: int):
        owner_place = place("цел", 0)
        loan = ЗаёмМИР(LoanId(loan_id), result_id, owner_place, True)
        borrow = ОператорМИР(
            ВидОперацииМИР.ЗАИМСТВОВАТЬ, "&изм цел", результат=result_id,
            место=owner_place, заём=loan,
        )
        bind = ОператорМИР(
            ВидОперацииМИР.ЗАПИСАТЬ_МЕСТО, "&изм цел",
            аргументы=(ОперандМИР("ssa", result_id),), место=place("&изм цел", 2),
        )
        return borrow, bind

    borrow_a, bind_a = branch_borrow(0, 1)
    borrow_b, bind_b = branch_borrow(1, 2)
    tail = []
    if direct_owner_write:
        tail.append(ОператорМИР(
            ВидОперацииМИР.ЗАПИСАТЬ_МЕСТО, "цел",
            аргументы=(ОперандМИР("литерал", 7),), место=place("цел", 0),
        ))
    tail.append(ОператорМИР(
        ВидОперацииМИР.ПРОЧИТАТЬ_МЕСТО, "цел", результат=3,
        место=place("цел", 2, (ПроекцияМИР("разыменование"),)), режим="чтение",
    ))

    blocks = (
        БазовыйБлокМИР(
            0, (condition,),
            ЗавершениеМИР("ветвление", условие=ОперандМИР("ssa", 0),
                          если_истина=1, если_ложь=2), (), (1, 2),
        ),
        БазовыйБлокМИР(1, (borrow_a, bind_a), ЗавершениеМИР("переход", цель=3), (0,), (3,)),
        БазовыйБлокМИР(2, (borrow_b, bind_b), ЗавершениеМИР("переход", цель=3), (0,), (3,)),
        БазовыйБлокМИР(3, tuple(tail), ЗавершениеМИР("возврат"), (1, 2), ()),
    )
    fn = ФункцияМИРТипизированная("ветви_займов", "ничто", (1,), локали, blocks, 0)
    model = МодульМИРТипизированный("<взаимоисключающие займы>", (fn,))
    проверить_типизированную_модель(model)
    return model

def synthetic_external_reborrow(parent_type: str) -> МодульМИРТипизированный:
    """Mutable reborrow from an external parameter, used for alias/type regressions."""
    def place(тип: str, root: int, projections=()):
        return МестоМИР("место", тип, корень=root, проекции=tuple(projections))

    parent = ЛокальМИРТипизированная(0, 0, "родитель", parent_type, False, True, "параметр")
    child = ЛокальМИРТипизированная(1, 1, "дочерняя", "&изм цел", True, False, "тест")
    target = place("цел", 0, (ПроекцияМИР("разыменование"),))
    loan = ЗаёмМИР(LoanId(0), 0, target, True, 0)
    borrow = ОператорМИР(
        ВидОперацииМИР.ЗАИМСТВОВАТЬ, "&изм цел", результат=0,
        место=target, заём=loan,
    )
    bind = ОператорМИР(
        ВидОперацииМИР.ЗАПИСАТЬ_МЕСТО, "&изм цел",
        аргументы=(ОперандМИР("ssa", 0),), место=place("&изм цел", 1),
    )
    keep = ОператорМИР(
        ВидОперацииМИР.ПРОЧИТАТЬ_МЕСТО, "&изм цел", результат=1,
        место=place("&изм цел", 1), режим="чтение",
    )
    block = БазовыйБлокМИР(0, (borrow, bind, keep), ЗавершениеМИР("возврат"), (), ())
    fn = ФункцияМИРТипизированная("внешний_reborrow", "ничто", (0,), (parent, child), (block,), 0)
    model = МодульМИРТипизированный("<внешний reborrow>", (fn,))
    проверить_типизированную_модель(model)
    return model


def synthetic_branch_reborrow_alternatives() -> МодульМИРТипизированный:
    """Each branch binds one parent reference to a different owner and keeps
    a second disjoint mutable loan alive. Reborrow must resolve the parent
    address from the current path, not from the merged provenance union.
    """
    локали = (
        ЛокальМИРТипизированная(0, 0, "владелец_а", "цел", True, False, "тест"),
        ЛокальМИРТипизированная(1, 1, "владелец_б", "цел", True, False, "тест"),
        ЛокальМИРТипизированная(2, 2, "условие", "лог", False, True, "параметр"),
        ЛокальМИРТипизированная(3, 3, "родитель", "&изм цел", True, False, "тест"),
        ЛокальМИРТипизированная(4, 4, "другая_ссылка", "&изм цел", True, False, "тест"),
        ЛокальМИРТипизированная(5, 5, "дочерняя", "&изм цел", True, False, "тест"),
    )

    def place(тип: str, root: int, projections=()):
        return МестоМИР("место", тип, корень=root, проекции=tuple(projections))

    condition = ОператорМИР(
        ВидОперацииМИР.ПРОЧИТАТЬ_МЕСТО, "лог", результат=0,
        место=place("лог", 2), режим="чтение",
    )

    def borrow_and_bind(loan_id: int, ssa_id: int, owner: int, target: int):
        target_place = place("цел", owner)
        loan = ЗаёмМИР(LoanId(loan_id), ssa_id, target_place, True)
        borrow = ОператорМИР(
            ВидОперацииМИР.ЗАИМСТВОВАТЬ, "&изм цел", результат=ssa_id,
            место=target_place, заём=loan,
        )
        bind = ОператорМИР(
            ВидОперацииМИР.ЗАПИСАТЬ_МЕСТО, "&изм цел",
            аргументы=(ОперандМИР("ssa", ssa_id),), место=place("&изм цел", target),
        )
        return borrow, bind

    a_parent, a_parent_bind = borrow_and_bind(0, 1, 0, 3)
    a_other, a_other_bind = borrow_and_bind(1, 2, 1, 4)
    b_parent, b_parent_bind = borrow_and_bind(2, 3, 1, 3)
    b_other, b_other_bind = borrow_and_bind(3, 4, 0, 4)

    child_place = place("цел", 3, (ПроекцияМИР("разыменование"),))
    child_loan = ЗаёмМИР(LoanId(4), 5, child_place, True, 3)
    child_borrow = ОператорМИР(
        ВидОперацииМИР.ЗАИМСТВОВАТЬ, "&изм цел", результат=5,
        место=child_place, заём=child_loan,
    )
    child_bind = ОператорМИР(
        ВидОперацииМИР.ЗАПИСАТЬ_МЕСТО, "&изм цел",
        аргументы=(ОперандМИР("ssa", 5),), место=place("&изм цел", 5),
    )
    child_use = ОператорМИР(
        ВидОперацииМИР.ПРОЧИТАТЬ_МЕСТО, "цел", результат=6,
        место=place("цел", 5, (ПроекцияМИР("разыменование"),)), режим="чтение",
    )
    other_use = ОператорМИР(
        ВидОперацииМИР.ПРОЧИТАТЬ_МЕСТО, "&изм цел", результат=7,
        место=place("&изм цел", 4), режим="чтение",
    )

    blocks = (
        БазовыйБлокМИР(0, (condition,),
            ЗавершениеМИР("ветвление", условие=ОперандМИР("ssa", 0),
                          если_истина=1, если_ложь=2), (), (1, 2)),
        БазовыйБлокМИР(1, (a_parent, a_parent_bind, a_other, a_other_bind),
            ЗавершениеМИР("переход", цель=3), (0,), (3,)),
        БазовыйБлокМИР(2, (b_parent, b_parent_bind, b_other, b_other_bind),
            ЗавершениеМИР("переход", цель=3), (0,), (3,)),
        БазовыйБлокМИР(3, (child_borrow, child_bind, child_use, other_use),
            ЗавершениеМИР("возврат"), (1, 2), ()),
    )
    fn = ФункцияМИРТипизированная("reborrow_по_ветвям", "ничто", (2,), локали, blocks, 0)
    model = МодульМИРТипизированный("<path-local reborrow places>", (fn,))
    проверить_типизированную_модель(model)
    return model


def report(model, limit=64):
    return анализировать_модуль(model, лимит_вариантов=limit)["функции"][0]


def find(report, kind):
    return [x for x in report["диагностики"] if x["вид"] == kind]


def main() -> int:
    # 1. Mutable and shared loans to the same place overlap.
    r = report(synthetic([(False, ()), (True, ())]))
    require(bool(find(r, "конфликт_заимствований")),
            "изменяемое заимствование конфликтует с живым общим займом того же места")

    # 2. Two shared loans are compatible.
    r = report(synthetic([(False, ()), (False, ())]))
    require(not find(r, "конфликт_заимствований"),
            "два общих займа одного места разрешены")

    # 3. Distinct statically-known fields are disjoint.
    r = report(synthetic([(True, (("поле", 0),)), (True, (("поле", 1),))]))
    require(not find(r, "конфликт_заимствований"),
            "изменяемые займы разных статических полей не конфликтуют")

    # 4. Same field overlaps, parent aggregate overlaps a child field.
    r = report(synthetic([(True, (("поле", 0),)), (False, (("поле", 0),))]))
    require(bool(find(r, "конфликт_заимствований")),
            "общий и изменяемый займы одного поля конфликтуют")
    r = report(synthetic([(True, ()), (False, (("поле", 0),))]))
    require(bool(find(r, "конфликт_заимствований")),
            "заём целого агрегата пересекается с займом его поля")
    r = report(synthetic([(True, (("поле", 0),))],
                         access=("запись", 0, (("поле", 1),))))
    require(not find(r, "конфликт_доступа"),
            "прямая запись в непересекающееся соседнее поле разрешена")
    mixed_paths = (
        ПутьМеста("локаль", 0, (("поле", 0),)),
        ПутьМеста("локаль", 0, (("поле", "имя"),)),
    )
    require(len(_добавить_суффикс(mixed_paths, ())) == 2,
            "смешанные int/str ключи внутренних путей сортируются детерминированно")
    r = report(synthetic([(True, (("индекс", 0),))],
                         access=("запись", 0, (("индекс", 1),))))
    require(any(x["точность"] == "возможный" for x in find(r, "конфликт_доступа")),
            "динамические индексы дают возможный, а не доказанный конфликт")

    # 5. Direct writes/reads through an owner conflict with active loans.
    r = report(synthetic([(False, ())], access=("запись", 0, ())))
    require(bool(find(r, "конфликт_доступа")),
            "прямая запись владельца при живом общем займе диагностируется")
    r = report(synthetic([(True, ())], access=("чтение", 0, ())))
    require(bool(find(r, "конфликт_доступа")),
            "прямое чтение владельца при живом изменяемом займе диагностируется")

    # 6. Access through the corresponding mutable reference is allowed; writing
    # through an immutable reference is still rejected.
    r = report(synthetic([(True, ())], through_ref=("запись", 0, ())))
    require(not find(r, "конфликт_доступа"),
            "запись через собственную изменяемую ссылку разрешена")
    r = report(synthetic([(False, ())], through_ref=("запись", 0, ())))
    require(bool(find(r, "запись_через_общую_ссылку")),
            "запись через общую неизменяемую ссылку диагностируется")

    # 7. Mutable reborrow from an external shared parameter is a definite error;
    # from an external mutable parameter it is permitted.
    external_shared = report(synthetic_external_reborrow("&цел"))
    external_shared_errors = find(external_shared, "изменяемое_повторное_заимствование_из_общего")
    require(bool(external_shared_errors)
            and all(x["точность"] == "точный" for x in external_shared_errors),
            "изменяемое повторное заимствование из внешнего параметра &T диагностируется как точная ошибка")
    external_mutable = report(synthetic_external_reborrow("&изм цел"))
    require(not find(external_mutable, "изменяемое_повторное_заимствование_из_общего"),
            "изменяемое повторное заимствование из внешнего параметра &изм T разрешено")

    # 8. Reborrow address normalization must use only the parent source on the
    # current path. The same LocalId points to owner A/B on different branches;
    # each branch also keeps a separate borrow of the other owner alive.
    branch_reborrow = report(synthetic_branch_reborrow_alternatives())
    require(not branch_reborrow["диагностики"],
            "адрес reborrow нормализуется по родительскому источнику конкретного CFG-пути")

    # 9. Existing working examples should not report definite conflicts.
    for relative in (
        "примеры/повторное_заимствование.дмю",
        "примеры/заимствования_полей.дмю",
        "примеры/локальные_ссылки_nll.дмю",
    ):
        _, _, ir = подготовить(str(ROOT / relative))
        fn_report = анализировать_модуль(построить_МИР(ir).типизированная_модель)
        definite = [d for f in fn_report["функции"] for d in f["диагностики"]
                    if d["точность"] == "точный"]
        require(not definite, f"валидный пример {relative} не получает точных конфликтов")

    # 8. Distinct external reference parameters may alias at runtime. Keep the
    # result possible, not exact; use a compact focused program rather than
    # repeatedly running the expensive diagnostic on the whole compiler source.
    with tempfile.TemporaryDirectory(prefix="миюр_внешние_alias_") as directory:
        source = Path(directory) / "внешние_алиасы.дмю"
        source.write_text('''функция проверить(а: &изм цел, б: &цел) -> ничто:
    пусть первая = &изм а
    пусть вторая = &б
    печать(первая)
    печать(вторая)

функция главная() -> цел:
    вернуть 0
''', encoding="utf-8")
        _, _, alias_ir = подготовить(str(source))
        alias_report = анализировать_модуль(построить_МИР(alias_ir).типизированная_модель)
    alias_diagnostics = [
        d for fn in alias_report["функции"] for d in fn["диагностики"]
    ]
    require(bool(alias_diagnostics)
            and all(d["точность"] == "возможный" for d in alias_diagnostics),
            "alias разных внешних ссылочных параметров остаётся возможным, а не точным конфликтом")

    # 9. Two mutable loans to the same place created on sibling branches are
    # not simultaneously live. The merge retains distinct path variants.
    sibling_report = report(synthetic_branch_loans(False))
    require(not sibling_report["диагностики"],
            "займы на взаимоисключающих ветвях не создают ложных конфликтов при чтении через выбранную ссылку")
    require(sibling_report["статистика"]["вариантов_пути_проверено"] > 0,
            "диагностика использует варианты path-sensitive живости")

    # 10. A direct owner write after the merge conflicts with whichever loan
    # exists on the current path, and diagnostics identify that path variant.
    sibling_write = report(synthetic_branch_loans(True))
    owner_conflicts = find(sibling_write, "конфликт_доступа")
    require({x["активный_loan_id"] for x in owner_conflicts} == {0, 1},
            "доступ владельца после слияния проверяется против обоих альтернативных займов")
    require({x["вариант_пути"] for x in owner_conflicts} == {0, 1},
            "каждый конфликт доступа содержит идентификатор пути, на котором он доказан")
    require(not find(sibling_write, "конфликт_заимствований"),
            "альтернативные займы не сравниваются как одновременно существующие")

    # 11. Widening must not be treated as proof of safety. A low state cap
    # collapses branch alternatives and therefore downgrades conflicts to possible.
    widened = report(synthetic_branch_loans(True), limit=1)
    widened_owner = find(widened, "конфликт_доступа")
    require(bool(widened_owner) and all(x["точность"] == "возможный" for x in widened_owner),
            "widening сохраняет консервативные возможные конфликты и не объявляет безопасность")
    require(widened["статистика"]["неполных_вариантов"] > 0,
            "отчёт считает варианты путей с потерей точности")

    # 12. Invalid limits are rejected by the analysis API.
    for bad in (0, -1, 4097, True):
        try:
            анализировать_модуль(synthetic_branch_loans(True), лимит_вариантов=bad)
        except ОшибкаМиюр:
            require(True, f"недопустимый лимит конфликтного анализа {bad!r} отклоняется")
        else:
            require(False, f"недопустимый лимит конфликтного анализа {bad!r} должен быть отклонён")

    # 13. CLI exports a versioned JSON diagnostic report.
    cli = subprocess.run(
        [sys.executable, str(ROOT / "bootstrap" / "main.py"), "конфликты",
         "примеры/повторное_заимствование.дмю", "--формат", "json"],
        cwd=ROOT, text=True, encoding="utf-8", capture_output=True, timeout=90,
    )
    require(cli.returncode == 0, "русская команда «миюр конфликты» выполняется")
    payload = json.loads(cli.stdout)
    require(payload["формат"] == "миюр-конфликты-займов" and payload["версия"] == "0.2",
            "CLI выдаёт версионированный JSON-отчёт о конфликтах")
    require(payload["режим"] == "диагностический_path_sensitive_may",
            "экспериментальный анализ явно обозначен как path-sensitive диагностический")
    require(all("вариант_пути" in x for x in payload["функции"][0]["диагностики"]),
            "JSON-диагностики публикуют поле варианта пути")
    cli_limited = subprocess.run(
        [sys.executable, str(ROOT / "bootstrap" / "main.py"), "конфликты",
         "примеры/повторное_заимствование.дмю", "--формат", "json", "--лимит", "1"],
        cwd=ROOT, text=True, encoding="utf-8", capture_output=True, timeout=90,
    )
    require(cli_limited.returncode == 0 and json.loads(cli_limited.stdout)["лимит_вариантов_на_блок"] == 1,
            "CLI принимает явный лимит path-state вариантов")

    print(f"\nMIR Borrow Conflict Diagnostics: {УСПЕХОВ}/{УСПЕХОВ} проверок пройдено.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except subprocess.TimeoutExpired as exc:
        print(f"[ОШИБКА] проверка превысила лимит времени: {exc}", file=sys.stderr)
        raise SystemExit(1)
