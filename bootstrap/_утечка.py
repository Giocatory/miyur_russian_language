import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(__file__))
import main

d = main.аск_каталог()
try:
    with open(os.path.join(d, "main.c"), "w", encoding="utf-8") as f:
        f.write('#include "sreda.h"\nint main(void){ miyur_start(); miyur_alloc(123); return 0; }\n')
    shutil.copyfile("среда/sreda.c", os.path.join(d, "sreda.c"))
    shutil.copyfile("среда/sreda.h", os.path.join(d, "sreda.h"))
    rc, out = main.запустить_cl(
        d, main.найти_vcvars(),
        "cl /nologo /O2 " + main.флаги_памяти() + " /std:c11 /utf-8 /Fe:m.exe main.c sreda.c")
    print("сборка:", rc)
    print(out[-1500:])
    p = subprocess.run([os.path.join(d, "m.exe")], capture_output=True)
    print("код:", p.returncode)
    print("stdout:", p.stdout.decode("utf-8", "replace"))
    print("stderr:", p.stderr.decode("utf-8", "replace"))
finally:
    shutil.rmtree(d, ignore_errors=True)
