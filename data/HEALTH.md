# Quant job scraper: health report

Written by the problem solver (`jobscraper/healer.py`) at the end of every run. Sync this file into the Performance Analizer Claude project to track it there.

Last run: 2026-12-14T23:42:51+00:00

## Status

1 problem(s) need a look, 1 handled automatically.

Jobs in email: 15, new: 15, raw results: 14942, emailed: True.

## Needs a look

- **Careers sites**: 49 sites failed in the same run (likely an outage or block at their hosting platform). Not counted towards resting them; they are tried again next run.

## Fixed automatically

- **Careers sites**: 2 sites are resting after repeated failures. Skipped this run; each is retried when its rest ends.

## Careers sites resting

- Bain Capital: until 2026-12-17 (last error: HTTPError: 404 Client Error: Not Found for url: https://api.ashbyhq.com/posting-api/job-board/bain-capital)
- MetLife: until 2026-12-17 (last error: HTTPError: 404 Client Error: Not Found for url: https://api.lever.co/v0/postings/metlife?mode=json)

## Jobs found per source, last runs (oldest first)

| Source | 12-12 17:39 | 12-12 23:39 | 12-13 05:48 | 12-13 11:48 | 12-13 17:47 | 12-13 23:43 | 12-14 05:39 | 12-14 11:44 | 12-14 17:47 | 12-14 23:42 |
|---|---|---|---|---|---|---|---|---|---|---|
| Careers sites | 4349 (51 err) | 4345 (51 err) | 4501 (2 err) | 4344 (51 err) | 4488 (2 err) | 4341 (51 err) | 4314 (51 err) | 4318 (51 err) | 4434 (2 err) | 4315 (49 err) |
| Indeed | 88 | 128 | 124 | 142 | 134 | 414 | 185 | 148 | 94 | 94 |
| LinkedIn | 2435 (10 err) | 2301 (13 err) | 1840 (21 err) | 2356 (12 err) | 1877 (16 err) | 2297 (12 err) | 2305 (13 err) | 2633 (13 err) | 2285 (12 err) | 2753 (9 err) |
| NHS Jobs | 3613 | 3610 | 3531 | 3531 | 3528 | 3529 | 3356 | 3417 | 3509 | 3513 |
| eFinancialCareers | 4185 | 4206 | 4210 | 4245 | 4238 | 4226 | 4244 | 4251 | 4270 | 4267 |

## Most frequent problems, last 40 runs

- Careers sites: 37 run(s)
- Indeed: 5 run(s)
- Careers sites | Bain Capital: 1 run(s)
- Careers sites | MetLife: 1 run(s)
