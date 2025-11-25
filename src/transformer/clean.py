"""
Data cleaning utilities for Jira content.
"""
import re
import logging
from typing import Dict, List, Optional
from bs4 import BeautifulSoup

from src.config import MAX_DESCRIPTION_LENGTH, MAX_COMMENT_LENGTH

logger = logging.getLogger(__name__)


class JiraTextCleaner:
    """Cleans and normalizes Jira text content."""
    
    @staticmethod
    def strip_html(text: str) -> str:
        """
        Strip HTML tags from text.
        
        Args:
            text: Text potentially containing HTML
            
        Returns:
            Cleaned text
        """
        if not text:
            return ""
        
        soup = BeautifulSoup(text, "lxml")
        return soup.get_text()
    
    @staticmethod
    def normalize_whitespace(text: str) -> str:
        """
        Normalize whitespace in text.
        
        Args:
            text: Input text
            
        Returns:
            Text with normalized whitespace
        """
        if not text:
            return ""
        
        # Replace multiple spaces with single space
        text = re.sub(r' +', ' ', text)
        
        # Replace multiple newlines with double newline
        text = re.sub(r'\n\s*\n+', '\n\n', text)
        
        # Strip leading/trailing whitespace
        text = text.strip()
        
        return text
    
    @staticmethod
    def remove_jira_markup(text: str) -> str:
        """
        Remove Jira-specific markup patterns.
        
        Args:
            text: Text with potential Jira markup
            
        Returns:
            Cleaned text
        """
        if not text:
            return ""
        
        # Remove {code} blocks but keep content
        text = re.sub(r'\{code(?::[\w]+)?\}', '', text)
        
        # Remove {noformat} blocks but keep content
        text = re.sub(r'\{noformat\}', '', text)
        
        # Remove {quote} blocks but keep content
        text = re.sub(r'\{quote\}', '', text)
        
        # Remove [~username] mentions (keep just username)
        text = re.sub(r'\[~([\w\-\.]+)\]', r'\1', text)
        
        # Remove color markup {color:red}text{color}
        text = re.sub(r'\{color:[^\}]+\}', '', text)
        
        return text
    
    @staticmethod
    def truncate_text(text: str, max_length: int) -> str:
        """
        Truncate text to maximum length.
        
        Args:
            text: Input text
            max_length: Maximum allowed length
            
        Returns:
            Truncated text
        """
        if not text or len(text) <= max_length:
            return text
        
        return text[:max_length] + "..."
    
    def clean_text(self, text: str, max_length: Optional[int] = None) -> str:
        """
        Apply all cleaning operations to text.
        
        Args:
            text: Input text
            max_length: Optional maximum length
            
        Returns:
            Fully cleaned text
        """
        if not text:
            return ""
        
        # Apply cleaning steps
        text = self.strip_html(text)
        text = self.remove_jira_markup(text)
        text = self.normalize_whitespace(text)
        
        # Truncate if needed
        if max_length:
            text = self.truncate_text(text, max_length)
        
        return text
    
    def clean_issue(self, issue: Dict) -> Dict:
        """
        Clean all text fields in an issue.
        
        Args:
            issue: Issue dictionary
            
        Returns:
            Issue with cleaned text fields
        """
        cleaned = issue.copy()
        
        # Clean main text fields
        cleaned["summary"] = self.clean_text(issue.get("summary", ""))
        cleaned["description"] = self.clean_text(
            issue.get("description", ""),
            max_length=MAX_DESCRIPTION_LENGTH
        )
        
        # Clean comments
        cleaned_comments = []
        for comment in issue.get("comments", []):
            cleaned_comment = comment.copy()
            cleaned_comment["body"] = self.clean_text(
                comment.get("body", ""),
                max_length=MAX_COMMENT_LENGTH
            )
            cleaned_comments.append(cleaned_comment)
        
        cleaned["comments"] = cleaned_comments
        
        logger.debug(f"Cleaned issue {issue.get('key', 'UNKNOWN')}")
        
        return cleaned