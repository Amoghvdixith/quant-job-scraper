# Quant job scraper: health report

Written by the problem solver (`jobscraper/healer.py`) at the end of every run. Sync this file into the Performance Analizer Claude project to track it there.

Last run: 2026-12-01T17:40:55+00:00

## Status

2 problem(s) need a look, 0 handled automatically.

Jobs in email: 160, new: 8, raw results: 15098, emailed: True.

## Needs a look

- **Careers sites**: 50 sites failed in the same run (likely an outage or block at their hosting platform). Not counted towards resting them; they are tried again next run.
- **Indeed**: found 9 jobs; it usually finds about 77. Likely blocked or the site changed its page layout; the run carried on with the other sources. If it repeats next run, its scraper in jobscraper/sources needs a fix.

## Fixed automatically

- Nothing.

## Careers sites resting

- None.

## Jobs found per source, last runs (oldest first)

| Source | 11-29 11:14 | 11-29 17:38 | 11-29 23:41 | 11-30 05:39 | 11-30 11:40 | 11-30 17:43 | 11-30 23:44 | 12-01 05:39 | 12-01 11:42 | 12-01 17:40 |
|---|---|---|---|---|---|---|---|---|---|---|
| Careers sites | 4255 (51 err) | 4258 (51 err) | 4257 (51 err) | 4239 (51 err) | 4247 (51 err) | 4271 (51 err) | 4286 (51 err) | 4278 (51 err) | 4293 (51 err) | 4329 (50 err) |
| Indeed | 381 | 53 | 115 | 17 | 10 | 104 | 231 | 77 | 51 | 9 |
| LinkedIn | 4901 | 3158 (10 err) | 2037 (14 err) | 2342 (12 err) | 3099 (6 err) | 2136 (11 err) | 2991 (9 err) | 3317 (9 err) | 2794 (8 err) | 3027 (10 err) |
| NHS Jobs | 3556 | 3555 | 3551 | 3305 | 3345 | 3522 | 3537 | 3302 | 3389 | 3531 |
| eFinancialCareers | 4220 | 4203 | 4195 | 4200 | 4185 | 4204 (1 err) | 4216 | 4235 | 4229 | 4202 |

## Most frequent problems, last 40 runs

- Careers sites: 40 run(s)
- Indeed: 6 run(s)
