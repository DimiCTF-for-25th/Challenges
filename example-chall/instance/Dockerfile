FROM ubuntu:22.04 AS builder

RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential \
    && rm -rf /var/lib/apt/lists/*

RUN groupadd -r ctf \
    && useradd -r -g ctf -d /home/ctf -m ctf

WORKDIR /home/ctf

COPY chall.c Makefile /home/ctf/

RUN make

FROM ubuntu:22.04

RUN apt-get update \
    && apt-get install -y --no-install-recommends socat \
    && rm -rf /var/lib/apt/lists/*

RUN groupadd -r ctf \
    && useradd -r -g ctf -d /home/ctf -m ctf

WORKDIR /home/ctf

COPY --from=builder /home/ctf/chall /home/ctf/chall
COPY flag.txt /home/ctf/flag.txt

RUN chown root:ctf /home/ctf/chall /home/ctf/flag.txt \
    && chmod 4755 /home/ctf/chall \
    && chmod 440 /home/ctf/flag.txt

EXPOSE 1337

USER ctf

CMD ["socat", "TCP-LISTEN:1337,reuseaddr,fork", "EXEC:/home/ctf/chall,stderr,pty,setsid,sigint,sane"]
