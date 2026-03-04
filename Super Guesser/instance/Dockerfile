FROM ubuntu:20.04

ENV chall_port=31337

RUN apt-get update
RUN apt-get install -y socat python2

RUN useradd -m -s /bin/bash ctf
WORKDIR /home/ctf

COPY deploy/prob.py /home/ctf/prob.py
COPY deploy/flag /home/ctf/flag

RUN chown root:ctf /home/ctf/flag /home/ctf/prob.py && \
    chmod 440 /home/ctf/flag && \
    chmod 550 /home/ctf/prob.py

EXPOSE 31337

USER ctf


CMD socat -T 60 TCP-LISTEN:$chall_port,reuseaddr,fork EXEC:"python2 /home/ctf/prob.py",pty,stderr,setsid,sigint,sane
