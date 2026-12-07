
Data Engineering Platform
A Python-based data engineering project that implements a reliable ETL
(Extract, Transform, Load) pipeline to ingest customer data from CSV
files, validate data quality, handle rejected records, and load valid
records into PostgreSQL.

The project demonstrates practical data engineering concepts, including
modular pipeline development, schema validation, database transactions,
retry handling, structured logging, monitoring, centralized environment
configuration, and Docker-based deployment preparation.
Table of Contents
- Project Overview
- Project Objectives
- Architecture
- Technology Stack
- Project Structure
- Prerequisites
- Installation
- Environment Configuration
- PostgreSQL Setup
- Database Schema
- Running the ETL Pipeline
- Docker Deployment
- Health Checks
- Monitoring and Logging
- Testing
- Database Verification
- Troubleshooting
- Important Design Decisions
- Current Deployment Scope
- Future Improvements
- License
Project Overview
This project processes customer information stored in CSV files and
loads valid records into a PostgreSQL database.

The pipeline follows a modular architecture in which extraction, schema
validation, record validation, rejected-record handling, database
loading, and monitoring are maintained as separate components.

It is designed to demonstrate how a maintainable data ingestion system
can handle invalid records, database conflicts, transaction failures,
and operational monitoring.

The project supports two ETL execution modes:
- Local Python execution: runs the pipeline using the active local
  Python environment.
- Docker Compose execution: runs the pipeline inside a dedicated,
  short-lived ETL container alongside PostgreSQL.
Project Objectives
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
- Separate development and production application configurations.
- Containerize the ETL application.
- Apply container security and resource controls.
- Validate functionality through automated tests.
Architecture
ETL data flow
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
Docker Compose deployment architecture
                  Docker Compose
                        |
              +---------+---------+
              |                   |
              v                   v
        PostgreSQL 17          ETL Service
        de_postgres            Python 3.13
              |                   |
              |             Waits for PostgreSQL
              |                to be healthy
              |                   |
              v                   v
        postgres_data         ETL Pipeline
        named volume               |
                             +-----+------+
                             |            |
                             v            v
                        Valid records  Rejected records
                             |            |
                             v            v
                         PostgreSQL  Rejected CSV

                       Host-mounted logs
Pipeline stages
1. Extraction: Reads customer data from CSV files.
2. Schema validation: Checks whether the incoming CSV contains the
   expected columns.
3. Record validation: Checks individual customer records for
   invalid values.
4. Rejected-record handling: Saves invalid records separately for
   inspection.
5. Database loading: Inserts valid records into PostgreSQL.
6. Transaction management: Protects database writes against partial
   failures.
7. Retry handling: Handles eligible database operation failures.
8. Monitoring: Tracks execution metrics and data-quality
   indicators.
9. Logging: Records pipeline events and execution details.
Docker services
  Service                 Responsibility          Lifecycle
  postgres              Runs PostgreSQL 17 and  Long-running
stores database data    
etl                   Executes the customer   One-shot; exits after
ETL pipeline            execution
The ETL service depends on PostgreSQL's health check. Docker Compose
waits for PostgreSQL to become healthy before starting the ETL service.

The ETL service is not intended to remain running after the pipeline
completes. An exit code of 0 indicates successful process completion.
Technology Stack
  Technology          Purpose
  Python 3.13         ETL development and execution
