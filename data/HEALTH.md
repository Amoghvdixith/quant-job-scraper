# Quant job scraper: health report

Written by the problem solver (`jobscraper/healer.py`) at the end of every run. Sync this file into the Performance Analizer Claude project to track it there.

Last run: 2026-12-18T11:45:20+00:00

## Status

1 problem(s) need a look, 1 handled automatically.

Jobs in email: 22, new: 22, raw results: 14820, emailed: True.

## Needs a look

- **Careers sites**: 49 sites failed in the same run (likely an outage or block at their hosting platform). Not counted towards resting them; they are tried again next run.

## Fixed automatically

- **Careers sites**: 3 sites are resting after repeated failures. Skipped this run; each is retried when its rest ends.

## Careers sites resting

- Bain Capital: until 2026-12-20 (last error: HTTPError: 404 Client Error: Not Found for url: https://api.ashbyhq.com/posting-api/job-board/bain-capital)
- JPMorgan Chase: until 2026-12-20 (last error: JSONDecodeError: Expecting value: line 1 column 1 (char 0))
- MetLife: until 2026-12-20 (last error: HTTPError: 404 Client Error: Not Found for url: https://api.lever.co/v0/postings/metlife?mode=json)

## Jobs found per source, last runs (oldest first)

| Source | 12-16 05:42 | 12-16 11:39 | 12-16 17:42 | 12-16 23:48 | 12-17 05:43 | 12-17 11:41 | 12-17 17:46 | 12-17 23:42 | 12-18 05:39 | 12-18 11:45 |
|---|---|---|---|---|---|---|---|---|---|---|
| Careers sites | 4304 (48 err) | 4312 (47 err) | 4409 | 4194 (1 err) | 4187 (3 err) | 4058 (51 err) | 4168 (3 err) | 4194 (2 err) | 4190 | 4020 (49 err) |
| Indeed | 179 | 137 | 102 | 100 | 104 | 110 | 130 | 411 | 214 | 172 |
| LinkedIn | 1967 (12 err) | 1573 (20 err) | 2271 (15 err) | 1697 (18 err) | 2085 (14 err) | 2182 (11 err) | 2057 (14 err) | 2487 (9 err) | 1349 (19 err) | 2712 (11 err) |
| NHS Jobs | 3303 | 3384 | 3560 | 3570 | 3326 | 3409 | 3579 | 3586 | 3585 | 3617 |
| eFinancialCareers | 4280 | 4261 | 4258 | 4266 | 4264 | 4317 | 4324 | 4324 | 4329 | 4299 |

## Most frequent problems, last 40 runs

- Careers sites: 30 run(s)
- Indeed: 3 run(s)
- Careers sites | Bain Capital: 2 run(s)
- Careers sites | MetLife: 2 run(s)
- Careers sites | JPMorgan Chase: 1 run(s)
