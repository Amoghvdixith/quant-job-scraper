# Reading the Workday banks from your own computer

About half the careers sites (Barclays, Citi, Deutsche Bank, BlackRock and others, 49 in all) run
on Workday. Since 16 Nov 2026 Workday has refused GitHub's servers (429 Too Many Requests), so the
digest has had no jobs straight from those banks. Workday doesn't refuse a normal home connection,
so a small job on your computer reads them and hands them to the digest.

## How it works

Since 1 Jan 2027 the same job also runs the main LinkedIn searches (LinkedIn refuses most of
GitHub's requests) and saves them to `data/linkedin_jobs.json`, and the digest's timer starts the job
about an hour before each digest run, so both files are fresh for every email. The 3-hourly schedule
below is now only a backup. A run takes about 45 minutes.

1. Every 3 hours GitHub asks your computer to run **Workday from my computer**
   (`.github/workflows/workday-local.yml`).
2. Your computer reads each Workday site's newest postings, keeps the ones whose title fits your
   target roles, reads their full job ads, and saves them to `data/workday_jobs.json` in the repo.
   This takes about 20 minutes.
3. The digest run on GitHub uses that file while it is less than 8 hours old, and doesn't ask
   Workday itself. If the file is older (your computer was off), the digest does what it did
   before: it searches those banks on LinkedIn instead.

## One-time setup (about 15 minutes)

1. **Install Git and Python** on the computer, if they aren't there already:
   - Git: https://git-scm.com/downloads (on Windows this also installs Git Bash, which the job uses)
   - Python 3.11 or newer: https://www.python.org/downloads/ (on Windows, tick "Add python.exe to PATH")
2. **Add your computer as a runner.** On GitHub, open the repo, then
   **Settings → Actions → Runners → New self-hosted runner**. Pick your computer's system
   (Windows, macOS or Linux) and run the commands GitHub shows, in order. When `config` asks
   questions, press Enter to accept the defaults.
3. **Make it start by itself** so you don't have to keep a window open:
   - Windows: answer **Y** when `config.cmd` asks "run as service".
   - macOS or Linux: in the runner folder, run `./svc.sh install` and then `./svc.sh start`.
4. **Protect your computer** (the repo is public): **Settings → Actions → General → "Fork pull
   request workflows from outside collaborators"** → choose **"Require approval for all external
   contributors"**, then Save. The Workday job itself only starts on its schedule or when you
   press Run, never from a pull request.
5. **Test it:** open the **Actions** tab → **Workday from my computer** → **Run workflow**. After a
   few minutes it should be green, and the repo should have a new `data/workday_jobs.json`.

## Good to know

- **Windows:** the runner service uses its own limited account, which doesn't see your PATH. Add
  Git Bash and Python for it in `C:\actions-runner\.env`, for example
  `PATH=C:\Program Files\Git\bin;C:\Program Files\Python314;...`, then restart the runner service.
  Python must be installed "for all users" (or somewhere that account can read).
- Runner 2.339.0 on Windows fails at the "run as service" step of `config.cmd`
  (https://github.com/actions/runner/issues/4929). The runner still registers; install the
  service with the runner's own `bin\RunnerService.exe` (sc.exe create ... ) as an administrator.
- Press **Run workflow** once. A second press waits for the first run to finish.

- The computer must be switched on and awake at run times. If it is asleep or off, that run waits
  and is replaced by the next one; the digest falls back to LinkedIn for those banks.
- **Sleep during a run makes it fail.** If the computer sleeps part-way through the ~20 minute
  run, GitHub loses touch with the runner and marks the run red ("The self-hosted runner lost
  communication with the server"). The job now asks Windows not to idle-sleep while it runs, but
  closing the lid or choosing Sleep still stops it. To avoid these red runs entirely, set
  **Settings → System → Power → Sleep** to "Never" when plugged in, and in **Control Panel →
  Power Options → Choose what closing the lid does**, set "When I close the lid" to "Do nothing"
  for "Plugged in". A failed run does no harm: the next one replaces it.
- Python packages go in a folder in your home directory (`.quant-job-scraper-venv`), not
  system-wide.
- Workday is asked politely: one request every 4 seconds, at most 3 pages (60 postings) a site.
- To stop it, remove the runner under **Settings → Actions → Runners**.
- After saving, the job also checks the email digest: if an email slot was missed and no digest
  run is on its way, it starts one. This restarts the digest when GitHub drops its own runs.
