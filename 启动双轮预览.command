#!/bin/zsh
set -eu
cd "$(dirname "$0")"
export HSP_MODE=preview PYTHONDONTWRITEBYTECODE=1
umask 077
for runner in .venv/bin/python ../hsp-llm-platform/venv/bin/python python3; do
  if "$runner" -c 'import uvicorn, fastapi, dotenv, multipart, httpx, itsdangerous, jinja2' 2>/dev/null; then
    exec "$runner" preview.py
  fi
done
echo '缺少 Python 依赖，请先参照 README.md 的独立安装部分。'
read 'reply?按回车退出。'
