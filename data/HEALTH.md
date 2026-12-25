# Quant job scraper: health report

Written by the problem solver (`jobscraper/healer.py`) at the end of every run. Sync this file into the Performance Analizer Claude project to track it there.

Last run: 2026-12-25T23:37:56+00:00

## Status

0 problem(s) need a look, 1 handled automatically.

Jobs in email: 6, new: 6, raw results: 17589, emailed: True.

## Needs a look

- Nothing.

## Fixed automatically

- **Careers sites**: 3 sites are resting after repeated failures. Skipped this run; each is retried when its rest ends.

## Careers sites resting

- Bain Capital: until 2026-12-27 (last error: HTTPError: 404 Client Error: Not Found for url: https://api.ashbyhq.com/posting-api/job-board/bain-capital)
- JPMorgan Chase: until 2026-12-27 (last error: JSONDecodeError: Expecting value: line 1 column 1 (char 0))
- MetLife: until 2026-12-27 (last error: HTTPError: 404 Client Error: Not Found for url: https://api.lever.co/v0/postings/metlife?mode=json)

## Jobs found per source, last runs (oldest first)

| Source | 12-23 17:42 | 12-23 23:41 | 12-24 05:40 | 12-24 11:40 | 12-24 17:40 | 12-24 23:39 | 12-25 05:39 | 12-25 11:38 | 12-25 17:37 | 12-25 23:37 |
|---|---|---|---|---|---|---|---|---|---|---|
| Careers sites | 4215 (50 err) | 4337 (2 err) | 4110 (3 err) | 3983 (52 err) | 4113 (3 err) | 4124 (1 err) | 3983 (49 err) | 4002 (48 err) | 4118 | 4117 |
| Indeed | 123 | 379 | 179 | 137 | 103 | 122 | 109 | 114 | 124 | 384 |
| LinkedIn | 4857 (3 err) | 3334 (8 err) | 5236 (1 err) | 5104 | 4603 (3 err) | 4801 (2 err) | 4616 (8 err) | 4654 (2 err) | 4335 (4 err) | 5279 (1 err) |
| NHS Jobs | 3604 | 3615 | 3518 | 3540 | 3585 | 3586 | 3584 | 3582 | 3582 | 3582 |
| eFinancialCareers | 4275 | 4271 | 4288 | 4229 | 4224 | 4220 | 4229 | 4221 | 4221 (1 err) | 4227 |

## Most frequent problems, last 40 runs

- Careers sites: 19 run(s)
- Careers sites | Bain Capital: 3 run(s)
- Careers sites | MetLife: 3 run(s)
- Careers sites | JPMorgan Chase: 2 run(s)
