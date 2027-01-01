# Quant job scraper: health report

Written by the problem solver (`jobscraper/healer.py`) at the end of every run. Sync this file into the Performance Analizer Claude project to track it there.

Last run: 2027-01-01T17:54:05+00:00

## Status

1 problem(s) need a look, 1 handled automatically.

Jobs in email: 8, new: 8, raw results: 10589, emailed: True.

## Needs a look (new this run)

- **LinkedIn**: found 100 jobs; it usually finds about 709. Likely blocked or the site changed its page layout; the run carried on with the other sources. If it repeats next run, its scraper in jobscraper/sources needs a fix.

## Still failing (already reported in an earlier run)

- Nothing.

## Fixed automatically

- **Workday**: the file from your PC is 9 hours old. Used it anyway (ages still checked) and searched those banks on LinkedIn too.

## Careers sites resting

- Bain Capital: until 2027-01-03 (last error: HTTPError: 404 Client Error: Not Found for url: https://api.ashbyhq.com/posting-api/job-board/bain-capital)
- MetLife: until 2027-01-03 (last error: HTTPError: 404 Client Error: Not Found for url: https://api.lever.co/v0/postings/metlife?mode=json)

## Jobs found per source, last runs (oldest first)

| Source | 12-30 11:40 | 12-30 17:40 | 12-30 23:41 | 12-31 05:41 | 12-31 11:40 | 12-31 17:41 | 12-31 23:39 | 01-01 05:42 | 01-01 11:39 | 01-01 17:54 |
|---|---|---|---|---|---|---|---|---|---|---|
| Careers sites | 4225 | 4101 (49 err) | 4228 | 4226 (2 err) | 4116 (50 err) | 4226 (2 err) | 4221 (2 err) | 4220 | 4227 | 4226 |
| Indeed | 27 | 22 | 24 | 20 | 26 | 49 | 238 | 63 | 63 | 32 |
| LinkedIn | 1649 (14 err) | 778 (28 err) | 700 (30 err) | 830 (29 err) | 450 (33 err) | 509 (31 err) | 709 (32 err) | 608 (31 err) | 638 (35 err) | 100 (5 err) |
| NHS Jobs | 2171 | 2811 | 2839 | 2837 | 2917 | 3037 | 3039 | 3027 | 3025 | 1755 |
| eFinancialCareers | 4147 | 4160 | 4159 | 4158 | 4181 | 4162 | 4159 | 4123 | 4137 | 4476 |

## Most frequent problems, last 40 runs

- Careers sites: 16 run(s)
- Careers sites | Bain Capital: 3 run(s)
- Careers sites | MetLife: 3 run(s)
- LinkedIn: 3 run(s)
- Careers sites | JPMorgan Chase: 1 run(s)
- Indeed: 1 run(s)
