FROM ubuntu:22.04

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
    python3 qemu-system \
    && rm -rf /var/lib/apt/lists/*

RUN groupadd -r ctf \
    && useradd -r -g ctf -d /home/ctf -m ctf

WORKDIR /home/ctf

COPY openport.py /home/ctf/openport.py
COPY OS.iso /home/ctf/OS.iso

RUN chown root:ctf /home/ctf/openport.py /home/ctf/OS.iso \
    && chmod 755 /home/ctf/openport.py \
    && chmod 440 /home/ctf/OS.iso

EXPOSE 31337

USER ctf

CMD ["python3", "/home/ctf/openport.py"]
