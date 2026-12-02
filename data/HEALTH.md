# Quant job scraper: health report

Written by the problem solver (`jobscraper/healer.py`) at the end of every run. Sync this file into the Performance Analizer Claude project to track it there.

Last run: 2026-12-02T23:32:27+00:00

## Status

2 problem(s) need a look, 0 handled automatically.

Jobs in email: 186, new: 5, raw results: 15880, emailed: True.

## Needs a look

- **Careers sites**: 50 sites failed in the same run (likely an outage or block at their hosting platform). Not counted towards resting them; they are tried again next run.
- **Indeed**: found 17 jobs; it usually finds about 97. Likely blocked or the site changed its page layout; the run carried on with the other sources. If it repeats next run, its scraper in jobscraper/sources needs a fix.

## Fixed automatically

- Nothing.

## Careers sites resting

- None.

## Jobs found per source, last runs (oldest first)

| Source | 11-30 17:43 | 11-30 23:44 | 12-01 05:39 | 12-01 11:42 | 12-01 17:40 | 12-01 23:42 | 12-02 05:38 | 12-02 11:40 | 12-02 17:29 | 12-02 23:32 |
|---|---|---|---|---|---|---|---|---|---|---|
| Careers sites | 4271 (51 err) | 4286 (51 err) | 4278 (51 err) | 4293 (51 err) | 4329 (50 err) | 4314 (51 err) | 4327 (50 err) | 4311 (51 err) | 4313 (51 err) | 4328 (50 err) |
| Indeed | 104 | 231 | 77 | 51 | 9 | 16 | 307 | 97 | 139 | 17 |
| LinkedIn | 2136 (11 err) | 2991 (9 err) | 3317 (9 err) | 2794 (8 err) | 3027 (10 err) | 3048 (5 err) | 1697 (17 err) | 2534 (12 err) | 4489 (2 err) | 3763 (4 err) |
| NHS Jobs | 3522 | 3537 | 3302 | 3389 | 3531 | 3553 | 3408 | 3476 | 3559 | 3565 |
| eFinancialCareers | 4204 (1 err) | 4216 | 4235 | 4229 | 4202 | 4198 | 4186 | 4208 | 4192 | 4207 |

## Most frequent problems, last 40 runs

- Careers sites: 40 run(s)
- Indeed: 7 run(s)
