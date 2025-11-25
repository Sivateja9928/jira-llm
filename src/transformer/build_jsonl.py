"""
Build JSONL output for LLM training.
"""
import json
import logging
from pathlib import Path
from typing import List, Dict

logger = logging.getLogger(__name__)


class JSONLBuilder:
    """Builds JSONL dataset from enriched issues."""
    
    def __init__(self, output_path: Path):
        """
        Initialize JSONL builder.
        
        Args:
            output_path: Path to output JSONL file
        """
        self.output_path = output_path
    
    def _format_issue_for_jsonl(self, issue: Dict) -> Dict:
        """
        Format issue for JSONL output.
        
        Args:
            issue: Enriched issue dictionary
            
        Returns:
            Formatted dictionary for JSONL
        """
        return {
            "id": issue.get("id"),
            "key": issue.get("key"),
            "project": issue.get("project"),
            "url": issue.get("raw_url"),
            
            # Original content
            "summary": issue.get("summary"),
            "description": issue.get("description"),
            "status": issue.get("status"),
            "priority": issue.get("priority"),
            "issue_type": issue.get("issue_type"),
            "reporter": issue.get("reporter"),
            "assignee": issue.get("assignee"),
            "labels": issue.get("labels", []),
            "components": issue.get("components", []),
            "created": issue.get("created"),
            "updated": issue.get("updated"),
            
            # Comments
            "comments": [
                {
                    "author": c.get("author"),
                    "body": c.get("body"),
                    "created": c.get("created")
                }
                for c in issue.get("comments", [])
            ],
            
            # Derived tasks
            "derived_tasks": {
                "summary": issue.get("derived_summary"),
                "classification": issue.get("classification"),
                "qna_pairs": issue.get("qna_pairs", []),
                "title_rewrite": issue.get("title_rewrite")
            },
            
            # Metadata
            "metadata": issue.get("metadata", {})
        }
    
    def build_jsonl(self, issues: List[Dict]) -> int:
        """
        Build JSONL file from issues.
        
        Args:
            issues: List of enriched issue dictionaries
            
        Returns:
            Number of issues written
        """
        if not issues:
            logger.warning("No issues to write to JSONL")
            return 0
        
        # Ensure output directory exists
        self.output_path.parent.mkdir(parents=True, exist_ok=True)
        
        written_count = 0
        
        try:
            with open(self.output_path, 'w', encoding='utf-8') as f:
                for issue in issues:
                    try:
                        formatted = self._format_issue_for_jsonl(issue)
                        json_line = json.dumps(formatted, ensure_ascii=False)
                        f.write(json_line + '\n')
                        written_count += 1
                    except Exception as e:
                        logger.error(
                            f"Error writing issue {issue.get('key', 'UNKNOWN')} "
                            f"to JSONL: {e}"
                        )
                        continue
            
            logger.info(
                f"Successfully wrote {written_count} issues to {self.output_path}"
            )
            
        except IOError as e:
            logger.error(f"Error writing to JSONL file {self.output_path}: {e}")
            raise
        
        return written_count
    
    def append_to_jsonl(self, issue: Dict):
        """
        Append a single issue to JSONL file.
        
        Args:
            issue: Enriched issue dictionary
        """
        try:
            formatted = self._format_issue_for_jsonl(issue)
            
            with open(self.output_path, 'a', encoding='utf-8') as f:
                json_line = json.dumps(formatted, ensure_ascii=False)
                f.write(json_line + '\n')
            
            logger.debug(f"Appended issue {issue.get('key')} to JSONL")
            
        except Exception as e:
            logger.error(
                f"Error appending issue {issue.get('key', 'UNKNOWN')} to JSONL: {e}"
            )
            raise