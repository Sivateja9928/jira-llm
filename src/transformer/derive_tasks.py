"""
Derive LLM training tasks from cleaned Jira issues.
"""
import re
import logging
from typing import Dict, List, Tuple

from src.config import (
    MIN_SUMMARY_LENGTH,
    MAX_SUMMARY_LENGTH,
    NUM_QNA_PAIRS,
    ISSUE_TYPE_MAPPING
)

logger = logging.getLogger(__name__)


class TaskDeriver:
    """Derives training tasks from Jira issues."""
    
    def _generate_summary(self, issue: Dict) -> str:
        """
        Generate a summary for the issue.
        
        Args:
            issue: Cleaned issue dictionary
            
        Returns:
            Generated summary
        """
        summary = issue.get("summary", "")
        description = issue.get("description", "")
        
        # If description is short, combine with summary
        if len(description) < MIN_SUMMARY_LENGTH:
            combined = f"{summary}. {description}".strip()
            return combined[:MAX_SUMMARY_LENGTH]
        
        # Extract first few sentences from description
        sentences = description.split(". ")
        summary_text = summary + ". "
        
        for sentence in sentences[:3]:
            if len(summary_text) + len(sentence) > MAX_SUMMARY_LENGTH:
                break
            summary_text += sentence + ". "
        
        return summary_text.strip()
    
    def _classify_issue(self, issue: Dict) -> str:
        """
        Classify the issue type.
        
        Args:
            issue: Cleaned issue dictionary
            
        Returns:
            Classification label
        """
        # First try to use the issue_type field
        issue_type = issue.get("issue_type", "").lower()
        
        for category, keywords in ISSUE_TYPE_MAPPING.items():
            if issue_type in keywords:
                return category
        
        # Fallback: keyword-based classification
        text = (
            issue.get("summary", "") + " " +
            issue.get("description", "")
        ).lower()
        
        # Score each category
        scores = {}
        for category, keywords in ISSUE_TYPE_MAPPING.items():
            score = sum(1 for keyword in keywords if keyword in text)
            scores[category] = score
        
        # Return highest scoring category
        if scores:
            return max(scores, key=scores.get)
        
        return "other"
    
    def _generate_qna_pairs(self, issue: Dict) -> List[Dict[str, str]]:
        """
        Generate question-answer pairs for the issue.
        
        Args:
            issue: Cleaned issue dictionary
            
        Returns:
            List of Q&A dictionaries
        """
        qna_pairs = []
        
        # Q1: What is this issue about?
        summary = self._generate_summary(issue)
        if summary:
            qna_pairs.append({
                "question": "What is this issue about?",
                "answer": summary
            })
        
        # Q2: What is the current status?
        status = issue.get("status", "Unknown")
        qna_pairs.append({
            "question": "What is the current status of this issue?",
            "answer": f"The issue status is: {status}"
        })
        
        # Q3: What project does this belong to?
        project = issue.get("project", "Unknown")
        qna_pairs.append({
            "question": "What project does this issue belong to?",
            "answer": f"This issue belongs to the {project} project"
        })
        
        # Q4: Who reported this issue?
        reporter = issue.get("reporter")
        if reporter:
            qna_pairs.append({
                "question": "Who reported this issue?",
                "answer": f"This issue was reported by {reporter}"
            })
        
        # Q5: What is the priority?
        priority = issue.get("priority", "Unknown")
        qna_pairs.append({
            "question": "What is the priority of this issue?",
            "answer": f"The priority level is: {priority}"
        })
        
        # Q6: What type of issue is this?
        classification = self._classify_issue(issue)
        qna_pairs.append({
            "question": "What type of issue is this?",
            "answer": f"This is a {classification} type issue"
        })
        
        # Return requested number of pairs
        return qna_pairs[:NUM_QNA_PAIRS]
    
    def _rewrite_title(self, issue: Dict) -> str:
        """
        Rewrite the issue title in a cleaner format.
        
        Args:
            issue: Cleaned issue dictionary
            
        Returns:
            Rewritten title
        """
        summary = issue.get("summary", "")
        
        # Remove component prefixes like [HADOOP-COMMON]
        cleaned = re.sub(r'^\[[\w\-]+\]\s*', '', summary)
        
        # Remove issue key if present
        cleaned = re.sub(r'^\w+-\d+:\s*', '', cleaned)
        
        # Capitalize first letter
        if cleaned:
            cleaned = cleaned[0].upper() + cleaned[1:]
        
        return cleaned.strip()
    
    def _extract_metadata(self, issue: Dict) -> Dict:
        """
        Extract metadata for the issue.
        
        Args:
            issue: Cleaned issue dictionary
            
        Returns:
            Metadata dictionary
        """
        # Calculate approximate token count
        text = (
            issue.get("summary", "") + " " +
            issue.get("description", "") + " " +
            " ".join(c.get("body", "") for c in issue.get("comments", []))
        )
        
        word_count = len(text.split())
        token_estimate = int(word_count * 1.3)
        
        # Check for code and stack traces
        has_code = bool(
            re.search(r'```|{code}|<code>', text, re.IGNORECASE) or
            re.search(r'\bdef\b|\bclass\b|\bfunction\b', text)
        )
        
        has_stacktrace = bool(
            re.search(r'at [\w\.]+\([\w\.]+:\d+\)', text) or
            re.search(r'Traceback|Exception|Error:', text)
            )
        
        return {
            "content_length": len(text),
            "token_estimate": token_estimate,
            "word_count": word_count,
            "has_code": has_code,
            "has_stacktrace": has_stacktrace,
            "comment_count": len(issue.get("comments", [])),
            "label_count": len(issue.get("labels", []))
        }
    
    def derive_tasks(self, issue: Dict) -> Dict:
        """
        Derive all training tasks for an issue.
        
        Args:
            issue: Cleaned issue dictionary
            
        Returns:
            Issue with derived tasks added
        """
        enriched = issue.copy()
        
        try:
            # Generate derived tasks
            enriched["derived_summary"] = self._generate_summary(issue)
            enriched["classification"] = self._classify_issue(issue)
            enriched["qna_pairs"] = self._generate_qna_pairs(issue)
            enriched["title_rewrite"] = self._rewrite_title(issue)
            enriched["metadata"] = self._extract_metadata(issue)
            
            logger.debug(f"Derived tasks for issue {issue.get('key', 'UNKNOWN')}")
            
        except Exception as e:
            logger.error(
                f"Error deriving tasks for issue {issue.get('key', 'UNKNOWN')}: {e}"
            )
            # Add empty derived fields on error
            enriched["derived_summary"] = ""
            enriched["classification"] = "other"
            enriched["qna_pairs"] = []
            enriched["title_rewrite"] = issue.get("summary", "")
            enriched["metadata"] = {}
        
        return enriched