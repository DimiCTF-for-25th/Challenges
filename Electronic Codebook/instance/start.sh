#!/bin/sh
set -eu

exec socat TCP-LISTEN:${PORT},reuseaddr,fork EXEC:"python /app/realServer.py",pty,stderr,setsid,sigint,sane
