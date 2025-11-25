# Apache Jira to LLM Dataset Pipeline

This project scrapes public issue data from Apache Jira projects and transforms it into a clean dataset ready for LLM training.

## Quick Start

 This pipeline is fully modular and designed so every component (scraper, transformer, checkpointing, logging) can be used independently or extended for new data sources.

```bash
# Setup
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Run
python3 -m src.main
```

That's it! The pipeline will start scraping HADOOP, SPARK, and KAFKA issues and save the processed dataset to `data/processed/dataset.jsonl`.

## What This Does

The pipeline handles the complete workflow:

1. Fetches issues from Apache's Jira REST API (no authentication needed - it's all public data)
2. Handles all the annoying edge cases (rate limits, timeouts, server errors, etc.)
3. Saves progress so you can resume if something goes wrong
4. Cleans up the messy Jira markup and HTML
5. Generates useful derived data like summaries, classifications, and Q&A pairs
6. Outputs everything as clean JSONL

## Why Use the API Instead of Scraping HTML?

Apache provides a public REST API that's way better than parsing HTML:
- Structured JSON responses (no brittle HTML parsing)
- Faster and more reliable
- Officially supported
- Still completely public and free

You can test it yourself:
```bash
curl "https://issues.apache.org/jira/rest/api/2/search?jql=project=HADOOP&maxResults=1"
```

## Project Structure

```
jira-llm-pipeline/
├── src/
│   ├── config.py              # All configuration in one place
│   ├── main.py                # Main entry point
│   ├── scraper/               # Everything related to fetching data
│   │   ├── fetcher.py         # Makes HTTP requests with retries
│   │   ├── parser.py          # Normalizes Jira's JSON format
│   │   ├── retry.py           # Exponential backoff logic
│   │   └── checkpoint.py      # Saves progress for resumability
│   ├── transformer/           # Data cleaning and enrichment
│   │   ├── clean.py           # Strips markup, normalizes text
│   │   ├── derive_tasks.py    # Generates summaries, Q&A, etc.
│   │   └── build_jsonl.py     # Formats final output
│   └── utils/                 # Shared utilities
│       ├── logging_config.py
│       └── file_utils.py
├── data/
│   ├── raw/                   # Raw scraped data (batched)
│   └── processed/             # Final JSONL output
├── tests/                     # Unit tests
└── checkpoint.json            # Auto-generated progress file
```

## Configuration

Want to scrape different projects? Edit `src/config.py`:

```python
PROJECTS = ["HADOOP", "SPARK", "KAFKA"]  # Change these to any Apache project
PAGE_SIZE = 50                            # Issues per batch
MAX_RETRIES = 5                          # Retry attempts for failed requests
```

## How It Handles Failures

Real-world scraping means dealing with lots of failure modes:

**Rate Limits (HTTP 429)**
- Waits 60 seconds then retries
- Logs the wait so you know what's happening

**Server Errors (5xx)**
- Exponential backoff: waits 2s, 4s, 8s, 16s, 32s
- Gives up after 5 attempts and logs the failure

**Network Issues**
- Catches timeouts and connection errors
- Same exponential backoff as server errors

**Bad Data**
- Individual malformed issues are skipped (logged but don't crash the pipeline)
- Missing fields get safe defaults

**Interruptions**
- Progress saved after every batch
- Just run again and it picks up where it left off

## Output Format

Each line in `dataset.jsonl` is a complete JSON object:

```json
{
  "key": "HADOOP-1234",
  "project": "HADOOP",
  "summary": "Fix null pointer exception in FileSystem",
  "description": "When calling FileSystem.get() with null config...",
  "status": "Resolved",
  "comments": [
    {"author": "user1", "body": "I can reproduce this..."}
  ],
  "derived_tasks": {
    "summary": "Short summary of the issue...",
    "classification": "bug",
    "qna_pairs": [
      {"question": "What is this issue about?", "answer": "..."}
    ],
    "title_rewrite": "Clean version of the title"
  },
  "metadata": {
    "token_estimate": 450,
    "has_code": true,
    "has_stacktrace": true,
    "comment_count": 5
  }
}
```

## Running Tests

```bash
# All tests
python3 -m unittest discover tests

# Specific test files
python3 -m unittest tests.test_fetcher
python3 -m unittest tests.test_checkpoint
python3 -m unittest tests.test_transformer
```

Tests cover the critical parts: HTTP error handling, checkpointing, and data transformation.

## Resuming After Interruption

The pipeline automatically saves progress. If it crashes or you stop it:

```bash
# Just run it again - it continues from where it stopped
python3 -m src.main
```

To start completely fresh:

```bash
rm checkpoint.json
python3 -m src.main
```

## Logging

Two types of logs:

1. **Console** - Clean, high-level progress updates
2. **pipeline.log** - Detailed debug info for troubleshooting

If something goes wrong, check `pipeline.log` first.

## Common Issues

**"Module not found" errors**
```bash
# Make sure you're in the virtual environment
source venv/bin/activate
pip install -r requirements.txt
```

**Pipeline seems stuck**
- Check your internet connection
- Look at `pipeline.log` - it might be waiting due to rate limiting
- Jira might be slow - this is normal, just wait

**Out of memory**
- Reduce `PAGE_SIZE` in config.py
- Process fewer projects at once

## Performance Notes

The pipeline is reasonably fast but Jira has rate limits. Rough estimates:
- ~50 issues per request
- ~1-2 seconds per request (network + processing)
- Large projects (10k+ issues) take 1-2 hours

This is intentionally conservative to respect Jira's rate limits. You could probably go faster but it's not worth getting blocked.

## What Could Be Better

Things I'd improve with more time:

- Parallel scraping of multiple projects (currently sequential)
- Better NLP for summaries (maybe use a small model)
- Async HTTP for faster requests
- Progress bars for the transformation phase
- Statistics/metrics dashboard
- Docker container for easier deployment

## Dependencies

Pretty minimal:
- `requests` - HTTP client
- `beautifulsoup4` - HTML stripping
- `tqdm` - Progress bars
- `python-dateutil` - Date parsing

That's it. No heavy ML libraries or complicated dependencies.

## Notes

- All data is public and freely accessible
- No authentication required
- Respects Apache's rate limits
- Only uses documented public APIs

## Questions?

Check these in order:
1. `pipeline.log` for detailed error messages
2. `checkpoint.json` to see current progress
3. Run tests to verify everything works: `python3 -m unittest discover tests`

The architecture diagram in `architecture_diagram.txt` shows how everything fits together if you want to understand the internals.