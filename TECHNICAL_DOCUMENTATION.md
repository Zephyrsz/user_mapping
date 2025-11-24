# One ID Mapping System - Technical Documentation

## Table of Contents
1. [System Overview](#system-overview)
2. [Architecture](#architecture)
3. [Module Documentation](#module-documentation)
4. [Data Flow](#data-flow)
5. [Database Schema](#database-schema)
6. [API Endpoints](#api-endpoints)
7. [Configuration](#configuration)
8. [Key Algorithms](#key-algorithms)

---

## System Overview

**One ID Mapping System** is a graph-based user identity resolution platform designed for gaming companies with multiple products. The system:

- **Ingests** account data from multiple sources (CSV files, databases)
- **Validates** and **processes** account information
- **Stores** data in Neo4j graph database with relationships
- **Merges** duplicate accounts based on email addresses and confidence scoring
- **Provides** RESTful API for data operations and queries

### Key Features
- Multi-source data ingestion (CSV, PostgreSQL)
- Graph-based data storage (Neo4j)
- Email-based user merging with confidence scoring
- Data validation and quality checks
- Batch processing for large datasets
- API gateway for external access

---

## Architecture

### High-Level Architecture

```
┌─────────────────┐
│   API Gateway   │  ← External API Interface
└────────┬─────────┘
         │
┌────────▼─────────┐
│  Data Pipeline   │  ← Orchestrates processing workflow
└────────┬─────────┘
         │
    ┌────┴────┐
    │        │
┌───▼───┐ ┌──▼──────┐
│ Data  │ │ User    │
│Ingest │ │ Merging │
└───┬───┘ └──┬──────┘
    │        │
┌───▼────────▼───┐
│  Graph Service │  ← Neo4j Database Operations
└────────────────┘
```

### Technology Stack
- **Language**: Python 3.x
- **Database**: Neo4j (graph database)
- **Optional**: PostgreSQL, Redis
- **Libraries**: 
  - `neo4j` - Neo4j driver
  - `pydantic` - Data validation
  - `pandas` - Data processing
  - `asyncpg` - PostgreSQL async driver

---

## Module Documentation

### 1. Configuration Module (`src/config/`)

#### 1.1 Settings (`settings.py`)
**Purpose**: Centralized application configuration using Pydantic settings.

**Key Classes**:
- `Settings`: Main configuration class with environment variable support

**Configuration Categories**:
- **Application**: App name, version, debug mode
- **API**: Host, port, prefix
- **Security**: Secret key, token expiration
- **Database**: Neo4j, PostgreSQL, Redis connection settings
- **Processing**: Batch size, workers, retry settings, confidence threshold
- **Logging**: Log level, format
- **Monitoring**: Metrics enablement

**Key Functions**:
- `get_settings()`: Returns cached settings instance

#### 1.2 Database Configuration (`database_config.py`)
**Purpose**: Database connection configuration classes.

**Key Classes**:
- `Neo4jConfig`: Neo4j connection parameters
  - URI, username, password
  - Connection pool size, timeout settings
- `PostgreSQLConfig`: PostgreSQL connection parameters
  - Host, port, credentials
  - Connection pool settings
- `RedisConfig`: Redis connection parameters
- `DatabaseConfig`: Container for all database configs

#### 1.3 Processing Configuration (`processing_config.py`)
**Purpose**: Data processing and aggregation rules.

**Key Classes**:
- `ProcessingConfig`: Main processing settings
  - Batch size, max workers
  - Retry attempts and delays
  - Merge confidence threshold
  - Memory limits
- `FileConfig`: File path configuration
  - Account-email mapping file path
  - Account properties file path
- `AggregationRule`: Rules for field aggregation
  - Types: sum, max, min, latest, earliest, collect
  - Categories: financial, time, count, state, identity
- `AggregationRules`: Collection of aggregation rules

---

### 2. Data Models (`src/models/`)

#### 2.1 Account Data (`account_data.py`)
**Purpose**: Represents account data from various sources.

**Key Classes**:
- `AccountData`: Core account data model
  - Fields: account_id, email, financial metrics, timestamps
  - Validation: Ensures data integrity
  - Methods: `to_dict()`, `from_dict()`

**Data Fields**:
- `account_id` (str, required): Unique account identifier
- `email` (str, optional): Email address
- `deposit_amount_sum` (float, optional): Total deposits
- `deposit_times_sum` (int, optional): Number of deposits
- `bet_money_sum` (float, optional): Total betting amount
- `withdraw_amount_sum` (float, optional): Total withdrawals
- `active_time` (datetime, optional): Last activity time
- `reg_time` (datetime, optional): Registration time
- `current_money` (float, optional): Current balance
- `update_time` (datetime, optional): Last update time
- `source_id` (str): Data source identifier

#### 2.2 User Data (`user_data.py`)
**Purpose**: Represents merged user entities.

**Key Classes**:
- `UserData`: Aggregated user data
  - Aggregated financial metrics
  - Account and email counts
  - Time ranges
- `UserProfile`: Complete user profile
  - User data + related accounts + emails
- `UserInsights`: Analytics data
  - Financial insights, activity patterns

#### 2.3 Merge Data (`merge_data.py`)
**Purpose**: Models for user merging operations.

**Key Classes**:
- `MergeGroup`: Group of accounts to be merged
  - Accounts list, confidence score
  - Merge criteria, merge ID
  - Methods: `get_account_ids()`, `get_emails()`
- `MergeResult`: Result of merge operation
  - Success status, user ID
  - Accounts merged count, error messages

#### 2.4 API Models (`api_models.py`)
**Purpose**: Request/response models for API.

**Key Classes**:
- `PipelineResult`: Pipeline execution result
- `ErrorResponse`: Standard error format
- `HealthCheckResponse`: Health check response
- Various request/response models for API operations

---

### 3. Data Ingestion Module (`src/data_ingestion/`)

#### 3.1 Ingestion Service (`ingestion_service.py`)
**Purpose**: Main service for ingesting data from various sources.

**Key Classes**:
- `DataIngestionService`: Orchestrates data ingestion

**Key Methods**:
- `process_source(source_id, source_type, columns)`: Process data from a specific source
- `process_all_sources(columns)`: Process all configured sources
- `configure_csv_source(source_id, file_path, columns)`: Configure CSV source
- `configure_database_source(source_id, connector, columns)`: Configure DB source
- `get_source_summary(source_id, columns)`: Get source statistics

**Features**:
- Supports CSV and database sources
- Column filtering
- Batch validation
- Source configuration management

#### 3.2 CSV Processor (`csv_processor.py`)
**Purpose**: Processes CSV files and converts to AccountData objects.

**Key Classes**:
- `CSVDataProcessor`: CSV file processor

**Key Methods**:
- `process_file(file_path, columns)`: Process single CSV file
- `process_raw_data_to_csv(columns, chunk_size)`: Process all raw CSV files
  - Outputs: `account_email_mapping.csv` and `account_properties.csv`
- `_transform_row_to_account(row)`: Convert CSV row to AccountData
- `_parse_float()`, `_parse_int()`, `_parse_datetime()`: Data type parsers

**Features**:
- Chunked processing for large files
- Multiple datetime format support
- Column filtering
- Project ID prefixing for account IDs

#### 3.3 Data Validator (`data_validator.py`)
**Purpose**: Validates account data for quality and consistency.

**Key Classes**:
- `DataValidator`: Data validation service

**Key Methods**:
- `validate_account(account)`: Validate individual account
- `validate_batch(accounts)`: Validate batch of accounts
- `_validate_account_id()`: Account ID format validation
- `_validate_email()`: Email format validation
- `_validate_numeric_fields()`: Numeric field range validation
- `_validate_time_relationships()`: Time logic validation

**Validation Rules**:
- Account ID: Alphanumeric with hyphens/underscores, max 100 chars
- Email: Standard email format
- Numeric fields: Non-negative, reasonable max values
- Time relationships: Logical ordering (reg_time ≤ active_time ≤ update_time)

#### 3.4 Database Connector (`database_connector.py`)
**Purpose**: Connects to relational databases and fetches account data.

**Key Classes**:
- `DatabaseConnector`: Database connection manager

**Key Methods**:
- `connect()`: Establish database connection
- `disconnect()`: Close connection
- `fetch_accounts(query, params)`: Execute custom query
- `fetch_accounts_by_source(source_id, columns)`: Fetch by source
- `fetch_accounts_by_date_range(start, end, source_id, columns)`: Fetch by date range
- `_build_select_query(columns)`: Build SELECT query with column filtering

**Features**:
- Connection pooling
- Column filtering support
- Async operations
- Table schema inspection

---

### 4. User Merging Module (`src/user_merging/`)

#### 4.1 Merging Service (`merging_service.py`)
**Purpose**: Main service for user merging operations.

**Key Classes**:
- `UserMergingService`: Orchestrates merging process

**Key Methods**:
- `find_merge_candidates(accounts)`: Find accounts to merge
- `execute_merging(source_id, accounts)`: Execute complete merging
- `preview_merging(accounts)`: Preview without committing
- `execute_single_merge(merge_group)`: Execute single merge
- `get_merging_statistics(merge_groups)`: Get merge statistics

**Workflow**:
1. Find merge candidates using email-based merger
2. Validate merge groups
3. Execute merges via merge executor
4. Calculate and return statistics

#### 4.2 Email Merger (`email_merger.py`)
**Purpose**: Identifies accounts to merge based on email addresses.

**Key Classes**:
- `EmailBasedMerger`: Email-based merging algorithm

**Key Methods**:
- `find_merge_candidates(accounts)`: Find merge groups by email
- `_group_accounts_by_email(accounts)`: Group accounts by email
- `_calculate_confidence(accounts)`: Calculate merge confidence score
- `_calculate_time_proximity(accounts)`: Time-based confidence factor
- `_calculate_financial_similarity(accounts)`: Financial pattern similarity
- `_calculate_registration_similarity(accounts)`: Registration pattern similarity
- `get_merge_statistics(merge_groups)`: Get merge statistics

**Confidence Calculation**:
- Base confidence: 1.0 (email match) - 40% weight
- Time proximity: Registration time differences - 20% weight
- Financial similarity: Deposit pattern similarity - 20% weight
- Registration similarity: Registration time patterns - 20% weight
- Threshold: Default 0.8 (configurable)

#### 4.3 Merge Executor (`merge_executor.py`)
**Purpose**: Executes merge operations in the graph database.

**Key Classes**:
- `MergeExecutor`: Executes merge operations

**Key Methods**:
- `execute_merge(merge_group)`: Execute single merge
- `execute_merge_batch(merge_groups)`: Execute batch of merges
- `validate_merge_group(merge_group)`: Validate merge group
- `_generate_user_id()`: Generate unique user ID
- `_create_user_data(user_id, merge_group)`: Create aggregated user data
- `_log_merge_operation()`: Audit logging (placeholder)
- `_rollback_merge()`: Rollback failed merge (placeholder)

**Merge Process**:
1. Generate unique user ID
2. Create aggregated user data
3. Create user node in graph
4. Link accounts to user
5. Create email nodes and relationships
6. Log operation

---

### 5. Graph Service Module (`src/graph_service/`)

#### 5.1 Graph Data Ingest (`graph_data_ingest.py`)
**Purpose**: Manages Neo4j graph database operations.

**Key Classes**:
- `GraphDataIngest`: Neo4j database manager

**Key Methods**:
- `connect()`: Establish Neo4j connection
- `disconnect()`: Close connection
- `ingest_data_from_csv(mapping_file, properties_file)`: Ingest from CSV files
  - Step 1: Create account nodes
  - Step 2: Create email nodes
  - Step 3: Set account properties
  - Step 4: Create HAS_EMAIL relationships
- `get_ingestion_statistics()`: Get database statistics
- `clean_all_data()`: Delete all nodes and relationships
- `test_connection()`: Test database connectivity

**Cypher Operations**:
- Uses `:auto LOAD CSV` for bulk loading
- Transaction batching (100,000 rows per transaction)
- MERGE operations for idempotency

#### 5.2 Graph Query Service (`graph_query_service.py`)
**Purpose**: Query operations on graph database (stub implementation).

**Key Classes**:
- `GraphQueryService`: Graph query service (placeholder)

**Note**: Currently a stub, to be implemented for advanced queries.

---

### 6. Data Pipeline Module (`src/data_pipeline/`)

#### 6.1 Pipeline (`pipeline.py`)
**Purpose**: Orchestrates the complete data processing workflow.

**Key Classes**:
- `DataProcessingPipeline`: Main pipeline orchestrator

**Key Methods**:
- `process_data_source(source_id)`: Execute pipeline for a source
  1. Ingest data from source
  2. Find merge candidates
  3. Execute merges
  4. Return results
- `process_all_sources()`: Process all configured sources
- `preview_pipeline(source_id)`: Preview without committing
- `get_pipeline_status()`: Get pipeline status and statistics

**Pipeline Flow**:
```
Source Data → Ingestion → Validation → Merge Detection → Merge Execution → Graph Storage
```

---

### 7. API Gateway Module (`src/api_gateway/`)

#### 7.1 API Service (`api_service.py`)
**Purpose**: Main API service that orchestrates all operations.

**Key Classes**:
- `APIService`: Main API orchestrator

**Key Methods**:
- `initialize()`: Initialize all services and connections
- `cleanup()`: Clean up resources
- `ingest_data(request)`: Ingest data from CSV files
- `execute_pipeline(request)`: Execute data processing pipeline
- `clean_data()`: Clean all data from database
- `get_database_stats()`: Get database statistics
- `get_pipeline_status()`: Get pipeline status
- `health_check()`: Perform health check
- `process_csv(request)`: Process single CSV file
- `validate_csv(request)`: Validate CSV file
- `get_csv_info(file_path)`: Get CSV file information
- `process_raw_data(request)`: Process all raw data files

**Initialization Flow**:
1. Load settings
2. Create Neo4j configuration
3. Create processing configuration
4. Initialize graph manager and connect
5. Initialize ingestion service
6. Initialize merging service
7. Initialize pipeline

#### 7.2 API Models (`models.py`)
**Purpose**: Request/response models for API endpoints.

**Key Models**:
- `DataIngestionRequest/Response`: Data ingestion operations
- `PipelineExecutionRequest/Response`: Pipeline execution
- `DataCleaningResponse`: Data cleaning results
- `DatabaseStatsResponse`: Database statistics
- `PipelineStatusResponse`: Pipeline status
- `HealthCheckResponse`: Health check
- `CSVProcessingRequest/Response`: CSV processing
- `CSVValidationRequest/Response`: CSV validation
- `CSVInfoResponse`: CSV file information
- `RawDataProcessingRequest/Response`: Raw data processing

---

### 8. Utilities Module (`src/utils/`)

#### 8.1 Data Processor (`data_processor.py`)
**Purpose**: Utility functions for data processing.

**Key Functions**:
- `process_raw_data_to_csv(columns, output_dir, chunk_size)`: Process raw CSV files
- `get_processed_file_paths(output_dir)`: Get processed file paths
- `get_data_summary(df)`: Generate data summary statistics
- `validate_data(df)`: Validate DataFrame

---

## Data Flow

### 1. Data Ingestion Flow

```
Raw CSV Files (raw_data/)
    ↓
CSV Processor
    ↓
AccountData Objects
    ↓
Data Validator
    ↓
Validated AccountData
    ↓
Graph Data Ingest
    ↓
Neo4j Database
```

### 2. User Merging Flow

```
AccountData List
    ↓
Email-Based Merger
    ↓
Merge Groups (with confidence scores)
    ↓
Merge Executor
    ↓
User Nodes + Relationships
    ↓
Neo4j Database
```

### 3. Complete Pipeline Flow

```
1. Configure Data Sources
    ↓
2. Ingest Data
    ↓
3. Validate Data
    ↓
4. Find Merge Candidates
    ↓
5. Calculate Confidence Scores
    ↓
6. Execute Merges (if confidence ≥ threshold)
    ↓
7. Store in Graph Database
    ↓
8. Return Results
```

---

## Database Schema

### Neo4j Graph Schema

#### Node Types

1. **Account Node** (`:account`)
   - Properties:
     - `account_id` (string, unique)
     - `reg_time` (datetime)
     - `deposit_amount_sum` (float)
     - Other account properties

2. **Email Node** (`:email`)
   - Properties:
     - `email` (string, unique)

3. **User Node** (`:user`)
   - Properties:
     - `user_id` (string, unique)
     - `total_deposits` (float)
     - `total_bets` (float)
     - `earliest_reg_time` (datetime)
     - `latest_activity` (datetime)
     - `account_count` (int)
     - `email_count` (int)

#### Relationship Types

1. **HAS_EMAIL** (`(account)-[:HAS_EMAIL]->(email)`)
   - Links accounts to their email addresses

2. **BELONGS_TO** (`(account)-[:BELONGS_TO]->(user)`)
   - Links accounts to merged user entities

### Example Graph Structure

```
(account:account {account_id: "123"})
    -[:HAS_EMAIL]->
(email:email {email: "user@example.com"})
    <-[:HAS_EMAIL]-
(account:account {account_id: "456"})
    |
    v
(user:user {user_id: "user_abc123"})
```

---

## API Endpoints

### Data Ingestion
- **POST** `/api/v1/ingest`: Ingest data from CSV files
- **POST** `/api/v1/ingest/clean`: Clean data before ingestion

### Pipeline Operations
- **POST** `/api/v1/pipeline/execute`: Execute data processing pipeline
- **POST** `/api/v1/pipeline/preview`: Preview pipeline without committing
- **GET** `/api/v1/pipeline/status`: Get pipeline status

### CSV Operations
- **POST** `/api/v1/csv/process`: Process single CSV file
- **POST** `/api/v1/csv/validate`: Validate CSV file
- **GET** `/api/v1/csv/info`: Get CSV file information
- **POST** `/api/v1/csv/raw-data`: Process all raw data files

### Database Operations
- **GET** `/api/v1/database/stats`: Get database statistics
- **POST** `/api/v1/database/clean`: Clean all data

### System
- **GET** `/api/v1/health`: Health check

---

## Configuration

### Environment Variables

```bash
# Application
DEBUG=false
API_HOST=0.0.0.0
API_PORT=8000
API_PREFIX=/api/v1

# Security
SECRET_KEY=your-secret-key
ACCESS_TOKEN_EXPIRE_MINUTES=30

# Neo4j
NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=your-password

# PostgreSQL (optional)
POSTGRESQL_HOST=localhost
POSTGRESQL_PORT=5432
POSTGRESQL_USERNAME=user
POSTGRESQL_PASSWORD=password
POSTGRESQL_DATABASE=dbname

# Redis (optional)
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_PASSWORD=
REDIS_DATABASE=0

# Processing
BATCH_SIZE=1000
MAX_WORKERS=4
RETRY_ATTEMPTS=3
RETRY_DELAY=5
MERGE_CONFIDENCE_THRESHOLD=0.8

# Logging
LOG_LEVEL=INFO
LOG_FORMAT=json

# Monitoring
ENABLE_METRICS=true
METRICS_PORT=9090
```

### Configuration Files

- `neo4j_db.cfg`: Neo4j connection configuration
- `.env`: Environment variables (optional)

---

## Key Algorithms

### 1. Email-Based Merging Algorithm

**Purpose**: Identify accounts belonging to the same user based on email addresses.

**Steps**:
1. Normalize emails (lowercase, strip whitespace)
2. Group accounts by email address
3. For each email group with 2+ accounts:
   - Calculate confidence score
   - If confidence ≥ threshold, create merge group

**Confidence Score Calculation**:
```
confidence = (
    base_confidence * 0.4 +           # Email match (always 1.0)
    time_confidence * 0.2 +            # Registration time proximity
    financial_confidence * 0.2 +      # Deposit pattern similarity
    registration_confidence * 0.2      # Registration time pattern
)
```

**Time Proximity Scoring**:
- ≤ 30 days: 1.0
- ≤ 90 days: 0.8
- ≤ 180 days: 0.6
- > 180 days: 0.3

**Financial Similarity Scoring**:
- Based on coefficient of variation (CV) of deposit amounts
- CV ≤ 0.5: 1.0 (very similar)
- CV ≤ 1.0: 0.8
- CV ≤ 2.0: 0.6
- CV > 2.0: 0.3

### 2. Data Aggregation Rules

When merging accounts into a user, fields are aggregated:

- **Financial fields**: Sum (deposit_amount_sum, bet_money_sum, etc.)
- **Count fields**: Sum (deposit_times_sum)
- **Time fields**: 
  - `reg_time`: Min (earliest registration)
  - `active_time`: Max (latest activity)
  - `update_time`: Max (latest update)
- **State fields**: Latest (current_money)
- **Identity fields**: Collect (email - all unique emails)

### 3. Batch Processing

**Chunked CSV Processing**:
- Processes large CSV files in chunks (default: 100,000 rows)
- Reduces memory usage
- Enables progress tracking

**Transaction Batching**:
- Neo4j operations batched in transactions (100,000 rows)
- Improves performance
- Reduces transaction overhead

---

## File Structure

```
user_mapping/
├── data_pipeline/          # Data pipeline scripts
│   ├── fetch_email.py
│   ├── fetch_machine_list.py
│   ├── fetch_presto_data.py
│   ├── process_data.py
│   └── raw_data/          # Raw CSV files
├── src/
│   ├── api_gateway/       # API service layer
│   ├── config/            # Configuration
│   ├── data_ingestion/    # Data ingestion services
│   ├── data_pipeline/     # Pipeline orchestration
│   ├── graph_service/     # Neo4j operations
│   ├── models/            # Data models
│   ├── user_merging/      # User merging logic
│   └── utils/             # Utility functions
├── neo4j_db.cfg           # Neo4j configuration
└── requirement.txt        # Dependencies
```

---

## Dependencies

Key Python packages (from code analysis):
- `neo4j` - Neo4j database driver
- `pydantic` / `pydantic-settings` - Data validation and settings
- `pandas` - Data processing
- `asyncpg` - PostgreSQL async driver
- `aiomysql` - MySQL async driver (optional)

---

## Usage Examples

### 1. Initialize and Ingest Data

```python
from src.api_gateway.api_service import APIService
from src.api_gateway.models import DataIngestionRequest

# Initialize service
api_service = APIService()
await api_service.initialize()

# Ingest data
request = DataIngestionRequest(
    account_email_mapping_file="processed_data/account_email_mapping.csv",
    account_properties_file="processed_data/account_properties.csv",
    clean_before_ingestion=False
)
response = await api_service.ingest_data(request)
```

### 2. Execute Pipeline

```python
from src.api_gateway.models import PipelineExecutionRequest

request = PipelineExecutionRequest(
    source_id="source_1",
    enable_merging=True,
    preview_only=False
)
response = await api_service.execute_pipeline(request)
```

### 3. Process Raw Data

```python
from src.data_ingestion.csv_processor import CSVDataProcessor

processor = CSVDataProcessor(source_id="raw_data")
output_files = processor.process_raw_data_to_csv(
    columns=['account_id', 'email', 'deposit_amount_sum', 'reg_time'],
    chunk_size=100_000
)
```

---

## Notes for New Project

### Key Design Patterns
1. **Service Layer Pattern**: Clear separation between API, business logic, and data access
2. **Repository Pattern**: Database operations abstracted in graph service
3. **Factory Pattern**: Configuration objects created from settings
4. **Strategy Pattern**: Different merging strategies (email-based, extensible)

### Best Practices
1. **Async/Await**: All I/O operations are async
2. **Error Handling**: Custom exceptions for different error types
3. **Validation**: Data validated at multiple layers
4. **Logging**: Comprehensive logging throughout
5. **Configuration**: Environment-based configuration with defaults

### Extension Points
1. **Additional Merging Strategies**: Beyond email-based (e.g., device ID, phone number)
2. **Additional Data Sources**: Extend ingestion service for new sources
3. **Advanced Queries**: Implement graph query service for complex queries
4. **Audit Logging**: Implement audit logging in merge executor
5. **Rollback Mechanism**: Implement rollback in merge executor

---

## Conclusion

This system provides a robust foundation for user identity resolution with:
- Flexible data ingestion
- Graph-based storage
- Intelligent merging algorithms
- Comprehensive API
- Extensible architecture

The modular design allows for easy extension and customization for specific use cases.


