# backend/app/services/crawler

Finds learning materials on external sites and saves them.

- `__init__.py`: Exports the crawlers.
- `base.py`: Base class every crawler extends.
- `manager.py`: Runs crawlers, logs each run, saves results and maps them to syllabus weeks.
- `youtube_crawler.py`: YouTube videos and transcripts.
- `github_crawler.py`: Educational GitHub repositories.
- `arxiv_crawler.py`: arXiv papers.
- `oer_crawler.py`: Open educational resources such as MIT OCW and NPTEL.
- `async_http.py`: Shared async HTTP client.
- `crawler_health.py`: Crawl logging, health summary and statistics.
