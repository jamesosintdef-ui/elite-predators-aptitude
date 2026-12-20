![Elite Predators Field Test](fieldtest/static/cover.png)

# Elite Predators | Field Test

A private-chat Telegram bot for analytical reasoning practice. A 16-minute sitting draws 16 questions from 32 original items. Each section includes two foundation and two advanced items, with randomized answer positions. Topics include checking evidence, reading maps, working with base rates and testing deductions.

**Standard** participants get a written breakdown, practice advice and a question-by-question review. **VIP** members also receive a signed PDF at completion and can retrieve it with `/report`. A report ID identifies the sitting without publishing a Telegram ID.

## IQ-style practice score

Both membership levels see the same raw result and practice score. The scale starts at 60 and adds five points per correct response. For example, 13/16 gives 125 practice points. An unanswered sitting shows N/A. Incorrect, skipped and timed-out items add zero. The 60–140 range is a design choice. A score of 100 means eight correct answers and says nothing about a population average.

Use `/disclaimer` for scoring, permitted use and report limitations. Results are for personal practice only. They cannot establish IQ, a diagnosis or suitability for employment, education or military service. A PDF signature verifies the file and issuer only. Have local counsel review consumer notices, privacy and payment terms before launch.

These questions have no representative norms, reliability estimates or validation for individual decisions. Do not convert scores into IQ values, percentiles or selection recommendations. The two difficulty levels reflect author judgment. Pilot unseen items, review distractors and examine item performance and fairness before considering formal use.

## Deploy on a private VPS

Use the [VPS guide](deploy/README.md) for a Docker Compose deployment with a private token prompt, persistent test history and automatic restarts.

## Run locally

