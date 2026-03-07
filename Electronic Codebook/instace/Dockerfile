FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=1337

COPY realServer.py myArt.pyc ./

RUN apt-get update \
    && apt-get install -y --no-install-recommends socat \
    && pip install --no-cache-dir pycryptodome \
    && rm -rf /var/lib/apt/lists/*

COPY start.sh ./start.sh
RUN chmod +x ./start.sh

EXPOSE 1337

CMD ["./start.sh"]
