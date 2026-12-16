#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Структурные и регрессионные проверки типизированного MIR 0.2."""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from copy import deepcopy
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "bootstrap" / "main.py"
sys.path.insert(0, str(ROOT / "bootstrap"))
from main import подготовить  # noqa: E402
from мир import построить_МИР, проверить_МИР  # noqa: E402
from мир_модель import (  # noqa: E402
    ОперандМИР, ПроекцияМИР, МестоМИР, ОператорМИР, ВидОперацииМИР, ЗавершениеМИР, БазовыйБлокМИР,
    ЛокальМИРТипизированная, ФункцияМИРТипизированная, МодульМИРТипизированный,
    проверить_типизированную_модель, сериализовать_типизированную_модель,
)
from общее import ОшибкаМиюр  # noqa: E402


def run(*args: str, timeout: int = 90) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(CLI), *args], cwd=ROOT,
        text=True, encoding="utf-8", errors="replace",
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        timeout=timeout, check=False,
    )


def require(condition: bool, message: str, details: str = ""):
    if not condition:
        raise AssertionError(message + ("\n" + details if details else ""))
    print("[УСПЕХ] " + message, flush=True)


def read_mir(path: str) -> dict:
    """Строит каноническое MIR напрямую, не запуская новый CLI-процесс.

    Большая часть тестов проверяет модель компилятора, а не запуск оболочки.
    Поэтому подготовка выполняется через публичные функции bootstrap в одном
    процессе; отдельные smoke-тесты ниже по-прежнему проверяют CLI и его вывод.
    """
    source = Path(path)
    if not source.is_absolute():
        source = ROOT / source
    _, _, source_ir = подготовить(str(source))
    model = построить_МИР(source_ir).типизированная_модель
    require(model is not None, f"MIR строится для {path}")
    data = json.loads(сериализовать_типизированную_модель(model, "json"))
    require(data.get("формат") == "миюр-мир" and data.get("версия") == "0.2",
            "JSON содержит формат миюр-мир версии 0.2")
    return data


