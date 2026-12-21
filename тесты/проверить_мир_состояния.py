#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Проверки path-sensitive LoanState и приостановки родительских reborrow."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "bootstrap"))
sys.path.insert(0, str(ROOT / "тесты"))

from main import подготовить  # noqa: E402
from мир import построить_МИР  # noqa: E402
from состояния_займов_мир import анализировать_модуль  # noqa: E402
from проверка_конфликтов_мир import анализировать_модуль as анализировать_конфликты  # noqa: E402
from проверить_мир_происхождение import synthetic_cfg_merge  # noqa: E402

УСПЕХОВ = 0


def require(condition: bool, message: str):
    global УСПЕХОВ
    if not condition:
        raise AssertionError(message)
    УСПЕХОВ += 1
    print("[УСПЕХ] " + message, flush=True)


def загрузить_текст(исходник: str):
    with tempfile.TemporaryDirectory(prefix="миюр_состояния_") as каталог:
        путь = Path(каталог) / "проверка.дмю"
        путь.write_text(исходник, encoding="utf-8")
        _, _, ir = подготовить(str(путь))
        # MIR полностью материализуется до удаления временного файла.
        return построить_МИР(ir).типизированная_модель


def загрузить_файл(относительный: str):
    _, _, ir = подготовить(str(ROOT / относительный))
    return построить_МИР(ir).типизированная_модель


def функция(отчёт, имя="главная"):
    return next(x for x in отчёт["функции"] if x["имя"] == имя)


def позиция_состояния(функция_отчёта, loan_id: int, состояние: str):
    for блок in функция_отчёта["блоки"]:
        for точка in блок["позиции"]:
            for вариант in точка["варианты"]:
                for статус in вариант["статусы"]:
                    if статус["loan_id"] == loan_id and статус["состояние"] == состояние:
                        return блок["блок"], точка["позиция"], вариант
    return None


