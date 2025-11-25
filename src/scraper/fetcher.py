"""
HTTP fetcher for Jira API with error handling and retry logic.
"""
import logging
import requests
from typing import Dict, List, Optional
from requests.exceptions import RequestException, Timeout, ConnectionError
import requests.adapters

from src.config import (
    JIRA_SEARCH_API,
    JIRA_ISSUE_API,
    PAGE_SIZE,
    REQUEST_TIMEOUT,
    REQUEST_HEADERS,
    MAX_RETRIES,
    BACKOFF_BASE_SECONDS
)
from src.scraper.retry import retry_with_backoff, RateLimitError, TransientError

logger = logging.getLogger(__name__)


class JiraFetcher:
    """Fetches data from Apache Jira REST API."""
    
    def __init__(self):
        """Initialize Jira fetcher."""
        self.session = requests.Session()
        self.session.headers.update(REQUEST_HEADERS)
        adapter = requests.adapters.HTTPAdapter(pool_connections=10,
        pool_maxsize=20,
        max_retries=3,
        pool_block=False)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)
    
    @retry_with_backoff(max_retries=MAX_RETRIES, base_seconds=BACKOFF_BASE_SECONDS)
    def _make_request(self, url: str, params: Optional[Dict] = None) -> Dict:
        """
        Make HTTP GET request with error handling.
        
        Args:
            url: URL to request
            params: Query parameters
            
        Returns:
            Parsed JSON response
            
        Raises:
            RateLimitError: On HTTP 429
            TransientError: On retryable errors
            Exception: On non-retryable errors
        """
        try:
            response = self.session.get(
                url,
                params=params,
                timeout=REQUEST_TIMEOUT
            )
            
            # Handle rate limiting
            if response.status_code == 429:
                logger.warning(f"Rate limit hit (429) for URL: {url}")
                raise RateLimitError("API rate limit exceeded")
            
            # Handle server errors (5xx)
            if 500 <= response.status_code < 600:
                logger.warning(f"Server error {response.status_code} for URL: {url}")
                raise TransientError(f"Server error: {response.status_code}")
            
            # Handle client errors (4xx, except 429)
            if 400 <= response.status_code < 500:
                logger.error(
                    f"Client error {response.status_code} for URL: {url}. "
                    f"Response: {response.text[:200]}"
                )
                raise Exception(f"Client error: {response.status_code}")
            
            # Successful response
            response.raise_for_status()
            return response.json()
            
        except (Timeout, ConnectionError) as e:
            logger.warning(f"Network error for URL {url}: {e}")
            raise TransientError(f"Network error: {e}")
        except RequestException as e:
            logger.error(f"Request failed for URL {url}: {e}")
            raise TransientError(f"Request error: {e}")
    
    def fetch_issues_page(
        self,
        project: str,
        start_at: int = 0,
        max_results: int = PAGE_SIZE
    ) -> Dict:
        """
        Fetch a page of issues for a project.
        
        Args:
            project: Project key (e.g., "HADOOP")
            start_at: Starting index for pagination
            max_results: Maximum number of results per page
            
        Returns:
            Dictionary containing issues and metadata
        """
        jql = f"project = {project} ORDER BY created ASC"
        params = {
            "jql": jql,
            "startAt": start_at,
            "maxResults": max_results,
            "fields": "summary,description,status,reporter,assignee,priority,"
                     "labels,created,updated,issuetype,comment,components"
        }
        
        logger.info(
            f"Fetching issues for {project}: startAt={start_at}, "
            f"maxResults={max_results}"
        )
        
        result = self._make_request(JIRA_SEARCH_API, params)
        
        issues_count = len(result.get("issues", []))
        total = result.get("total", 0)
        logger.info(
            f"Fetched {issues_count} issues for {project} "
            f"(total available: {total})"
        )
        
        return result
    
    def fetch_issue_comments(self, issue_key: str) -> List[Dict]:
        """
        Fetch comments for a specific issue.
        
        Args:
            issue_key: Issue key (e.g., "HADOOP-1234")
            
        Returns:
            List of comment dictionaries
        """
        url = f"{JIRA_ISSUE_API}/{issue_key}/comment"
        
        logger.debug(f"Fetching comments for {issue_key}")
        
        result = self._make_request(url)
        comments = result.get("comments", [])
        
        logger.debug(f"Fetched {len(comments)} comments for {issue_key}")
        
        return comments
    
    def close(self):
        """Close the session."""
        self.session.close()