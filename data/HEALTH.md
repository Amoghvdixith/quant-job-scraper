# Quant job scraper: health report

Written by the problem solver (`jobscraper/healer.py`) at the end of every run. Sync this file into the Performance Analizer Claude project to track it there.

Last run: 2026-12-26T17:40:40+00:00

## Status

0 problem(s) need a look, 1 handled automatically.

Jobs in email: 14, new: 14, raw results: 17166, emailed: True.

## Needs a look

- Nothing.

## Fixed automatically

- **Careers sites**: 3 sites are resting after repeated failures. Skipped this run; each is retried when its rest ends.

## Careers sites resting

- Bain Capital: until 2026-12-27 (last error: HTTPError: 404 Client Error: Not Found for url: https://api.ashbyhq.com/posting-api/job-board/bain-capital)
- JPMorgan Chase: until 2026-12-27 (last error: JSONDecodeError: Expecting value: line 1 column 1 (char 0))
- MetLife: until 2026-12-27 (last error: HTTPError: 404 Client Error: Not Found for url: https://api.lever.co/v0/postings/metlife?mode=json)

## Jobs found per source, last runs (oldest first)

| Source | 12-24 11:40 | 12-24 17:40 | 12-24 23:39 | 12-25 05:39 | 12-25 11:38 | 12-25 17:37 | 12-25 23:37 | 12-26 05:38 | 12-26 11:39 | 12-26 17:40 |
|---|---|---|---|---|---|---|---|---|---|---|
| Careers sites | 3983 (52 err) | 4113 (3 err) | 4124 (1 err) | 3983 (49 err) | 4002 (48 err) | 4118 | 4117 | 3982 (49 err) | 3982 (49 err) | 4115 |
| Indeed | 137 | 103 | 122 | 109 | 114 | 124 | 384 | 181 | 118 | 95 |
| LinkedIn | 5104 | 4603 (3 err) | 4801 (2 err) | 4616 (8 err) | 4654 (2 err) | 4335 (4 err) | 5279 (1 err) | 5113 (4 err) | 5229 | 5185 |
| NHS Jobs | 3540 | 3585 | 3586 | 3584 | 3582 | 3582 | 3582 | 3578 | 3576 | 3579 |
| eFinancialCareers | 4229 | 4224 | 4220 | 4229 | 4221 | 4221 (1 err) | 4227 | 4227 | 4190 | 4192 |

## Most frequent problems, last 40 runs

- Careers sites: 18 run(s)
- Careers sites | Bain Capital: 3 run(s)
- Careers sites | MetLife: 3 run(s)
- Careers sites | JPMorgan Chase: 2 run(s)
