# Quant job scraper: health report

Written by the problem solver (`jobscraper/healer.py`) at the end of every run. Sync this file into the Performance Analizer Claude project to track it there.

Last run: 2027-01-02T12:00:39+00:00

## Status

2 problem(s) need a look, 1 handled automatically.

Jobs in email: 4, new: 4, raw results: 10529, emailed: True.

## Needs a look (new this run)

- **LinkedIn**: start-of-run check failed: test search returned 0 usable cards: refused (429). The run carried on; if LinkedIn keeps refusing, the searches your PC runs (data/linkedin_jobs.json) are what keep its jobs coming.
- **LinkedIn**: found 30 jobs; it usually finds about 608. Likely blocked or the site changed its page layout; the run carried on with the other sources. If it repeats next run, its scraper in jobscraper/sources needs a fix.

## Still failing (already reported in an earlier run)

- Nothing.

## Fixed automatically

- **Workday**: the file from your PC is 27 hours old. Used it anyway (ages still checked) and searched those banks on LinkedIn too.

## Careers sites resting

- Bain Capital: until 2027-01-03 (last error: HTTPError: 404 Client Error: Not Found for url: https://api.ashbyhq.com/posting-api/job-board/bain-capital)
- MetLife: until 2027-01-03 (last error: HTTPError: 404 Client Error: Not Found for url: https://api.lever.co/v0/postings/metlife?mode=json)

## Jobs found per source, last runs (oldest first)

| Source | 12-31 05:41 | 12-31 11:40 | 12-31 17:41 | 12-31 23:39 | 01-01 05:42 | 01-01 11:39 | 01-01 17:54 | 01-01 23:56 | 01-02 05:56 | 01-02 12:00 |
|---|---|---|---|---|---|---|---|---|---|---|
| Careers sites | 4226 (2 err) | 4116 (50 err) | 4226 (2 err) | 4221 (2 err) | 4220 | 4227 | 4226 | 4227 | 4224 | 4229 |
| Indeed | 20 | 26 | 49 | 238 | 63 | 63 | 32 | 36 | 30 | 34 |
| LinkedIn | 830 (29 err) | 450 (33 err) | 509 (31 err) | 709 (32 err) | 608 (31 err) | 638 (35 err) | 100 (5 err) | 130 (6 err) | 210 (6 err) | 30 (5 err) |
| NHS Jobs | 2837 | 2917 | 3037 | 3039 | 3027 | 3025 | 1755 | 1785 | 1785 | 1783 |
| eFinancialCareers | 4158 | 4181 | 4162 | 4159 | 4123 | 4137 | 4476 | 4481 | 4471 | 4453 |

## Most frequent problems, last 40 runs

- Careers sites: 13 run(s)
- LinkedIn: 6 run(s)
- Careers sites | Bain Capital: 3 run(s)
- Careers sites | MetLife: 3 run(s)
- Careers sites | JPMorgan Chase: 1 run(s)
- Indeed: 1 run(s)
