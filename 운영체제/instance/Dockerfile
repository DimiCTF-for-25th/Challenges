FROM ubuntu:22.04

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        python3 socat \
    && rm -rf /var/lib/apt/lists/*

RUN groupadd -r ctf \
    && useradd -r -g ctf -d /home/ctf -m ctf

WORKDIR /home/ctf

COPY openport.py /home/ctf/openport.py

RUN chown root:ctf /home/ctf/chall /home/ctf/flag.txt \
    && chmod 4755 /home/ctf/chall \
    && chmod 440 /home/ctf/flag.txt

EXPOSE 1337

USER ctf

CMD ["python3", "/home/ctf/openport.py"]

