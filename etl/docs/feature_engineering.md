# Feature Engineering & Data Quality System

## Overview

The Purple Merit ETL system includes a comprehensive feature engineering and data quality validation system that handles both batch and streaming processing with GDPR compliance and data validation.

## 🏗️ Architecture

### Components

1. **Data Quality Validator** (`config/validation_rules.py`)
   - Validation rules engine
   - GDPR compliance checking
   - Data type and format validation
   - Business logic validation

2. **Feature Engine** (`features/feature_engine.py`)
   - Feature computation pipelines
   - Text processing (TF-IDF, embeddings)
   - Statistical feature generation
   - Feature storage and retrieval

3. **Feature Processor** (`processors/feature_processor.py`)
   - Batch and streaming processing
   - GDPR filtering
   - Validation integration
   - Error handling and reporting

4. **Main Script** (`process_features.py`)
   - Command-line interface
   - Batch and streaming modes
   - Data quality validation
   - Statistics and monitoring

## 🔍 Data Quality Validation

### Validation Rules

#### Critical Rules (Must Pass)
- **Unique Key Validation**: Ensures campaign_id and lead_id are unique
- **ISO Date Format**: Validates date fields are in YYYY-MM-DD format
- **ISO DateTime Format**: Validates timestamp fields are in ISO format
- **JSON Format**: Ensures JSON fields are valid JSON
- **Campaign Date Range**: End date must be after start date

#### GDPR Compliance Rules
- **GDPR Consent Required**: Marketing outreach requires explicit consent
- **Data Retention**: Personal data must not exceed 2-year retention period
- **Email Consent**: Email marketing requires explicit consent

#### Data Quality Rules
- **Email Format**: Validates email address format
- **Phone Format**: Validates phone number format
- **Lead Score Range**: Score must be between 0-100
- **Channel Mix Total**: Percentages must sum to 1.0

### Usage Examples

```bash
# Validate data quality for all datasets
python process_features.py validate --data-dir data/sample

# Validate with specific rules
python process_features.py validate --data-dir data/sample --rules gdpr_consent_required iso_date_format

# Validate with custom log level
python process_features.py validate --data-dir data/sample --log-level DEBUG
```

## 🚀 Feature Engineering

### Feature Types

#### 1. Interaction Aggregates
- `num_emails_sent`: Total emails sent to lead
- `num_emails_opened`: Total emails opened
- `num_clicks`: Total clicks on emails/ads
- `num_form_submissions`: Total form submissions
- `num_chat_interactions`: Total chat interactions
- `email_open_rate`: Email open rate (opens/sent)
- `click_rate`: Click rate (clicks/sent)
- `last_interaction_days_ago`: Days since last interaction
- `first_interaction_days_ago`: Days since first interaction
- `preferred_channel`: Most used channel
- `channel_diversity`: Number of different channels used
- `campaigns_engaged`: Number of campaigns engaged with
- `primary_campaign`: Most engaged campaign

#### 2. RFM (Recency, Frequency, Monetary)
- `days_since_last_conversion`: Days since last conversion
- `total_conversions`: Total number of conversions
- `conversion_frequency`: Conversions per day
- `total_conversion_value`: Total value of conversions
- `avg_conversion_value`: Average conversion value
- `max_conversion_value`: Maximum conversion value
- `total_campaign_spend`: Total campaign spending
- `avg_daily_spend`: Average daily spend
- `roi`: Return on investment

#### 3. Channel Preference
- `most_used_channel`: Channel with most interactions
- `channel_usage_count`: Number of channels used
- `most_effective_channel`: Channel with highest click rate
- `stated_preferred_channel`: Channel preference from lead data
- `channel_preference_match`: Whether stated and actual preferences match

#### 4. Campaign Context (One-hot Encoded)
- `campaign_objective_*`: One-hot encoded campaign objectives
- `channel_mix_*`: Channel mix percentages
- `kpi_*`: Key performance indicators

