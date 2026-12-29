# Сборка миюр из семени: нужен только C-компилятор и make.   make && sudo make install
CC ?= cc
PREFIX ?= /usr/local
CFLAGS ?= -O2

all: build/miyur

build/miyur: семя/миюр.c
	mkdir -p build
	$(CC) -std=c11 $(CFLAGS) -w $< -o $@ -lm

# Самосборка: компилятор переводит свои исходники и должен получить то же семя.
selfhost: build/miyur
	build/miyur перевести компилятор/миюр.дмю --целиком -о build/stage2.c
	cmp build/stage2.c семя/миюр.c
	@echo "ок: неподвижная точка достигнута"

test: build/miyur
	build/miyur запустить примеры/привет.дмю

install: build/miyur
	install -d $(DESTDIR)$(PREFIX)/bin
	install -m 755 build/miyur $(DESTDIR)$(PREFIX)/bin/miyur
	ln -sf miyur $(DESTDIR)$(PREFIX)/bin/миюр

clean:
	rm -rf build

.PHONY: all selfhost test install clean
