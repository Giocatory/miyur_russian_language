import io

основа = io.open("компилятор/миюр.дмю", encoding="utf-8").read()
части = [io.open("сборка/сем_а.дмю.inc", encoding="utf-8").read(),
         io.open("сборка/сем_б.дмю.inc", encoding="utf-8").read(),
         io.open("сборка/сем_в.дмю.inc", encoding="utf-8").read()]
семантика = "\n".join(части)
маркер = "# === ЧАСТЬ 2 ==="
if маркер not in основа:
    raise SystemExit("нет маркера")
итог = основа.replace(маркер, семантика + "\n" + маркер, 1)
io.open("сборка/миюр_сем.дмю", "w", encoding="utf-8", newline="\n").write(итог)
print("строк:", len(итог.splitlines()))
