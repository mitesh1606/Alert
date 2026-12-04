# Stock news website + AI explanations + phone alerts

On weekdays (about 7:05-8:15 AM and around 1 PM India time, plus any time you press Run) a GitHub job collects official NSE and BSE filings plus Indian stock news, asks Claude to judge each headline
(good / bad / neutral, how big) and explain it in simple words, updates the website, and sends a phone alert
for important good news.

## Setup
1. Create a new **public** GitHub repo. Upload all these files, keeping `.github/workflows/alerts.yml`.
2. Settings > Pages > Build from branch: **main**, folder **/ (root)** > Save.
3. Get an API key at console.anthropic.com (add a little credit there; this is separate from the Claude app plan).
4. Settings > Secrets and variables > Actions > New repository secret:
   - `ANTHROPIC_API_KEY` = your key
   - `NTFY_TOPIC` = a long random name you also subscribe to in the ntfy app (optional, for phone alerts)
5. Actions tab > "stock-alerts" > Run workflow. Wait about a minute, then open
   `https://YOUR-USERNAME.github.io/YOUR-REPO/` in Chrome.

## Options
- Explanation language: in `.github/workflows/alerts.yml` change `EXPLAIN_LANGUAGE` (for example `simple Hindi`, `simple Gujarati`).
- Cost: only new headlines are sent to the AI, at most 60 per run, using the small, cheap model. Watch your usage
  in the console for the first few days. Lower `MAX_AI_PER_RUN` in `stock_alerts.py` to spend less.
- Without `ANTHROPIC_API_KEY` it still works, using simple keyword tags instead of AI.

## About timing and sources
- Official NSE and BSE filing feeds are read first, because the company files there before news sites write about it.
  Items from them are marked "Official filing" on the website.
- GitHub runs the job at the times set in `.github/workflows/alerts.yml` (UTC; IST = UTC + 5:30) and can delay a run by a few minutes, so nothing is truly instant. The look-back is 24 hours (72 hours on Monday) so overnight and weekend news is not missed; set `NEWS_WINDOW_HOURS` to change it.
- If NSE or BSE blocks a feed, that feed is skipped and the rest still work. Check the Actions log
  ("feed failed: ...") to see which ones fail.
- Routine paperwork (trading window notices, certificates, voting results and so on) is skipped to save cost and noise.

## My stocks (watchlist.txt)
Open `watchlist.txt` in your GitHub repo (pencil icon works on a phone), add one company name per line
(for example `Tata Motors`), and save. Those companies get their own news search every run, are tagged
"My stock" on the website (there is a "My stocks" button), and alert you on good news AND on medium or
bigger bad news. With more than 25 stocks the list rotates, so each stock is searched every few runs.

## New: safer alerts, upcoming events, price check
**1. Alerts wait for the AI, and follow your settings (`alert_settings.json`).**
- When an AI key is set, a story is never alerted on keyword guesses: it waits until Claude has read it (up to 3 hours, then it is dropped).
- `min_strength`: 1 small, 2 medium (default), 3 big. General good news below this does not alert. Your own stocks still alert on any good news.
- `quiet_hours`: set `"enabled": true` and the `start` and `end` (24-hour, India time). Alerts are held and sent when quiet time ends (dropped if older than 12 hours). Stories of `except_strength` or bigger (default 3) still come through; use 4 for no exceptions.
- On GitHub, edit the file with the pencil icon. Locally, edit it and the next run uses it.

**2. Upcoming events (menu: Events).** Board meetings, results dates, and ex/record dates for dividend, bonus, split, buyback and rights, read from the official filings. Only dates written clearly next to a label are used; if a notice has several unlabelled dates the event is skipped rather than guessed. Reminders go to your phone from 5 PM the day before and from 8 AM on the day, for your watchlist stocks (`remind_all` for every company). Reminders respect quiet hours.

**3. Price check on each story.** For recent stories about a company, the app looks up the price, the % change and today's volume against the 20-day average, and shows "Price agrees / disagrees / No clear price reaction" (a move of 1.5% or more is needed to say either). The price comes from Yahoo Finance and can be about 15 minutes late. A company is matched only when its name matches exactly; otherwise no price is shown. If the price source is blocked, stories simply appear without a price. Set `PRICE_CHECK=off` to turn it off.

## Only real good news
- Mutual fund, ETF, debt and bond notices (for example "HDFC Dividend Yield ... IDCW (9006083)") are skipped completely. BSE codes that start with 9 or have 7 digits are not company shares.
- **Good news** shows only confirmed (not rumour) good news that is medium or big, or is about one of your stocks. Small items are still in All news.
- Broker upgrades, target-price changes, "stocks to buy" lists and share price moves are opinions, not company events, so they are neutral. Issuing new shares is neutral too.
- Without an AI key the app can only guess from keywords. It is now strict (clear orders, profit rises, dividend/bonus/buyback announcements, approvals), but for accurate judgement add `ANTHROPIC_API_KEY` to your `.env` file.