def main() -> int:
    # Mutable parent -> shared child: parent is retained and suspended.
    mutable_parent_shared_child = загрузить_текст('''функция главная() -> цел:
    пусть изм число = 7
    пусть родитель: &изм цел = &изм число
    пусть ребёнок: &цел = &родитель
    печать(ребёнок)
    родитель = 12
    печать(число)
    вернуть 0
''')
    mutable_report = анализировать_модуль(mutable_parent_shared_child)
    mutable_fn = функция(mutable_report)
    suspended = позиция_состояния(mutable_fn, 0, "приостановлен")
    require(suspended is not None,
            "shared reborrow приостанавливает изменяемого родителя, пока ребёнок жив")
    _, _, suspended_variant = suspended
    require({"вид": "заём", "loan_id": 0} in suspended_variant["приостановленные_родители"],
            "mutable LoanId родителя явно перечислен в состоянии приостановки")
    require(suspended_variant["статусы"][0]["активные_дети"] == [1],
            "родительская запись содержит активный дочерний LoanId")

    # After the child's last use, the parent is resumed and the child is completed.
    resumed = None
    for блок in mutable_fn["блоки"]:
        for точка in блок["позиции"]:
            for вариант in точка["варианты"]:
                состояния = {x["loan_id"]: x["состояние"] for x in вариант["статусы"]}
                if состояния.get(0) == "активен" and состояния.get(1) == "завершён":
                    resumed = (блок["блок"], точка["позиция"], вариант)
                    break
            if resumed:
                break
        if resumed:
            break
    require(resumed is not None,
            "после последнего использования ребёнка изменяемый родитель возобновляется")
    _, _, resumed_variant = resumed
    require(not resumed_variant["приостановленные_родители"],
            "после завершения ребёнка набор приостановленных родителей пуст")

    # Shared parent -> shared child: parent remains active/readable, not suspended.
    shared_parent_shared_child = загрузить_текст('''функция главная() -> цел:
    пусть число = 7
    пусть родитель: &цел = &число
    пусть ребёнок: &цел = &родитель
    печать(родитель)
    печать(ребёнок)
    вернуть 0
''')
    shared_report = анализировать_модуль(shared_parent_shared_child)
    shared_fn = функция(shared_report)
    shared_child_point = None
    for блок in shared_fn["блоки"]:
        for точка in блок["позиции"]:
            for вариант in точка["варианты"]:
                состояния = {x["loan_id"]: x["состояние"] for x in вариант["статусы"]}
                if состояния.get(0) == "активен" and состояния.get(1) == "активен":
                    shared_child_point = вариант
                    break
            if shared_child_point:
                break
        if shared_child_point:
            break
    require(shared_child_point is not None,
            "общий родитель и shared-ребёнок могут оставаться активными одновременно")
    require({"вид": "заём", "loan_id": 0} not in shared_child_point["приостановленные_родители"],
            "shared reborrow не приостанавливает общий родительский заём")
    require({"вид": "заём", "loan_id": 0} in shared_child_point["удерживаемые_родители"],
            "shared reborrow всё равно удерживает родительский источник живым")

    # Mutable parameter -> child loan must suspend the external parameter.
    parameter_model = загрузить_файл("примеры/повторное_заимствование_параметров.дмю")
    parameter_report = анализировать_модуль(parameter_model)
    parameter_fn = функция(parameter_report, "обновить_пару")
    suspended_parameter = any(
        {"вид": "внешний_параметр", "local_id": 0} in вариант["приостановленные_родители"]
        for блок in parameter_fn["блоки"]
        for точка in блок["позиции"]
        for вариант in точка["варианты"]
    )
    require(suspended_parameter,
            "reborrow через &изм параметр приостанавливает внешний родительский источник")

    # Nested mutable reborrows suspend the direct mutable parent; the source
    # chain still retains every ancestor as a live dependency.
    nested_model = загрузить_файл("примеры/повторное_заимствование.дмю")
    nested_report = анализировать_модуль(nested_model)
    nested_fn = функция(nested_report)
    nested_state = None
    for блок in nested_fn["блоки"]:
        for точка in блок["позиции"]:
            for вариант in точка["варианты"]:
                states = {x["loan_id"]: x["состояние"] for x in вариант["статусы"]}
                if states.get(2) == "приостановлен" and states.get(3) == "активен" and states.get(4) == "активен":
                    nested_state = вариант
                    break
            if nested_state:
                break
        if nested_state:
            break
    require(nested_state is not None,
            "два активных дочерних field-reborrow удерживают и приостанавливают mutable-родителя")
    require(nested_state["статусы"][2]["активные_дети"] == [3, 4],
            "состояние родителя перечисляет обоих активных потомков")

    # At a CFG merge each branch-specific loan has a status on the matching
    # path and is explicitly not-created on the sibling path.
    branch_report = анализировать_модуль(synthetic_cfg_merge())
    branch_fn = функция(branch_report, "слияние")
    merge_point = next(
        p for b in branch_fn["блоки"] if b["блок"] == 3
        for p in b["позиции"] if p["позиция"] == 0
    )
    branch_statuses = [
        {x["loan_id"]: x["состояние"] for x in v["статусы"]}
        for v in merge_point["варианты"]
    ]
    require(len(branch_statuses) == 2,
            "LoanState сохраняет две альтернативы на CFG-слиянии")
    require(any(x[1] == "активен" and x[2] == "не_создан_на_этом_пути" for x in branch_statuses)
            and any(x[2] == "активен" and x[1] == "не_создан_на_этом_пути" for x in branch_statuses),
            "LoanId одной ветви не объявляется созданным на соседнем пути")

    # The union is only a summary; each concrete path variant must retain
    # only its own active loan and path-aware liveness must end the overwritten loan.
    branch_active = [tuple(v["активные_займы"]) for v in merge_point["варианты"]]
    require(set(branch_active) == {(1,), (2,)},
            "path-sensitive LoanState не смешивает активные займы соседних ветвей")
    require(all(v["статусы"][0]["состояние"] == "завершён" for v in merge_point["варианты"]),
            "перезаписанный до слияния заём завершён в обоих вариантах")
    require(merge_point["полнота_путей"] is True,
            "точное CFG-слияние сохраняет признак полного path-state покрытия")

    # Widening never turns missing-path evidence into a definite completion.
    widened = анализировать_модуль(synthetic_cfg_merge(), лимит_вариантов=1)
    any_incomplete = any(
        not точка["полнота_путей"]
        for ф in widened["функции"] for блок in ф["блоки"] for точка in блок["позиции"]
        if точка["варианты"]
    )
    require(any_incomplete,
            "после widening отчёт явно помечает неполноту path-state покрытия")

    # LoanState diagnostics must not affect the ordinary conflict report or compile pipeline.
    conflicts = анализировать_конфликты(mutable_parent_shared_child)
    require(conflicts["формат"] == "миюр-конфликты-займов",
            "новая state-machine диагностика не меняет контракт конфликтного отчёта")

    cli = subprocess.run(
        [sys.executable, str(ROOT / "bootstrap" / "main.py"), "состояния",
         "примеры/повторное_заимствование.дмю", "--формат", "json"],
        cwd=ROOT, text=True, encoding="utf-8", capture_output=True, timeout=90,
    )
    require(cli.returncode == 0, "русская команда «миюр состояния --формат json» завершается успешно")
    exported = json.loads(cli.stdout)
    require(exported["формат"] == "миюр-состояния-займов" and exported["версия"] == "0.1",
            "CLI публикует версионированную схему LoanState")
    text_cli = subprocess.run(
        [sys.executable, str(ROOT / "bootstrap" / "main.py"), "состояния",
         "примеры/повторное_заимствование.дмю"],
        cwd=ROOT, text=True, encoding="utf-8", capture_output=True, timeout=90,
    )
    require(text_cli.returncode == 0 and "приостановлен" in text_cli.stdout,
            "текстовая команда показывает активные и приостановленные состояния")

    # Existing liveness report must distinguish retained from suspended parent.
    from живость_займов_мир import анализировать_модуль as анализировать_живость  # noqa: E402
    from мир import построить_МИР  # already imported above
    # liveness details are tested on a real MIR model, not on hand-written reports.
    _, _, ir = подготовить(str(ROOT / "примеры" / "повторное_заимствование.дмю"))
    liveness = анализировать_живость(построить_МИР(ir).типизированная_модель)
    live_fn = функция(liveness, "главная")
    require(any(
        {"вид": "заём", "loan_id": 0} in точка["удерживаемые_родители_до"]
        and {"вид": "заём", "loan_id": 0} in точка["приостановленные_родители_до"]
        for блок in live_fn["блоки"] for точка in блок["позиции"]
    ), "backward liveness отдельно сообщает удержание и приостановку mutable-родителя")

    print(f"\nMIR Loan States: {УСПЕХОВ}/{УСПЕХОВ} проверок пройдено.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except subprocess.TimeoutExpired as exc:
        print(f"[ОШИБКА] проверка превысила лимит времени: {exc}", file=sys.stderr)
        raise SystemExit(1)
    except AssertionError as exc:
        print(f"[ОШИБКА] {exc}", file=sys.stderr)
        raise SystemExit(1)
