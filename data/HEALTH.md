# Quant job scraper: health report

Written by the problem solver (`jobscraper/healer.py`) at the end of every run. Sync this file into the Performance Analizer Claude project to track it there.

Last run: 2026-12-10T05:42:36+00:00

## Status

2 problem(s) need a look, 0 handled automatically.

Jobs in email: 7, new: 7, raw results: 13229, emailed: True.

## Needs a look

- **Careers sites**: 51 sites failed in the same run (likely an outage or block at their hosting platform). Not counted towards resting them; they are tried again next run.
- **Indeed**: found 16 jobs; it usually finds about 90. Likely blocked or the site changed its page layout; the run carried on with the other sources. If it repeats next run, its scraper in jobscraper/sources needs a fix.

## Fixed automatically

- Nothing.

## Careers sites resting

- None.

## Jobs found per source, last runs (oldest first)

| Source | 12-07 23:40 | 12-08 05:39 | 12-08 11:39 | 12-08 17:43 | 12-08 23:39 | 12-09 05:37 | 12-09 11:39 | 12-09 17:44 | 12-09 23:46 | 12-10 05:42 |
|---|---|---|---|---|---|---|---|---|---|---|
| Careers sites | 4418 (50 err) | 4378 (51 err) | 4419 (49 err) | 4363 (51 err) | 4357 (51 err) | 4148 (51 err) | 4336 (51 err) | 4356 (51 err) | 4377 (50 err) | 4333 (51 err) |
| Indeed | 126 | 332 | 85 | 54 | 8 | 26 | 355 | 90 | 127 | 16 |
| LinkedIn | 1993 (14 err) | 900 (28 err) | 1465 (22 err) | 3566 (7 err) | 1938 (19 err) | 2200 (13 err) | 2546 (8 err) | 2525 (7 err) | 2316 (11 err) | 1238 (24 err) |
| NHS Jobs | 3607 | 3439 | 3492 | 3594 | 3599 | 3449 | 3509 | 3554 | 3556 | 3373 |
| eFinancialCareers | 4257 | 4253 | 4256 | 4281 | 4288 | 4293 | 4281 | 4288 | 4281 | 4269 |

## Most frequent problems, last 40 runs

- Careers sites: 40 run(s)
- Indeed: 9 run(s)