PostgreSQL 17       Relational database
SQLAlchemy          Database connectivity and transactions
Psycopg 3           PostgreSQL database driver
Docker Desktop      Local container environment
Docker Compose      PostgreSQL and ETL service orchestration
Python CSV module   CSV ingestion and processing
python-dotenv       Environment configuration
Pytest              Automated testing
Git and GitHub      Version control
Project Structure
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
|   |-- database/
|   |   |-- connection.py
|   |   |-- create_customers.py
|   |   |-- create_tables.py
|   |   |-- health_check.py
|   |   |-- insert_customers.py
|   |   |-- read_customers.py
|   |   |-- test_connection.py
|   |   |-- test_health_check.py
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
|-- .dockerignore
|-- .env.example
|-- .env.development.example
|-- .env.production.example
|-- .gitignore
|-- compose.yaml
|-- Dockerfile
|-- requirements.txt
|-- requirements-dev.txt
|-- README.md
Generated files, temporary files, and test artifacts may vary depending
on pipeline execution. The structure above highlights the principal
project components.
Prerequisites
Install the following software:
- Python 3.13
- Docker Desktop
- Git
- Visual Studio Code (recommended)
Verify the installations:
python --version
docker --version
docker compose version
git --version
Ensure Docker Desktop is running before starting PostgreSQL or executing
the Docker-based ETL pipeline.
Installation
1. Clone the repository
git clone https://github.com/sanya-6976/DATA-ENGINEERING_PIPELINE.git
cd DATA-ENGINEERING_PIPELINE
2. Create a virtual environment
python -m venv .venv
3. Activate the virtual environment
.\.venv\Scripts\Activate.ps1
4. Install dependencies
Install the project dependencies:
python -m pip install -r requirements-dev.txt
The development requirements include the runtime dependencies and
testing tools.
Environment Configuration
The project supports separate development and production application
configurations.

Environment files containing credentials are excluded from version
control. Use the supplied example files as templates and enter
environment-specific values locally.
1. Local development configuration
Create the development environment file:
Copy-Item .env.development.example .env.development
Configure the required database connection values in .env.development.

For local Python execution, the application uses the selected
application environment. Set the environment before launching Python:
$env:APP_ENV = "development"
The local development database host is normally 127.0.0.1, because the
Python process runs on the host machine and PostgreSQL is published on
localhost.
2. Docker Compose configuration
Docker Compose reads the root .env file through compose.yaml.

Create it using the supplied template:
Copy-Item .env.example .env
Configure the PostgreSQL container credentials and connection settings
in the root .env file.

The Compose ETL service currently sets:
- APP_ENV=development
- POSTGRES_HOST=postgres
The hostname postgres is the Compose service name. It is used by the
ETL container to connect to PostgreSQL over the Compose network.

Keep the database name, username, and password consistent between the
root .env file and the local application configuration when using both
execution modes.
3. Production application configuration
Create the production environment file:
Copy-Item .env.production.example .env.production
Configure actual production values in .env.production before launching
the local Python application in production mode.

Set the environment before starting Python:
$env:APP_ENV = "production"
The environment selection happens before the application loads the
selected environment file. Setting APP_ENV only inside
.env.production is not sufficient to select that file.

The current Compose ETL service explicitly sets APP_ENV=development.
Therefore, the Compose configuration documented here is a development
deployment configuration, not a production Compose deployment
configuration.

Remove a PowerShell environment override when finished:
Remove-Item Env:APP_ENV -ErrorAction SilentlyContinue
Configuration notes
- The application defaults to development when APP_ENV is not
  explicitly provided.
- The application loads the environment file selected by APP_ENV.
- The root .env file is a development fallback for application
  configuration; Compose also reads it to configure its services.
- Production configuration must use actual deployment values rather
  than template placeholders.
- Never commit .env, .env.development, .env.production, or real
  database credentials.
- Never publish secrets in logs, screenshots, or documentation.
- Do not print or share the contents of real environment files.
PostgreSQL Setup
PostgreSQL runs locally inside a Docker container.
1. Start PostgreSQL only
Make sure Docker Desktop is running, then execute:
docker compose up -d postgres
This starts only the PostgreSQL service. The ETL service is separate and
can be executed when required.
2. Verify the container
docker compose ps
The PostgreSQL container is named:
de_postgres
3. Verify database readiness
docker exec -it de_postgres pg_isready
The PostgreSQL service should report that it is accepting connections.
4. Initialize the customer table
After PostgreSQL is ready, execute:
python -m src.database.create_customers
This script creates the customers table if it does not already exist.

