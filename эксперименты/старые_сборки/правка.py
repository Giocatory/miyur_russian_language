import glob
import io

for p in glob.glob("сборка/семантика*.inc"):
    s = io.open(p, encoding="utf-8").read()
    s = s.replace("для и в сп:", "для элемент_с в сп:")
    s = s.replace("если и == имя:", "если элемент_с == имя:")
    s = s.replace("пусть и =", "пусть изм инд_ц =")
    s = s.replace("пока и ", "пока инд_ц ")
    s = s.replace("длина(с) и и <", "длина(с) и инд_ц <")
    s = s.replace("длина(а) и и <", "длина(а) и инд_ц <")
    s = s.replace("длина(б) и и <", "длина(б) и инд_ц <")
    s = s.replace("[и]", "[инд_ц]")
    s = s.replace("и += 1", "инд_ц += 1")
    s = s.replace("и -= 1", "инд_ц -= 1")
    s = s.replace("и = 0", "инд_ц = 0")
    s = s.replace("и + 1", "инд_ц + 1")
    io.open(p, "w", encoding="utf-8", newline="\n").write(s)
