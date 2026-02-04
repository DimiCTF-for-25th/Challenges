FROM ubuntu:24.04

ENV user freshman
ENV chall_port 31337

RUN apt-get update
RUN apt-get -y install socat

RUN useradd $user

ADD ./src/flag /home/$user/flag
ADD ./src/prob /home/$user/prob

WORKDIR /home/$user

RUN chown root:$user flag
RUN chown root:$user prob

RUN chmod 755 prob
RUN chmod 440 flag

EXPOSE $chall_port

USER $user

CMD socat -T 60 TCP-LISTEN:$chall_port,reuseaddr,fork EXEC:/home/$user/prob
