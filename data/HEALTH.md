# Quant job scraper: health report

Written by the problem solver (`jobscraper/healer.py`) at the end of every run. Sync this file into the Performance Analizer Claude project to track it there.

Last run: 2026-12-07T17:45:29+00:00

## Status

2 problem(s) need a look, 0 handled automatically.

Jobs in email: 5, new: 5, raw results: 13963, emailed: True.

## Needs a look

- **Careers sites**: 51 sites failed in the same run (likely an outage or block at their hosting platform). Not counted towards resting them; they are tried again next run.
- **Indeed**: found 11 jobs; it usually finds about 92. Likely blocked or the site changed its page layout; the run carried on with the other sources. If it repeats next run, its scraper in jobscraper/sources needs a fix.

## Fixed automatically

- Nothing.

## Careers sites resting

- None.

## Jobs found per source, last runs (oldest first)

| Source | 12-05 11:36 | 12-05 17:37 | 12-05 23:39 | 12-06 05:40 | 12-06 11:39 | 12-06 17:38 | 12-06 23:37 | 12-07 05:38 | 12-07 11:43 | 12-07 17:45 |
|---|---|---|---|---|---|---|---|---|---|---|
| Careers sites | 4291 (51 err) | 4299 (51 err) | 4299 (51 err) | 4319 (50 err) | 4310 (51 err) | 4337 (51 err) | 4354 (51 err) | 4339 (51 err) | 4323 (51 err) | 4338 (51 err) |
| Indeed | 92 | 139 | 29 | 10 | 56 | 434 | 28 | 116 | 23 | 11 |
| LinkedIn | 1821 (17 err) | 2584 (8 err) | 2494 (11 err) | 2465 (13 err) | 2152 (15 err) | 2022 (11 err) | 1615 (17 err) | 1376 (21 err) | 1851 (16 err) | 1764 (16 err) |
| NHS Jobs | 3701 | 3701 | 3699 | 3626 | 3623 | 3623 | 3622 | 3439 | 3507 | 3594 |
| eFinancialCareers | 4247 | 4241 | 4233 | 4233 | 4244 | 4247 | 4243 | 4254 | 4260 | 4256 |

## Most frequent problems, last 40 runs

- Careers sites: 40 run(s)
- Indeed: 9 run(s)
