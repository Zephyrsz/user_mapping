# Module Function Reference - Quick Guide

## Module Overview

### Core Modules

| Module | Purpose | Key Classes/Functions |
|--------|---------|---------------------|
| **config/** | Configuration management | `Settings`, `Neo4jConfig`, `ProcessingConfig` |
| **models/** | Data models | `AccountData`, `UserData`, `MergeGroup`, `MergeResult` |
| **data_ingestion/** | Data ingestion | `DataIngestionService`, `CSVDataProcessor`, `DataValidator` |
| **user_merging/** | User merging logic | `UserMergingService`, `EmailBasedMerger`, `MergeExecutor` |
| **graph_service/** | Neo4j operations | `GraphDataIngest`, `GraphQueryService` |
| **data_pipeline/** | Pipeline orchestration | `DataProcessingPipeline` |
| **api_gateway/** | API layer | `APIService` |

---

## Module Functions

### 1. Configuration Module

#### `src/config/settings.py`
- **`get_settings()`** → Returns cached Settings instance
- **`Settings`** class:
  - Loads from environment variables
  - Supports `.env` file
  - Cached with `@lru_cache()`

#### `src/config/database_config.py`
- **`Neo4jConfig`**: Neo4j connection configuration
- **`PostgreSQLConfig`**: PostgreSQL connection configuration
- **`RedisConfig`**: Redis connection configuration
- **`DatabaseConfig`**: Container for all DB configs

#### `src/config/processing_config.py`
- **`ProcessingConfig`**: Processing settings (batch size, workers, thresholds)
- **`FileConfig`**: File path configuration
- **`AggregationRule`**: Field aggregation rules
- **`AggregationRules`**: Collection of aggregation rules

---

### 2. Data Models

#### `src/models/account_data.py`
- **`AccountData`**: Account data model
  - Fields: account_id, email, financial metrics, timestamps
  - Methods: `to_dict()`, `from_dict()`

#### `src/models/user_data.py`
- **`UserData`**: Aggregated user data
- **`UserProfile`**: Complete user profile
- **`UserInsights`**: Analytics data

#### `src/models/merge_data.py`
- **`MergeGroup`**: Group of accounts to merge
  - Methods: `get_account_ids()`, `get_emails()`, `to_dict()`
- **`MergeResult`**: Merge operation result
  - Methods: `to_dict()`

#### `src/models/api_models.py`
- Request/Response models for API endpoints

---

### 3. Data Ingestion Module

#### `src/data_ingestion/ingestion_service.py`
- **`DataIngestionService`**:
  - `process_source(source_id, source_type, columns)` → List[AccountData]
  - `process_all_sources(columns)` → Dict[str, List[AccountData]]
  - `configure_csv_source(source_id, file_path, columns)` → None
  - `configure_database_source(source_id, connector, columns)` → None
  - `get_source_summary(source_id, columns)` → Dict

#### `src/data_ingestion/csv_processor.py`
- **`CSVDataProcessor`**:
  - `process_file(file_path, columns)` → List[AccountData]
  - `process_raw_data_to_csv(columns, chunk_size)` → Dict[str, str]
    - Returns: `{"account_email_mapping": path, "account_properties": path}`
  - `_transform_row_to_account(row)` → AccountData
  - `_parse_float(value)` → Optional[float]
  - `_parse_int(value)` → Optional[int]
  - `_parse_datetime(value)` → Optional[datetime]

#### `src/data_ingestion/data_validator.py`
- **`DataValidator`**:
  - `validate_account(account)` → bool
  - `validate_batch(accounts)` → Tuple[List[AccountData], List[str]]
  - `_validate_account_id(account_id)` → bool
  - `_validate_email(email)` → bool
  - `_validate_numeric_fields(account)` → bool
  - `_validate_time_relationships(account)` → bool

#### `src/data_ingestion/database_connector.py`
- **`DatabaseConnector`**:
  - `connect()` → bool
  - `disconnect()` → None
  - `fetch_accounts(query, params)` → List[AccountData]
  - `fetch_accounts_by_source(source_id, columns)` → List[AccountData]
  - `fetch_accounts_by_date_range(start, end, source_id, columns)` → List[AccountData]
  - `test_connection()` → bool
  - `get_table_info(table_name)` → Dict

---

### 4. User Merging Module

#### `src/user_merging/merging_service.py`
- **`UserMergingService`**:
  - `find_merge_candidates(accounts)` → List[MergeGroup]
  - `execute_merging(source_id, accounts)` → List[MergeResult]
  - `preview_merging(accounts)` → Dict
  - `execute_single_merge(merge_group)` → MergeResult
  - `get_merging_statistics(merge_groups)` → Dict

#### `src/user_merging/email_merger.py`
- **`EmailBasedMerger`**:
  - `find_merge_candidates(accounts)` → List[MergeGroup]
  - `_group_accounts_by_email(accounts)` → Dict[str, List[AccountData]]
  - `_calculate_confidence(accounts)` → float
  - `_calculate_time_proximity(accounts)` → float
  - `_calculate_financial_similarity(accounts)` → float
  - `_calculate_registration_similarity(accounts)` → float
  - `get_merge_statistics(merge_groups)` → Dict

#### `src/user_merging/merge_executor.py`
- **`MergeExecutor`**:
  - `execute_merge(merge_group)` → MergeResult
  - `execute_merge_batch(merge_groups)` → List[MergeResult]
  - `validate_merge_group(merge_group)` → bool
  - `_generate_user_id()` → str
  - `_create_user_data(user_id, merge_group)` → UserData
  - `_log_merge_operation(merge_group, user_id)` → None
  - `_rollback_merge(merge_id)` → None
  - `get_merge_status(merge_id)` → Optional[Dict]

---

### 5. Graph Service Module

#### `src/graph_service/graph_data_ingest.py`
- **`GraphDataIngest`**:
  - `connect()` → bool
  - `disconnect()` → None
  - `ingest_data_from_csv(mapping_file, properties_file)` → Dict
    - Returns: `{"success": bool, "accounts_created": int, "emails_created": int, "relationships_created": int}`
  - `get_ingestion_statistics()` → Dict
    - Returns: `{"account_count": int, "email_count": int, "relationship_count": int, "sample_accounts": List}`
  - `clean_all_data()` → Dict
    - Returns: `{"success": bool, "nodes_deleted": int, "relationships_deleted": int, ...}`
  - `test_connection()` → bool

#### `src/graph_service/graph_query_service.py`
- **`GraphQueryService`**: Stub implementation (to be extended)

---

### 6. Data Pipeline Module

#### `src/data_pipeline/pipeline.py`
- **`DataProcessingPipeline`**:
  - `process_data_source(source_id)` → PipelineResult
  - `process_all_sources()` → Dict[str, PipelineResult]
  - `preview_pipeline(source_id)` → Dict
  - `get_pipeline_status()` → Dict

---

### 7. API Gateway Module

#### `src/api_gateway/api_service.py`
- **`APIService`**:
  - `initialize()` → bool
  - `cleanup()` → None
  - `ingest_data(request)` → DataIngestionResponse
  - `execute_pipeline(request)` → PipelineExecutionResponse
  - `clean_data()` → DataCleaningResponse
  - `get_database_stats()` → DatabaseStatsResponse
  - `get_pipeline_status()` → PipelineStatusResponse
  - `health_check()` → HealthCheckResponse
  - `process_csv(request)` → CSVProcessingResponse
  - `validate_csv(request)` → CSVValidationResponse
  - `get_csv_info(file_path)` → CSVInfoResponse
  - `process_raw_data(request)` → RawDataProcessingResponse

#### `src/api_gateway/models.py`
- Request/Response models for all API endpoints

---

### 8. Utilities Module

#### `src/utils/data_processor.py`
- **`process_raw_data_to_csv(columns, output_dir, chunk_size)`** → Dict[str, str]
- **`get_processed_file_paths(output_dir)`** → Dict[str, str]
- **`get_data_summary(df)`** → Dict[str, Any]
- **`validate_data(df)`** → List[str]

---

## Common Workflows

### Workflow 1: Process Raw Data and Ingest

```python
# 1. Process raw CSV files
processor = CSVDataProcessor(source_id="raw_data")
output_files = processor.process_raw_data_to_csv(
    columns=['account_id', 'email', 'deposit_amount_sum', 'reg_time']
)

# 2. Initialize API service
api_service = APIService()
await api_service.initialize()

# 3. Ingest data
request = DataIngestionRequest(
    account_email_mapping_file=output_files["account_email_mapping"],
    account_properties_file=output_files["account_properties"]
)
response = await api_service.ingest_data(request)
```

### Workflow 2: Execute User Merging Pipeline

```python
# 1. Configure data source
ingestion_service = DataIngestionService()
ingestion_service.configure_csv_source(
    source_id="source_1",
    file_path="data/accounts.csv",
    columns=['account_id', 'email', 'deposit_amount_sum']
)

# 2. Initialize services
graph_manager = GraphDataIngest(neo4j_config, processing_config)
await graph_manager.connect()

merging_service = UserMergingService(
    graph_manager=graph_manager,
    confidence_threshold=0.8
)

pipeline = DataProcessingPipeline(
    ingestion_service=ingestion_service,
    merging_service=merging_service,
    graph_manager=graph_manager
)

# 3. Execute pipeline
result = await pipeline.process_data_source("source_1")
```

### Workflow 3: Preview Merging Without Committing

```python
# 1. Process source
accounts = await ingestion_service.process_source("source_1")

# 2. Preview merging
preview = await merging_service.preview_merging(accounts)
print(f"Found {preview['statistics']['total_groups']} merge groups")
print(f"Average confidence: {preview['statistics']['average_confidence']:.2f}")
```

---

## Key Data Structures

### AccountData
```python
AccountData(
    account_id: str,
    email: Optional[str],
    deposit_amount_sum: Optional[float],
    deposit_times_sum: Optional[int],
    bet_money_sum: Optional[float],
    withdraw_amount_sum: Optional[float],
    active_time: Optional[datetime],
    reg_time: Optional[datetime],
    current_money: Optional[float],
    update_time: Optional[datetime],
    source_id: str
)
```

### MergeGroup
```python
MergeGroup(
    accounts: List[AccountData],
    confidence_score: float,  # 0.0 - 1.0
    merge_criteria: str,      # e.g., "email"
    merge_id: str
)
```

### MergeResult
```python
MergeResult(
    success: bool,
    user_id: str,              # Generated if successful
    accounts_merged: int,
    merge_id: str,
    error_message: str         # If failed
)
```

### UserData
```python
UserData(
    user_id: str,
    total_deposits: float,
    total_bets: float,
    earliest_reg_time: Optional[datetime],
    latest_activity: Optional[datetime],
    account_count: int,
    email_count: int
)
```

---

## Configuration Parameters

### Processing Configuration
- `batch_size`: 1000 (default)
- `max_workers`: 4 (default)
- `retry_attempts`: 3 (default)
- `retry_delay`: 5 seconds (default)
- `merge_confidence_threshold`: 0.8 (default)

### Neo4j Configuration
- `max_connection_pool_size`: 50 (default)
- `connection_timeout`: 30 seconds (default)
- `max_transaction_retry_time`: 15 seconds (default)

### CSV Processing
- `chunk_size`: 100,000 rows (default for large files)
- Transaction batch size: 100,000 rows (Neo4j)

---

## Error Handling

### Custom Exceptions
- `GraphDatabaseError`: Neo4j operation failures
- `DatabaseConnectionError`: Database connection failures
- `PipelineError`: Pipeline execution failures
- `MergeExecutionError`: Merge operation failures

### Validation Errors
- Invalid account_id format
- Invalid email format
- Negative numeric values
- Invalid time relationships
- Missing required fields

---

## Performance Considerations

### Optimization Strategies
1. **Chunked Processing**: Large CSV files processed in chunks
2. **Batch Transactions**: Neo4j operations batched (100K rows)
3. **Connection Pooling**: Database connections pooled
4. **Async Operations**: All I/O operations are async
5. **Caching**: Settings cached with `@lru_cache()`

### Memory Management
- Default chunk size: 100,000 rows
- Configurable max memory usage
- Streaming for large files

---

## Extension Points

### Adding New Merging Strategy
1. Create new merger class (similar to `EmailBasedMerger`)
2. Implement `find_merge_candidates()` method
3. Add to `UserMergingService`

### Adding New Data Source
1. Extend `DataIngestionService`
2. Implement source-specific processing method
3. Configure via `configure_*_source()` methods

### Adding New Aggregation Rules
1. Extend `AggregationRules` class
2. Add new `AggregationRule` instances
3. Update merge executor to use new rules

---

## Testing Checklist

### Unit Tests
- [ ] Data validation
- [ ] Email merging algorithm
- [ ] Confidence score calculation
- [ ] CSV processing
- [ ] Data transformation

### Integration Tests
- [ ] End-to-end pipeline
- [ ] Database operations
- [ ] API endpoints
- [ ] Error handling

### Performance Tests
- [ ] Large file processing
- [ ] Concurrent operations
- [ ] Database query performance
- [ ] Memory usage

---

## Quick Reference

### Most Used Functions
1. `CSVDataProcessor.process_raw_data_to_csv()` - Process raw data
2. `GraphDataIngest.ingest_data_from_csv()` - Ingest to Neo4j
3. `UserMergingService.execute_merging()` - Execute merging
4. `DataProcessingPipeline.process_data_source()` - Full pipeline
5. `APIService.initialize()` - Initialize all services

### Key Configuration
- Confidence threshold: 0.8 (80%)
- Batch size: 1000
- Chunk size: 100,000 rows
- Transaction batch: 100,000 rows

---

## Notes
- All async functions should be awaited
- All file paths should be absolute or relative to project root
- CSV files should have headers
- Account IDs must be unique within a source
- Email addresses are normalized (lowercase, stripped)


