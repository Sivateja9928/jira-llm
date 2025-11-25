"""
Parser for normalizing raw Jira API responses.
"""
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime

logger = logging.getLogger(__name__)


class JiraParser:
    """Parses and normalizes Jira API responses."""
    
    @staticmethod
    def _safe_get(data: Dict, *keys: str, default: Any = None) -> Any:
        """
        Safely get nested dictionary values.
        
        Args:
            data: Dictionary to traverse
            *keys: Keys to traverse
            default: Default value if key not found
            
        Returns:
            Value at nested key or default
        """
        current = data
        for key in keys:
            if not isinstance(current, dict):
                return default
            current = current.get(key, default)
            if current is None:
                return default
        return current
    
    @staticmethod
    def _parse_user(user_data: Optional[Dict]) -> Optional[str]:
        """
        Parse user information.
        
        Args:
            user_data: User dictionary from Jira
            
        Returns:
            User display name or None
        """
        if not user_data:
            return None
        return user_data.get("displayName") or user_data.get("name")
    
    @staticmethod
    def _parse_comments(comments_data: Optional[Dict]) -> List[Dict]:
        """
        Parse comments from issue.
        
        Args:
            comments_data: Comments dictionary from Jira
            
        Returns:
            List of normalized comment dictionaries
        """
        if not comments_data:
            return []
        
        comments = comments_data.get("comments", [])
        parsed = []
        
        for comment in comments:
            parsed.append({
                "id": comment.get("id"),
                "author": JiraParser._parse_user(comment.get("author")),
                "body": comment.get("body", ""),
                "created": comment.get("created"),
                "updated": comment.get("updated")
            })
        
        return parsed
    
    def parse_issue(self, raw_issue: Dict) -> Dict:
        """
        Parse and normalize a raw Jira issue.
        
        Args:
            raw_issue: Raw issue dictionary from Jira API
            
        Returns:
            Normalized issue dictionary
        """
        fields = raw_issue.get("fields", {})
        
        # Extract basic information
        issue_key = raw_issue.get("key", "UNKNOWN")
        issue_id = raw_issue.get("id")
        
        # Extract fields with safe defaults
        summary = fields.get("summary", "")
        description = fields.get("description") or ""
        
        # Status
        status = self._safe_get(fields, "status", "name", default="Unknown")
        
        # People
        reporter = self._parse_user(fields.get("reporter"))
        assignee = self._parse_user(fields.get("assignee"))
        
        # Priority and type
        priority = self._safe_get(fields, "priority", "name", default="Unknown")
        issue_type = self._safe_get(fields, "issuetype", "name", default="Unknown")
        
        # Labels and components
        labels = fields.get("labels", [])
        components = [
            comp.get("name", "")
            for comp in fields.get("components", [])
            if comp.get("name")
        ]
        
        # Timestamps
        created = fields.get("created")
        updated = fields.get("updated")
        
        # Comments
        comments = self._parse_comments(fields.get("comment"))
        
        # Project (extract from key)
        project = issue_key.split("-")[0] if "-" in issue_key else "UNKNOWN"
        
        normalized = {
            "id": issue_id,
            "key": issue_key,
            "project": project,
            "summary": summary,
            "description": description,
            "status": status,
            "reporter": reporter,
            "assignee": assignee,
            "priority": priority,
            "issue_type": issue_type,
            "labels": labels,
            "components": components,
            "created": created,
            "updated": updated,
            "comments": comments,
            "raw_url": f"https://issues.apache.org/jira/browse/{issue_key}"
        }
        
        logger.debug(f"Parsed issue {issue_key}")
        
        return normalized
    
    def parse_issues_batch(self, raw_response: Dict) -> List[Dict]:
        """
        Parse a batch of issues from search API response.
        
        Args:
            raw_response: Raw response from Jira search API
            
        Returns:
            List of normalized issue dictionaries
        """
        raw_issues = raw_response.get("issues", [])
        
        if not raw_issues:
            logger.warning("No issues found in response")
            return []
        
        parsed_issues = []
        for raw_issue in raw_issues:
            try:
                parsed = self.parse_issue(raw_issue)
                parsed_issues.append(parsed)
            except Exception as e:
                issue_key = raw_issue.get("key", "UNKNOWN")
                logger.error(f"Error parsing issue {issue_key}: {e}")
                continue
        
        logger.info(f"Successfully parsed {len(parsed_issues)}/{len(raw_issues)} issues")
        
        return parsed_issues