#### 5. A/B Testing Features
- `variants_exposed`: Number of A/B variants exposed to
- `primary_variant`: Most used variant
- `variant_ctr`: Click-through rate per variant
- `conversion_lift`: Conversion lift from A/B testing

#### 6. Text Features
- `embedding_*`: Sentence embeddings (384 dimensions)
- `text_length`: Total text length
- `word_count`: Number of words
- `avg_word_length`: Average word length

### Feature Computation

#### Batch Processing
```bash
# Process all leads in batch mode
python process_features.py batch --data-dir data/sample --output-dir results

# Process with specific feature store
python process_features.py batch --data-dir data/sample --feature-store redis

# Process without validation (for testing)
python process_features.py batch --data-dir data/sample --disable-validation --disable-gdpr
```

#### Streaming Processing
```bash
# Process single lead with new interaction
python process_features.py stream \
  --lead-id LEAD001 \
  --interaction-data '{"event_type": "click", "channel": "email", "campaign_id": "CAMP001"}'

# Process with custom feature store
python process_features.py stream \
  --lead-id LEAD001 \
  --interaction-data '{"event_type": "email_open"}' \
  --feature-store postgres
```

## 🔒 GDPR Compliance

### Consent Checking
The system automatically checks GDPR consent before processing features:

1. **Marketing Consent**: Required for email marketing features
2. **Data Retention**: Enforces 2-year retention period
3. **Consent Types**: Tracks different types of consent
4. **Filtering**: Automatically filters leads without consent

### GDPR Features
- `gdpr_consent`: Boolean consent flag
- `gdpr_consent_date`: When consent was given
- `gdpr_consent_type`: Type of consent (marketing, analytics, etc.)

## 💾 Feature Storage

### Storage Options

#### 1. Local Storage (Default)
- Features stored as pickle files
- Directory: `./feature_store/`
- Files: `features_{lead_id}.pkl`

#### 2. Redis Storage
- Features stored as JSON with TTL
- Key format: `features:{lead_id}`
- Default TTL: 24 hours

#### 3. PostgreSQL Storage
- Features stored in `lead_features` table
- JSON column for feature data
- Automatic upsert on conflicts

### Feature Retrieval
```python
from processors.feature_processor import FeatureProcessor

# Initialize processor
processor = FeatureProcessor(feature_store_type='local')

# Get features for a lead
features = processor.get_lead_features('LEAD001')

# Get processing statistics
stats = processor.get_feature_statistics()
```

## 📊 Monitoring & Statistics

### Feature Statistics
```bash
# Get feature processing statistics
python process_features.py stats --feature-store local

# Output includes:
# - Cache sizes
# - Feature store type
# - Validation status
# - GDPR filtering status
```

### Batch Processing Results
Batch processing generates detailed reports:
- Processing time
- Success/failure counts
- GDPR filtering counts
- Validation error details
- Error logs

## 🔧 Configuration

### Environment Variables
```env
# Feature Store Configuration
FEATURE_STORE_TYPE=local  # local, redis, postgres
FEATURE_STORE_PATH=./feature_store

# Validation Configuration
ENABLE_DATA_VALIDATION=true
ENABLE_GDPR_FILTERING=true

# Processing Configuration
BATCH_SIZE=1000
LOG_LEVEL=INFO
```

### Validation Rule Configuration
```python
# Custom validation rules
from config.validation_rules import DataQualityValidator

validator = DataQualityValidator()

# Add custom rule
validator.add_rule(
    name="custom_rule",
    description="Custom validation rule",
    severity=ValidationSeverity.ERROR,
    validator=my_validator_function,
    error_message="Custom error message",
    gdpr_related=False
)
```

## 🧪 Testing

### Unit Tests
```bash
# Run feature engineering tests
pytest tests/test_feature_engine.py

# Run validation tests
pytest tests/test_validation_rules.py

# Run processor tests
pytest tests/test_feature_processor.py
```

