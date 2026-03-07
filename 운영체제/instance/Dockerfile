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

COPY iso_remote/kernel_x86.bin /home/ctf/iso_remote/kernel_x86.bin
COPY iso_remote/kernel_x64.bin /home/ctf/iso_remote/kernel_x64.bin
COPY iso_remote/kernel_x86.elf /home/ctf/iso_remote/kernel_x86.elf
COPY iso_remote/kernel_x64.elf /home/ctf/iso_remote/kernel_x64.elf

RUN chown root:ctf /home/ctf/openport.py /home/ctf/OS.iso /home/ctf/iso_remote/kernel_x86.bin /home/ctf/iso_remote/kernel_x64.bin \
    && chmod 755 /home/ctf/openport.py \
    && chmod 440 /home/ctf/OS.iso /home/ctf/iso_remote/kernel_x86.bin /home/ctf/iso_remote/kernel_x64.bin

EXPOSE 31337

USER ctf

CMD ["python3", "/home/ctf/openport.py"]
