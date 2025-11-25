"""
Main orchestrator for Jira scraping and transformation pipeline.
"""
import logging
from datetime import datetime
from pathlib import Path
from tqdm import tqdm

from src.config import (
    PROJECTS,
    RAW_DATA_DIR,
    PROCESSED_DATA_DIR,
    CHECKPOINT_FILE,
    LOG_FILE,
    PAGE_SIZE
)
from src.utils.logging_config import setup_logging
from src.utils.file_utils import ensure_directory, save_batch, load_all_batches
from src.scraper.fetcher import JiraFetcher
from src.scraper.parser import JiraParser
from src.scraper.checkpoint import CheckpointManager
from src.transformer.clean import JiraTextCleaner
from src.transformer.derive_tasks import TaskDeriver
from src.transformer.build_jsonl import JSONLBuilder

logger = logging.getLogger(__name__)


class JiraPipeline:
    """Main pipeline orchestrator."""
    
    def __init__(self):
        """Initialize pipeline components."""
        self.fetcher = JiraFetcher()
        self.parser = JiraParser()
        self.checkpoint_manager = CheckpointManager(CHECKPOINT_FILE)
        self.cleaner = JiraTextCleaner()
        self.task_deriver = TaskDeriver()
    
    def scrape_project(self, project: str) -> int:
        """
        Scrape all issues for a project.
        
        Args:
            project: Project key (e.g., "HADOOP")
            
        Returns:
            Total number of issues scraped
        """
        logger.info(f"Starting scrape for project: {project}")
        
        # Get checkpoint
        checkpoint = self.checkpoint_manager.get_project_checkpoint(project)
        start_at = checkpoint.get("start_at", 0)
        total_fetched = checkpoint.get("total_fetched", 0)
        
        # Create project directory
        project_dir = RAW_DATA_DIR / project
        ensure_directory(project_dir)
        
        batch_number = start_at // PAGE_SIZE
        
        while True:
            try:
                # Fetch page
                response = self.fetcher.fetch_issues_page(
                    project=project,
                    start_at=start_at,
                    max_results=PAGE_SIZE
                )
                
                # Parse issues
                issues = self.parser.parse_issues_batch(response)
                
                if not issues:
                    logger.info(f"No more issues for {project}. Scraping complete.")
                    break
                
                # Save batch
                batch_name = f"batch_{batch_number:04d}"
                save_batch(issues, project_dir, batch_name)
                
                # Update counts
                issues_count = len(issues)
                total_fetched += issues_count
                start_at += issues_count
                batch_number += 1
                
                # Update checkpoint
                self.checkpoint_manager.update_project_checkpoint(
                    project=project,
                    start_at=start_at,
                    total_fetched=total_fetched,
                    last_updated=datetime.now().isoformat()
                )
                
                logger.info(
                    f"{project}: Fetched {issues_count} issues "
                    f"(total: {total_fetched})"
                )
                
                # Check if we've fetched all available issues
                total_available = response.get("total", 0)
                if start_at >= total_available:
                    logger.info(
                        f"{project}: Reached end of available issues "
                        f"({total_fetched}/{total_available})"
                    )
                    break
                
            except Exception as e:
                logger.error(f"Error scraping {project} at startAt={start_at}: {e}")
                raise
        
        logger.info(f"Completed scraping {project}: {total_fetched} total issues")
        return total_fetched
    
    def transform_project(self, project: str) -> int:
        """
        Transform scraped data for a project.
        
        Args:
            project: Project key
            
        Returns:
            Number of issues transformed
        """
        logger.info(f"Starting transformation for project: {project}")
        
        # Load all batches for project
        project_dir = RAW_DATA_DIR / project
        
        if not project_dir.exists():
            logger.warning(f"No raw data found for {project}")
            return 0
        
        raw_issues = load_all_batches(project_dir)
        
        if not raw_issues:
            logger.warning(f"No issues loaded for {project}")
            return 0
        
        logger.info(f"Loaded {len(raw_issues)} raw issues for {project}")
        
        # Transform issues
        enriched_issues = []
        
        for issue in tqdm(raw_issues, desc=f"Transforming {project}"):
            try:
                # Clean
                cleaned = self.cleaner.clean_issue(issue)
                
                # Derive tasks
                enriched = self.task_deriver.derive_tasks(cleaned)
                
                enriched_issues.append(enriched)
                
            except Exception as e:
                logger.error(
                    f"Error transforming issue {issue.get('key', 'UNKNOWN')}: {e}"
                )
                continue
        
        logger.info(
            f"Successfully transformed {len(enriched_issues)}/{len(raw_issues)} "
            f"issues for {project}"
        )
        
        return enriched_issues
    
    def run(self):
        """Run the complete pipeline."""
        logger.info("=" * 80)
        logger.info("Starting Jira LLM Pipeline")
        logger.info("=" * 80)
        
        all_enriched_issues = []
        
        # Scraping phase
        logger.info("\n" + "=" * 80)
        logger.info("PHASE 1: SCRAPING")
        logger.info("=" * 80)
        
        for project in PROJECTS:
            try:
                total = self.scrape_project(project)
                logger.info(f"✓ {project}: Scraped {total} issues")
            except Exception as e:
                logger.error(f"✗ {project}: Scraping failed - {e}")
                continue
        
        # Transformation phase
        logger.info("\n" + "=" * 80)
        logger.info("PHASE 2: TRANSFORMATION")
        logger.info("=" * 80)
        
        for project in PROJECTS:
            try:
                enriched = self.transform_project(project)
                all_enriched_issues.extend(enriched)
                logger.info(f"✓ {project}: Transformed {len(enriched)} issues")
            except Exception as e:
                logger.error(f"✗ {project}: Transformation failed - {e}")
                continue
        
        # Build JSONL
        logger.info("\n" + "=" * 80)
        logger.info("PHASE 3: BUILDING JSONL")
        logger.info("=" * 80)
        
        if all_enriched_issues:
            output_file = PROCESSED_DATA_DIR / "dataset.jsonl"
            builder = JSONLBuilder(output_file)
            
            try:
                written = builder.build_jsonl(all_enriched_issues)
                logger.info(f"✓ Built JSONL dataset: {written} issues")
                logger.info(f"✓ Output file: {output_file}")
            except Exception as e:
                logger.error(f"✗ JSONL building failed: {e}")
        else:
            logger.warning("No enriched issues to write to JSONL")
        
        # Cleanup
        self.fetcher.close()
        
        # Summary
        logger.info("\n" + "=" * 80)
        logger.info("PIPELINE COMPLETE")
        logger.info("=" * 80)
        logger.info(f"Total issues processed: {len(all_enriched_issues)}")
        logger.info(f"Output: {PROCESSED_DATA_DIR / 'dataset.jsonl'}")
        logger.info("=" * 80)


def main():
    """Entry point for the pipeline."""
    # Setup logging
    setup_logging(log_file=LOG_FILE, log_level=logging.INFO)
    
    # Run pipeline
    pipeline = JiraPipeline()
    
    try:
        pipeline.run()
    except KeyboardInterrupt:
        logger.warning("\nPipeline interrupted by user")
    except Exception as e:
        logger.error(f"Pipeline failed with error: {e}", exc_info=True)
        raise


if __name__ == "__main__":
    main()