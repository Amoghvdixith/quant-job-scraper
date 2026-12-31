# Quant job scraper: health report

Written by the problem solver (`jobscraper/healer.py`) at the end of every run. Sync this file into the Performance Analizer Claude project to track it there.

Last run: 2026-12-31T23:39:16+00:00

## Status

2 problem(s) need a look, 0 handled automatically.

Jobs in email: 11, new: 11, raw results: 12366, emailed: True.

## Needs a look

- **Careers sites | Bain Capital**: failed on 3 runs in a row (last: HTTPError: 404 Client Error: Not Found for url: https://api.ashbyhq.com/posting-api/job-board/bain-capital). Resting it until 2027-01-03, then it is tried again; if it keeps failing, check its entry in careers_sites_manual.yaml.
- **Careers sites | MetLife**: failed on 3 runs in a row (last: HTTPError: 404 Client Error: Not Found for url: https://api.lever.co/v0/postings/metlife?mode=json). Resting it until 2027-01-03, then it is tried again; if it keeps failing, check its entry in careers_sites_manual.yaml.

## Fixed automatically

- Nothing.

## Careers sites resting

- Bain Capital: until 2027-01-03 (last error: HTTPError: 404 Client Error: Not Found for url: https://api.ashbyhq.com/posting-api/job-board/bain-capital)
- MetLife: until 2027-01-03 (last error: HTTPError: 404 Client Error: Not Found for url: https://api.lever.co/v0/postings/metlife?mode=json)

## Jobs found per source, last runs (oldest first)

| Source | 12-29 17:44 | 12-29 23:41 | 12-30 05:37 | 12-30 11:40 | 12-30 17:40 | 12-30 23:41 | 12-31 05:41 | 12-31 11:40 | 12-31 17:41 | 12-31 23:39 |
|---|---|---|---|---|---|---|---|---|---|---|
| Careers sites | 4133 (49 err) | 4253 | 4217 | 4225 | 4101 (49 err) | 4228 | 4226 (2 err) | 4116 (50 err) | 4226 (2 err) | 4221 (2 err) |
| Indeed | 22 | 162 | 34 | 27 | 22 | 24 | 20 | 26 | 49 | 238 |
| LinkedIn | 1739 (19 err) | 2687 (8 err) | 2249 (11 err) | 1649 (14 err) | 778 (28 err) | 700 (30 err) | 830 (29 err) | 450 (33 err) | 509 (31 err) | 709 (32 err) |
| NHS Jobs | 2843 | 2851 | 1699 | 2171 | 2811 | 2839 | 2837 | 2917 | 3037 | 3039 |
| eFinancialCareers | 4227 | 4227 | 4228 | 4147 | 4160 | 4159 | 4158 | 4181 | 4162 | 4159 |

## Most frequent problems, last 40 runs

- Careers sites: 18 run(s)
- Careers sites | Bain Capital: 3 run(s)
- Careers sites | MetLife: 3 run(s)
- LinkedIn: 2 run(s)
- Careers sites | JPMorgan Chase: 1 run(s)
- Indeed: 1 run(s)
