# Quant job scraper: health report

Written by the problem solver (`jobscraper/healer.py`) at the end of every run. Sync this file into the Performance Analizer Claude project to track it there.

Last run: 2026-12-04T17:43:07+00:00

## Status

2 problem(s) need a look, 0 handled automatically.

Jobs in email: 12, new: 12, raw results: 14896, emailed: True.

## Needs a look

- **Careers sites**: 50 sites failed in the same run (likely an outage or block at their hosting platform). Not counted towards resting them; they are tried again next run.
- **Indeed**: found 12 jobs; it usually finds about 97. Likely blocked or the site changed its page layout; the run carried on with the other sources. If it repeats next run, its scraper in jobscraper/sources needs a fix.

## Fixed automatically

- Nothing.

## Careers sites resting

- None.

## Jobs found per source, last runs (oldest first)

| Source | 12-02 11:40 | 12-02 17:29 | 12-02 23:32 | 12-03 05:46 | 12-03 11:43 | 12-03 17:39 | 12-03 23:41 | 12-04 05:41 | 12-04 11:40 | 12-04 17:43 |
|---|---|---|---|---|---|---|---|---|---|---|
| Careers sites | 4311 (51 err) | 4313 (51 err) | 4328 (50 err) | 4301 (51 err) | 4306 (51 err) | 4325 (51 err) | 4356 (50 err) | 4306 (51 err) | 4323 (50 err) | 4326 (50 err) |
| Indeed | 97 | 139 | 17 | 2 | 38 | 381 | 65 | 153 | 27 | 12 |
| LinkedIn | 2534 (12 err) | 4489 (2 err) | 3763 (4 err) | 2424 (13 err) | 3306 (5 err) | 3665 (5 err) | 2670 (10 err) | 3459 (5 err) | 2236 (16 err) | 2620 (8 err) |
| NHS Jobs | 3476 | 3559 | 3565 | 3460 | 3509 | 3578 | 3588 | 3582 | 3595 | 3685 |
| eFinancialCareers | 4208 | 4192 | 4207 | 4195 | 4233 | 4268 | 4267 | 4275 | 4248 | 4253 |

## Most frequent problems, last 40 runs

- Careers sites: 40 run(s)
- Indeed: 8 run(s)