### Integration Tests
```bash
# Test batch processing
python process_features.py batch --data-dir tests/test_data --output-dir test_results

# Test streaming processing
python process_features.py stream --lead-id TEST001 --interaction-data '{"test": true}'

# Test validation
python process_features.py validate --data-dir tests/test_data
```

## 📈 Performance Considerations

### Optimization Tips
1. **Batch Processing**: Use batch mode for large datasets
2. **Caching**: Enable feature caching for frequently accessed leads
3. **Validation**: Disable validation for testing/development
4. **GDPR Filtering**: Disable GDPR filtering for non-EU data
5. **Feature Store**: Use Redis for high-frequency access

### Memory Management
- Features are cached in memory for streaming processing
- Large datasets are processed in chunks
- Feature storage uses efficient serialization
- Automatic cache cleanup for old features

## 🚨 Error Handling

### Common Errors
1. **Validation Errors**: Data quality issues
2. **GDPR Violations**: Missing consent
3. **Database Errors**: Connection issues
4. **Feature Computation Errors**: Missing data or invalid formats

### Error Recovery
- Failed leads are logged with detailed error messages
- Batch processing continues despite individual failures
- Streaming processing retries on transient errors
- Validation errors are categorized by severity

## 📚 API Reference

### FeatureProcessor Class
```python
class FeatureProcessor:
    def __init__(self, feature_store_type='local', 
                 enable_validation=True, enable_gdpr_filtering=True)
    
    def process_batch_features(self, data_directory, output_directory=None)
    async def process_streaming_features(self, lead_id, interaction_data)
    def get_lead_features(self, lead_id)
    def get_feature_statistics(self)
    def clear_cache(self)
```

### FeatureEngine Class
```python
class FeatureEngine:
    def compute_interaction_features(self, interactions_df, lead_id=None)
    def compute_rfm_features(self, conversions_df, campaign_daily_df, lead_id=None)
    def compute_channel_preference_features(self, interactions_df, leads_df, lead_id=None)
    def compute_campaign_context_features(self, campaigns_df, lead_id=None)
    def compute_ab_variant_features(self, ab_variants_df, interactions_df, lead_id=None)
    def compute_text_features(self, text_data, feature_type='tfidf')
    def compute_all_features(self, lead_id, **datasets)
    def store_features(self, features, feature_store_type='local')
    def get_features(self, lead_id, feature_store_type='local')
```

### DataQualityValidator Class
```python
class DataQualityValidator:
    def validate_record(self, record, rules_to_apply=None)
    def validate_dataset(self, data, rules_to_apply=None)
    def add_rule(self, name, description, severity, validator, error_message, gdpr_related=False)
```

## 🔄 Integration with ETL Pipeline

### Stream Processor Integration
The feature processor integrates with the main ETL stream processor:

```python
# In stream_processor.py
from processors.feature_processor import FeatureProcessor

class StreamProcessor:
    def __init__(self):
        self.feature_processor = FeatureProcessor()
    
    async def _process_interaction(self, interaction_data):
        # Process interaction data
        # ...
        
        # Update features for the lead
        lead_id = interaction_data['lead_id']
        await self.feature_processor.process_streaming_features(lead_id, interaction_data)
```

### Batch Integration
```python
# In main_etl.py
from processors.feature_processor import FeatureProcessor

def run_seed_ingestion(data_dir, batch_size=1000):
    # Process data ingestion
    # ...
    
    # Process features
    feature_processor = FeatureProcessor()
    feature_results = feature_processor.process_batch_features(data_dir, 'results/features')
```

## 🎯 Best Practices

1. **Data Quality First**: Always validate data before feature computation
2. **GDPR Compliance**: Respect consent and data retention policies
3. **Performance Monitoring**: Track processing times and error rates
4. **Feature Versioning**: Include feature version in stored features
5. **Error Handling**: Implement comprehensive error handling and logging
6. **Testing**: Test with realistic data scenarios
7. **Documentation**: Document custom validation rules and features
8. **Monitoring**: Set up alerts for validation failures and GDPR violations
