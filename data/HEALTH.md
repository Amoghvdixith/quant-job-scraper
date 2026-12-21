# Quant job scraper: health report

Written by the problem solver (`jobscraper/healer.py`) at the end of every run. Sync this file into the Performance Analizer Claude project to track it there.

Last run: 2026-12-21T17:48:21+00:00

## Status

0 problem(s) need a look, 1 handled automatically.

Jobs in email: 41, new: 41, raw results: 15797, emailed: True.

## Needs a look

- Nothing.

## Fixed automatically

- **Careers sites**: 2 sites are resting after repeated failures. Skipped this run; each is retried when its rest ends.

## Careers sites resting

- Bain Capital: until 2026-12-23 (last error: HTTPError: 404 Client Error: Not Found for url: https://api.ashbyhq.com/posting-api/job-board/bain-capital)
- MetLife: until 2026-12-23 (last error: HTTPError: 404 Client Error: Not Found for url: https://api.lever.co/v0/postings/metlife?mode=json)

## Jobs found per source, last runs (oldest first)

| Source | 12-19 05:39 | 12-19 11:44 | 12-19 17:39 | 12-19 23:40 | 12-20 05:41 | 12-20 11:40 | 12-20 17:40 | 12-20 23:40 | 12-21 05:39 | 12-21 17:48 |
|---|---|---|---|---|---|---|---|---|---|---|
| Careers sites | 4000 (49 err) | 4000 (49 err) | 4151 | 4150 | 4378 (2 err) | 4253 (50 err) | 4374 (2 err) | 4371 (2 err) | 4252 (47 err) | 4362 |
| Indeed | 151 | 170 | 166 | 454 | 225 | 174 | 124 | 115 | 104 | 117 |
| LinkedIn | 2832 (11 err) | 5539 (2 err) | 5259 (3 err) | 5458 (3 err) | 5668 (2 err) | 4214 (2 err) | 5932 (1 err) | 5377 (2 err) | 4012 (5 err) | 3367 (8 err) |
| NHS Jobs | 3680 | 3679 | 3680 | 3679 | 3610 | 3608 | 3607 | 3607 | 3420 | 3620 |
| eFinancialCareers | 4282 | 4351 | 4370 | 4360 | 4356 | 4319 | 4346 | 4340 | 4350 | 4331 |

## Most frequent problems, last 40 runs

- Careers sites: 22 run(s)
- Careers sites | Bain Capital: 3 run(s)
- Careers sites | MetLife: 3 run(s)
- Careers sites | JPMorgan Chase: 1 run(s)