## Accuracy upgrades (v7)
- **The AI answers in a fixed format** (tool output), so one badly formed answer no longer throws away a whole batch. Valid answers are kept, invalid ones are skipped and tried again on the next run, and a failed call is retried once.
- **Stricter proof.** A good or bad call needs evidence: at least 2 words from the headline that are not the company name (Ltd and Limited do not count), matched as whole words in order. Otherwise the story is shown as neutral. A company name is kept only if every word of it is in the headline.
- **Narrower rumour wording.** Only clear signs of an unconfirmed story count: reportedly, rumours, in talks, likely to, expected to, "sources said", and lower-case may/could/might. "Plans to", "eyes", "set to" and the month May no longer mark confirmed news as a rumour. Official filings are never rumours.
- **Company matching by NSE symbol.** The app downloads NSE's company list (`symbols_master.json`, refreshed weekly). Your watchlist can be a name or a symbol, and matches whole words only ("ITC" no longer matches "switch"). A story found by searching for one of your stocks is marked "My stock" only if it really names that stock. Prices use the exact NSE symbol. If the list cannot be downloaded (GitHub's servers are sometimes blocked), download `EQUITY_L.csv` from NSE's website, put it next to `stock_alerts.py`, and it is used instead.
- **Duplicates.** The same news from several outlets is shown once, with "Also reported by". Stories merge only if they start with the same company word, carry the same numbers and share most of their words, so two different companies are never merged by mistake.

## Accuracy safeguards
- Rumours ("reportedly", "sources said", "may acquire", "in talks"...) are marked **Unconfirmed** and never send alerts.
- Official exchange filings are marked "Official filing"; the AI is told to use only the numbers written in the headline.
- If the NSE and BSE feeds fail for several runs in a row, you get a warning notification.
- The website shows "sources ok / total" and a red warning if updates look delayed (older than 30 minutes).
- GitHub can switch off scheduled jobs in a repo that has had no activity for a long time. If the website
  warns about delays, open the Actions tab and re-enable the workflow.
- Still true: each feed lists only its latest stories, so during a very busy moment a story can slip between runs.
  The AI sees only headlines, so always open the story and check the price before acting.

## How the AI prompt is protected
- The AI must copy the exact words from the headline that justify a good/bad call (`evidence`). The script checks
  those words really are in the headline; if not, or if the AI says its confidence is low, the story is shown as
  neutral ("Not clear from the headline alone").
- A company name is kept only if it appears in the headline text.
- Mixed news is neutral, and strength 3 is allowed only for clearly major news.

## Running on your own computer (.env file)
1. Open the `.env` file (it may be hidden: turn on "show hidden files") and paste your values:
   `ANTHROPIC_API_KEY=...` and, if you want phone alerts, `NTFY_TOPIC=...`. No spaces, no quotes.
2. Run `python stock_alerts.py`. The script reads `.env` by itself, nothing to install.
3. Start the app: `python server.py`, then open http://localhost:8000 (use this instead of `python -m http.server`, which also shows your `.env` file to the browser).
4. `.env` is listed in `.gitignore`, so git will not upload it. Do not drag it into GitHub's web uploader either.
   On GitHub, put the same values in Settings > Secrets and variables > Actions instead.
5. If your key is ever exposed, delete it in console.anthropic.com and create a new one.

## Run from the website + automatic schedule (local app)
With `python server.py` running, the top of the website has two buttons:
- **Run now**: runs `stock_alerts.py` immediately and refreshes the news when it finishes.
- **Auto run**: choose Off, Every few minutes (1 to 120), or Fixed times every day (for example `09:30, 13:00, 16:45`, India time).
  The choice is saved in `schedule.json` and used again next time. Auto run works only while `server.py` is open.
- On GitHub Pages these buttons are disabled. GitHub runs the job by itself; to use fixed times there, change the `cron` line in
  `.github/workflows/alerts.yml` (GitHub uses UTC: India time minus 5:30, e.g. `"0 4 * * 1-5"` = 9:30 AM IST on weekdays).
- Duplicates: the same filing posted under two scrip codes (for example Welspun 532144 and 973309) is now shown once.

## The website (index.html)
- Light theme with a vertical menu on the left. Every item opens its own view:
  Period (Last 1 day, Last 3 days); News (All news, Good news, Bad news, Official filings, My stocks,
  Unconfirmed), each with a story count; and Stocks (one line per company).
- Each story shows the company name, headline, a plain explanation, tags, and the exact date and time in
  Indian Standard Time (IST), for example "01 Dec 2026 06:33 PM IST", plus how long ago.
- A coloured bar on the left of each story: green good, red bad, grey neutral.
- Stocks view: tap a company to see its news.
- Run locally: `python stock_alerts.py`, then `python -m http.server 8000` and open http://localhost:8000
