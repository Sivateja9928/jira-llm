"""
Checkpoint management for resumable scraping.
"""
import json
import logging
from pathlib import Path
from typing import Dict, Optional

logger = logging.getLogger(__name__)


class CheckpointManager:
    """Manages checkpoints for scraping progress."""
    
    def __init__(self, checkpoint_file: Path):
        """
        Initialize checkpoint manager.
        
        Args:
            checkpoint_file: Path to checkpoint JSON file
        """
        self.checkpoint_file = checkpoint_file
        self._checkpoint = self._load()
    
    def _load(self) -> Dict:
        """
        Load checkpoint from file.
        
        Returns:
            Checkpoint dictionary
        """
        if not self.checkpoint_file.exists():
            logger.info(f"No checkpoint file found at {self.checkpoint_file}. Starting fresh.")
            return {}
        
        try:
            with open(self.checkpoint_file, 'r', encoding='utf-8') as f:
                checkpoint = json.load(f)
                logger.info(f"Loaded checkpoint from {self.checkpoint_file}")
                return checkpoint
        except (json.JSONDecodeError, IOError) as e:
            logger.warning(f"Error loading checkpoint: {e}. Starting fresh.")
            return {}
    
    def _save(self):
        """Save checkpoint to file."""
        try:
            with open(self.checkpoint_file, 'w', encoding='utf-8') as f:
                json.dump(self._checkpoint, f, indent=2)
            logger.debug(f"Checkpoint saved to {self.checkpoint_file}")
        except IOError as e:
            logger.error(f"Error saving checkpoint: {e}")
    
    def get_project_checkpoint(self, project: str) -> Dict:
        """
        Get checkpoint for a specific project.
        
        Args:
            project: Project key (e.g., "HADOOP")
            
        Returns:
            Project checkpoint dictionary
        """
        return self._checkpoint.get(project, {
            "start_at": 0,
            "total_fetched": 0,
            "last_updated": None
        })
    
    def update_project_checkpoint(
        self,
        project: str,
        start_at: int,
        total_fetched: int,
        last_updated: Optional[str] = None
    ):
        """
        Update checkpoint for a project.
        
        Args:
            project: Project key
            start_at: Current startAt position
            total_fetched: Total issues fetched so far
            last_updated: Timestamp of last update
        """
        self._checkpoint[project] = {
            "start_at": start_at,
            "total_fetched": total_fetched,
            "last_updated": last_updated
        }
        self._save()
        logger.info(
            f"Updated checkpoint for {project}: "
            f"start_at={start_at}, total_fetched={total_fetched}"
        )
    
    def reset_project(self, project: str):
        """
        Reset checkpoint for a project.
        
        Args:
            project: Project key to reset
        """
        if project in self._checkpoint:
            del self._checkpoint[project]
            self._save()
            logger.info(f"Reset checkpoint for {project}")
    
    def reset_all(self):
        """Reset all checkpoints."""
        self._checkpoint = {}
        self._save()
        logger.info("Reset all checkpoints")