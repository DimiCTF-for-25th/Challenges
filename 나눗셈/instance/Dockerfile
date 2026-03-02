FROM ubuntu:22.04

ENV DEBIAN_FRONTEND=noninteractive \
    TZ=Etc/UTC \
    NOVNC_VERSION=1.5.0

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
    qemu-system-x86 \
    python3 \
    python3-pip \
    ca-certificates \
    wget \
    && python3 -m pip install --no-cache-dir websockify==0.13.0 \
    && wget -qO- "https://github.com/novnc/noVNC/archive/refs/tags/v${NOVNC_VERSION}.tar.gz" | tar xz -C /opt \
    && mv "/opt/noVNC-${NOVNC_VERSION}" /opt/novnc \
    && printf '%s\n' '<!doctype html><meta http-equiv="refresh" content="0; url=/vnc_lite.html?path=websockify"><title>Redirecting...</title>' > /opt/novnc/index.html \
    && apt-get purge -y --auto-remove python3-pip wget \
    && rm -rf /var/lib/apt/lists/*

RUN groupadd -r ctf \
    && useradd -r -g ctf -d /home/ctf -m ctf

WORKDIR /home/ctf

COPY division.iso /home/ctf/division.iso

RUN chown root:ctf /home/ctf/division.iso \
    && chmod 440 /home/ctf/division.iso

EXPOSE 31337

USER ctf

CMD ["sh", "-c", "qemu-system-x86_64 -m 64M -cdrom /home/ctf/division.iso -boot d -vnc 127.0.0.1:1 -no-reboot -no-shutdown -net none -sandbox on & exec websockify --web=/opt/novnc/ 31337 127.0.0.1:5901"]
