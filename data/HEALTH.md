# Quant job scraper: health report

Written by the problem solver (`jobscraper/healer.py`) at the end of every run. Sync this file into the Performance Analizer Claude project to track it there.

Last run: 2026-12-06T05:40:36+00:00

## Status

2 problem(s) need a look, 0 handled automatically.

Jobs in email: 2, new: 2, raw results: 14653, emailed: True.

## Needs a look

- **Careers sites**: 50 sites failed in the same run (likely an outage or block at their hosting platform). Not counted towards resting them; they are tried again next run.
- **Indeed**: found 10 jobs; it usually finds about 92. Likely blocked or the site changed its page layout; the run carried on with the other sources. If it repeats next run, its scraper in jobscraper/sources needs a fix.

## Fixed automatically

- Nothing.

## Careers sites resting

- None.

## Jobs found per source, last runs (oldest first)

| Source | 12-03 23:41 | 12-04 05:41 | 12-04 11:40 | 12-04 17:43 | 12-04 23:43 | 12-05 05:39 | 12-05 11:36 | 12-05 17:37 | 12-05 23:39 | 12-06 05:40 |
|---|---|---|---|---|---|---|---|---|---|---|
| Careers sites | 4356 (50 err) | 4306 (51 err) | 4323 (50 err) | 4326 (50 err) | 4305 (51 err) | 4306 (51 err) | 4291 (51 err) | 4299 (51 err) | 4299 (51 err) | 4319 (50 err) |
| Indeed | 65 | 153 | 27 | 12 | 47 | 464 | 92 | 139 | 29 | 10 |
| LinkedIn | 2670 (10 err) | 3459 (5 err) | 2236 (16 err) | 2620 (8 err) | 2969 (8 err) | 1787 (20 err) | 1821 (17 err) | 2584 (8 err) | 2494 (11 err) | 2465 (13 err) |
| NHS Jobs | 3588 | 3582 | 3595 | 3685 | 3705 | 3704 | 3701 | 3701 | 3699 | 3626 |
| eFinancialCareers | 4267 | 4275 | 4248 | 4253 | 4258 | 4240 | 4247 | 4241 | 4233 | 4233 |

## Most frequent problems, last 40 runs

- Careers sites: 40 run(s)
- Indeed: 8 run(s)
