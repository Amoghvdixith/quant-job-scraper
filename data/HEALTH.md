# Quant job scraper: health report

Written by the problem solver (`jobscraper/healer.py`) at the end of every run. Sync this file into the Performance Analizer Claude project to track it there.

Last run: 2026-12-15T05:40:48+00:00

## Status

1 problem(s) need a look, 1 handled automatically.

Jobs in email: 10, new: 10, raw results: 14426, emailed: True.

## Needs a look

- **Careers sites**: 47 sites failed in the same run (likely an outage or block at their hosting platform). Not counted towards resting them; they are tried again next run.

## Fixed automatically

- **Careers sites**: 2 sites are resting after repeated failures. Skipped this run; each is retried when its rest ends.

## Careers sites resting

- Bain Capital: until 2026-12-17 (last error: HTTPError: 404 Client Error: Not Found for url: https://api.ashbyhq.com/posting-api/job-board/bain-capital)
- MetLife: until 2026-12-17 (last error: HTTPError: 404 Client Error: Not Found for url: https://api.lever.co/v0/postings/metlife?mode=json)

## Jobs found per source, last runs (oldest first)

| Source | 12-12 23:39 | 12-13 05:48 | 12-13 11:48 | 12-13 17:47 | 12-13 23:43 | 12-14 05:39 | 12-14 11:44 | 12-14 17:47 | 12-14 23:42 | 12-15 05:40 |
|---|---|---|---|---|---|---|---|---|---|---|
| Careers sites | 4345 (51 err) | 4501 (2 err) | 4344 (51 err) | 4488 (2 err) | 4341 (51 err) | 4314 (51 err) | 4318 (51 err) | 4434 (2 err) | 4315 (49 err) | 4355 (47 err) |
| Indeed | 128 | 124 | 142 | 134 | 414 | 185 | 148 | 94 | 94 | 85 |
| LinkedIn | 2301 (13 err) | 1840 (21 err) | 2356 (12 err) | 1877 (16 err) | 2297 (12 err) | 2305 (13 err) | 2633 (13 err) | 2285 (12 err) | 2753 (9 err) | 2326 (13 err) |
| NHS Jobs | 3610 | 3531 | 3531 | 3528 | 3529 | 3356 | 3417 | 3509 | 3513 | 3384 |
| eFinancialCareers | 4206 | 4210 | 4245 | 4238 | 4226 | 4244 | 4251 | 4270 | 4267 | 4276 |

## Most frequent problems, last 40 runs

- Careers sites: 37 run(s)
- Indeed: 5 run(s)
- Careers sites | Bain Capital: 1 run(s)
- Careers sites | MetLife: 1 run(s)
