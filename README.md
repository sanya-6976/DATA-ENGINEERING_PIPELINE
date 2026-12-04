
# Data Engineering Platform

A Python-based data engineering project that implements a reliable ETL (Extract, Transform, Load) pipeline to ingest customer data from CSV files, validate data quality, handle rejected records, and load valid records into PostgreSQL.

The project demonstrates practical data engineering concepts, including modular pipeline development, schema validation, database transactions, retry handling, structured logging, monitoring, and centralized environment configuration.

---

## Table of Contents

- [Project Overview](#project-overview)
- [Project Objectives](#project-objectives)
- [Architecture](#architecture)
- [Technology Stack](#technology-stack)
- [Project Structure](#project-structure)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Environment Configuration](#environment-configuration)
- [PostgreSQL Setup](#postgresql-setup)
- [Database Schema](#database-schema)
- [Running the ETL Pipeline](#running-the-etl-pipeline)
- [Monitoring and Logging](#monitoring-and-logging)
- [Testing](#testing)
- [Database Verification](#database-verification)
- [Important Design Decisions](#important-design-decisions)
- [Future Improvements](#future-improvements)
- [License](#license)

---

## Project Overview

This project processes customer information stored in CSV files and loads valid records into a PostgreSQL database.

The pipeline follows a modular architecture in which extraction, schema validation, record validation, rejected-record handling, database loading, and monitoring are maintained as separate components.

It is designed to demonstrate how a maintainable data ingestion system can handle invalid records, database conflicts, transaction failures, and operational monitoring.

## Project Objectives

- Extract customer records from CSV files.
- Validate incoming CSV schemas.
- Perform record-level data validation.
- Identify invalid records.
- Handle duplicate customer IDs safely.
- Store rejected records separately.
- Load valid records into PostgreSQL.
- Implement database transaction management.
- Implement retry handling for database operations.
- Track pipeline execution using unique run IDs.
- Maintain structured application logs.
- Monitor pipeline performance and data quality.
- Support centralized configuration.
- Separate development and production environments.
- Validate functionality through automated tests.

---

## Architecture

The pipeline follows this general workflow:

```text
                CSV Input
                    |
                    v
             Schema Validation
                    |
                    v
              Data Extraction
                    |
                    v
             Record Validation
                    |
              +-----+-----+
              |           |
              v           v
         Valid Records  Rejected Records
              |           |
              v           v
          PostgreSQL   Rejected CSV
              |
              v
       Pipeline Monitoring
              |
              v
       Execution Summary
```

### Pipeline Stages

1. **Extraction:** Reads customer data from CSV files.
2. **Schema validation:** Checks whether the incoming CSV contains the expected columns.
3. **Record validation:** Checks individual customer records for invalid values.
4. **Rejected-record handling:** Saves invalid records separately for inspection.
5. **Database loading:** Inserts valid records into PostgreSQL.
6. **Transaction management:** Protects database writes against partial failures.
7. **Retry handling:** Handles eligible database operation failures.
8. **Monitoring:** Tracks execution metrics and data-quality indicators.
9. **Logging:** Records pipeline events and execution details.

---

## Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.13 | ETL development |
| PostgreSQL 17 | Relational database |
| SQLAlchemy | Database connectivity and transactions |
| Psycopg 3 | PostgreSQL database driver |
| Docker Desktop | Local container environment |
| Docker Compose | PostgreSQL container management |
| Python CSV module | CSV ingestion and processing |
| python-dotenv | Environment configuration |
| Pytest | Automated testing |
| Git and GitHub | Version control |

---

## Project Structure

```text
data-engineering-platform/
|
|-- data/
|   |-- raw/
|   |   |-- customers_test.csv
|   |
|   |-- rejected/
|       |-- rejected_customers.csv
|
|-- docker/
|   |-- postgres/
|       |-- init/
|
|-- logs/
|   |-- etl_pipeline.log
|   |-- etl_pipeline.jsonl
|
|-- src/
|   |
|   |-- database/
|   |   |-- connection.py
|   |   |-- create_customers.py
|   |   |-- create_tables.py
|   |   |-- insert_customers.py
|   |   |-- read_customers.py
|   |   |-- test_connection.py
|   |   |-- test_reusable_connection.py
|   |   |-- transaction_rollback.py
|   |   |-- update_customer.py
|   |   |-- verify_customers.py
|   |
|   |-- ingestion/
|   |   |-- extract_csv.py
|   |   |-- load_customers.py
|   |   |-- logger_config.py
|   |   |-- monitoring.py
|   |   |-- retry.py
|   |   |-- save_rejected.py
|   |   |-- schema_validator.py
|   |   |-- validate_customers.py
|   |   |-- test_*.py
|   |
|   |-- config.py
|   |-- test_config.py
|
|-- .env.example
|-- .env.development.example
|-- .env.production.example
|-- .gitignore
|-- compose.yaml
|-- requirements.txt
|-- requirements-dev.txt
|-- README.md
```

Generated files, temporary files, and test artifacts may vary depending on pipeline execution.

---

## Prerequisites

Install the following software:

- Python 3.13
- Docker Desktop
- Git
- Visual Studio Code (recommended)

Verify the installations:

```powershell
python --version
docker --version
docker compose version
git --version
```

Ensure Docker Desktop is running before starting PostgreSQL.

---

## Installation

### 1. Clone the Repository

```powershell
git clone https://github.com/sanya-6976/DATA-ENGINEERING_PIPELINE.git
cd DATA-ENGINEERING_PIPELINE
```

### 2. Create a Virtual Environment

```powershell
python -m venv .venv
```

### 3. Activate the Virtual Environment

```powershell
.\.venv\Scripts\Activate.ps1
```

### 4. Install Dependencies

Install the project dependencies:

```powershell
python -m pip install -r requirements-dev.txt
```

The development requirements include the runtime dependencies and testing tools.

---

## Environment Configuration

The project supports separate development and production configurations.

Environment files are excluded from version control to prevent accidental exposure of credentials.

### 1. Development Configuration

Create the development environment file:

```powershell
Copy-Item .env.development.example .env.development
```

Configure the required database connection values in `.env.development`.

### 2. Docker Compose Configuration

Docker Compose uses the root `.env` file through `compose.yaml`.

Create it using the supplied template:

```powershell
Copy-Item .env.example .env
```

Configure the PostgreSQL container credentials in the root `.env` file.

The application configuration and Docker Compose configuration are separate. Ensure their database connection settings are consistent.

### 3. Environment Selection

Select the development environment before starting the Python application:

```powershell
$env:APP_ENV = "development"
```

For production configuration:

```powershell
Copy-Item .env.production.example .env.production
$env:APP_ENV = "production"
```

Configure actual production values in `.env.production` before launching the application.

Remove the environment override when finished:

```powershell
Remove-Item Env:APP_ENV -ErrorAction SilentlyContinue
```

### Configuration Notes

- The application defaults to development when `APP_ENV` is not explicitly provided.
- Environment selection is performed before loading the selected environment file.
- Production configuration must use actual deployment values rather than template placeholders.
- Never commit `.env`, `.env.development`, `.env.production`, or real database credentials.
- Never publish secrets in logs, screenshots, or documentation.

---

## PostgreSQL Setup

PostgreSQL runs locally inside a Docker container.

### 1. Start PostgreSQL

Make sure Docker Desktop is running, then execute:

```powershell
docker compose up -d
```

### 2. Verify the Container

```powershell
docker ps
```

The PostgreSQL container is named:

```text
de_postgres
```

### 3. Verify Database Readiness

```powershell
docker exec -it de_postgres pg_isready
```

### 4. Initialize the Customer Table

After PostgreSQL is ready, execute:

```powershell
python -m src.database.create_customers
```

This script creates the `customers` table if it does not already exist.

Verify the table structure:

```powershell
docker exec -it de_postgres psql -U de_user -d engineering_db -c "\d customers"
```

**Important:** The initialization script uses `CREATE TABLE IF NOT EXISTS`. It does not modify an existing table or add missing columns. Existing schema changes require an appropriate migration or schema update.

The PostgreSQL database uses a persistent Docker volume named `postgres_data`.

The database port is bound to localhost by default.

---

## Database Schema

The current `public.customers` table contains five columns.

| Column | Data Type | Constraint |
|---|---|---|
| customer_id | INTEGER | Primary Key |
| customer_name | VARCHAR(100) | NOT NULL |
| city | VARCHAR(100) | Nullable |
| signup_source | VARCHAR(50) | Nullable |
| email | VARCHAR(255) | Nullable |

### Email Field

The `email` field is optional.

Incoming CSV files can contain the four core fields without an email column or include the optional email field.

When email is absent or blank, the application supports a `NULL` value.

The database schema must support all five fields used by the current ETL loader.

---

## Running the ETL Pipeline

Run the pipeline from the project root directory:

```powershell
python -m src.ingestion.load_customers
```

The pipeline performs the following operations:

1. Validates the incoming CSV schema.
2. Extracts customer records.
3. Validates individual records.
4. Separates valid and rejected records.
5. Saves rejected records to a CSV file.
6. Loads valid records into PostgreSQL.
7. Handles database conflicts.
8. Applies retry handling where appropriate.
9. Calculates execution metrics.
10. Monitors pipeline health and data quality.
11. Generates an execution summary.

### Input Data

Raw CSV files are stored in:

```text
data/raw/
```

### Rejected Records

Invalid records are stored in:

```text
data/rejected/rejected_customers.csv
```

### Logging Output

The pipeline maintains:

```text
logs/etl_pipeline.log
logs/etl_pipeline.jsonl
```

The log files contain execution details and structured pipeline events.

### Duplicate Handling

The database loader uses:

```sql
ON CONFLICT (customer_id) DO NOTHING
```

This prevents duplicate customer IDs from being inserted into the database.

A repeated pipeline execution may therefore report zero newly inserted records if the valid customer IDs already exist.

---

## Monitoring and Logging

The project includes pipeline monitoring and structured logging.

The pipeline tracks:

- Unique ETL run IDs.
- Pipeline start and end timestamps.
- Execution status.
- Number of extracted records.
- Number of valid records.
- Number of rejected records.
- Database loading results.
- Retry attempts.
- Failure stages and classifications.
- Execution duration.
- Rejection rates.
- Data-quality metrics.

### Pipeline Status vs Data Quality

A successful ETL execution does not necessarily mean that every data-quality check passed.

For example, the pipeline can complete successfully while monitoring reports a high rejection rate.

These statuses represent different things:

- **Pipeline SUCCESS:** The pipeline completed its execution without an unhandled failure.
- **Monitoring ERROR:** A data-quality threshold or monitoring condition was exceeded.

This distinction helps separate operational execution health from the quality of incoming data.

---

## Testing

The project uses Pytest for automated testing.

Run the complete test suite:

```powershell
python -m pytest -v
```

### Run Ingestion Tests

```powershell
python -m pytest .\src\ingestion -v
```

### Run Configuration Tests

```powershell
python -m pytest .\src\test_config.py -v
```

### Run the Transaction Rollback Test

```powershell
python -m pytest .\src\ingestion\test_load_customers.py::test_database_transaction_rolls_back_after_integrity_error -v
```

Tests cover areas such as:

- Configuration validation.
- CSV schema validation.
- Record validation.
- Rejected-record handling.
- Database loading.
- Transaction rollback.
- Retry handling.
- Monitoring.
- Exception classification.

---

## Database Verification

### Connect to PostgreSQL

```powershell
docker exec -it de_postgres psql -U de_user -d engineering_db
```

### Inspect the Customer Table

```sql
\d customers
```

### View Customer Records

```sql
SELECT * FROM customers ORDER BY customer_id;
```

### Count Customer Records

```sql
SELECT COUNT(*) AS total_customers FROM customers;
```

### Exit PostgreSQL

```sql
\q
```

---

## Important Design Decisions

The project follows several practical data engineering principles:

- Centralized configuration using `src/config.py`.
- Reusable SQLAlchemy engine creation.
- Parameterized SQL statements.
- Transaction-based database writes.
- Safe duplicate handling using `ON CONFLICT DO NOTHING`.
- Optional email field support.
- Separate storage for rejected records.
- Structured JSON logging.
- Retry handling for database operations.
- Unique pipeline execution identifiers.
- Environment-specific configuration.
- Monitoring of pipeline execution and data quality.
- Automated testing using Pytest.

---

## Future Improvements

Potential areas for future development include:

- Database schema migration management.
- Automated pipeline scheduling.
- Incremental data ingestion.
- Advanced data-quality reporting.
- Pipeline orchestration.
- Improved observability and alerting.
- Dashboard-based monitoring.
- CI/CD automation.
- Cloud deployment.
- Additional source integrations.

These are planned improvements and are not represented as currently implemented features.

---

## License

No license has currently been specified for this project.

Add an appropriate open-source license before distributing the project publicly.

---

**Built as a practical Data Engineering learning project, demonstrating ETL development, PostgreSQL integration, data quality validation, and reliable pipeline operations.**
