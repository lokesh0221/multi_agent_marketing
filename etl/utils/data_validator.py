"""
Data validation utilities for ETL pipeline.
"""

import pandas as pd
import numpy as np
from typing import Dict, Any, List, Optional
import structlog
from ..config.schemas import validate_data, get_schema

logger = structlog.get_logger(__name__)

def validate_data_quality(data: List[Dict[str, Any]], schema_name: str) -> Dict[str, Any]:
    """
    Comprehensive data quality validation.
    
    Args:
        data: List of data records
        schema_name: Name of the schema to validate against
    
    Returns:
        Validation results dictionary
    """
    results = {
        'total_records': len(data),
        'valid_records': 0,
        'invalid_records': 0,
        'validation_errors': [],
        'quality_metrics': {},
        'schema_validation': {},
        'data_type_validation': {},
        'range_validation': {},
        'completeness_validation': {}
    }
    
    if not data:
        logger.warning("No data to validate")
        return results
    
    # Schema validation
    schema_results = validate_schema_compliance(data, schema_name)
    results['schema_validation'] = schema_results
    
    # Data type validation
    type_results = validate_data_types(data, schema_name)
    results['data_type_validation'] = type_results
    
    # Range validation
    range_results = validate_data_ranges(data, schema_name)
    results['range_validation'] = range_results
    
    # Completeness validation
    completeness_results = validate_data_completeness(data, schema_name)
    results['completeness_validation'] = completeness_results
    
    # Calculate overall metrics
    results['valid_records'] = schema_results['valid_records']
    results['invalid_records'] = schema_results['invalid_records']
    results['validation_errors'] = schema_results['errors']
    
    # Quality metrics
    results['quality_metrics'] = {
        'completeness_rate': completeness_results['completeness_rate'],
        'validity_rate': schema_results['validity_rate'],
        'type_accuracy_rate': type_results['type_accuracy_rate'],
        'range_accuracy_rate': range_results['range_accuracy_rate']
    }
    
    return results

def validate_schema_compliance(data: List[Dict[str, Any]], schema_name: str) -> Dict[str, Any]:
    """
    Validate data against canonical schema.
    
    Args:
        data: List of data records
        schema_name: Name of the schema to validate against
    
    Returns:
        Schema validation results
    """
    results = {
        'valid_records': 0,
        'invalid_records': 0,
        'validity_rate': 0.0,
        'errors': []
    }
    
    for i, record in enumerate(data):
        try:
            # Validate against schema
            validated_record = validate_data(record, schema_name)
            results['valid_records'] += 1
            
        except Exception as e:
            results['invalid_records'] += 1
            results['errors'].append({
                'record_index': i,
                'record_id': record.get('id', f'record_{i}'),
                'error_type': 'schema_validation',
                'error_message': str(e)
            })
    
    # Calculate validity rate
    total_records = len(data)
    if total_records > 0:
        results['validity_rate'] = results['valid_records'] / total_records
    
    return results

def validate_data_types(data: List[Dict[str, Any]], schema_name: str) -> Dict[str, Any]:
    """
    Validate data types against expected types.
    
    Args:
        data: List of data records
        schema_name: Name of the schema to validate against
    
    Returns:
        Data type validation results
    """
    results = {
        'type_errors': [],
        'type_accuracy_rate': 0.0,
        'field_type_errors': {}
    }
    
    schema_class = get_schema(schema_name)
    if not schema_class:
        results['errors'] = [f"Schema {schema_name} not found"]
        return results
    
    # Get expected field types from schema
    expected_types = {}
    for field_name, field_info in schema_class.__fields__.items():
        expected_types[field_name] = field_info.type_
    
    total_fields = 0
    valid_fields = 0
    
    for i, record in enumerate(data):
        for field_name, value in record.items():
            total_fields += 1
            
            if field_name in expected_types:
                expected_type = expected_types[field_name]
                
                # Check if value matches expected type
                if is_valid_type(value, expected_type):
                    valid_fields += 1
                else:
                    error_info = {
                        'record_index': i,
                        'field_name': field_name,
                        'expected_type': str(expected_type),
                        'actual_value': str(value),
                        'actual_type': type(value).__name__
                    }
                    results['type_errors'].append(error_info)
                    
                    # Track field-specific errors
                    if field_name not in results['field_type_errors']:
                        results['field_type_errors'][field_name] = 0
                    results['field_type_errors'][field_name] += 1
    
    # Calculate type accuracy rate
    if total_fields > 0:
        results['type_accuracy_rate'] = valid_fields / total_fields
    
    return results

def validate_data_ranges(data: List[Dict[str, Any]], schema_name: str) -> Dict[str, Any]:
    """
    Validate data ranges and constraints.
    
    Args:
        data: List of data records
        schema_name: Name of the schema to validate against
    
    Returns:
        Range validation results
    """
    results = {
        'range_errors': [],
        'range_accuracy_rate': 0.0,
        'field_range_errors': {}
    }
    
    # Define range constraints for different fields
    range_constraints = {
        'lead_score': {'min': 0, 'max': 100},
        'importance_score': {'min': 0, 'max': 1},
        'sentiment_score': {'min': -1, 'max': 1},
        'confidence': {'min': 0, 'max': 1},
        'ctr': {'min': 0, 'max': 1},
        'conversion_rate': {'min': 0, 'max': 1},
        'traffic_allocation': {'min': 0, 'max': 1}
    }
    
    total_constraints = 0
    valid_constraints = 0
    
    for i, record in enumerate(data):
        for field_name, value in record.items():
            if field_name in range_constraints and value is not None:
                total_constraints += 1
                constraint = range_constraints[field_name]
                
                try:
                    numeric_value = float(value)
                    if constraint['min'] <= numeric_value <= constraint['max']:
                        valid_constraints += 1
                    else:
                        error_info = {
                            'record_index': i,
                            'field_name': field_name,
                            'value': value,
                            'min': constraint['min'],
                            'max': constraint['max']
                        }
                        results['range_errors'].append(error_info)
                        
                        # Track field-specific errors
                        if field_name not in results['field_range_errors']:
                            results['field_range_errors'][field_name] = 0
                        results['field_range_errors'][field_name] += 1
                        
                except (ValueError, TypeError):
                    # Value is not numeric
                    error_info = {
                        'record_index': i,
                        'field_name': field_name,
                        'value': value,
                        'error': 'Non-numeric value for range validation'
                    }
                    results['range_errors'].append(error_info)
    
    # Calculate range accuracy rate
    if total_constraints > 0:
        results['range_accuracy_rate'] = valid_constraints / total_constraints
    
    return results

def validate_data_completeness(data: List[Dict[str, Any]], schema_name: str) -> Dict[str, Any]:
    """
    Validate data completeness and required fields.
    
    Args:
        data: List of data records
        schema_name: Name of the schema to validate against
    
    Returns:
        Completeness validation results
    """
    results = {
        'completeness_rate': 0.0,
        'missing_fields': {},
        'required_field_errors': [],
        'field_completeness': {}
    }
    
    schema_class = get_schema(schema_name)
    if not schema_class:
        results['errors'] = [f"Schema {schema_name} not found"]
        return results
    
    # Get required fields from schema
    required_fields = []
    optional_fields = []
    
    for field_name, field_info in schema_class.__fields__.items():
        if field_info.required:
            required_fields.append(field_name)
        else:
            optional_fields.append(field_name)
    
    total_fields = 0
    present_fields = 0
    
    for i, record in enumerate(data):
        # Check required fields
        for field_name in required_fields:
            total_fields += 1
            if field_name in record and record[field_name] is not None:
                present_fields += 1
            else:
                error_info = {
                    'record_index': i,
                    'field_name': field_name,
                    'error': 'Required field missing or null'
                }
                results['required_field_errors'].append(error_info)
                
                # Track missing fields
                if field_name not in results['missing_fields']:
                    results['missing_fields'][field_name] = 0
                results['missing_fields'][field_name] += 1
        
        # Check optional fields
        for field_name in optional_fields:
            if field_name in record:
                total_fields += 1
                if record[field_name] is not None:
                    present_fields += 1
    
    # Calculate completeness rate
    if total_fields > 0:
        results['completeness_rate'] = present_fields / total_fields
    
    # Calculate field-level completeness
    for field_name in required_fields + optional_fields:
        field_present = 0
        field_total = 0
        
        for record in data:
            if field_name in record:
                field_total += 1
                if record[field_name] is not None:
                    field_present += 1
        
        if field_total > 0:
            results['field_completeness'][field_name] = field_present / field_total
    
    return results