Verify the table structure:
docker exec -it de_postgres psql -U de_user -d engineering_db -c "\d customers"
Important: The initialization script uses
CREATE TABLE IF NOT EXISTS. It does not modify an existing table or
add missing columns. Existing schema changes require an appropriate
migration or schema update.

The PostgreSQL database uses a persistent Docker volume named
postgres_data. The database port is bound to localhost by default.
Database Schema
The current public.customers table contains five columns.

  Column          Data Type      Constraint
  customer_id     INTEGER        Primary Key
customer_name   VARCHAR(100)   NOT NULL
city            VARCHAR(100)   Nullable
signup_source   VARCHAR(50)    Nullable
email           VARCHAR(255)   Nullable
Email field
The email field is optional.

Incoming CSV files can contain the four core fields without an email
column or include the optional email field.

When email is absent or blank, the application supports a NULL value.

The database schema must support all five fields used by the current ETL
loader.
Running the ETL Pipeline
The ETL pipeline can be executed in two ways: directly through the local
Python environment or inside a Docker container.
1. Run locally
Ensure PostgreSQL is running and the local application environment is
configured.

Run the pipeline from the project root directory:
python -m src.ingestion.load_customers
This method uses the active local Python environment and the selected
application configuration.
2. Build the Docker image
Before the first Docker execution, build the ETL image:
docker compose build etl
Rebuild the image whenever application source code or runtime
dependencies change.
3. Run through Docker Compose
Execute the ETL pipeline inside its container:
docker compose run --rm etl
Docker Compose waits for PostgreSQL to become healthy before starting
the ETL service.

The --rm option automatically removes the temporary ETL container
after execution. Database storage remains persistent through the
postgres_data volume.

The Docker ETL service currently uses the development configuration.
4. Verify container status
docker compose ps -a
PostgreSQL should remain running and healthy. After a successful run
with docker compose run --rm etl, the temporary ETL container is
removed automatically. If the ETL service was started using
docker compose up, its stopped container may remain visible with exit
status 0.
Pipeline operations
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
11. Generates an execution summary and structured completion event.
Input data
Raw CSV files are stored in:
data/raw/
When executed through Docker Compose, this directory is mounted
read-only inside the ETL container.
Rejected records
Invalid records are stored in:
data/rejected/rejected_customers_<run_id>.csv
Each run writes to a separate report. The report is staged in the same
directory and published atomically, and an existing report is never
overwritten. The rejected-record output is mounted from the host so it
remains available after the ETL container exits.
Logging output
The pipeline maintains:
logs/etl_pipeline.log
logs/etl_pipeline.jsonl
The log files contain execution details and structured pipeline events.
The logs directory is mounted from the host when the ETL service runs in
Docker, so log output remains available after the container exits.
Duplicate handling
The database loader uses:
ON CONFLICT (customer_id) DO NOTHING
This prevents duplicate customer IDs from being inserted into the
database.

A repeated pipeline execution may therefore report zero newly inserted
records if the valid customer IDs already exist.
Docker Deployment
The project uses a custom ETL image and a Docker Compose configuration
to orchestrate PostgreSQL and ETL execution.
Dockerfile
The root Dockerfile:
- Uses python:3.13-slim as its base image.
- Installs dependencies from requirements.txt.
- Copies the application source code into the image.
- Creates a dedicated unprivileged user named etl with UID/GID
  10001.
- Creates the rejected-record and log directories.
- Runs the application as the non-root etl user.
- Starts the pipeline using the Python module entry point.
The container command is:
CMD ["python", "-m", "src.ingestion.load_customers"]
Docker Compose configuration
The compose.yaml file defines two services.

PostgreSQL service
- Uses PostgreSQL 17.
- Reads its database configuration from the root .env file.
- Publishes the database port on localhost.
- Stores database files in the persistent postgres_data named
  volume.
