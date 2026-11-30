# Quant job scraper: health report

Written by the problem solver (`jobscraper/healer.py`) at the end of every run. Sync this file into the Performance Analizer Claude project to track it there.

Last run: 2026-11-30T05:39:52+00:00

## Status

2 problem(s) need a look, 0 handled automatically.

Jobs in email: 205, new: 0, raw results: 14103, emailed: True.

## Needs a look

- **Careers sites**: 51 sites failed in the same run (likely an outage or block at their hosting platform). Not counted towards resting them; they are tried again next run.
- **Indeed**: found 17 jobs; it usually finds about 100. Likely blocked or the site changed its page layout; the run carried on with the other sources. If it repeats next run, its scraper in jobscraper/sources needs a fix.

## Fixed automatically

- Nothing.

## Careers sites resting

- None.

## Jobs found per source, last runs (oldest first)

| Source | 11-27 23:42 | 11-28 05:43 | 11-28 11:38 | 11-28 17:40 | 11-28 23:39 | 11-29 05:40 | 11-29 11:14 | 11-29 17:38 | 11-29 23:41 | 11-30 05:39 |
|---|---|---|---|---|---|---|---|---|---|---|
| Careers sites | 4262 (51 err) | 4253 (51 err) | 4254 (51 err) | 4274 (50 err) | 4254 (51 err) | 4254 (51 err) | 4255 (51 err) | 4258 (51 err) | 4257 (51 err) | 4239 (51 err) |
| Indeed | 441 | 100 | 140 | 28 | 13 | 42 | 381 | 53 | 115 | 17 |
| LinkedIn | 2866 (10 err) | 4475 (3 err) | 2516 (9 err) | 2073 (14 err) | 2694 (10 err) | 3051 (10 err) | 4901 | 3158 (10 err) | 2037 (14 err) | 2342 (12 err) |
| NHS Jobs | 3658 | 3655 | 3655 | 3653 | 3650 | 3556 | 3556 | 3555 | 3551 | 3305 |
| eFinancialCareers | 4215 | 4223 | 4209 | 4226 | 4212 | 4221 | 4220 | 4203 | 4195 | 4200 |

## Most frequent problems, last 40 runs

- Careers sites: 40 run(s)
- Indeed: 5 run(s)
