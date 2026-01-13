CC := gcc
CFLAGS := -O0 -g -fno-stack-protector -no-pie -z execstack
LDFLAGS := -no-pie -z execstack

all: chall

chall: chall.c
	$(CC) $(CFLAGS) -o $@ $< $(LDFLAGS)

clean:
	rm -f chall
