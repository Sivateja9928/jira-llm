"""
Tests for transformation modules.
"""
import unittest
from src.transformer.clean import JiraTextCleaner
from src.transformer.derive_tasks import TaskDeriver


class TestJiraTextCleaner(unittest.TestCase):
    """Test cases for JiraTextCleaner."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.cleaner = JiraTextCleaner()
    
    def test_strip_html(self):
        """Test HTML stripping."""
        text = "<p>This is <strong>bold</strong> text</p>"
        cleaned = self.cleaner.strip_html(text)
        self.assertEqual(cleaned, "This is bold text")
    
    def test_remove_jira_markup(self):
        """Test Jira markup removal."""
        text = "{code}int x = 5;{code} and [~username] said {color:red}error{color}"
        cleaned = self.cleaner.remove_jira_markup(text)
        self.assertNotIn("{code}", cleaned)
        self.assertNotIn("{color:red}", cleaned)
        self.assertIn("username", cleaned)
    
    def test_normalize_whitespace(self):
        """Test whitespace normalization."""
        text = "This    has   multiple    spaces\n\n\n\nand newlines"
        cleaned = self.cleaner.normalize_whitespace(text)
        self.assertNotIn("    ", cleaned)
        self.assertNotIn("\n\n\n", cleaned)
    
    def test_truncate_text(self):
        """Test text truncation."""
        text = "a" * 100
        truncated = self.cleaner.truncate_text(text, 50)
        self.assertEqual(len(truncated), 53)  # 50 + "..."
        self.assertTrue(truncated.endswith("..."))
    
    def test_clean_issue(self):
        """Test full issue cleaning."""
        issue = {
            "key": "TEST-1",
            "summary": "<p>Test  issue</p>",
            "description": "{code}code here{code}\n\n\nDescription",
            "comments": [
                {"body": "[~user] said <strong>hello</strong>"}
            ]
        }
        
        cleaned = self.cleaner.clean_issue(issue)
        
        self.assertNotIn("<p>", cleaned["summary"])
        self.assertNotIn("{code}", cleaned["description"])
        self.assertNotIn("<strong>", cleaned["comments"][0]["body"])


class TestTaskDeriver(unittest.TestCase):
    """Test cases for TaskDeriver."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.deriver = TaskDeriver()
    
    def test_generate_summary(self):
        """Test summary generation."""
        issue = {
            "summary": "Fix bug in parser",
            "description": "The parser fails when input is empty. Need to add validation."
        }
        
        summary = self.deriver._generate_summary(issue)
        self.assertIn("Fix bug", summary)
        self.assertIn("parser", summary)
    
    def test_classify_issue(self):
        """Test issue classification."""
        bug_issue = {
            "summary": "Fix null pointer exception",
            "description": "Error occurs when...",
            "issue_type": "Bug"
        }
        
        classification = self.deriver._classify_issue(bug_issue)
        self.assertEqual(classification, "bug")
    
    def test_generate_qna_pairs(self):
        """Test Q&A pair generation."""
        issue = {
            "key": "TEST-1",
            "project": "TEST",
            "summary": "Test issue",
            "description": "This is a test",
            "status": "Open",
            "priority": "High",
            "reporter": "John Doe"
        }
        
        qna_pairs = self.deriver._generate_qna_pairs(issue)
        
        self.assertIsInstance(qna_pairs, list)
        self.assertGreater(len(qna_pairs), 0)
        self.assertTrue(all("question" in pair and "answer" in pair for pair in qna_pairs))
    
    def test_rewrite_title(self):
        """Test title rewriting."""
        issue = {
            "summary": "[HADOOP-COMMON] HADOOP-1234: Fix parser bug"
        }
        
        rewritten = self.deriver._rewrite_title(issue)
        self.assertNotIn("[", rewritten)
        self.assertNotIn("HADOOP-1234:", rewritten)
    
    def test_extract_metadata(self):
        """Test metadata extraction."""
        issue = {
            "summary": "Test",
            "description": "This is a test with some code:\n```python\nprint('hello')\n```",
            "comments": [
                {"body": "Good point"},
                {"body": "I agree"}
            ],
            "labels": ["bug", "critical"]
        }
        
        metadata = self.deriver._extract_metadata(issue)
        
        self.assertIn("token_estimate", metadata)
        self.assertIn("has_code", metadata)
        self.assertIn("has_stacktrace", metadata)
        self.assertIn("comment_count", metadata)
        self.assertEqual(metadata["comment_count"], 2)
        self.assertEqual(metadata["label_count"], 2)
    
    def test_derive_tasks_complete(self):
        """Test complete task derivation."""
        issue = {
            "key": "TEST-1",
            "project": "TEST",
            "summary": "Fix critical bug",
            "description": "Application crashes on startup",
            "status": "Open",
            "priority": "Critical",
            "issue_type": "Bug",
            "reporter": "Jane Doe",
            "assignee": "John Smith",
            "labels": ["bug"],
            "comments": []
        }
        
        enriched = self.deriver.derive_tasks(issue)
        
        # Verify all derived fields exist
        self.assertIn("derived_summary", enriched)
        self.assertIn("classification", enriched)
        self.assertIn("qna_pairs", enriched)
        self.assertIn("title_rewrite", enriched)
        self.assertIn("metadata", enriched)
        
        # Verify types
        self.assertIsInstance(enriched["derived_summary"], str)
        self.assertIsInstance(enriched["classification"], str)
        self.assertIsInstance(enriched["qna_pairs"], list)
        self.assertIsInstance(enriched["metadata"], dict)


class TestJSONLOutput(unittest.TestCase):
    """Test JSONL output format."""
    
    def test_jsonl_line_is_valid_json(self):
        """Test that JSONL output is valid JSON per line."""
        import json
        from src.transformer.build_jsonl import JSONLBuilder
        import tempfile
        from pathlib import Path
        
        # Create temp file
        temp_file = tempfile.NamedTemporaryFile(mode='w', suffix='.jsonl', delete=False)
        temp_file.close()
        temp_path = Path(temp_file.name)
        
        try:
            # Create sample issue
            issue = {
                "id": "12345",
                "key": "TEST-1",
                "project": "TEST",
                "summary": "Test issue",
                "description": "Description",
                "status": "Open",
                "priority": "High",
                "issue_type": "Bug",
                "reporter": "Jane",
                "assignee": "John",
                "labels": ["test"],
                "components": [],
                "created": "2025-01-01",
                "updated": "2025-01-02",
                "comments": [],
                "derived_summary": "Test",
                "classification": "bug",
                "qna_pairs": [{"question": "Q?", "answer": "A"}],
                "title_rewrite": "Test Issue",
                "metadata": {"token_estimate": 100},
                "raw_url": "http://test.com"
            }
            
            # Build JSONL
            builder = JSONLBuilder(temp_path)
            builder.build_jsonl([issue])
            
            # Read and verify
            with open(temp_path, 'r') as f:
                line = f.readline()
                parsed = json.loads(line)  # Should not raise
                
                # Verify structure
                self.assertEqual(parsed["key"], "TEST-1")
                self.assertIn("derived_tasks", parsed)
                self.assertIn("metadata", parsed)
        
        finally:
            if temp_path.exists():
                temp_path.unlink()


if __name__ == "__main__":
    unittest.main()