# Quant job scraper: health report

Written by the problem solver (`jobscraper/healer.py`) at the end of every run. Sync this file into the Performance Analizer Claude project to track it there.

Last run: 2026-12-29T11:40:59+00:00

## Status

1 problem(s) need a look, 1 handled automatically.

Jobs in email: 26, new: 26, raw results: 16902, emailed: True.

## Needs a look

- **Indeed**: found 17 jobs; it usually finds about 87. Likely blocked or the site changed its page layout; the run carried on with the other sources. If it repeats next run, its scraper in jobscraper/sources needs a fix.

## Fixed automatically

- **Careers sites**: 2 sites are resting after repeated failures. Skipped this run; each is retried when its rest ends.

## Careers sites resting

- Bain Capital: until 2026-12-31 (last error: HTTPError: 404 Client Error: Not Found for url: https://api.ashbyhq.com/posting-api/job-board/bain-capital)
- MetLife: until 2026-12-31 (last error: HTTPError: 404 Client Error: Not Found for url: https://api.lever.co/v0/postings/metlife?mode=json)

## Jobs found per source, last runs (oldest first)

| Source | 12-27 05:39 | 12-27 11:40 | 12-27 17:39 | 12-27 23:37 | 12-28 05:40 | 12-28 11:40 | 12-28 17:41 | 12-28 23:41 | 12-29 05:41 | 12-29 11:40 |
|---|---|---|---|---|---|---|---|---|---|---|
| Careers sites | 4332 (2 err) | 4198 (51 err) | 3982 (52 err) | 4090 (3 err) | 4283 (2 err) | 4164 (49 err) | 4276 | 4159 (49 err) | 4240 | 4244 |
| Indeed | 90 | 87 | 80 | 235 | 87 | 52 | 46 | 36 | 18 | 17 |
| LinkedIn | 5931 (2 err) | 4688 (3 err) | 4962 (4 err) | 4848 (5 err) | 5091 (2 err) | 4756 (1 err) | 4766 (5 err) | 5849 (2 err) | 5027 (2 err) | 6143 (1 err) |
| NHS Jobs | 3477 | 3474 | 3468 | 3468 | 3144 | 3144 | 3144 | 3144 | 1979 | 2280 |
| eFinancialCareers | 4172 | 4171 | 4163 | 4172 | 4170 | 4171 | 4175 | 4169 | 4177 | 4218 |

## Most frequent problems, last 40 runs

- Careers sites: 19 run(s)
- Careers sites | Bain Capital: 3 run(s)
- Careers sites | MetLife: 3 run(s)
- Careers sites | JPMorgan Chase: 1 run(s)
- Indeed: 1 run(s)
