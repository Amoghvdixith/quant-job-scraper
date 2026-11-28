# Quant job scraper: health report

Written by the problem solver (`jobscraper/healer.py`) at the end of every run. Sync this file into the Performance Analizer Claude project to track it there.

Last run: 2026-11-28T23:39:50+00:00

## Status

2 problem(s) need a look, 0 handled automatically.

Jobs in email: 327, new: 5, raw results: 14823, emailed: True.

## Needs a look

- **Careers sites**: 51 sites failed in the same run (likely an outage or block at their hosting platform). Not counted towards resting them; they are tried again next run.
- **Indeed**: found 13 jobs; it usually finds about 100. Likely blocked or the site changed its page layout; the run carried on with the other sources. If it repeats next run, its scraper in jobscraper/sources needs a fix.

## Fixed automatically

- Nothing.

## Careers sites resting

- None.

## Jobs found per source, last runs (oldest first)

| Source | 11-26 17:39 | 11-26 23:21 | 11-27 05:34 | 11-27 11:40 | 11-27 17:41 | 11-27 23:42 | 11-28 05:43 | 11-28 11:38 | 11-28 17:40 | 11-28 23:39 |
|---|---|---|---|---|---|---|---|---|---|---|
| Careers sites | 4287 (51 err) | 4300 (51 err) | 4281 (51 err) | 4277 (50 err) | 4277 (50 err) | 4262 (51 err) | 4253 (51 err) | 4254 (51 err) | 4274 (50 err) | 4254 (51 err) |
| Indeed | 65 | 152 | 29 | 20 | 57 | 441 | 100 | 140 | 28 | 13 |
| LinkedIn | 5112 (3 err) | 5213 | 5112 (1 err) | 5075 (3 err) | 4301 (4 err) | 2866 (10 err) | 4475 (3 err) | 2516 (9 err) | 2073 (14 err) | 2694 (10 err) |
| NHS Jobs | 3571 | 3576 | 3571 | 3592 | 3641 | 3658 | 3655 | 3655 | 3653 | 3650 |
| eFinancialCareers | 4239 | 4237 | 4241 | 4226 | 4218 | 4215 | 4223 | 4209 | 4226 | 4212 |

## Most frequent problems, last 40 runs

- Careers sites: 40 run(s)
- Indeed: 5 run(s)
