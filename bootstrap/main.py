#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Бутстрап-компилятор языка миюр. Все команды и сообщения — на русском."""
import os
import sys
import shutil
import subprocess
import tempfile
import shlex

ЗДЕСЬ = os.path.dirname(os.path.abspath(__file__))
КОРЕНЬ = os.path.dirname(ЗДЕСЬ)
sys.path.insert(0, ЗДЕСЬ)

from общее import ОшибкаМиюр
from лексер import лексировать
from разбор import разобрать
from семантика import проверить
from генератор import сгенерировать_c
from типы import ТаблицаТипов
from промежуточное import построить_IR, сериализовать
from генератор_ir import сгенерировать_c_из_IR
from ssa import преобразовать_в_SSA
from потоки_владения import анализировать_модуль
from заимствования import анализировать_модуль as анализировать_заимствования

ВЕРСИЯ = "0.15.0"


def сообщить(текст: str = ""):
    print(текст, flush=True)


def ошибка_и_выход(текст: str):
    print("ошибка: " + текст, file=sys.stderr)
    sys.exit(1)


def прочитать(путь: str) -> str:
    if not os.path.exists(путь):
        ошибка_и_выход(f"файл не найден: {путь}")
    try:
        with open(путь, "r", encoding="utf-8-sig") as f:
            return f.read()
    except OSError as e:
        ошибка_и_выход(f"не удалось прочитать {путь}: {e}")


def обработать(путь: str, нужен_c: bool = False, backend: str = "ast"):
    исходник = прочитать(путь)
    try:
        токены = лексировать(исходник, путь)
        прог = разобрать(токены, ТаблицаТипов(), путь)
        анализ = проверить(прог)
        # CFG строится для всех режимов, не только для экспериментального
        # backend: потоковая проверка владения должна защищать и AST-сборку.
        модуль = построить_IR(прог, анализ)
        анализировать_модуль(модуль)
        анализировать_заимствования(модуль)
        c_код = None
        if нужен_c:
            if backend == "ast":
                c_код = сгенерировать_c(прог, анализ)
            elif backend in ("ir", "ssa"):
                заимствование = next((инструкция
                    for функция in модуль.функции
                    for блок in функция.блоки
                    for инструкция in блок.инструкции
                    if инструкция.операция == "заимствовать"), None)
                if заимствование is not None:
                    raise ОшибкаМиюр(
                        "локальные ссылки и повторное заимствование пока поддерживаются только движком «дерево»; для этой программы используйте --движок дерево",
                        заимствование.строка, заимствование.столбец, путь,
                    )
                if backend == "ssa":
                    модуль = преобразовать_в_SSA(модуль)
                c_код = сгенерировать_c_из_IR(прог, анализ, модуль)
            else:
                ошибка_и_выход("движок должен быть дерево, ир или сса")
        return прог, анализ, c_код
    except ОшибкаМиюр as e:
        ошибка_и_выход(e.полный())