- Uses pg_isready as its health check.
- Uses the unless-stopped restart policy.
ETL service
- Builds from the root Dockerfile.
- Uses the image name data-engineering-etl:batch20.
- Uses a one-shot lifecycle with restart: "no".
- Waits for PostgreSQL to become healthy.
- Connects to PostgreSQL using the Compose hostname postgres.
- Mounts raw input data read-only.
- Mounts rejected output and logs as writable host directories.
Container security controls
The ETL service is configured with the following controls:
  Control                 Configuration              Purpose
  User                    UID/GID 10001 (etl)    Avoid running the
application as root

  Root filesystem         Read-only                  Reduce unintended
filesystem changes

  Temporary filesystem    /tmp tmpfs               Provide temporary
writable storage

  Linux capabilities      cap_drop: ALL            Remove unnecessary
capabilities

  Privilege escalation    no-new-privileges:true   Prevent gaining
additional privileges

  Memory limit            1g                       Limit container memory

  Memory reservation      256m                     Set the memory
reservation

  CPU limit               1.0                      Limit the service to
one CPU
Init process            init: true               Provide init-process
signal and
child-process handling
The application needs writable access to the mounted rejected-data and
log directories even though its container root filesystem is read-only.
Docker build and execution commands
Build the image:
docker compose build etl
Start only PostgreSQL:
docker compose up -d postgres
Run ETL:
docker compose run --rm etl
Inspect service state:
docker compose ps -a
Validate Compose configuration without printing its expanded environment
values:
docker compose config --quiet
List configured services:
docker compose config --services
Expected services:
postgres
etl
Operational note: Avoid publishing the expanded output of
docker compose config, because it can include resolved environment
values. Do not remove the PostgreSQL named volume as part of routine ETL
cleanup.
Health Checks
PostgreSQL container health check
The PostgreSQL service uses pg_isready to check whether the database
is accepting connections.

Inspect service health:
docker compose ps
Inspect the PostgreSQL health state:
docker inspect de_postgres --format 'Health={{.State.Health.Status}} | FailingStreak={{.State.Health.FailingStreak}}'
Application-level database health check
The project also provides a callable database health check in
src/database/health_check.py.

Run it from the project root using the local Python environment:
python -c "from src.database.health_check import check_database_health; print(check_database_health())"
A successful check returns a structured result similar to:
{'status': 'healthy', 'database': 'connected', 'message': 'Database connection successful'}
The application-level check attempts a database connection and executes
SELECT 1. It returns a safe status message without exposing
credentials or connection details.

Scope: This is a callable application-level health check. It is not
configured as a Docker health check for the one-shot ETL service.
PostgreSQL has its own Docker health check.
Monitoring and Logging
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
- Retry attempt counts, delay, failure category, and run ID.
- Failure stages and classifications.
- Execution duration.
- Rejection rates.
- Data-quality metrics.
- Pipeline completion events.
Pipeline status vs data quality
A successful ETL execution does not necessarily mean that every
data-quality check passed.

For example, the pipeline can complete successfully while monitoring
reports a high rejection rate.

These statuses represent different things:
- Pipeline SUCCESS: The pipeline completed its execution without
  an unhandled failure.
- Monitoring ERROR: A data-quality threshold or monitoring
  condition was exceeded.
This distinction helps separate operational execution health from the
quality of incoming data.
Log files
  File                        Purpose
  logs/etl_pipeline.log     Human-readable application logs
logs/etl_pipeline.jsonl   Structured JSON Lines events

The JSONL output includes structured events such as successful pipeline
completion, with run identifiers, status, record counts, and execution
timing.
Testing
The project uses Pytest for automated testing.

Activate the project virtual environment before running tests.

