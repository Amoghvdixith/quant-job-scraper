# Quant job scraper: health report

Written by the problem solver (`jobscraper/healer.py`) at the end of every run. Sync this file into the Performance Analizer Claude project to track it there.

Last run: 2026-12-16T05:42:11+00:00

## Status

1 problem(s) need a look, 1 handled automatically.

Jobs in email: 21, new: 21, raw results: 14033, emailed: True.

## Needs a look

- **Careers sites**: 48 sites failed in the same run (likely an outage or block at their hosting platform). Not counted towards resting them; they are tried again next run.

## Fixed automatically

- **Careers sites**: 2 sites are resting after repeated failures. Skipped this run; each is retried when its rest ends.

## Careers sites resting

- Bain Capital: until 2026-12-17 (last error: HTTPError: 404 Client Error: Not Found for url: https://api.ashbyhq.com/posting-api/job-board/bain-capital)
- MetLife: until 2026-12-17 (last error: HTTPError: 404 Client Error: Not Found for url: https://api.lever.co/v0/postings/metlife?mode=json)

## Jobs found per source, last runs (oldest first)

| Source | 12-13 23:43 | 12-14 05:39 | 12-14 11:44 | 12-14 17:47 | 12-14 23:42 | 12-15 05:40 | 12-15 11:45 | 12-15 17:44 | 12-15 23:42 | 12-16 05:42 |
|---|---|---|---|---|---|---|---|---|---|---|
| Careers sites | 4341 (51 err) | 4314 (51 err) | 4318 (51 err) | 4434 (2 err) | 4315 (49 err) | 4355 (47 err) | 4308 (49 err) | 4438 | 4302 (49 err) | 4304 (48 err) |
| Indeed | 414 | 185 | 148 | 94 | 94 | 85 | 105 | 98 | 368 | 179 |
| LinkedIn | 2297 (12 err) | 2305 (13 err) | 2633 (13 err) | 2285 (12 err) | 2753 (9 err) | 2326 (13 err) | 1798 (18 err) | 1747 (13 err) | 4708 (5 err) | 1967 (12 err) |
| NHS Jobs | 3529 | 3356 | 3417 | 3509 | 3513 | 3384 | 3456 | 3537 | 3536 | 3303 |
| eFinancialCareers | 4226 | 4244 | 4251 | 4270 | 4267 | 4276 | 4276 | 4263 | 4266 | 4280 |

## Most frequent problems, last 40 runs

- Careers sites: 36 run(s)
- Indeed: 4 run(s)
- Careers sites | Bain Capital: 1 run(s)
- Careers sites | MetLife: 1 run(s)
