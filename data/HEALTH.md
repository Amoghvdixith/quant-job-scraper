# Quant job scraper: health report

Written by the problem solver (`jobscraper/healer.py`) at the end of every run. Sync this file into the Performance Analizer Claude project to track it there.

Last run: 2026-12-29T23:41:08+00:00

## Status

0 problem(s) need a look, 1 handled automatically.

Jobs in email: 19, new: 19, raw results: 14180, emailed: True.

## Needs a look

- Nothing.

## Fixed automatically

- **Careers sites**: 2 sites are resting after repeated failures. Skipped this run; each is retried when its rest ends.

## Careers sites resting

- Bain Capital: until 2026-12-31 (last error: HTTPError: 404 Client Error: Not Found for url: https://api.ashbyhq.com/posting-api/job-board/bain-capital)
- MetLife: until 2026-12-31 (last error: HTTPError: 404 Client Error: Not Found for url: https://api.lever.co/v0/postings/metlife?mode=json)

## Jobs found per source, last runs (oldest first)

| Source | 12-27 17:39 | 12-27 23:37 | 12-28 05:40 | 12-28 11:40 | 12-28 17:41 | 12-28 23:41 | 12-29 05:41 | 12-29 11:40 | 12-29 17:44 | 12-29 23:41 |
|---|---|---|---|---|---|---|---|---|---|---|
| Careers sites | 3982 (52 err) | 4090 (3 err) | 4283 (2 err) | 4164 (49 err) | 4276 | 4159 (49 err) | 4240 | 4244 | 4133 (49 err) | 4253 |
| Indeed | 80 | 235 | 87 | 52 | 46 | 36 | 18 | 17 | 22 | 162 |
| LinkedIn | 4962 (4 err) | 4848 (5 err) | 5091 (2 err) | 4756 (1 err) | 4766 (5 err) | 5849 (2 err) | 5027 (2 err) | 6143 (1 err) | 1739 (19 err) | 2687 (8 err) |
| NHS Jobs | 3468 | 3468 | 3144 | 3144 | 3144 | 3144 | 1979 | 2280 | 2843 | 2851 |
| eFinancialCareers | 4163 | 4172 | 4170 | 4171 | 4175 | 4169 | 4177 | 4218 | 4227 | 4227 |

## Most frequent problems, last 40 runs

- Careers sites: 19 run(s)
- Careers sites | Bain Capital: 3 run(s)
- Careers sites | MetLife: 3 run(s)
- Careers sites | JPMorgan Chase: 1 run(s)
- Indeed: 1 run(s)
