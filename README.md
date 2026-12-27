<div align="center">

# hirequake.github.io

**The tech job market on one map: who is hiring, who is cutting, and where.**

[![CI](https://github.com/Yedman3585/HireQuake.io/actions/workflows/ci.yml/badge.svg)](https://github.com/Yedman3585/HireQuake.io/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
![Python 3.10+](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)
![React](https://img.shields.io/badge/React-MapLibre%20GL-61DAFB?logo=react&logoColor=black)
![MCP server](https://img.shields.io/badge/MCP-server-8A2BE2)

[Quick start](#quick-start) · [How it works](#how-it-works) · [Ask it from Claude or ChatGPT](#ask-it-from-claude-or-chatgpt) · [Roadmap](#roadmap) · [Contributing](CONTRIBUTING.md)

<img src="docs/images/globe.png" alt="A globe with open tech jobs as green bubbles, red-edged where there were layoffs" width="100%">

</div>

News says "AI replaces everyone" and "tech is hiring again" in the same week. Hire Quake counts instead. It reads the job boards of the employers themselves and official layoff registers, removes the copies, remembers when each job appeared and disappeared, and puts all of it on a map.

| Open jobs | Companies | Countries and territories | Layoff notices |
|:---:|:---:|:---:|:---:|
| **211,106** | **17,347** | **187** | **20,379** |

<sub>In the database on 25 December 2026. A job advertised in several cities counts once; there were 258,249 ads.</sub>

## What you can ask it

- *What is NVIDIA looking for in Santa Clara, and what in Bengaluru?* Every company has a table of its cities, by kind of work and seniority.
- *Who hires in Munich, and who was let go there?* Every city shows both next to each other.
- *Remote Python in Germany.* Type it as it is: the search turns words into filters, in English and in Russian.
- *Which skills are wanted most, and what do they pay?* `/market/` counts them.

| A company, city by city | The market in numbers |
|---|---|
| ![NVIDIA: open jobs by city and kind of work](docs/images/company.png) | ![Skills named in job ads, with shares and median salaries](docs/images/market.png) |

Zoomed in, every job is an icon for its kind of work, and layoffs are red. The icons are spread out so that each can be seen; they are not office addresses.

![Munich: job icons across the city, with a layoff in red](docs/images/city.png)

<details>
<summary><b>Everything the map can do</b></summary>

- **The map.** From afar, places are bubbles sized by their open jobs, with a red edge where there were layoffs. Zoomed in, each job is an icon for its role; recent ones are brighter. It opens as a globe with the real night side, and can be switched to a flat map.
- **Search and filters**: skill, company, city, country, job title, or several at once: "remote python germany" turns into filters; role, level, workplace, published salary, age, confidence. Ads older than six months are hidden unless asked for. Every view is a link.
- **Lists and numbers for what is on the screen**: latest jobs, top companies, cities and countries, roles, most wanted skills, median published US salary, and a replay of the past year.
- **What is new**: jobs posted since the last visit light up on the map and can be shown alone.
- **Saved jobs and watched companies**, with what changed at them since the last visit. An ad that was taken down stays in the list, marked. All of it is stored in the browser, so no account is needed.
- **Columns in 3D** instead of bubbles, at the press of a button.
- **English and Russian**, by the browser's language or by hand. The search understands both.
- **Pages for a search**: `/jobs/remote-python/germany/`, `/jobs/go/berlin/`, wherever there are enough open jobs, and `/market/` with the most wanted and best paid skills, remote work by country, and companies that hire and cut at once.
- **New jobs and layoffs in Telegram**, once a bot is set up (see [DEPLOY.md](DEPLOY.md)): send it "remote python germany", "nvidia", "junior data berlin" or "layoffs california", or press the button on the card of a company or a city.
- **Growth**: the map in green, red and grey for places that gained, lost or kept their jobs in 7 or 30 days, with the kinds of work, cities and employers that moved most. Counted only at employers followed all that time, and shown once there is a week of unbroken collection.
- **How old the ads are**: median age and the share older than 60 and 90 days for a company and its cities, with a score that is never shown without its parts, and a filter that hides jobs open for more than 90 days. `/methods/` says how it is counted and what is not known.
- **Pages in Russian** under `/ru/`: every skill, country and city, the market, layoffs, and companies that are large or hire in Russian-speaking countries. The other company pages are in English only, because GitHub Pages allows 1 GB.
- **What a company looks for in each city, and whom it cut there.** `/company/nvidia…/` has a table of its cities with the jobs by kind of work and seniority, next to the layoff notices of the last two years from the same city. `/jobs/tech/munich/` turns it round: who hires in the city, for what, and who was let go. The cards on the map show the same.
- **Answers for Claude and ChatGPT.** `/mcp` is a read-only [MCP](https://modelcontextprotocol.io) server without accounts. An assistant that is connected to it can count: "what is NVIDIA looking for in Tel Aviv?", "who cut jobs in California this month?". Every answer comes with the date of the data, what is not covered and links to the sources. [How to connect it](DEPLOY.md#claude-and-chatgpt-mcp).
- **Pages** for the latest layoffs, each country, US state and company (`/layoffs/`, `/layoffs/germany/`, `/layoffs/texas/`, `/company/stripe/`): plain HTML that search engines can index, with a sitemap.
- **An RSS feed** for each of those pages, which also works in Slack, Zapier and similar tools.

</details>

## Quick start

With Docker:

```bash
git clone https://github.com/Yedman3585/HireQuake.io.git
cd HireQuake.io
docker compose up --build -d
```

Or with Python 3.10+ and Node.js 18+:

```bash
pip install -r backend/requirements.txt
python start.py
```

Open http://localhost:8000. No keys or accounts are needed.

**The map starts empty.** The first collection reads thousands of job boards and takes one to two hours; after that it repeats every 6 hours. To look around at once, load 72 made-up events, which disappear when real data arrives:

```bash
cd backend && alembic upgrade head && python -m ingestion.seed_demo_data && cd ..
python start.py --no-collect
```

To keep collecting while the map is closed, let the computer do it in the background:

```bash
python collector.py install    # every 12 hours; "status" shows what was read, "remove" stops it
```

It looks once an hour which sources are due, so a collection cut short by sleep or a restart goes on where it stopped. On Windows this is a scheduled task, elsewhere it prints a line for cron.

To put it online, free on GitHub Pages or on a server, see [DEPLOY.md](DEPLOY.md).

## How it works

```mermaid
flowchart LR
    subgraph S["Public sources"]
        direction TB
        B["Company job boards<br/>Greenhouse, Workday, Oracle,<br/>SuccessFactors and others"]
        P["Public job services<br/>Sweden, Czech Republic"]
        L["Layoff registers<br/>US WARN, Quebec, EU"]
    end

    subgraph I["Collect: backend/ingestion"]
        direction TB
        F["One reader per source<br/>own pace, robots.txt, back-off"]
        N["Clean<br/>company, place, role, skills"]
        U["Insert or refresh<br/>close what disappeared"]
        F --> N --> U
    end

    DB[("SQLite or<br/>PostgreSQL")]

    subgraph A["Serve: backend/app"]
        direction TB
        API["JSON API"]
        PG["HTML pages and RSS<br/>English, Russian"]
        MCP["MCP server"]
        BOT["Telegram bot"]
    end

    M["Map<br/>React, MapLibre GL"]
    AI["Claude, ChatGPT"]

    S --> F
    U --> DB
    DB --> API & PG & MCP & BOT
    API --> M
    MCP --> AI
```

The same code runs in two ways: as a normal service (FastAPI, PostgreSQL, a scheduler), or **without any server**, where GitHub Actions collects the data and publishes ready files on GitHub Pages. The files come from the real API endpoints, so both show the same numbers.

What makes the numbers worth trusting:

- **A broken source cannot fake news.** If a job board does not answer, its jobs are not counted as closed.
- **One job is one job.** An ad copied to ten cities is ten icons but one job in every number.
- **Growth means growth.** Changes are counted only at employers followed the whole time, so a newly added source does not look like a hiring boom.
- **Doubt is shown.** Every event has a confidence level, and "somewhere in Texas" is drawn differently from "Austin".
- **Sources are respected.** Nothing is read where `robots.txt` or the terms forbid it. That is why the career sites of Google, Amazon, Apple and Meta are missing.

More in [docs/architecture.md](docs/architecture.md); the reasons behind each decision, and the bugs that led to them, are in the [design notes](docs/design-notes.md).

<details>
<summary><b>Where the data comes from</b></summary>

| Source | Events that day | Confidence |
|---|---:|---|
| Greenhouse, Ashby, BambooHR, Recruitee, Teamtailor, Personio, Gupy, Workable, Lever and Breezy job boards | 101,542 | high |
| Workday career sites of about 1,620 employers | 70,587 | high |
| Oracle Recruiting and Eightfold career sites of about 810 large employers | 46,155 | high |
| SAP SuccessFactors career sites of 139 large employers, among them HCLTech, EY, Capgemini and Wipro | 23,188 | high |
| Japanese job boards HRMOS and HERP, about 1,600 companies | 14,421 | high |
| All tech ads in Sweden ([JobTech](https://jobtechdev.se), CC0) | 3,294 | high |
| Tech ads of the Czech Labour Office (open data) | 911 | high |
| Career sites of Sber, VK, MTS, Kaspersky and others in Russia | 759 | high |
| IT vacancies on jobs.ge (Georgia) and jobsearch.az (Azerbaijan) | 203 | high |
| US WARN Act layoff notices from the registers of 12 states and DC, and a national sample | 6,607 | high |
| US WARN Act notices of the other states and earlier years ([CanaryWhistle](https://canarywhistle.com/data), CC BY 4.0) | 12,517 | high |
| Collective dismissal notices of Quebec | 439 | high |
| Large job cuts in the EU and Norway ([Eurofound ERM](https://apps.eurofound.europa.eu/restructuring-events)) | 816 | medium |
| schema.org/JobPosting on career pages | 42 | medium |

</details>

<details>
<summary><b>API</b></summary>

| Endpoint | Returns |
|---|---|
| `/api/map` | everything the map shows, in one compact answer |
| `/api/links` | the addresses of those ads |
| `/api/events` | events as GeoJSON, filtered by type, date, country, confidence |
| `/api/events/export` | the same selection as CSV |
| `/api/delta?days=7` | jobs opened and taken down in the last 7 to 30 days, by kind of work, country, city and employer |
| `/api/trends` | hiring and layoffs over time |
| `/api/companies/{company}/timeline` | history of one company |
| `/api/quality` | how long postings stay open |
| `/api/sources` | health of each data source |
| `/jobs/{skill}/{place}/feed.xml`, `/layoffs/feed.xml`, `/layoffs/{state}/feed.xml`, `/company/{name}/feed.xml` | Atom feeds |

Interactive documentation is at `/docs` of a running server.
</details>

## Ask it from Claude or ChatGPT

`/mcp` is a read-only [MCP](https://modelcontextprotocol.io) server. An assistant connected to it can count instead of quoting news: "who cut jobs in California this month?". Each answer carries the date of the data, what is not covered, and links to the sources. [How to connect it](DEPLOY.md#claude-and-chatgpt-mcp).

## Roadmap

**Layer 1, the map.** Done, and growing with every new source.

**Layer 2, the analysis.** The idea is to answer one question with counts instead of headlines: *is AI really replacing people, or is the news just noisy?* Four modules on top of the same data; the original idea is in [docs/vision-ru.md](docs/vision-ru.md) (in Russian).

| Module | Question | Already there | Missing |
|---|---|---|---|
| 1. Net hiring delta | Where is hiring really growing? | Jobs opened and taken down by company, city and kind of work, the map coloured by it, layoffs next to it | Layoffs in the same number |
| 2. Ghost job index | Which ads are not real openings? | Age of ads by company and city, a score with its parts, a filter on the map, a repost check by text | Enough closed ads for the repost rate; dates of Workday ads |
| 3. Hub shift | Do jobs move to cheaper cities? | A weekly record by company, city, kind of work and level, since December 2026 | Months of it; flows on the map |
| 4. Task drift and AI exposure | How do the jobs themselves change? | Skills counted weekly; the share of junior jobs by kind of work; ad texts, since December 2026 | Months of texts; the comparison itself |

### The plan

The order follows one rule: **history cannot be bought back, only collected.** So what has to be stored goes first, the cheap modules come next, and the ones that need months of history come last.

**Step 0. Start collecting what the later modules need.** *Done, except for Workday.* Nothing is shown to users yet.
- Store the text of every ad, once per change: a new table keyed by job and text hash, with the date it was first seen. Only a changed text adds a row.
- Make the repost check independent of the title: hash the description, so a job that is closed and opened again under a new number is still the same job.
- Keep a weekly snapshot of open jobs per company, city, kind of work and seniority, so that "what was open on that day" is a lookup instead of a rebuild.
- Estimate the storage first. The texts stay in the database and out of the static GitHub Pages export, which is limited to 1 GB.
- Workday ads are the gap: their text is not read today. Decide whether to read it, within what `robots.txt` and the terms allow.

**Step 1. Net hiring delta.** *Done.* The first numbers appear after a week of unbroken collection. Needs no new data.
- `Net delta = opened - closed - confirmed layoffs` for each company, city and kind of work, over 7 and 30 days.
- Count only employers followed the whole period, as `/api/changes` already does, so a new source is not a hiring boom.
- Add `/api/delta`, colour the map by it (green growing, red shrinking, grey flat) and add a short line on every company and city page.
- A layoff notice is placed where the notice says, which is not always where the jobs were. Show it as a separate number next to the delta before folding it in.

**Step 2. Ghost job index.** *Done for the age of ads;* the repost rate is shown for a company once 10 of its ads were taken down. Needs step 0 for reposts; age and stale share can start at once.
- Three numbers per company and per office: median age of ads, share of ads older than 60 and 90 days, and repost rate.
- A score from 0 to 100 with its parts shown, never the score alone. A "Hide zombie jobs" filter on the map.
- Below a minimum number of ads, show "not enough data" instead of a score.

**Step 3. Hub shift.** Needs a few months of snapshots from step 0.
- For one company and one kind of work, compare roles closed in expensive hubs with roles opened in cheaper ones in a window of ±60 days.
- Start with a fixed list of hub pairs, then let the data suggest others. Show flows as arcs on the globe.
- Report it as "consistent with moving jobs", not as proof: the same company can open roles in a new city for many reasons.

**Step 4. Task drift and AI exposure.** Needs step 0 and a few months of texts.
- *Junior squeeze*: the share of junior and intern jobs against middle and senior, by kind of work, month by month. *Started:* `/market/` shows the share today, and its history is being collected.
- *Task drift*: each month, compare the texts of the same job at the same company; list the skills and duties that disappeared and those that appeared. An LLM reads the texts. Its output is checked by hand on a sample first, the way the 300-job check was done for roles.
- *AI exposure against reality*: join a published measure of how exposed each occupation is to the actual change in open jobs. The finding worth reporting is a role that is highly exposed and still growing.

**Rules for all four modules**
- Every number comes with the date, the sample size and what is not covered, as the MCP answers already do.
- A small sample is shown as unknown, not as a small number.
- Nothing is said about a named company that the counts do not support.
- Every module has a methods page and is checked by hand on a random sample before it is published.
- Each result is reachable from `/mcp`, so an assistant can quote the count instead of the headline.

Ideas and help are welcome: [CONTRIBUTING.md](CONTRIBUTING.md) shows how to add a company or a source.

## Tests

```bash
cd backend && python -m pytest tests/ -q
cd frontend && npm test
```

729 backend tests, none of which needs the internet. CI also applies the migrations, rolls them back and checks that they match the models.

## Limitations

- Jobs come from about 16,300 companies with a public job board, plus the tech ads of the Swedish and Czech public job services, jobs.ge and jobsearch.az. In most of the former Soviet Union the large job sites forbid automated reading, so Kazakhstan, Uzbekistan and Belarus are thinly covered. Half are in the US. Companies on other systems are missing, and Workable limits requests so strictly that only a small part of its companies is covered.
- Layoffs cover all industries, not only tech: the EU, Norway, Quebec and some US states. Elsewhere there is no open register, so an empty country means no data.
- European cases are press announcements of 100+ jobs; smaller cuts are missing.
- Two different openings with the same company, title and skills count as one job. An ad that itself lists several cities is shown in the first.
- The age of an ad is not known for Workday (it stops at 30 days), SuccessFactors, HRMOS, Personio and Breezy, so employers there have no age score. An old ad is not proof of a fake one.
- Skills are the technologies an ad names, which are not always required. Workday ads have only those in the title, if any, because their text is not read.
- Role and level are guessed from the job title. In a check of 300 random jobs by hand, about 5% were not tech jobs, 4% had the wrong role and 3% the wrong level; the rules were corrected after it. Salary and workplace are stored only when the employer published them.
- Around a city, icons are arranged so that each can be seen. They are not office addresses.
- Places are worked out offline from the text on the job board (`backend/app/places.py`). On 4,326 real postings, 87% were placed in a city, 13% in a state or country and marked as approximate, and no point fell outside its stated country.
- US layoff notices are placed with a list of every town and county. On 1,109 real Texas notices, 1,097 were matched to the town and 12 to the county.
- News matching (GDELT) uses keywords and is off on the live site, because GDELT rejects requests from GitHub's shared addresses. It finds few events, and they are marked as low confidence.
- The Adzuna adapter is tested only on saved examples, never on the live API. The Telegram bot is tested against a stand-in; it has not run with a real token yet.
- The API is public and read-only: it has rate limits but no authentication.

Swedish jobs: Arbetsförmedlingen/JobTech, CC0. European job cuts: Eurofound, European Restructuring Monitor. Place names: [GeoNames](https://www.geonames.org), CC BY 4.0. County centres: US Census Bureau via us-atlas.
