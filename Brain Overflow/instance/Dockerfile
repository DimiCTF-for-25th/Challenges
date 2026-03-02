FROM ubuntu:24.04

ENV user freshman
ENV chall_port 31337

RUN apt-get update
RUN apt-get -y install socat adduser

RUN adduser $user

ADD ./deploy/flag /home/$user/flag
ADD ./deploy/prob /home/$user/prob

RUN chown root:$user /home/$user/flag
RUN chown root:$user /home/$user/prob

RUN chmod 755 /home/$user/prob
RUN chmod 440 /home/$user/flag

RUN chmod 1777 /home/$user

WORKDIR /home/$user
USER $user
EXPOSE $chall_port
CMD socat -T 60 TCP-LISTEN:$chall_port,reuseaddr,fork EXEC:/home/$user/prob

