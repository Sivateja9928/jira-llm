"""
Tests for Jira fetcher module.
"""
import unittest
from unittest.mock import Mock, patch
from src.scraper.fetcher import JiraFetcher
from src.scraper.retry import RateLimitError, TransientError


class TestJiraFetcher(unittest.TestCase):
    """Test cases for JiraFetcher."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.fetcher = JiraFetcher()
    
    def tearDown(self):
        """Clean up."""
        self.fetcher.close()
    
    @patch('src.scraper.fetcher.requests.Session.get')
    def test_successful_request(self, mock_get):
        """Test successful API request."""
        # Mock successful response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "issues": [{"key": "TEST-1"}],
            "total": 1
        }
        mock_get.return_value = mock_response
        
        # Make request
        result = self.fetcher.fetch_issues_page("TEST")
        
        # Verify
        self.assertEqual(len(result["issues"]), 1)
        self.assertEqual(result["issues"][0]["key"], "TEST-1")
    
    @patch('src.scraper.fetcher.requests.Session.get')
    def test_rate_limit_error(self, mock_get):
        """Test handling of 429 rate limit."""
        # Mock 429 response
        mock_response = Mock()
        mock_response.status_code = 429
        mock_get.return_value = mock_response
        
        # Should raise RateLimitError (caught by retry decorator)
        with self.assertRaises(RateLimitError):
            self.fetcher._make_request("http://test.com")
    
    @patch('src.scraper.fetcher.requests.Session.get')
    def test_server_error(self, mock_get):
        """Test handling of 5xx errors."""
        # Mock 503 response
        mock_response = Mock()
        mock_response.status_code = 503
        mock_get.return_value = mock_response
        
        # Should raise TransientError
        with self.assertRaises(TransientError):
            self.fetcher._make_request("http://test.com")
    
    @patch('src.scraper.fetcher.requests.Session.get')
    def test_pagination_stops_on_empty(self, mock_get):
        """Test that pagination stops when no issues returned."""
        # Mock empty response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "issues": [],
            "total": 0
        }
        mock_get.return_value = mock_response
        
        result = self.fetcher.fetch_issues_page("TEST")
        
        self.assertEqual(len(result["issues"]), 0)
        self.assertEqual(result["total"], 0)


if __name__ == "__main__":
    unittest.main()