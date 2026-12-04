# Deploy guide: GitHub -> phone (safe for your API key)

## The golden rule
Your API key must live ONLY in **GitHub Secrets** (and your private local `.env`). Never inside any file in the repo.
This zip contains NO key. `.env` is blocked by `.gitignore`. I also removed a line that printed part of your key into the (public) Actions log.

---
## PART 1 - Put it on GitHub (do this on a laptop, 10 min)

### A. Create the repo
1. github.com > **New repository** > name `stock-alerts` > **Public** (needed for free GitHub Pages) > Create.
   (Public is OK because the key is in Secrets, not in files.)

### B. Upload the files (pick ONE way)
**Easy way (browser):**
1. Unzip `stock-alerts.zip` on your computer.
2. In the new repo click **uploading an existing file**, drag ALL files from inside the folder, including the `.github` folder.
   - If `.github` doesn't drag in (hidden folder), click **Add file > Create new file**, type `.github/workflows/alerts.yml`, paste the content of that file, commit.
3. Commit changes.

**Git way (terminal):**
```
cd stock-alerts
git init
git add .
git status          # CHECK: .env must NOT be listed
git commit -m "first version"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/stock-alerts.git
git push -u origin main
```

### C. Add secrets (this is where the key goes)
Repo > **Settings > Secrets and variables > Actions > New repository secret**
- Name: `ANTHROPIC_API_KEY`  Value: your key (sk-ant-...)
- Name: `NTFY_TOPIC`  Value: a long random name, e.g. `mitesh-stock-k29x8qv7zt41` (no spaces)
  Anyone who knows this name can read your alerts, so make it long and never post it.

### D. Allow the bot to save results
Repo > **Settings > Actions > General > Workflow permissions** > choose **Read and write permissions** > Save.

### E. Turn on the website
Repo > **Settings > Pages** > Source: *Deploy from a branch* > Branch `main`, folder `/ (root)` > Save.

### F. First run
Repo > **Actions** tab > click **stock-alerts** > **Run workflow**. Wait ~1 minute. A green tick = working.
Your site: `https://YOUR-USERNAME.github.io/stock-alerts/`

---
## PART 2 - Notifications on your phone (ntfy)
1. Install the **ntfy** app (Play Store / App Store).
2. Open it > **+** > topic = exactly the same `NTFY_TOPIC` you saved in GitHub > Subscribe.
3. Android: allow notifications for ntfy, and set battery to "Unrestricted" for ntfy so alerts aren't delayed.
4. iPhone: allow notifications when asked.
5. Test: Actions > Run workflow again; or in the ntfy app open your topic and send a test message.

Alerts arrive only for news that passes your `alert_settings.json` rules (default: medium+ good news, and any good news on your watchlist stocks).

---
## When it runs (India time) and how to run it yourself
Automatic, Monday to Friday only:
- **Morning: every 10 min from 7:05 to 8:15 AM**, so the news is ready and your phone alerts have arrived before 8:30 AM (market opens 9:15 AM).
- **Afternoon: 12:45 PM and 1:05 PM.**
- GitHub can delay a scheduled run by 5-15 minutes, which is why the morning has many runs, not one.
- Each run looks back 24 hours (72 hours on Monday, to catch weekend news), so overnight news is included.

**Run it yourself any time (from your phone):**
1. Open your site and tap **Run now**. It opens GitHub's Actions page for this workflow.
2. Tap **Run workflow** (grey button), then the green **Run workflow** button. Log in to GitHub if asked.
3. Wait ~1 minute, go back to the site and refresh. New alerts arrive in the ntfy app.
Tip: bookmark that GitHub page, or add it to your home screen too.

**Change the times:** edit the `cron` lines in `.github/workflows/alerts.yml` (UTC = IST minus 5:30; 8:00 AM IST = `30 2`). Use `1-5` for Mon-Fri, or `*` to include weekends.

Note: event reminders ("Tomorrow: board meeting") are normally sent from 5 PM the day before. With these times there is no 5 PM run, so you get the reminder the next morning instead. To also get 5 PM reminders, add `- cron: "30 11 * * 1-5"` (5:00 PM IST).

---
## PART 3 - Open the UI on your phone like an app
1. Open `https://YOUR-USERNAME.github.io/stock-alerts/` in **Chrome** (Android) or **Safari** (iPhone).
2. Android: menu (3 dots) > **Install app** / **Add to Home screen**.
   iPhone: Share button > **Add to Home Screen**.
3. A "Stock Alerts" icon appears on your home screen and opens full-screen.

Tip: in the ntfy app you can also tap an alert and it opens the story link.

---
## PART 4 - Your watchlist
Repo > open `watchlist.txt` > pencil icon > add one company per line > Commit. Works from phone browser too.

---
## Key safety checklist
- [ ] Key only in GitHub Secrets (never in a file, never in `.env.example`)
- [ ] `git status` does not show `.env` before committing
- [ ] Set a monthly spend limit in console.anthropic.com > Billing/Limits
- [ ] If you ever paste the key anywhere by mistake: delete it in console.anthropic.com and create a new one, then update the GitHub Secret
- [ ] Don't share your `NTFY_TOPIC` name

## Troubleshooting
- **Site shows 404**: wait 2 min after enabling Pages; check the repo is Public.
- **Workflow fails at "Save state" (permission)**: redo step D.
- **No news / AI off banner**: check the secret name is exactly `ANTHROPIC_API_KEY`.
- **No phone alerts**: topic must match exactly in GitHub secret and ntfy app.
- **Updates stop after weeks of no activity**: GitHub pauses idle schedules; Actions tab > re-enable workflow.
- **Cost**: only new headlines go to the AI (max 60/run, cheap model). Lower `MAX_AI_PER_RUN` in `stock_alerts.py` to spend less. The new schedule is only about 10 runs per day, so AI cost and GitHub minutes are much lower than before.
