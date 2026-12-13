import io

for п in ["сборка/сем_а.дмю.inc", "сборка/сем_в.дмю.inc"]:
    с = io.open(п, encoding="utf-8").read()
    с = с.replace("виденные.добавить(имя_п)", "виденные.добавить(копия(имя_п))")
    io.open(п, "w", encoding="utf-8", newline="\n").write(с)
print("готово")