Use Python 3.12 and a persistent local filesystem. No Telegram or Razorpay account is needed for the tests or sample.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q
python -m fieldtest.sample
python -m fieldtest.preview
cp .env.example .env
```

Open `output/field-test.html` in a browser for an offline walkthrough. It simulates the timed test and answer review using the public practice bank. Telegram renders its own native message styling.

The sample creates `output/sample.pdf` with an ephemeral self-signed certificate. With Poppler, `pdfsig output/sample.pdf` verifies file integrity. Expect an unknown issuer for this sample. The private key is discarded.

1. Register **Elite Predators | Field Test** with [BotFather](https://t.me/BotFather). Suggested username `ElitePredatorsFieldTestBot` is subject to availability. Disable group use. Set the avatar from [the brand artwork](fieldtest/static/avatar.png).
2. Store the token in `BOT_TOKEN`. Set `SUPPORT` to a monitored public contact and optionally `CHANNEL_URL` to the actual channel. Keep all secrets outside Git.
3. Run `python -m fieldtest.bot` with one worker. It uses outbound long polling. Send `/start` in a private chat. Standard tests work without payment or signing credentials.

| Command | Action |
| --- | --- |
| /test | Start or resume. The deadline persists across restarts. |
| /result | View the latest completed sitting and review explanations. |
| /vip, /redeem CODE | Check membership or activate an existing code. |
| /report | Retrieve the latest signed PDF while membership is active. |
| /privacy, /erase | Inspect retention or remove current and completed tests. |
| /paysupport | Find the operator's support contact. |

## Telegram pilot on Railway

The root `railway.toml` starts one polling worker from the GitHub source. Use a dedicated BotFather bot and stop any other poller for that token first. A public domain, HTTP health check and payment keys are unnecessary for this pilot.

1. Attach persistent storage at `/data`, set `DATABASE=/data/fieldtest.sqlite`, and keep the replica count at one. Leave sleeping disabled for continuous polling.
2. In the service variables, set `BOT_TOKEN` as a sealed secret. Never paste it in an issue, chat, build command or tracked file. Use a public support handle in `SUPPORT` if available. Leave sales disabled.
3. Deploy and check the startup log for the expected bot username. In a private chat send `/start`, choose **Begin or resume**, answer one item and send `/test` to verify resume. Finish the test, check **Review answers**, then check `/result`, `/disclaimer` and `/vip`. Confirm that `/report` does not issue a PDF for a standard account. Recheck `/result` after a restart to verify storage.
4. This worker runs only the bot. Before deploying the separate checkout, plan shared database access. Separate Railway services cannot mount the same SQLite volume simultaneously.

## Signing and membership

Provide an encrypted PKCS#12 certificate and private key to the **bot worker only** using `SIGNING_P12` and `SIGNING_PASSWORD`. Use an issuer trusted by intended readers or distribute the public certificate separately for explicit trust. Signatures attest to the issued file. They do not establish the test taker's identity. A failed signature never falls back to an unsigned PDF.

[Telegram requires Stars for digital purchases in bots and mini apps](https://core.telegram.org/bots/payments-stars). The bot has no payment link or UPI checkout. An independent membership site accepts UPI through Razorpay. Do not embed it in Telegram or use it to direct bot users to an alternate payment channel. Review platform and merchant terms before selling. If offering purchases inside Telegram, implement Stars separately.

Run the website and bot on the same host with the same absolute `DATABASE` path. Use separate service environments in production. The web worker needs only the database, public support contact and payment settings. The checked-in configuration keeps sales disabled.

```sh
gunicorn --workers 2 --bind 127.0.0.1:5000 fieldtest.web:app
```

1. Serve the website behind HTTPS. Limit request rates at the proxy, especially for `POST /order`. Use Razorpay test keys first. Enable UPI and automatic capture. Set `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, a distinct `RAZORPAY_WEBHOOK_SECRET`, `SUPPORT`, whole-rupee `VIP_PRICE_INR` and `VIP_DAYS` (default 30 days). No price is assumed.
2. Configure [Razorpay webhooks](https://razorpay.com/docs/webhooks/) at `/webhooks/razorpay` for `payment.captured`, `refund.processed` and `payment.dispute.created`. Use a dedicated account or reconcile unrelated events. Keep live and test data separate.
3. Verify the signing setup before enabling `SALES_ENABLED=yes` in staging. Test a full checkout, redemption, PDF validation and refund with test credentials before production. Check merchant disclosures, refund policy, privacy terms and applicable taxes before going live.
4. The server checks the webhook signature against the raw body and matches the order, amount, INR, captured status and UPI method. Client callbacks and screenshots cannot grant access. A secure HTTP-only browser cookie can recover the activation code for seven days from order creation. The database stores its digest. A code binds to one Telegram account on redemption. Membership starts at activation and does not auto-renew or stack. Any processed refund or opened dispute revokes the linked grant. Review partial refunds and resolved disputes manually.
5. Monitor unmatched payments and webhook delivery in Razorpay. For a lost cookie, verify the order and purchaser with the processor before refund or support action. Never accept a screenshot alone or request a PIN. Use a supervisor to restart both services and back up the SQLite database securely.

## Question bank and privacy

The included practice questions and keys are public. For fresh private sittings, set `PRIVATE_BANK` to a protected JSON file outside the repository. Supply an array of objects like the following, with at least two per domain (`logic`, `data`, `space`, `source`) and tier (`1`, `2`). Use unique IDs and put the correct response first. Keep IDs, option order and keys stable while attempts are retained.

```json
{"key":"data-1-private01","prompt":"Six of 24 entries are late. What share is late?","answers":"25%|20%|30%|40%","why":"Six divided by 24 is one quarter."}
```

SQLite holds Telegram IDs, responses, times, order IDs, payment references and membership expiry. The bot retains the active sitting and ten completed results per account. Erasing tests preserves financial records and access. Protect the database, restrict log access, publish an appropriate retention policy and handle deletion requests through the support contact. Results already delivered remain in Telegram until removed there.

## Branding

The [EP vector artwork](fieldtest/static/elite-predators.svg) is a redraw of the channel logo. The report and welcome card use both paths. The Telegram avatar uses the monogram so the letters stay clear at small sizes. To rebuild the static PNGs with Poppler and refresh the offline demo, run the following from the project root.

```sh
python -m fieldtest.sample
pdftocairo -singlefile -png -r 144 output/cover.pdf fieldtest/static/cover
pdftocairo -singlefile -png -r 144 output/avatar.pdf fieldtest/static/avatar
python -m fieldtest.preview
```
