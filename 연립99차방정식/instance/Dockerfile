FROM python:3.13-slim

WORKDIR /app
COPY chall.py /app/chall.py
COPY server.py /app/server.py

EXPOSE 1337
CMD ["python3", "-u", "/app/server.py"]