Run the complete test suite:
python -m pytest -v
Run ingestion tests
python -m pytest .\src\ingestion -v
Run configuration tests
python -m pytest .\src\test_config.py -v
Run database health-check tests
python -m pytest .\src\database\test_health_check.py -v
Run the transaction rollback test
python -m pytest .\src\ingestion\test_load_customers.py::test_database_transaction_rolls_back_after_integrity_error -v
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
- Database health-check behaviour.
Database Verification
Connect to PostgreSQL
docker exec -it de_postgres psql -U de_user -d engineering_db
Inspect the customer table
\d customers
View customer records
SELECT * FROM customers ORDER BY customer_id;
Count customer records
SELECT COUNT(*) AS total_customers FROM customers;
Exit PostgreSQL
\q
Troubleshooting
PostgreSQL is not healthy
Check that Docker Desktop is running:
docker compose ps
Inspect PostgreSQL logs:
docker compose logs postgres
Check database readiness:
docker exec -it de_postgres pg_isready
ETL cannot connect to PostgreSQL
Check the connection host for the execution mode:
- Local Python execution normally connects to 127.0.0.1.
- ETL execution inside Docker Compose connects to postgres.
Confirm that the database name, username, password, and port are
consistent between the relevant environment configuration and Compose
setup. Do not paste credentials into logs, screenshots, or support
messages.
Docker image does not include recent source changes
Rebuild the ETL image after changing application source code or runtime
dependencies:
docker compose build etl
Then run the service again:
docker compose run --rm etl
ETL container exits
Inspect the service state:
docker compose ps -a
An exit code of 0 indicates successful process completion. For an
unsuccessful run, review the terminal output and the application log
files:
logs/etl_pipeline.log
logs/etl_pipeline.jsonl
Rejected records are present
Rejected records are written to:
data/rejected/rejected_customers.csv
A high rejection rate is a data-quality condition and does not
automatically mean the ETL process itself failed. Review the rejected
rows and their validation errors.
Database schema does not match the application
The initialization script uses CREATE TABLE IF NOT EXISTS and does not
migrate an existing table. Review the current schema before making a
schema change. Use an appropriate migration or schema update rather than
assuming the initialization script will alter existing columns.
Important Design Decisions
The project follows several practical data engineering principles:
- Centralized configuration using src/config.py.
- Reusable SQLAlchemy engine creation.
- Parameterized SQL statements.
- Transaction-based database writes.
- Safe duplicate handling using ON CONFLICT DO NOTHING.
- Optional email field support.
- Separate storage for rejected records.
- Structured JSON logging.
- Retry handling for database operations.
- Unique pipeline execution identifiers.
- Environment-specific configuration.
- Monitoring of pipeline execution and data quality.
- Automated testing using Pytest.
- Containerized ETL execution.
- Non-root container execution and restricted container privileges.
- Persistent database storage through a Docker named volume.
Current Deployment Scope
The current Docker Compose configuration is intended for local
development and deployment preparation.

Implemented capabilities include:
- A PostgreSQL 17 container.
- A custom Python ETL image.
- One-shot ETL execution through Docker Compose.
- PostgreSQL readiness checks.
- Persistent PostgreSQL storage.
- Host-mounted rejected-record and log directories.
- Non-root ETL container execution.
- Read-only container root filesystem with explicit writable paths.
- Dropped Linux capabilities and no-new-privileges protection.
- ETL memory and CPU limits.
- Application-level database health-check functionality.
The Compose ETL service currently selects APP_ENV=development. A
production Compose deployment configuration, production
secret-management arrangement, and production infrastructure deployment
are not represented as completed features here.
Future Improvements
Potential areas for future development include:
- Database schema migration management.
- Automated pipeline scheduling.
- Incremental data ingestion.
- Advanced data-quality reporting.
- Pipeline orchestration.
- Improved observability and alerting.
- Dashboard-based monitoring.
- CI/CD automation.
- Production deployment configuration and secret management.
- Cloud deployment.
- Additional source integrations.
These are planned improvements and are not represented as currently
implemented features.
License
No license has currently been specified for this project.

Add an appropriate open-source license before distributing the project
publicly.
Built as a practical Data Engineering learning project, demonstrating
ETL development, PostgreSQL integration, data-quality validation, and
reliable pipeline operations.