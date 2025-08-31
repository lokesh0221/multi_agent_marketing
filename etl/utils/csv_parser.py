"""
CSV parsing utilities for ETL pipeline.
"""

import pandas as pd
import os
from typing import Dict, Any, List, Optional
import structlog

logger = structlog.get_logger(__name__)

def read_csv_file(file_path: str, **kwargs) -> pd.DataFrame:
    """
    Read CSV file with error handling and validation.
    
    Args:
        file_path: Path to CSV file
        **kwargs: Additional arguments to pass to pd.read_csv
    
    Returns:
        pandas DataFrame
    """
    try:
        # Validate file exists
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"CSV file not found: {file_path}")
        
        # Read CSV with pandas
        df = pd.read_csv(file_path, **kwargs)
        
        # Basic validation
        if df.empty:
            logger.warning(f"CSV file is empty: {file_path}")
        else:
            logger.info(f"Successfully read CSV file: {file_path} ({len(df)} rows, {len(df.columns)} columns)")
        
        return df
        
    except Exception as e:
        logger.error(f"Failed to read CSV file {file_path}: {e}")
        raise

def validate_csv_structure(df: pd.DataFrame, expected_columns: List[str]) -> Dict[str, Any]:
    """
    Validate CSV structure against expected columns.
    
    Args:
        df: pandas DataFrame
        expected_columns: List of expected column names
    
    Returns:
        Validation results dictionary
    """
    results = {
        'valid': True,
        'missing_columns': [],
        'extra_columns': [],
        'total_columns': len(df.columns),
        'expected_columns': len(expected_columns)
    }
    
    # Check for missing columns
    missing_columns = set(expected_columns) - set(df.columns)
    if missing_columns:
        results['missing_columns'] = list(missing_columns)
        results['valid'] = False
    
    # Check for extra columns
    extra_columns = set(df.columns) - set(expected_columns)
    if extra_columns:
        results['extra_columns'] = list(extra_columns)
    
    return results

def clean_csv_data(df: pd.DataFrame) -> pd.DataFrame:
    """
    Clean CSV data by removing duplicates, handling missing values, etc.
    
    Args:
        df: pandas DataFrame
    
    Returns:
        Cleaned pandas DataFrame
    """
    original_count = len(df)
    
    # Remove duplicate rows
    df = df.drop_duplicates()
    duplicates_removed = original_count - len(df)
    
    # Handle missing values
    # Replace empty strings with None
    df = df.replace('', None)
    
    # Log cleaning results
    logger.info(f"Data cleaning completed: {duplicates_removed} duplicates removed")
    
    return df

def chunk_dataframe(df: pd.DataFrame, chunk_size: int) -> List[pd.DataFrame]:
    """
    Split DataFrame into chunks for batch processing.
    
    Args:
        df: pandas DataFrame
        chunk_size: Size of each chunk
    
    Returns:
        List of DataFrame chunks
    """
    chunks = []
    for i in range(0, len(df), chunk_size):
        chunk = df.iloc[i:i + chunk_size]
        chunks.append(chunk)
    
    logger.info(f"Split DataFrame into {len(chunks)} chunks of size {chunk_size}")
    return chunks

def get_csv_metadata(file_path: str) -> Dict[str, Any]:
    """
    Get metadata about a CSV file.
    
    Args:
        file_path: Path to CSV file
    
    Returns:
        Metadata dictionary
    """
    try:
        # Get file stats
        stat = os.stat(file_path)
        
        # Read first few rows to get column info
        df_sample = pd.read_csv(file_path, nrows=5)
        
        metadata = {
            'file_path': file_path,
            'file_size_bytes': stat.st_size,
            'file_size_mb': stat.st_size / (1024 * 1024),
            'last_modified': stat.st_mtime,
            'columns': list(df_sample.columns),
            'column_count': len(df_sample.columns),
            'sample_rows': len(df_sample),
            'encoding': 'utf-8'  # Default assumption
        }
        
        # Try to get row count (for smaller files)
        try:
            df_full = pd.read_csv(file_path)
            metadata['total_rows'] = len(df_full)
        except:
            metadata['total_rows'] = 'unknown'
        
        return metadata
        
    except Exception as e:
        logger.error(f"Failed to get CSV metadata for {file_path}: {e}")
        return {'error': str(e)}

def detect_csv_delimiter(file_path: str) -> str:
    """
    Detect CSV delimiter by analyzing the file content.
    
    Args:
        file_path: Path to CSV file
    
    Returns:
        Detected delimiter
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            first_line = f.readline().strip()
        
        # Common delimiters to check
        delimiters = [',', ';', '\t', '|']
        
        for delimiter in delimiters:
            if delimiter in first_line:
                parts = first_line.split(delimiter)
                if len(parts) > 1:
                    logger.info(f"Detected delimiter '{delimiter}' for {file_path}")
                    return delimiter
        
        # Default to comma
        logger.warning(f"Could not detect delimiter for {file_path}, using comma")
        return ','
        
    except Exception as e:
        logger.error(f"Failed to detect delimiter for {file_path}: {e}")
        return ','

def validate_csv_encoding(file_path: str) -> str:
    """
    Validate and detect CSV file encoding.
    
    Args:
        file_path: Path to CSV file
    
    Returns:
        Detected encoding
    """
    import chardet
    
    try:
        with open(file_path, 'rb') as f:
            raw_data = f.read(10000)  # Read first 10KB for detection
        
        result = chardet.detect(raw_data)
        encoding = result['encoding']
        confidence = result['confidence']
        
        logger.info(f"Detected encoding '{encoding}' with confidence {confidence:.2f} for {file_path}")
        
        return encoding if confidence > 0.7 else 'utf-8'
        
    except Exception as e:
        logger.error(f"Failed to detect encoding for {file_path}: {e}")
        return 'utf-8'

def read_csv_with_auto_detection(file_path: str, **kwargs) -> pd.DataFrame:
    """
    Read CSV file with automatic delimiter and encoding detection.
    
    Args:
        file_path: Path to CSV file
        **kwargs: Additional arguments to pass to pd.read_csv
    
    Returns:
        pandas DataFrame
    """
    try:
        # Detect delimiter and encoding
        delimiter = detect_csv_delimiter(file_path)
        encoding = validate_csv_encoding(file_path)
        
        # Read CSV with detected parameters
        df = pd.read_csv(
            file_path,
            delimiter=delimiter,
            encoding=encoding,
            **kwargs
        )
        
        logger.info(f"Successfully read CSV with auto-detection: {file_path}")
        return df
        
    except Exception as e:
        logger.error(f"Failed to read CSV with auto-detection {file_path}: {e}")
        raise

def save_processed_data(df: pd.DataFrame, output_path: str, format: str = 'csv') -> bool:
    """
    Save processed data to file.
    
    Args:
        df: pandas DataFrame
        output_path: Output file path
        format: Output format ('csv', 'json', 'parquet')
    
    Returns:
        True if successful, False otherwise
    """
    try:
        if format.lower() == 'csv':
            df.to_csv(output_path, index=False)
        elif format.lower() == 'json':
            df.to_json(output_path, orient='records', indent=2)
        elif format.lower() == 'parquet':
            df.to_parquet(output_path, index=False)
        else:
            raise ValueError(f"Unsupported format: {format}")
        
        logger.info(f"Successfully saved processed data to {output_path}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to save processed data to {output_path}: {e}")
        return False
