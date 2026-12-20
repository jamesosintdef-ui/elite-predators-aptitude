#!/usr/bin/env bash
# Run in an interactive terminal on the VPS. Never use shell tracing for secrets.
set +x
set -euo pipefail
cd "$(dirname "$0")/.."
umask 077
docker compose version >/dev/null
if [[ ! -f .env ]]; then
    read -rsp "Paste your BotFather token (hidden) and press Enter: " token
    printf '\n'
    if [[ ! "$token" =~ ^[0-9]+:[A-Za-z0-9_-]+$ ]]; then
        echo "Unexpected token format. Copy the full token from BotFather." >&2
        exit 1
    fi
    (set -C; printf 'BOT_TOKEN=%s\n' "$token" > .env)
    unset token
else
    echo "Using the existing .env file."
fi
chmod 600 .env
unset BOT_TOKEN
docker compose build bot
docker compose run --rm --no-deps -T bot python -m fieldtest.preflight
docker compose up -d --no-build bot
docker compose logs --tail 10 bot
echo "Open the Telegram link printed above and send /start. Check logs with docker compose logs --tail 30 bot."
