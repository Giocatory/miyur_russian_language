import io
import glob

файлы = sorted(glob.glob("сборка/сем_*.inc"))
данные = {п: io.open(п, encoding="utf-8").read() for п in файлы}
for п, с in данные.items():
    с = с.replace("пусть в = ", "пусть вид_уз = ")
    с = с.replace("если в == ", "если вид_уз == ")
    с = с.replace("или в == ", "или вид_уз == ")
    данные[п] = с
for п, с in данные.items():
    io.open(п, "w", encoding="utf-8", newline="\n").write(с)
print("готово")
