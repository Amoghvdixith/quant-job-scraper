# Quant job scraper: health report

Written by the problem solver (`jobscraper/healer.py`) at the end of every run. Sync this file into the Performance Analizer Claude project to track it there.

Last run: 2026-12-30T17:40:58+00:00

## Status

2 problem(s) need a look, 1 handled automatically.

Jobs in email: 16, new: 16, raw results: 11872, emailed: True.

## Needs a look

- **Careers sites**: 49 sites failed in the same run (likely an outage or block at their hosting platform). Not counted towards resting them; they are tried again next run.
- **LinkedIn**: found 778 jobs; it usually finds about 4766. Likely blocked or the site changed its page layout; the run carried on with the other sources. If it repeats next run, its scraper in jobscraper/sources needs a fix.

## Fixed automatically

- **Careers sites**: 2 sites are resting after repeated failures. Skipped this run; each is retried when its rest ends.

## Careers sites resting

- Bain Capital: until 2026-12-31 (last error: HTTPError: 404 Client Error: Not Found for url: https://api.ashbyhq.com/posting-api/job-board/bain-capital)
- MetLife: until 2026-12-31 (last error: HTTPError: 404 Client Error: Not Found for url: https://api.lever.co/v0/postings/metlife?mode=json)

## Jobs found per source, last runs (oldest first)

| Source | 12-28 11:40 | 12-28 17:41 | 12-28 23:41 | 12-29 05:41 | 12-29 11:40 | 12-29 17:44 | 12-29 23:41 | 12-30 05:37 | 12-30 11:40 | 12-30 17:40 |
|---|---|---|---|---|---|---|---|---|---|---|
| Careers sites | 4164 (49 err) | 4276 | 4159 (49 err) | 4240 | 4244 | 4133 (49 err) | 4253 | 4217 | 4225 | 4101 (49 err) |
| Indeed | 52 | 46 | 36 | 18 | 17 | 22 | 162 | 34 | 27 | 22 |
| LinkedIn | 4756 (1 err) | 4766 (5 err) | 5849 (2 err) | 5027 (2 err) | 6143 (1 err) | 1739 (19 err) | 2687 (8 err) | 2249 (11 err) | 1649 (14 err) | 778 (28 err) |
| NHS Jobs | 3144 | 3144 | 3144 | 1979 | 2280 | 2843 | 2851 | 1699 | 2171 | 2811 |
| eFinancialCareers | 4171 | 4175 | 4169 | 4177 | 4218 | 4227 | 4227 | 4228 | 4147 | 4160 |

## Most frequent problems, last 40 runs

- Careers sites: 19 run(s)
- Careers sites | Bain Capital: 3 run(s)
- Careers sites | MetLife: 3 run(s)
- Careers sites | JPMorgan Chase: 1 run(s)
- Indeed: 1 run(s)
- LinkedIn: 1 run(s)
