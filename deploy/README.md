# Run Field Test on a private VPS

The Telegram pilot runs as one non-root worker with a persistent SQLite volume and bounded logs. It uses outbound HTTPS to Telegram. No domain, TLS certificate, public application port, web server or payment account is required. The bot answers anyone who opens a private chat with it. Keep the bot username unadvertised while testing.

## First run

Use a Linux server with Git, Bash, Docker Engine and Docker Compose v2. Ensure the Docker service starts on boot. Use an account you trust with Docker access. In Telegram, register a dedicated bot with [BotFather](https://t.me/BotFather) using `/newbot`. Keep the token on the VPS. Stop any previous poller using that token.

```bash
git clone https://github.com/jamesosintdef-ui/elite-predators-aptitude.git
cd elite-predators-aptitude
bash deploy/start.sh
```

Enter the token at the hidden prompt. The script writes a new mode-600 `.env` if absent, reuses an existing file, builds the image, checks Telegram credentials and any active webhook, then starts the bot. Look for the printed Telegram link. To correct a token or add the optional `SUPPORT` and `CHANNEL_URL` settings, use a text editor on the VPS and run the script again.

The token stays out of source control and the Docker build context. Users with Docker or root access can inspect container environment variables. Do not share `.env`, `docker inspect` or expanded Compose configuration. If a token leaks, revoke it with BotFather and replace it on the server.

## Test in Telegram

1. Follow the printed link and send `/start`. Check that the Elite Predators welcome card appears.
2. Choose **Begin or resume**, answer one item and send `/test`. Check that it resumes at question two.
3. Finish the sitting. Confirm the practice points, raw score, section breakdown and **Review answers**. Check `/disclaimer` and `/vip`. A standard user should see the membership requirement for `/report`.
4. Run `docker compose restart bot` on the VPS and send `/result` after startup. The latest score should still be there.

## Operations

Run commands from the same checkout to retain the same Compose project and volume.

- Check status with `docker compose ps` and `docker compose logs --tail 30 bot`. The startup log shows the bot username. A conflict usually means another process is polling the same bot.
- Stop with `docker compose stop bot`. Start with `bash deploy/start.sh`. The worker restarts after a reboot unless deliberately stopped.
- Update with `git pull --ff-only && bash deploy/start.sh`. Only deploy reviewed changes. Keep one replica per token.
- The database is at `/data/fieldtest.sqlite` on the `fieldtest-data` volume. Back it up securely. Avoid `docker compose down -v`, which deletes the data volume.
- This Compose profile runs the free Telegram flow only. The standalone VIP checkout and production signing require separate configuration before launch.
