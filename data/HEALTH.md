# Quant job scraper: health report

Written by the problem solver (`jobscraper/healer.py`) at the end of every run. Sync this file into the Performance Analizer Claude project to track it there.

Last run: 2026-12-22T23:40:15+00:00

## Status

1 problem(s) need a look, 1 handled automatically.

Jobs in email: 10, new: 10, raw results: 17289, emailed: True.

## Needs a look

- **Careers sites**: 49 sites failed in the same run (likely an outage or block at their hosting platform). Not counted towards resting them; they are tried again next run.

## Fixed automatically

- **Careers sites**: 2 sites are resting after repeated failures. Skipped this run; each is retried when its rest ends.

## Careers sites resting

- Bain Capital: until 2026-12-23 (last error: HTTPError: 404 Client Error: Not Found for url: https://api.ashbyhq.com/posting-api/job-board/bain-capital)
- MetLife: until 2026-12-23 (last error: HTTPError: 404 Client Error: Not Found for url: https://api.lever.co/v0/postings/metlife?mode=json)

## Jobs found per source, last runs (oldest first)

| Source | 12-20 11:40 | 12-20 17:40 | 12-20 23:40 | 12-21 05:39 | 12-21 17:48 | 12-21 23:40 | 12-22 05:39 | 12-22 11:43 | 12-22 17:43 | 12-22 23:40 |
|---|---|---|---|---|---|---|---|---|---|---|
| Careers sites | 4253 (50 err) | 4374 (2 err) | 4371 (2 err) | 4252 (47 err) | 4362 | 4211 (49 err) | 4359 | 4199 (49 err) | 4223 (49 err) | 4225 (49 err) |
| Indeed | 174 | 124 | 115 | 104 | 117 | 398 | 181 | 158 | 115 | 123 |
| LinkedIn | 4214 (2 err) | 5932 (1 err) | 5377 (2 err) | 4012 (5 err) | 3367 (8 err) | 4129 (7 err) | 4175 (4 err) | 5448 (1 err) | 4881 (2 err) | 5041 (3 err) |
| NHS Jobs | 3608 | 3607 | 3607 | 3420 | 3620 | 3624 | 3430 | 3460 | 3602 | 3604 |
| eFinancialCareers | 4319 | 4346 | 4340 | 4350 | 4331 | 4329 | 4339 | 4282 | 4295 | 4296 |

## Most frequent problems, last 40 runs

- Careers sites: 21 run(s)
- Careers sites | Bain Capital: 3 run(s)
- Careers sites | MetLife: 3 run(s)
- Careers sites | JPMorgan Chase: 1 run(s)
