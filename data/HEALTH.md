# Quant job scraper: health report

Written by the problem solver (`jobscraper/healer.py`) at the end of every run. Sync this file into the Performance Analizer Claude project to track it there.

Last run: 2026-12-25T05:39:10+00:00

## Status

1 problem(s) need a look, 1 handled automatically.

Jobs in email: 10, new: 10, raw results: 16521, emailed: True.

## Needs a look

- **Careers sites**: 49 sites failed in the same run (likely an outage or block at their hosting platform). Not counted towards resting them; they are tried again next run.

## Fixed automatically

- **Careers sites**: 3 sites are resting after repeated failures. Skipped this run; each is retried when its rest ends.

## Careers sites resting

- Bain Capital: until 2026-12-27 (last error: HTTPError: 404 Client Error: Not Found for url: https://api.ashbyhq.com/posting-api/job-board/bain-capital)
- JPMorgan Chase: until 2026-12-27 (last error: JSONDecodeError: Expecting value: line 1 column 1 (char 0))
- MetLife: until 2026-12-27 (last error: HTTPError: 404 Client Error: Not Found for url: https://api.lever.co/v0/postings/metlife?mode=json)

## Jobs found per source, last runs (oldest first)

| Source | 12-22 23:40 | 12-23 05:39 | 12-23 11:41 | 12-23 17:42 | 12-23 23:41 | 12-24 05:40 | 12-24 11:40 | 12-24 17:40 | 12-24 23:39 | 12-25 05:39 |
|---|---|---|---|---|---|---|---|---|---|---|
| Careers sites | 4225 (49 err) | 4247 (49 err) | 4205 (51 err) | 4215 (50 err) | 4337 (2 err) | 4110 (3 err) | 3983 (52 err) | 4113 (3 err) | 4124 (1 err) | 3983 (49 err) |
| Indeed | 123 | 106 | 123 | 123 | 379 | 179 | 137 | 103 | 122 | 109 |
| LinkedIn | 5041 (3 err) | 4712 (4 err) | 4974 (1 err) | 4857 (3 err) | 3334 (8 err) | 5236 (1 err) | 5104 | 4603 (3 err) | 4801 (2 err) | 4616 (8 err) |
| NHS Jobs | 3604 | 3440 | 3532 | 3604 | 3615 | 3518 | 3540 | 3585 | 3586 | 3584 |
| eFinancialCareers | 4296 | 4294 | 4278 | 4275 | 4271 | 4288 | 4229 | 4224 | 4220 | 4229 |

## Most frequent problems, last 40 runs

- Careers sites: 20 run(s)
- Careers sites | Bain Capital: 3 run(s)
- Careers sites | MetLife: 3 run(s)
- Careers sites | JPMorgan Chase: 2 run(s)