def main() -> int:
    # Два одноимённых объявления в одной функции должны стать двумя LocalId.
    shadow = read_mir("примеры/единое_разрешение_имён.дмю")
    main_fn = next(f for f in shadow["функции"] if f["имя"] == "главная")
    same_name = [l for l in main_fn["локали"] if l["имя"] == "число"]
    require(len(same_name) == 2 and same_name[0]["номер"] != same_name[1]["номер"],
            "затенённые локальные переменные получают разные LocalId")
    require(same_name[0]["исходный_ид"] != same_name[1]["исходный_ид"],
            "MIR сохраняет разные исходные ID для затенённых объявлений")

    # CFG edges are explicit and symmetric.
    for fn in shadow["функции"]:
        blocks = {b["номер"]: b for b in fn["блоки"]}
        for block in fn["блоки"]:
            for succ in block["преемники"]:
                require(block["номер"] in blocks[succ]["предшественники"],
                        f"CFG симметричен для функции {fn['имя']} и ребра {block['номер']}→{succ}")

    # Field paths are precise; dynamic indexes stay explicitly opaque instead of guessing a root.
    fields = read_mir("примеры/заимствования_полей.дмю")
    field_places = []
    for fn in fields["функции"]:
        for block in fn["блоки"]:
            for instruction in block["инструкции"]:
                place = instruction.get("место")
                if place and place.get("проекции"):
                    field_places.append(place)
    require(any(p["вид"] == "место" and p["проекции"][0]["вид"] == "поле"
                and p["проекции"][0]["имя"] == "имя" for p in field_places),
            "поля структур представлены как точные проекции базового места")

    nested = read_mir("примеры/частичное_владение.дмю")
    nested_paths = []
    for fn in nested["функции"]:
        for block in fn["блоки"]:
            for instruction in block["инструкции"]:
                place = instruction.get("место")
                if place and place.get("вид") == "место" and len(place.get("проекции", [])) >= 2:
                    nested_paths.append(place["проекции"])
    require(any([p.get("имя") for p in path if p.get("вид") == "поле"] == ["адрес", "город"]
                for path in nested_paths),
            "вложенные поля сохраняются в правильном порядке проекций")

    ref_source = "\n".join([
        "структура Точка:", "    икс: цел",
        "функция получить(т: &Точка) -> цел:", "    вернуть т.икс",
        "функция главная() -> цел:", "    пусть точка = Точка(икс = 7)",
        "    печать(получить(&точка))", "    вернуть 0", "",
    ])
    with tempfile.TemporaryDirectory(prefix="миюр_mir_ref_") as tmp:
        ref_file = Path(tmp) / "ссылка_поле.дмю"
        ref_file.write_text(ref_source, encoding="utf-8")
        via_ref = read_mir(str(ref_file))
    ref_projections = []
    for fn in via_ref["функции"]:
        for block in fn["блоки"]:
            for instruction in block["инструкции"]:
                place = instruction.get("место")
                if place and place.get("вид") == "место":
                    ref_projections.extend(place.get("проекции", []))
    require(any(p.get("вид") == "разыменование" for p in ref_projections),
            "доступ к полю через ссылку включает явную проекцию разыменования")

    # Запись по ссылочному параметру также должна превратиться в явный deref.
    mutable_ref = read_mir("примеры/локальные_ссылки_nll.дмю")
    writes_through_ref = []
    for fn in mutable_ref["функции"]:
        for block in fn["блоки"]:
            for instruction in block["инструкции"]:
                place = instruction.get("место")
                if instruction["операция"] == "записать_место" and place and place.get("проекции"):
                    writes_through_ref.append(place)
    require(any(p["проекции"][0]["вид"] == "разыменование" for p in writes_through_ref),
            "запись через &изм T содержит явную проекцию разыменования")

    reborrow = read_mir("примеры/повторное_заимствование.дмю")
    reborrow_main = next(f for f in reborrow["функции"] if f["имя"] == "главная")
    loan_ops = [i for b in reborrow_main["блоки"] for i in b["инструкции"]
                if i["операция"] == "заимствовать"]
    loan_ids = [i["заём"]["loan_id"] for i in loan_ops]
    require(len(loan_ops) >= 4 and all("заём" in i for i in loan_ops),
            "MIR 0.2 экспортирует нормализованную запись каждого займа")
    require(sorted(loan_ids) == list(range(len(loan_ids))),
            "LoanId плотны и уникальны в пределах функции")
    require(all(i["заём"]["ссылка_ssa"] == i["результат"] for i in loan_ops),
            "JSON связывает LoanId с SSA-значением ссылки")
    require(any("родитель_local_id" in i["заём"] for i in loan_ops),
            "JSON сохраняет родительский LocalId повторного заимствования")

    reborrow_params = read_mir("примеры/повторное_заимствование_параметров.дмю")
    reset_ids = []
    for function in reborrow_params["функции"]:
        ids = [i["заём"]["loan_id"] for b in function["блоки"]
               for i in b["инструкции"] if i["операция"] == "заимствовать"]
        if ids:
            reset_ids.append(min(ids))
    require(bool(reset_ids) and all(x == 0 for x in reset_ids),
            "LoanId-нумерация независимо начинается в каждой функции")

    index = read_mir("тесты/основной.дмю")
    unknown_places = []
    operations = set()
    for fn in index["функции"]:
        for block in fn["блоки"]:
            for instruction in block["инструкции"]:
                operations.add(instruction["операция"])
                place = instruction.get("место")
                if isinstance(place, dict) and place.get("вид") == "неизвестное_место":
                    unknown_places.append(place)
    require(bool(unknown_places),
            "динамическая индексация сохраняется как неизвестное место без ложного LocalId")
    require("прочитать_место" in operations and "объявить_локаль" in operations,
            "локальные чтения и объявления имеют отдельные MIR-операции")

    # MIR 0.2 хранит операнды и завершения в закрытых типизированных вариантах.
    hello = read_mir("примеры/привет.дмю")
    hello_main = next(f for f in hello["функции"] if f["имя"] == "главная")
    call = next(i for b in hello_main["блоки"] for i in b["инструкции"]
                if i["операция"] == "вызов_встроенной")
    require(call["аргументы"] and call["аргументы"][0]["вид"] == "ssa",
            "аргументы инструкций представлены типизированными SSA-операндами")
    require(hello_main["блоки"][0]["завершение"]["вид"] == "возврат",
            "завершения базовых блоков имеют закрытый типизированный вариант")
    require(hello["свойства"]["проверка_ssa_ссылок"] and hello["свойства"]["проверка_доминирования"]
            and hello["свойства"]["есть_идентификаторы_займов"],
            "MIR 0.2 публикует гарантии SSA, доминирования и наличия LoanId")
    text_output = run("мир", "примеры/единое_разрешение_имён.дмю", "--формат", "текст")
    require(text_output.returncode == 0 and "миюр MIR 0.2" in text_output.stdout
            and "LocalId" in text_output.stdout and "source=" in text_output.stdout,
            "текстовый вывод использует ту же каноническую модель MIR 0.2",
            text_output.stdout + text_output.stderr)

    # Прямые отрицательные тесты валидатора типизированной модели.
    valid_term = ЗавершениеМИР("возврат")
    invalid_use = МодульМИРТипизированный(
        "тест.дмю",
        (ФункцияМИРТипизированная(
            "главная", "ничто", (), (),
            (БазовыйБлокМИР(0, (ОператорМИР(ВидОперацииМИР.ВЫЗОВ_ВСТРОЕННОЙ, "ничто", аргументы=(
                ОперандМИР("ssa", 77),)),), valid_term, (), ()),), 0),),
    )
    try:
        проверить_типизированную_модель(invalid_use)
    except ОшибкаМиюр as exc:
        require("неопределённого SSA-значения %77" in str(exc),
                "валидатор отклоняет использование неопределённого SSA-значения")
    else:
        raise AssertionError("валидатор принял неопределённое SSA-значение")

    dominance = МодульМИРТипизированный(
        "тест.дмю",
        (ФункцияМИРТипизированная(
            "главная", "ничто", (), (),
            (
                БазовыйБлокМИР(0, (ОператорМИР(ВидОперацииМИР.КОНСТАНТА, "лог", результат=0),),
                    ЗавершениеМИР("ветвление", условие=ОперандМИР("ssa", 0),
                                  если_истина=1, если_ложь=2), (), (1, 2)),
                БазовыйБлокМИР(1, (ОператорМИР(ВидОперацииМИР.КОНСТАНТА, "цел", результат=1),),
                    ЗавершениеМИР("переход", цель=3), (0,), (3,)),
                БазовыйБлокМИР(2, (), ЗавершениеМИР("переход", цель=3), (0,), (3,)),
                БазовыйБлокМИР(3, (ОператорМИР(ВидОперацииМИР.ВЫЗОВ_ВСТРОЕННОЙ, "ничто", аргументы=(
                    ОперандМИР("ssa", 1),)),), valid_term, (1, 2), ()),
            ), 0),),
    )
    try:
        проверить_типизированную_модель(dominance)
    except ОшибкаМиюр as exc:
        require("не доминирует использование" in str(exc),
                "валидатор отклоняет SSA-значение из одной ветви на общем пути слияния")
    else:
        raise AssertionError("валидатор принял SSA-значение, не доминирующее точку использования")

    # The modulo token '%' is an operator, not a temporary SSA name.
    baseline = run("мир", "тесты/основной.дмю", "--формат", "json")
    require(baseline.returncode == 0,
            "оператор остатка '%' не принимается за ссылку на SSA-значение",
            baseline.stdout + baseline.stderr)

    dot = run("мир", "примеры/ssa_ветви_и_циклы.дмю", "--формат", "dot")
    require(dot.returncode == 0 and "digraph миюр_MIR_CFG" in dot.stdout and "->" in dot.stdout,
            "команда мир поддерживает Graphviz DOT для CFG", dot.stdout + dot.stderr)
    узлы = re.findall(r"^\s+(ф_[0-9a-f]+_б[0-9]+) \[label=", dot.stdout, re.MULTILINE)
    рёбра = re.findall(r"^\s+(ф_[0-9a-f]+_б[0-9]+) -> (ф_[0-9a-f]+_б[0-9]+);$",
                       dot.stdout, re.MULTILINE)
    require(len(узлы) >= 2 and len(узлы) == len(set(узлы))
            and all(источник in set(узлы) and цель in set(узлы) for источник, цель in рёбра),
            "DOT использует глобально уникальные узлы для блоков разных функций")

    # Negative tests exercise MIR validation rather than only successful construction.
    _, _, field_ir = подготовить("примеры/заимствования_полей.дмю")
    field_mir = построить_МИР(field_ir)
    bad_local = deepcopy(field_mir)
    испорченное_место = None
    for fn in bad_local.функции:
        for block in fn.блоки:
            for instruction in block.инструкции:
                place = instruction.свойства.get("место")
                if isinstance(place, dict) and place.get("вид") == "место":
                    испорченное_место = place
                    break
            if испорченное_место:
                break
        if испорченное_место:
            break
    require(испорченное_место is not None,
            "негативные проверки находят тестовое адресуемое место")
    испорченное_место["локаль"] = 999999
    try:
        проверить_МИР(bad_local)
        bad_local_rejected = False
    except Exception:
        bad_local_rejected = True
    require(bad_local_rejected, "валидатор MIR отклоняет ссылку на отсутствующий LocalId")

    bad_type = deepcopy(field_mir)
    испорченное_место = None
    for fn in bad_type.функции:
        for block in fn.блоки:
            for instruction in block.инструкции:
                place = instruction.свойства.get("место")
                if isinstance(place, dict) and place.get("вид") == "место" and place.get("проекции"):
                    испорченное_место = place
                    break
            if испорченное_место:
                break
        if испорченное_место:
            break
    require(испорченное_место is not None, "негативные проверки находят проекцию поля")
    испорченное_место["тип"] = "__несуществующий_тип__"
    try:
        проверить_МИР(bad_type)
        bad_type_rejected = False
    except Exception:
        bad_type_rejected = True
    require(bad_type_rejected, "валидатор MIR отклоняет несовпадающий тип пути поля")

    _, _, cfg_ir = подготовить("примеры/ssa_ветви_и_циклы.дмю")
    bad_cfg = построить_МИР(cfg_ir)
    successor = next((b for f in bad_cfg.функции for b in f.блоки if b.предшественники), None)
    require(successor is not None, "негативные проверки находят CFG-блок с предшественником")
    successor.предшественники.clear()
    try:
        проверить_МИР(bad_cfg)
        bad_cfg_rejected = False
    except Exception:
        bad_cfg_rejected = True
    require(bad_cfg_rejected, "валидатор MIR отклоняет нарушенную симметрию CFG")

    # Полная smoke-проверка типизированного lowering для всех встроенных
    # примеров и учебных .дмю тестов в одном процессе без повторного запуска CLI.
    source_files = (
        sorted((ROOT / "примеры").glob("*.дмю"))
        + sorted((ROOT / "тесты").glob("*.дмю"))
        + [ROOT / "компилятор" / "миюр.дмю"]
    )
    наблюдаемые_операции: set[ВидОперацииМИР] = set()
    for source_file in source_files:
        _, _, source_ir = подготовить(str(source_file.relative_to(ROOT)))
        typed = построить_МИР(source_ir).типизированная_модель
        require(typed is not None and typed.версия == "0.2",
                f"типизированное MIR 0.2 строится для {source_file.relative_to(ROOT)}")
        for функция in typed.функции:
            for блок in функция.блоки:
                наблюдаемые_операции.update(инструкция.операция for инструкция in блок.инструкции)
    require(наблюдаемые_операции == set(ВидОперацииМИР),
            "все варианты закрытого набора операций используются и lowering компилятора их поддерживает",
            "не покрыты: " + repr(sorted(x.value for x in set(ВидОперацииМИР) - наблюдаемые_операции)))


    # Strict schema validation: malformed typed objects must be rejected before
    # any later dataflow pass can accidentally trust their shape.
    schema_base = МодульМИРТипизированный(
        "схема.дмю",
        (ФункцияМИРТипизированная(
            "главная", "ничто", (), (),
            (БазовыйБлокМИР(0, (
                ОператорМИР(ВидОперацииМИР.КОНСТАНТА, "цел", результат=0),
                ОператорМИР(ВидОперацииМИР.ВЫЗОВ_ВСТРОЕННОЙ, "ничто", аргументы=(ОперандМИР("ssa", 0),)),
            ), ЗавершениеМИР("возврат"), (), ()),), 0),),
    )

    def reject_model(модель, сообщение, причина):
        try:
            проверить_типизированную_модель(модель)
        except ОшибкаМиюр as exc:
            require(причина in str(exc), сообщение, str(exc))
        else:
            raise AssertionError("валидатор принял некорректную модель MIR")

    base_fn = schema_base.функции[0]
    base_block = base_fn.блоки[0]
    bad_operand = replace(
        schema_base,
        функции=(replace(base_fn, блоки=(replace(base_block, инструкции=(
            base_block.инструкции[0],
            replace(base_block.инструкции[1], аргументы=(ОперандМИР("неизвестный", 4),)),
        )),)),),
    )
    reject_model(bad_operand, "валидатор отклоняет неизвестный вариант операнда", "неизвестный вид операнда")

    bad_ssa_type = replace(
        schema_base,
        функции=(replace(base_fn, блоки=(replace(base_block, инструкции=(
            base_block.инструкции[0],
            replace(base_block.инструкции[1], аргументы=(ОперандМИР("ssa", True),)),
        )),)),),
    )
    reject_model(bad_ssa_type, "валидатор отклоняет логическое значение вместо SSA ID", "SSA ID должен быть неотрицательным целым")

    bad_projection = replace(
        schema_base,
        функции=(replace(base_fn, локали=(
            ЛокальМИРТипизированная(0, 0, "точка", "Точка", True, False, "объявление"),
        ), параметры=(), блоки=(replace(base_block, инструкции=(
            replace(base_block.инструкции[0], место=МестоМИР(
                "место", "цел", корень=0,
                проекции=(ПроекцияМИР("поле", имя_поля="икс", индекс_поля=-1),),
            )), base_block.инструкции[1],
        )),)),),
    )
    reject_model(bad_projection, "валидатор отклоняет отрицательный индекс проекции поля", "некорректная проекция поля")

    bad_terminator = replace(
        schema_base,
        функции=(replace(base_fn, блоки=(replace(base_block, завершение=ЗавершениеМИР("ветвление", если_истина=1, если_ложь=2)),)),),
    )
    reject_model(bad_terminator, "валидатор отклоняет ветвление без условия", "поля завершения")

    cfg_duplicate = МодульМИРТипизированный(
        "cfg.дмю",
        (ФункцияМИРТипизированная(
            "главная", "ничто", (), (),
            (
                БазовыйБлокМИР(0, (), ЗавершениеМИР("переход", цель=1), (), (1,)),
                БазовыйБлокМИР(1, (), ЗавершениеМИР("возврат"), (0, 0), ()),
            ), 0),),
    )
    reject_model(cfg_duplicate, "валидатор отклоняет дублированное ребро CFG", "повторяющиеся рёбра CFG")


    wrong_branch_type = МодульМИРТипизированный(
        "ветвь.дмю",
        (ФункцияМИРТипизированная(
            "главная", "ничто", (), (),
            (
                БазовыйБлокМИР(0, (ОператорМИР(ВидОперацииМИР.КОНСТАНТА, "цел", результат=0),),
                    ЗавершениеМИР("ветвление", условие=ОперандМИР("ssa", 0),
                                  если_истина=1, если_ложь=2), (), (1, 2)),
                БазовыйБлокМИР(1, (), ЗавершениеМИР("возврат"), (0,), ()),
                БазовыйБлокМИР(2, (), ЗавершениеМИР("возврат"), (0,), ()),
            ), 0),),
    )
    reject_model(wrong_branch_type, "валидатор проверяет логический тип условия ветвления", "ожидался лог")

    wrong_return_type = МодульМИРТипизированный(
        "возврат.дмю",
        (ФункцияМИРТипизированная(
            "главная", "цел", (), (),
            (БазовыйБлокМИР(0, (ОператорМИР(ВидОперацииМИР.КОНСТАНТА, "строка", результат=0),),
                ЗавершениеМИР("возврат", значения=(ОперандМИР("ssa", 0),)), (), ()),), 0),),
    )
    reject_model(wrong_return_type, "валидатор проверяет совместимость типа возвращаемого значения", "ожидался цел")

    bad_operation = replace(
        schema_base,
        функции=(replace(base_fn, блоки=(replace(base_block, инструкции=(
            replace(base_block.инструкции[0], операция="неизвестная_операция"),
            base_block.инструкции[1],
        )),)),),
    )
    reject_model(bad_operation, "валидатор отклоняет произвольную строку вместо операции", "некорректная форма инструкции")
    require(
        isinstance(base_block.инструкции[0].операция, ВидОперацииМИР),
        "инструкции публичной модели используют закрытый перечислимый тип операции",
    )

    print("\nMIR 0.2: проверки пройдены.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (AssertionError, subprocess.TimeoutExpired, json.JSONDecodeError) as exc:
        print("[ОШИБКА] " + str(exc), file=sys.stderr)
        raise SystemExit(1)
