FROM ubuntu:24.04

RUN apt-get update
RUN apt-get -y install socat adduser

RUN adduser ctf

ADD flag /home/ctf/flag
ADD sha /home/ctf/sha

RUN chown root:ctf /home/ctf/sha
RUN chown root:ctf /home/ctf/flag

RUN chmod 755 /home/ctf/sha
RUN chmod 440 /home/ctf/flag

WORKDIR /home/ctf
USER ctf
EXPOSE 31337
CMD socat -T 60 TCP-LISTEN:31337,reuseaddr,fork EXEC:/home/ctf/sha


