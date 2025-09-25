import zipfile
import os
from pathlib import Path
from typing import Optional
from ..config import UPLOAD_DIR

def extract_zip(zip_path: Path, extract_to: Path) -> Optional[Path]:
    """
    Extract ZIP file and return the path to export.xml
    
    Args:
        zip_path: Path to ZIP file
        extract_to: Directory to extract to
        
    Returns:
        Path: Path to export.xml file, or None if not found
    """
    try:
        with zipfile.ZipFile(zip_path, 'r') as zip_ref:
            # Extract all files
            zip_ref.extractall(extract_to)
            
            # Find export.xml file
            for root, dirs, files in os.walk(extract_to):
                for file in files:
                    if file == "export.xml":
                        return Path(root) / file
                        
            # If not found in subdirectories, check root directory
            export_xml_path = extract_to / "export.xml"
            if export_xml_path.exists():
                return export_xml_path
                
        return None
    except Exception as e:
        print(f"Error extracting file: {e}")
        return None

def get_file_size(file_path: Path) -> int:
    """
    Get file size in bytes
    
    Args:
        file_path: Path to file
        
    Returns:
        int: File size in bytes
    """
    return file_path.stat().st_size if file_path.exists() else 0

def is_allowed_file(filename: str) -> bool:
    """
    Check if file extension is allowed
    
    Args:
        filename: Name of file
        
    Returns:
        bool: Whether file is allowed
    """
    from ..config import ALLOWED_EXTENSIONS
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS