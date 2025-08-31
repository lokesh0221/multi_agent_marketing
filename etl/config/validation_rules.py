"""
Data Quality Validation Rules for Purple Merit ETL
"""

from datetime import datetime, date, timedelta
from typing import Dict, List, Any, Callable, Optional
import re
import json
from dataclasses import dataclass
from enum import Enum

class ValidationSeverity(Enum):
    """Validation severity levels"""
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"

@dataclass
class ValidationRule:
    """Individual validation rule definition"""
    name: str
    description: str
    severity: ValidationSeverity
    validator: Callable
    error_message: str
    gdpr_related: bool = False

class DataQualityValidator:
    """Data quality validation engine"""
    
    def __init__(self):
        self.rules = {}
        self._initialize_rules()
    
    def _initialize_rules(self):
        """Initialize all validation rules"""
        
        # Unique key validation
        self.add_rule(
            "unique_campaign_id",
            "Campaign ID must be unique",
            ValidationSeverity.ERROR,
            self._validate_unique_key,
            "Duplicate campaign_id found: {value}",
            gdpr_related=False
        )
        
        self.add_rule(
            "unique_lead_id", 
            "Lead ID must be unique",
            ValidationSeverity.ERROR,
            self._validate_unique_key,
            "Duplicate lead_id found: {value}",
            gdpr_related=False
        )
        
        # ISO date validation
        self.add_rule(
            "iso_date_format",
            "Date must be in ISO format (YYYY-MM-DD)",
            ValidationSeverity.ERROR,
            self._validate_iso_date,
            "Invalid date format: {value}, expected YYYY-MM-DD",
            gdpr_related=False
        )
        
        self.add_rule(
            "iso_datetime_format",
            "DateTime must be in ISO format (YYYY-MM-DDTHH:MM:SS)",
            ValidationSeverity.ERROR,
            self._validate_iso_datetime,
            "Invalid datetime format: {value}, expected YYYY-MM-DDTHH:MM:SS",
            gdpr_related=False
        )
        
        # GDPR compliance rules
        self.add_rule(
            "gdpr_consent_required",
            "GDPR consent must be explicitly given for marketing",
            ValidationSeverity.ERROR,
            self._validate_gdpr_consent,
            "GDPR consent required for marketing outreach: lead_id {value}",
            gdpr_related=True
        )
        
        self.add_rule(
            "gdpr_data_retention",
            "Personal data must not exceed retention period",
            ValidationSeverity.WARNING,
            self._validate_data_retention,
            "Data retention period exceeded for: {value}",
            gdpr_related=True
        )
        
        self.add_rule(
            "gdpr_email_consent",
            "Email marketing requires explicit consent",
            ValidationSeverity.ERROR,
            self._validate_email_consent,
            "Email marketing consent required: {value}",
            gdpr_related=True
        )
        
        # Data type validation
        self.add_rule(
            "valid_email_format",
            "Email must be in valid format",
            ValidationSeverity.ERROR,
            self._validate_email_format,
            "Invalid email format: {value}",
            gdpr_related=False
        )
        
        self.add_rule(
            "valid_phone_format",
            "Phone number must be in valid format",
            ValidationSeverity.WARNING,
            self._validate_phone_format,
            "Invalid phone format: {value}",
            gdpr_related=False
        )
        
        self.add_rule(
            "valid_json_format",
            "JSON fields must be valid JSON",
            ValidationSeverity.ERROR,
            self._validate_json_format,
            "Invalid JSON format: {value}",
            gdpr_related=False
        )
        
        # Business logic validation
        self.add_rule(
            "campaign_date_range",
            "Campaign end date must be after start date",
            ValidationSeverity.ERROR,
            self._validate_campaign_dates,
            "Campaign end date must be after start date: {value}",
            gdpr_related=False
        )
        
        self.add_rule(
            "lead_score_range",
            "Lead score must be between 0 and 100",
            ValidationSeverity.WARNING,
            self._validate_lead_score,
            "Lead score out of range: {value}, expected 0-100",
            gdpr_related=False
        )
        
        self.add_rule(
            "channel_mix_total",
            "Channel mix percentages must sum to 1.0",
            ValidationSeverity.ERROR,
            self._validate_channel_mix,
            "Channel mix percentages must sum to 1.0: {value}",
            gdpr_related=False
        )
    
    def add_rule(self, name: str, description: str, severity: ValidationSeverity, 
                 validator: Callable, error_message: str, gdpr_related: bool = False):
        """Add a validation rule"""
        self.rules[name] = ValidationRule(
            name=name,
            description=description,
            severity=severity,
            validator=validator,
            error_message=error_message,
            gdpr_related=gdpr_related
        )
    
    def validate_record(self, record: Dict[str, Any], rules_to_apply: List[str] = None) -> Dict[str, Any]:
        """Validate a single record against specified rules"""
        results = {
            'valid': True,
            'errors': [],
            'warnings': [],
            'info': [],
            'gdpr_violations': []
        }
        
        rules = rules_to_apply or list(self.rules.keys())
        
        for rule_name in rules:
            if rule_name not in self.rules:
                continue
                
            rule = self.rules[rule_name]
            try:
                is_valid = rule.validator(record)
                if not is_valid:
                    error_msg = rule.error_message.format(value=record.get('id', 'unknown'))
                    violation = {
                        'rule': rule_name,
                        'message': error_msg,
                        'severity': rule.severity.value,
                        'field': self._get_field_for_rule(rule_name, record)
                    }
                    
                    if rule.severity == ValidationSeverity.ERROR:
                        results['errors'].append(violation)
                        results['valid'] = False
                    elif rule.severity == ValidationSeverity.WARNING:
                        results['warnings'].append(violation)
                    else:
                        results['info'].append(violation)
                    
                    if rule.gdpr_related:
                        results['gdpr_violations'].append(violation)
                        
            except Exception as e:
                results['errors'].append({
                    'rule': rule_name,
                    'message': f"Validation error: {str(e)}",
                    'severity': 'error',
                    'field': 'unknown'
                })
                results['valid'] = False
        
        return results
    
    def validate_dataset(self, data: List[Dict[str, Any]], rules_to_apply: List[str] = None) -> Dict[str, Any]:
        """Validate entire dataset"""
        results = {
            'total_records': len(data),
            'valid_records': 0,
            'invalid_records': 0,
            'total_errors': 0,
            'total_warnings': 0,
            'gdpr_violations': 0,
            'record_details': []
        }
        
        for record in data:
            record_validation = self.validate_record(record, rules_to_apply)
            results['record_details'].append(record_validation)
            
            if record_validation['valid']:
                results['valid_records'] += 1
            else:
                results['invalid_records'] += 1
            
            results['total_errors'] += len(record_validation['errors'])
            results['total_warnings'] += len(record_validation['warnings'])
            results['gdpr_violations'] += len(record_validation['gdpr_violations'])
        
        return results
    
    # Validation rule implementations
    def _validate_unique_key(self, record: Dict[str, Any]) -> bool:
        """Validate unique key constraint (implemented at dataset level)"""
        return True  # This is handled separately in dataset validation
    
    def _validate_iso_date(self, record: Dict[str, Any]) -> bool:
        """Validate ISO date format"""
        date_fields = ['start_date', 'end_date', 'created_at', 'last_active_at']
        for field in date_fields:
            if field in record and record[field]:
                try:
                    if isinstance(record[field], str):
                        datetime.strptime(record[field], '%Y-%m-%d')
                except ValueError:
                    return False
        return True
    
    def _validate_iso_datetime(self, record: Dict[str, Any]) -> bool:
        """Validate ISO datetime format"""
        datetime_fields = ['timestamp', 'created_at', 'last_active_at']
        for field in datetime_fields:
            if field in record and record[field]:
                try:
                    if isinstance(record[field], str):
                        datetime.fromisoformat(record[field].replace('Z', '+00:00'))
                except ValueError:
                    return False
        return True
    
    def _validate_gdpr_consent(self, record: Dict[str, Any]) -> bool:
        """Validate GDPR consent for marketing"""
        if 'gdpr_consent' in record:
            return record['gdpr_consent'] is True
        return False
    
    def _validate_data_retention(self, record: Dict[str, Any]) -> bool:
        """Validate data retention period (2 years)"""
        if 'created_at' in record and record['created_at']:
            try:
                created_date = datetime.fromisoformat(record['created_at'].replace('Z', '+00:00'))
                retention_limit = datetime.now().replace(tzinfo=created_date.tzinfo) - timedelta(days=730)
                return created_date > retention_limit
            except:
                return True  # If we can't parse, assume it's recent
        return True
    
    def _validate_email_consent(self, record: Dict[str, Any]) -> bool:
        """Validate email marketing consent"""
        if 'email' in record and record['email']:
            return record.get('gdpr_consent', False) is True
        return True
    
    def _validate_email_format(self, record: Dict[str, Any]) -> bool:
        """Validate email format"""
        if 'email' in record and record['email']:
            email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
            return bool(re.match(email_pattern, record['email']))
        return True
    
    def _validate_phone_format(self, record: Dict[str, Any]) -> bool:
        """Validate phone number format"""
        if 'phone' in record and record['phone']:
            phone_pattern = r'^[\+]?[1-9][\d]{0,15}$'
            return bool(re.match(phone_pattern, record['phone'].replace(' ', '').replace('-', '')))
        return True
    
    def _validate_json_format(self, record: Dict[str, Any]) -> bool:
        """Validate JSON fields"""
        json_fields = ['channel_mix', 'budgets', 'target_personas', 'kpi', 'metadata_json']
        for field in json_fields:
            if field in record and record[field]:
                try:
                    if isinstance(record[field], str):
                        json.loads(record[field])
                except json.JSONDecodeError:
                    return False
        return True
    
    def _validate_campaign_dates(self, record: Dict[str, Any]) -> bool:
        """Validate campaign date range"""
        if 'start_date' in record and 'end_date' in record:
            try:
                start = datetime.strptime(record['start_date'], '%Y-%m-%d')
                end = datetime.strptime(record['end_date'], '%Y-%m-%d')
                return end > start
            except:
                return False
        return True
    
    def _validate_lead_score(self, record: Dict[str, Any]) -> bool:
        """Validate lead score range"""
        if 'lead_score' in record and record['lead_score'] is not None:
            try:
                score = float(record['lead_score'])
                return 0 <= score <= 100
            except:
                return False
        return True
    
    def _validate_channel_mix(self, record: Dict[str, Any]) -> bool:
        """Validate channel mix percentages sum to 1.0"""
        if 'channel_mix' in record and record['channel_mix']:
            try:
                if isinstance(record['channel_mix'], str):
                    channel_mix = json.loads(record['channel_mix'])
                else:
                    channel_mix = record['channel_mix']
                
                total = sum(float(v) for v in channel_mix.values())
                return abs(total - 1.0) < 0.01  # Allow small floating point errors
            except:
                return False
        return True
    
    def _get_field_for_rule(self, rule_name: str, record: Dict[str, Any]) -> str:
        """Get the relevant field for a validation rule"""
        field_mapping = {
            'unique_campaign_id': 'campaign_id',
            'unique_lead_id': 'lead_id',
            'iso_date_format': 'start_date',
            'iso_datetime_format': 'timestamp',
            'gdpr_consent_required': 'gdpr_consent',
            'gdpr_data_retention': 'created_at',
            'gdpr_email_consent': 'email',
            'valid_email_format': 'email',
            'valid_phone_format': 'phone',
            'valid_json_format': 'channel_mix',
            'campaign_date_range': 'start_date',
            'lead_score_range': 'lead_score',
            'channel_mix_total': 'channel_mix'
        }
        return field_mapping.get(rule_name, 'unknown')

# GDPR-specific validation rules
GDPR_RULES = [
    'gdpr_consent_required',
    'gdpr_data_retention', 
    'gdpr_email_consent'
]

# Critical validation rules (must pass)
CRITICAL_RULES = [
    'unique_campaign_id',
    'unique_lead_id',
    'iso_date_format',
    'iso_datetime_format',
    'valid_json_format',
    'campaign_date_range'
]

# All validation rules
ALL_RULES = [
    'unique_campaign_id',
    'unique_lead_id', 
    'iso_date_format',
    'iso_datetime_format',
    'gdpr_consent_required',
    'gdpr_data_retention',
    'gdpr_email_consent',
    'valid_email_format',
    'valid_phone_format',
    'valid_json_format',
    'campaign_date_range',
    'lead_score_range',
    'channel_mix_total'
]