def найти_vcvars() -> str:
    """Ищет окружение MSVC. Пустая строка означает, что его нет."""
    for имя in ("МИЮР_VCVARS", "VCVARS", "VCVARS64"):
        путь = os.environ.get(имя)
        if путь and os.path.exists(путь):
            return путь
    vswhere = r"C:\Program Files (x86)\Microsoft Visual Studio\Installer\vswhere.exe"
    if os.path.exists(vswhere):
        try:
            р = subprocess.run(
                [vswhere, "-latest", "-products", "*", "-requires",
                 "Microsoft.VisualStudio.Component.VC.Tools.x86.x64", "-property", "installationPath"],
                capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
            строки = р.stdout.strip().splitlines()
            каталог = строки[0] if р.returncode == 0 and строки else ""
            if каталог:
                v = os.path.join(каталог, "VC", "Auxiliary", "Build", "vcvars64.bat")
                if os.path.exists(v):
                    return v
        except (OSError, subprocess.SubprocessError):
            pass
    for v in (
        r"C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars64.bat",
        r"C:\Program Files\Microsoft Visual Studio\2022\Professional\VC\Auxiliary\Build\vcvars64.bat",
        r"C:\Program Files\Microsoft Visual Studio\2022\Enterprise\VC\Auxiliary\Build\vcvars64.bat",
    ):
        if os.path.exists(v):
            return v
    return ""


def запустить_cl(каталог: str, vcvars: str, команда_cl: str):
    """Выполняет команду cl.exe внутри окружения MSVC через временный bat-файл."""
    bat = os.path.join(каталог, "build.bat")
    with open(bat, "w", encoding="ascii", newline="\r\n") as f:
        f.write("@echo off\n")
        f.write(f'call "{vcvars}" >nul\n')
        f.write(команда_cl + "\n")
        f.write("exit /b %errorlevel%\n")
    try:
        р = subprocess.run(
            f'cmd /d /s /c ""{bat}""', cwd=каталог,
            capture_output=True, timeout=120,
        )
    except subprocess.TimeoutExpired:
        return 124, "сборка MSVC превысила лимит времени 120 секунд"
    вывод = (р.stdout + р.stderr).decode("cp866", errors="replace")
    return р.returncode, вывод


def _команда_сс() -> list[str]:
    """Возвращает команду системного C-компилятора без запуска оболочки."""
    задано = os.environ.get("МИЮР_C") or os.environ.get("CC") or ""
    варианты = [shlex.split(задано)] if задано else [["clang"], ["gcc"], ["cc"]]
    for команда in варианты:
        if команда and shutil.which(команда[0]):
            return команда
    ошибка_и_выход("не найден C-компилятор. Установите GCC/Clang либо MSVC и задайте МИЮР_C.")


def аск_каталог() -> str:
    пользовательский = os.environ.get("МИЮР_СБОРКА")
    базовые = [пользовательский, r"C:\Users\Public" if os.name == "nt" else None, tempfile.gettempdir()]
    for база in базовые:
        if not база:
            continue
        try:
            каталог = tempfile.mkdtemp(prefix="miyur_build_", dir=база)
            # MSVC плохо работает с частью не-ASCII путей; для других компиляторов
            # сохраняем обычное поведение системного временного каталога.
            if os.name != "nt" or all(ord(c) < 128 for c in каталог):
                return каталог
            shutil.rmtree(каталог, ignore_errors=True)
        except OSError:
            continue
    return tempfile.mkdtemp(prefix="miyur_build_")


def флаги_памяти() -> str:
    if os.environ.get("МИЮР_ОТЛАДКА"):
        return "/MTd /D_DEBUG"
    return "/MT"


def собрать_в_каталоге(c_код: str, каталог: str) -> str:
    """Собирает C-backend на Windows (MSVC или GCC/Clang) и POSIX."""
    исходник = os.path.join(каталог, "main.c")
    среда_c = os.path.join(каталог, "sreda.c")
    среда_h = os.path.join(каталог, "sreda.h")
    с_выход = os.path.join(каталог, "miyur_out.exe" if os.name == "nt" else "miyur_out")
    with open(исходник, "w", encoding="utf-8", newline="\n") as f:
        f.write(c_код)
    shutil.copyfile(os.path.join(КОРЕНЬ, "среда", "sreda.c"), среда_c)
    shutil.copyfile(os.path.join(КОРЕНЬ, "среда", "sreda.h"), среда_h)

    vcvars = найти_vcvars() if os.name == "nt" else ""
    if vcvars:
        rc, вывод = запустить_cl(
            каталог, vcvars,
            f'cl /nologo /O2 {флаги_памяти()} /std:c11 /utf-8 /Fe:"{с_выход}" "{исходник}" "{среда_c}"')
    else:
        команда = _команда_сс()
        оптимизация = ["-O0", "-g", "-D_DEBUG"] if os.environ.get("МИЮР_ОТЛАДКА") else ["-O2"]
        команда += ["-std=c11", *оптимизация, "-I", каталог, исходник, среда_c, "-o", с_выход]
        if os.environ.get("МИЮР_САНИТАЙЗЕР"):
            команда[1:1] = ["-fsanitize=address,undefined", "-fno-omit-frame-pointer"]
        try:
            р = subprocess.run(
                команда, cwd=каталог, capture_output=True, text=True,
                encoding="utf-8", errors="replace", timeout=120,
            )
        except subprocess.TimeoutExpired:
            ошибка_и_выход("сборка C превысила лимит времени 120 секунд")
        rc, вывод = р.returncode, р.stdout + р.stderr

    if rc != 0:
        ошибка_и_выход("сборка C завершилась ошибкой:\n" + вывод)
    if not os.path.exists(с_выход):
        ошибка_и_выход("C-компилятор не создал исполняемый файл:\n" + вывод)
    return с_выход

def собрать_исполняемый(c_код: str, выход: str):
    каталог = аск_каталог()
    try:
        готовый = собрать_в_каталоге(c_код, каталог)
        выход = os.path.abspath(выход)
        os.makedirs(os.path.dirname(выход) or ".", exist_ok=True)
        shutil.copy2(готовый, выход)
        if os.name != "nt":
            os.chmod(выход, os.stat(выход).st_mode | 0o111)
        return выход
    finally:
        shutil.rmtree(каталог, ignore_errors=True)


def помощь():
    сообщить(f"""миюр {ВЕРСИЯ} — русский язык программирования

Использование:
  миюр проверить <файл.дмю>              проверить типы и владение
  миюр перевести <файл.дмю> [-о файл.c] [--движок дерево|ир|сса]
                                           получить C-код выбранного генератора
  миюр ир <файл.дмю> [--формат текст|json|dot] [--сса] [-о файл]
                                           построить IR / CFG; --сса включает SSA
  миюр собрать <файл.дмю> [-о файл] [--движок дерево|ир|сса]
                                           собрать исполняемый файл
  миюр запустить <файл.дмю> [--движок дерево|ир|сса] [-- аргументы]
                                           собрать и запустить
  миюр новый <каталог>                    создать проект
  миюр тест                               полный интеграционный набор
  миюр тест быстрый                       быстрая проверка front-end и backend
  миюр тест нативный                      тесты self-hosted-анализатора
  миюр тест ир                             целевые тесты IR → C backend
  миюр тест полный                         полный интеграционный набор
  миюр версия                             показать версию
  миюр помощь                             эта справка

Сборка: автоматически используются MSVC, Clang или GCC.
Для выбора компилятора задайте переменную МИЮР_C (например, gcc или clang).

Расширение исходников: .дмю
Движки: «дерево» (основной), «ир» (экспериментальный) и «сса» (экспериментальный SSA-путь).
Движок «сса» строит SSA, понижает phi на рёбрах CFG и передаёт результат IR→C backend.
Для совместимости также принимаются --backend ast|ir|ssa.
Сборщик мусора отсутствует; анализ владения по CFG проверяет перемещения корневых владеющих значений, но пока не является полной системой безопасности памяти.
""")


def команда_проверить(args):
    if len(args) != 1:
        ошибка_и_выход("использование: миюр проверить <файл.дмю>")
    прог, анализ, _ = обработать(args[0])
    сообщить(f"проверка прошла: {os.path.basename(args[0])}")
    сообщить(f"  функций: {len(прог.функции)}")
    сообщить(f"  структур: {len(прог.структуры)}")
    сообщить(f"  констант: {len(прог.константы)}")


def _параметры_backend(args, команда: str, по_умолчанию: str = "ast"):
    """Разбирает общие флаги backend и -о, не используя системный язык CLI."""
    if not args:
        ошибка_и_выход(f"использование: миюр {команда} <файл.дмю>")
    путь = args[0]
    выход = ""
    backend = по_умолчанию
    остальные = []
    i = 1
    после_разделителя = False
    while i < len(args):
        a = args[i]
        if a == "--":
            после_разделителя = True
            остальные = args[i + 1:]
            break
        if a in ("-о", "--выход", "--out") and i + 1 < len(args):
            выход = args[i + 1]
            i += 2
            continue
        if a in ("--backend", "--движок", "-д") and i + 1 < len(args):
            выбранный = args[i + 1].lower()
            псевдонимы = {
                "ast": "ast", "дерево": "ast", "синтаксическое_дерево": "ast",
                "ir": "ir", "ир": "ir", "промежуточное": "ir",
                "промежуточное_представление": "ir",
                "ssa": "ssa", "сса": "ssa", "форма_ssa": "ssa",
            }
            backend = псевдонимы.get(выбранный, выбранный)
            i += 2
            continue
        if команда == "запустить":
            # Совместимость: оставшиеся позиционные аргументы программы допустимы.
            остальные = args[i:]
            break
        ошибка_и_выход(f"неизвестный аргумент команды «{команда}»: {a}")
    if backend not in ("ast", "ir", "ssa"):
        ошибка_и_выход("движок должен быть «дерево», «ир» или «сса» (совместимые значения: ast, ir, ssa)")
    return путь, выход, backend, остальные


def команда_перевести(args):
    путь, выход, backend, _ = _параметры_backend(args, "перевести")
    if not выход:
        выход = os.path.splitext(путь)[0] + ".c"
    _, _, c_код = обработать(путь, нужен_c=True, backend=backend)
    with open(выход, "w", encoding="utf-8", newline="\n") as f:
        f.write(c_код)
    названия = {"ast": "основной генератор по дереву", "ir": "экспериментальный генератор IR",
                "ssa": "экспериментальный SSA → IR → C"}
    сообщить(f"C-код записан ({названия[backend]}): " + os.path.abspath(выход))


def команда_ир(args):
    if not args:
        ошибка_и_выход("использование: миюр ир <файл.дмю> [--формат текст|json|dot] [-о файл]")
    путь = args[0]
    формат = "текст"
    выход = ""
    режим_ssa = False
    позиция = 1
    while позиция < len(args):
        аргумент = args[позиция]
        if аргумент in ("--сса", "--ssa"):
            режим_ssa = True
            позиция += 1
        elif аргумент in ("--формат", "-ф") and позиция + 1 < len(args):
            формат = args[позиция + 1]
            позиция += 2
        elif аргумент in ("-о", "--выход") and позиция + 1 < len(args):
            выход = args[позиция + 1]
            позиция += 2
        else:
            ошибка_и_выход(f"неизвестный аргумент команды «ир»: {аргумент}")
    if формат not in ("текст", "json", "dot"):
        ошибка_и_выход("формат IR должен быть одним из: текст, json, dot")
    прог, анализ, _ = обработать(путь)
    модуль = построить_IR(прог, анализ)
    if режим_ssa:
        модуль = преобразовать_в_SSA(модуль)
    содержимое = сериализовать(модуль, формат)
    if выход:
        with open(выход, "w", encoding="utf-8", newline="\n") as файл:
            файл.write(содержимое)
        режим = "SSA" if режим_ssa else "обычное IR"
        сообщить(f"IR записано ({режим}, {формат}): {os.path.abspath(выход)}")
    else:
        sys.stdout.write(содержимое)


def команда_собрать(args):
    путь, выход, backend, _ = _параметры_backend(args, "собрать")
    if not выход:
        выход = os.path.splitext(путь)[0] + (".exe" if os.name == "nt" else "")
    _, _, c_код = обработать(путь, нужен_c=True, backend=backend)
    готовый = собрать_исполняемый(c_код, выход)
    названия = {"ast": "основной генератор по дереву", "ir": "экспериментальный генератор IR",
                "ssa": "экспериментальный SSA → IR → C"}
    сообщить(f"собрано ({названия[backend]}): " + готовый)


def команда_запустить(args):
    путь, _выход, backend, остальные = _параметры_backend(args, "запустить")
    _, _, c_код = обработать(путь, нужен_c=True, backend=backend)
    каталог = аск_каталог()
    try:
        exe = собрать_в_каталоге(c_код, каталог)
        р = subprocess.run([exe] + остальные, cwd=os.getcwd())
        sys.exit(р.returncode)
    finally:
        shutil.rmtree(каталог, ignore_errors=True)


def команда_новый(args):
    if len(args) != 1:
        ошибка_и_выход("использование: миюр новый <каталог>")
    каталог = args[0]
    if os.path.exists(каталог) and os.listdir(каталог):
        ошибка_и_выход("каталог уже существует и не пуст: " + каталог)
    os.makedirs(каталог, exist_ok=True)
    with open(os.path.join(каталог, "главная.дмю"), "w", encoding="utf-8", newline="\n") as f:
        f.write('функция главная() -> цел:\n    печать("Привет, мир!")\n    вернуть 0\n')
    with open(os.path.join(каталог, "README.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write("# Проект на языке миюр\n\n"
                "Собрать: `миюр собрать главная.дмю`\n\n"
                "Запустить: `миюр запустить главная.дмю`\n")
    сообщить("создан проект: " + os.path.abspath(каталог))
    сообщить("  главная.дмю")


def команда_тесты(args):
    """Запускает полный или выбранный целевой набор проверок."""
    if len(args) > 1:
        ошибка_и_выход("использование: миюр тест [быстрый|нативный|ир|полный]")

    режим = args[0].lower() if args else "полный"
    сценарии = {
        "быстрый": [
            os.path.join("тесты", "проверить_нативные_ссылки.py"),
            os.path.join("тесты", "проверить_ir_backend.py"),
        ],
        "нативный": [os.path.join("тесты", "проверить_нативные_ссылки.py")],
        "ир": [os.path.join("тесты", "проверить_ir_backend.py")],
        "полный": [os.path.join("тесты", "проверить.py")],
    }
    if режим not in сценарии:
        ошибка_и_выход("неизвестный набор тестов: " + режим +
                       ". Допустимые значения: быстрый, нативный, ир, полный")

    for относительный_путь in сценарии[режим]:
        сценарий = os.path.join(КОРЕНЬ, относительный_путь)
        if not os.path.isfile(сценарий):
            ошибка_и_выход("не найден сценарий тестирования: " + сценарий)
        сообщить("[ТЕСТЫ] " + относительный_путь)
        р = subprocess.run([sys.executable, сценарий], cwd=КОРЕНЬ)
        if р.returncode != 0:
            sys.exit(р.returncode)


def main():
    args = sys.argv[1:]
    if not args:
        помощь()
        return
    команда = args[0]
    if команда in ("помощь", "справка", "-п", "--помощь", "-h", "--help"):
        помощь()
    elif команда in ("версия", "-в", "--версия"):
        сообщить(f"миюр {ВЕРСИЯ} (загрузочный компилятор на Python)")
    elif команда == "проверить":
        команда_проверить(args[1:])
    elif команда == "перевести":
        команда_перевести(args[1:])
    elif команда == "ир":
        команда_ир(args[1:])
    elif команда == "собрать":
        команда_собрать(args[1:])
    elif команда == "запустить":
        команда_запустить(args[1:])
    elif команда == "новый":
        команда_новый(args[1:])
    elif команда == "тест":
        команда_тесты(args[1:])
    else:
        ошибка_и_выход(f"неизвестная команда «{команда}». Введите «миюр помощь».")


if __name__ == "__main__":
    try:
        main()
    except ОшибкаМиюр as e:
        ошибка_и_выход(e.полный())
    except KeyboardInterrupt:
        sys.exit(130)
