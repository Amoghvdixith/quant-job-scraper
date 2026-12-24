# Quant job scraper: health report

Written by the problem solver (`jobscraper/healer.py`) at the end of every run. Sync this file into the Performance Analizer Claude project to track it there.

Last run: 2026-12-24T17:40:50+00:00

## Status

2 problem(s) need a look, 0 handled automatically.

Jobs in email: 21, new: 21, raw results: 16628, emailed: True.

## Needs a look

- **Careers sites | Bain Capital**: failed on 3 runs in a row (last: HTTPError: 404 Client Error: Not Found for url: https://api.ashbyhq.com/posting-api/job-board/bain-capital). Resting it until 2026-12-27, then it is tried again; if it keeps failing, check its entry in careers_sites_manual.yaml.
- **Careers sites | MetLife**: failed on 3 runs in a row (last: HTTPError: 404 Client Error: Not Found for url: https://api.lever.co/v0/postings/metlife?mode=json). Resting it until 2026-12-27, then it is tried again; if it keeps failing, check its entry in careers_sites_manual.yaml.

## Fixed automatically

- Nothing.

## Careers sites resting

- Bain Capital: until 2026-12-27 (last error: HTTPError: 404 Client Error: Not Found for url: https://api.ashbyhq.com/posting-api/job-board/bain-capital)
- MetLife: until 2026-12-27 (last error: HTTPError: 404 Client Error: Not Found for url: https://api.lever.co/v0/postings/metlife?mode=json)

## Jobs found per source, last runs (oldest first)

| Source | 12-22 11:43 | 12-22 17:43 | 12-22 23:40 | 12-23 05:39 | 12-23 11:41 | 12-23 17:42 | 12-23 23:41 | 12-24 05:40 | 12-24 11:40 | 12-24 17:40 |
|---|---|---|---|---|---|---|---|---|---|---|
| Careers sites | 4199 (49 err) | 4223 (49 err) | 4225 (49 err) | 4247 (49 err) | 4205 (51 err) | 4215 (50 err) | 4337 (2 err) | 4110 (3 err) | 3983 (52 err) | 4113 (3 err) |
| Indeed | 158 | 115 | 123 | 106 | 123 | 123 | 379 | 179 | 137 | 103 |
| LinkedIn | 5448 (1 err) | 4881 (2 err) | 5041 (3 err) | 4712 (4 err) | 4974 (1 err) | 4857 (3 err) | 3334 (8 err) | 5236 (1 err) | 5104 | 4603 (3 err) |
| NHS Jobs | 3460 | 3602 | 3604 | 3440 | 3532 | 3604 | 3615 | 3518 | 3540 | 3585 |
| eFinancialCareers | 4282 | 4295 | 4296 | 4294 | 4278 | 4275 | 4271 | 4288 | 4229 | 4224 |

## Most frequent problems, last 40 runs

- Careers sites: 20 run(s)
- Careers sites | Bain Capital: 4 run(s)
- Careers sites | MetLife: 4 run(s)
- Careers sites | JPMorgan Chase: 1 run(s)
