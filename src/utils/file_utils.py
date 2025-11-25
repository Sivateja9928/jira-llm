"""
File operation utilities.
"""
import json
import logging
from pathlib import Path
from typing import Dict, List, Any

logger = logging.getLogger(__name__)


def ensure_directory(path: Path):
    """
    Ensure a directory exists.
    
    Args:
        path: Directory path to create
    """
    path.mkdir(parents=True, exist_ok=True)
    logger.debug(f"Ensured directory exists: {path}")


def save_json(data: Any, file_path: Path):
    """
    Save data to JSON file.
    
    Args:
        data: Data to save
        file_path: Path to JSON file
    """
    try:
        ensure_directory(file_path.parent)
        
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        logger.debug(f"Saved JSON to {file_path}")
        
    except IOError as e:
        logger.error(f"Error saving JSON to {file_path}: {e}")
        raise


def load_json(file_path: Path) -> Any:
    """
    Load data from JSON file.
    
    Args:
        file_path: Path to JSON file
        
    Returns:
        Loaded data
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        logger.debug(f"Loaded JSON from {file_path}")
        return data
        
    except FileNotFoundError:
        logger.warning(f"JSON file not found: {file_path}")
        return None
    except json.JSONDecodeError as e:
        logger.error(f"Error decoding JSON from {file_path}: {e}")
        return None


def list_json_files(directory: Path) -> List[Path]:
    """
    List all JSON files in a directory.
    
    Args:
        directory: Directory to search
        
    Returns:
        List of JSON file paths
    """
    if not directory.exists():
        logger.warning(f"Directory does not exist: {directory}")
        return []
    
    json_files = list(directory.glob("*.json"))
    logger.debug(f"Found {len(json_files)} JSON files in {directory}")
    
    return json_files


def save_batch(data: List[Dict], directory: Path, batch_name: str):
    """
    Save a batch of data to a JSON file.
    
    Args:
        data: List of dictionaries to save
        directory: Directory to save in
        batch_name: Name for the batch file
    """
    if not data:
        logger.warning(f"No data to save for batch {batch_name}")
        return
    
    file_path = directory / f"{batch_name}.json"
    save_json(data, file_path)
    logger.info(f"Saved batch of {len(data)} items to {file_path}")


def load_all_batches(directory: Path) -> List[Dict]:
    """
    Load all JSON batches from a directory.
    
    Args:
        directory: Directory containing batch files
        
    Returns:
        Combined list of all items from all batches
    """
    all_data = []
    
    json_files = list_json_files(directory)
    
    for json_file in json_files:
        batch_data = load_json(json_file)
        if batch_data:
            if isinstance(batch_data, list):
                all_data.extend(batch_data)
            else:
                all_data.append(batch_data)
    
    logger.info(f"Loaded {len(all_data)} total items from {len(json_files)} batches")
    
    return all_data