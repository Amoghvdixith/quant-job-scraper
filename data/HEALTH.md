# Quant job scraper: health report

Written by the problem solver (`jobscraper/healer.py`) at the end of every run. Sync this file into the Performance Analizer Claude project to track it there.

Last run: 2026-12-28T17:41:00+00:00

## Status

0 problem(s) need a look, 1 handled automatically.

Jobs in email: 19, new: 19, raw results: 16407, emailed: True.

## Needs a look

- Nothing.

## Fixed automatically

- **Careers sites**: 2 sites are resting after repeated failures. Skipped this run; each is retried when its rest ends.

## Careers sites resting

- Bain Capital: until 2026-12-31 (last error: HTTPError: 404 Client Error: Not Found for url: https://api.ashbyhq.com/posting-api/job-board/bain-capital)
- MetLife: until 2026-12-31 (last error: HTTPError: 404 Client Error: Not Found for url: https://api.lever.co/v0/postings/metlife?mode=json)

## Jobs found per source, last runs (oldest first)

| Source | 12-26 11:39 | 12-26 17:40 | 12-26 23:38 | 12-27 05:39 | 12-27 11:40 | 12-27 17:39 | 12-27 23:37 | 12-28 05:40 | 12-28 11:40 | 12-28 17:41 |
|---|---|---|---|---|---|---|---|---|---|---|
| Careers sites | 3982 (49 err) | 4115 | 4113 | 4332 (2 err) | 4198 (51 err) | 3982 (52 err) | 4090 (3 err) | 4283 (2 err) | 4164 (49 err) | 4276 |
| Indeed | 118 | 95 | 105 | 90 | 87 | 80 | 235 | 87 | 52 | 46 |
| LinkedIn | 5229 | 5185 | 4739 (2 err) | 5931 (2 err) | 4688 (3 err) | 4962 (4 err) | 4848 (5 err) | 5091 (2 err) | 4756 (1 err) | 4766 (5 err) |
| NHS Jobs | 3576 | 3579 | 3578 | 3477 | 3474 | 3468 | 3468 | 3144 | 3144 | 3144 |
| eFinancialCareers | 4190 | 4192 | 4180 | 4172 | 4171 | 4163 | 4172 | 4170 | 4171 | 4175 |

## Most frequent problems, last 40 runs

- Careers sites: 19 run(s)
- Careers sites | Bain Capital: 3 run(s)
- Careers sites | MetLife: 3 run(s)
- Careers sites | JPMorgan Chase: 1 run(s)
