# Quant job scraper: health report

Written by the problem solver (`jobscraper/healer.py`) at the end of every run. Sync this file into the Performance Analizer Claude project to track it there.

Last run: 2026-12-08T23:39:23+00:00

## Status

2 problem(s) need a look, 0 handled automatically.

Jobs in email: 6, new: 6, raw results: 14190, emailed: True.

## Needs a look

- **Careers sites**: 51 sites failed in the same run (likely an outage or block at their hosting platform). Not counted towards resting them; they are tried again next run.
- **Indeed**: found 8 jobs; it usually finds about 85. Likely blocked or the site changed its page layout; the run carried on with the other sources. If it repeats next run, its scraper in jobscraper/sources needs a fix.

## Fixed automatically

- Nothing.

## Careers sites resting

- None.

## Jobs found per source, last runs (oldest first)

| Source | 12-06 17:38 | 12-06 23:37 | 12-07 05:38 | 12-07 11:43 | 12-07 17:45 | 12-07 23:40 | 12-08 05:39 | 12-08 11:39 | 12-08 17:43 | 12-08 23:39 |
|---|---|---|---|---|---|---|---|---|---|---|
| Careers sites | 4337 (51 err) | 4354 (51 err) | 4339 (51 err) | 4323 (51 err) | 4338 (51 err) | 4418 (50 err) | 4378 (51 err) | 4419 (49 err) | 4363 (51 err) | 4357 (51 err) |
| Indeed | 434 | 28 | 116 | 23 | 11 | 126 | 332 | 85 | 54 | 8 |
| LinkedIn | 2022 (11 err) | 1615 (17 err) | 1376 (21 err) | 1851 (16 err) | 1764 (16 err) | 1993 (14 err) | 900 (28 err) | 1465 (22 err) | 3566 (7 err) | 1938 (19 err) |
| NHS Jobs | 3623 | 3622 | 3439 | 3507 | 3594 | 3607 | 3439 | 3492 | 3594 | 3599 |
| eFinancialCareers | 4247 | 4243 | 4254 | 4260 | 4256 | 4257 | 4253 | 4256 | 4281 | 4288 |

## Most frequent problems, last 40 runs

- Careers sites: 40 run(s)
- Indeed: 9 run(s)