def is_valid_type(value: Any, expected_type: type) -> bool:
    """
    Check if a value matches the expected type.
    
    Args:
        value: Value to check
        expected_type: Expected type
    
    Returns:
        True if value matches expected type
    """
    if value is None:
        return True  # None is valid for optional fields
    
    # Handle common type checks
    if expected_type == str:
        return isinstance(value, str)
    elif expected_type == int:
        return isinstance(value, int) or (isinstance(value, float) and value.is_integer())
    elif expected_type == float:
        return isinstance(value, (int, float))
    elif expected_type == bool:
        return isinstance(value, bool)
    elif expected_type == dict:
        return isinstance(value, dict)
    elif expected_type == list:
        return isinstance(value, list)
    
    # For complex types, try to create an instance
    try:
        expected_type(value)
        return True
    except:
        return False

def generate_validation_report(validation_results: Dict[str, Any]) -> str:
    """
    Generate a human-readable validation report.
    
    Args:
        validation_results: Results from validate_data_quality
    
    Returns:
        Formatted validation report
    """
    report = []
    report.append("=" * 60)
    report.append("DATA VALIDATION REPORT")
    report.append("=" * 60)
    
    # Summary
    report.append(f"\nSUMMARY:")
    report.append(f"  Total Records: {validation_results['total_records']}")
    report.append(f"  Valid Records: {validation_results['valid_records']}")
    report.append(f"  Invalid Records: {validation_results['invalid_records']}")
    
    # Quality metrics
    metrics = validation_results.get('quality_metrics', {})
    report.append(f"\nQUALITY METRICS:")
    report.append(f"  Completeness Rate: {metrics.get('completeness_rate', 0):.2%}")
    report.append(f"  Validity Rate: {metrics.get('validity_rate', 0):.2%}")
    report.append(f"  Type Accuracy Rate: {metrics.get('type_accuracy_rate', 0):.2%}")
    report.append(f"  Range Accuracy Rate: {metrics.get('range_accuracy_rate', 0):.2%}")
    
    # Schema validation details
    schema_results = validation_results.get('schema_validation', {})
    if schema_results.get('errors'):
        report.append(f"\nSCHEMA VALIDATION ERRORS:")
        for error in schema_results['errors'][:10]:  # Show first 10 errors
            report.append(f"  Record {error.get('record_index')}: {error.get('error_message')}")
    
    # Data type validation details
    type_results = validation_results.get('data_type_validation', {})
    if type_results.get('type_errors'):
        report.append(f"\nDATA TYPE ERRORS:")
        for error in type_results['type_errors'][:10]:  # Show first 10 errors
            report.append(f"  {error.get('field_name')}: expected {error.get('expected_type')}, got {error.get('actual_type')}")
    
    # Range validation details
    range_results = validation_results.get('range_validation', {})
    if range_results.get('range_errors'):
        report.append(f"\nRANGE VALIDATION ERRORS:")
        for error in range_results['range_errors'][:10]:  # Show first 10 errors
            report.append(f"  {error.get('field_name')}: {error.get('value')} not in range [{error.get('min')}, {error.get('max')}]")
    
    # Completeness details
    completeness_results = validation_results.get('completeness_validation', {})
    if completeness_results.get('required_field_errors'):
        report.append(f"\nREQUIRED FIELD ERRORS:")
        for error in completeness_results['required_field_errors'][:10]:  # Show first 10 errors
            report.append(f"  Record {error.get('record_index')}: {error.get('field_name')} is required")
    
    report.append("\n" + "=" * 60)
    
    return "\n".join(report)
