FROM python:3.13-slim

ENV PORT=31337

RUN apt-get update && apt-get install -y --no-install-recommends socat \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY app.py /app/app.py

EXPOSE 31337

CMD ["sh", "-c", "socat TCP-LISTEN:${PORT},reuseaddr,fork EXEC:'python3 /app/app.py',pty,stderr,setsid,sigint,sane"]
