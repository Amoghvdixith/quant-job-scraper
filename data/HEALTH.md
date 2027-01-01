# Quant job scraper: health report

Written by the problem solver (`jobscraper/healer.py`) at the end of every run. Sync this file into the Performance Analizer Claude project to track it there.

Last run: 2027-01-01T11:39:59+00:00

## Status

0 problem(s) need a look, 1 handled automatically.

Jobs in email: 15, new: 15, raw results: 12090, emailed: True.

## Needs a look

- Nothing.

## Fixed automatically

- **Careers sites**: 2 sites are resting after repeated failures. Skipped this run; each is retried when its rest ends.

## Careers sites resting

- Bain Capital: until 2027-01-03 (last error: HTTPError: 404 Client Error: Not Found for url: https://api.ashbyhq.com/posting-api/job-board/bain-capital)
- MetLife: until 2027-01-03 (last error: HTTPError: 404 Client Error: Not Found for url: https://api.lever.co/v0/postings/metlife?mode=json)

## Jobs found per source, last runs (oldest first)

| Source | 12-30 05:37 | 12-30 11:40 | 12-30 17:40 | 12-30 23:41 | 12-31 05:41 | 12-31 11:40 | 12-31 17:41 | 12-31 23:39 | 01-01 05:42 | 01-01 11:39 |
|---|---|---|---|---|---|---|---|---|---|---|
| Careers sites | 4217 | 4225 | 4101 (49 err) | 4228 | 4226 (2 err) | 4116 (50 err) | 4226 (2 err) | 4221 (2 err) | 4220 | 4227 |
| Indeed | 34 | 27 | 22 | 24 | 20 | 26 | 49 | 238 | 63 | 63 |
| LinkedIn | 2249 (11 err) | 1649 (14 err) | 778 (28 err) | 700 (30 err) | 830 (29 err) | 450 (33 err) | 509 (31 err) | 709 (32 err) | 608 (31 err) | 638 (35 err) |
| NHS Jobs | 1699 | 2171 | 2811 | 2839 | 2837 | 2917 | 3037 | 3039 | 3027 | 3025 |
| eFinancialCareers | 4228 | 4147 | 4160 | 4159 | 4158 | 4181 | 4162 | 4159 | 4123 | 4137 |

## Most frequent problems, last 40 runs

- Careers sites: 17 run(s)
- Careers sites | Bain Capital: 3 run(s)
- Careers sites | MetLife: 3 run(s)
- LinkedIn: 2 run(s)
- Careers sites | JPMorgan Chase: 1 run(s)
- Indeed: 1 run(s)
