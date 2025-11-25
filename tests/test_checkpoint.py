"""
Tests for checkpoint management.
"""
import unittest
import tempfile
from pathlib import Path
from src.scraper.checkpoint import CheckpointManager


class TestCheckpointManager(unittest.TestCase):
    """Test cases for CheckpointManager."""
    
    def setUp(self):
        """Set up test fixtures."""
        # Create temporary checkpoint file
        self.temp_file = tempfile.NamedTemporaryFile(
            mode='w',
            suffix='.json',
            delete=False
        )
        self.temp_file.close()
        self.checkpoint_path = Path(self.temp_file.name)
        self.manager = CheckpointManager(self.checkpoint_path)
    
    def tearDown(self):
        """Clean up."""
        if self.checkpoint_path.exists():
            self.checkpoint_path.unlink()
    
    def test_checkpoint_created_if_missing(self):
        """Test checkpoint file is created if it doesn't exist."""
        # Delete the file
        if self.checkpoint_path.exists():
            self.checkpoint_path.unlink()
        
        # Create new manager
        manager = CheckpointManager(self.checkpoint_path)
        checkpoint = manager.get_project_checkpoint("TEST")
        
        # Should return default values
        self.assertEqual(checkpoint["start_at"], 0)
        self.assertEqual(checkpoint["total_fetched"], 0)
    
    def test_update_and_load_checkpoint(self):
        """Test updating and loading checkpoint."""
        # Update checkpoint
        self.manager.update_project_checkpoint(
            project="HADOOP",
            start_at=100,
            total_fetched=200,
            last_updated="2025-01-01T00:00:00"
        )
        
        # Load checkpoint
        checkpoint = self.manager.get_project_checkpoint("HADOOP")
        
        # Verify
        self.assertEqual(checkpoint["start_at"], 100)
        self.assertEqual(checkpoint["total_fetched"], 200)
        self.assertEqual(checkpoint["last_updated"], "2025-01-01T00:00:00")
    
    def test_multiple_projects(self):
        """Test managing checkpoints for multiple projects."""
        # Update multiple projects
        self.manager.update_project_checkpoint("HADOOP", 100, 150)
        self.manager.update_project_checkpoint("SPARK", 200, 250)
        self.manager.update_project_checkpoint("KAFKA", 300, 350)
        
        # Verify each project
        self.assertEqual(
            self.manager.get_project_checkpoint("HADOOP")["start_at"],
            100
        )
        self.assertEqual(
            self.manager.get_project_checkpoint("SPARK")["start_at"],
            200
        )
        self.assertEqual(
            self.manager.get_project_checkpoint("KAFKA")["start_at"],
            300
        )
    
    def test_reset_project(self):
        """Test resetting a project checkpoint."""
        # Update checkpoint
        self.manager.update_project_checkpoint("HADOOP", 100, 150)
        
        # Reset
        self.manager.reset_project("HADOOP")
        
        # Should return default values
        checkpoint = self.manager.get_project_checkpoint("HADOOP")
        self.assertEqual(checkpoint["start_at"], 0)
    
    def test_reset_all(self):
        """Test resetting all checkpoints."""
        # Update multiple projects
        self.manager.update_project_checkpoint("HADOOP", 100, 150)
        self.manager.update_project_checkpoint("SPARK", 200, 250)
        
        # Reset all
        self.manager.reset_all()
        
        # All should return defaults
        self.assertEqual(
            self.manager.get_project_checkpoint("HADOOP")["start_at"],
            0
        )
        self.assertEqual(
            self.manager.get_project_checkpoint("SPARK")["start_at"],
            0
        )


if __name__ == "__main__":
    unittest.main()