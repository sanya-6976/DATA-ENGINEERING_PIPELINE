from sqlalchemy import text
from sqlalchemy.exc import (
    IntegrityError, 
    OperationalError, 
    SQLAlchemyError,
)


from src.database.connection import get_engine
from src.ingestion.extract_csv import (
    extract_customers,
    CSV_PATH,
)
from src.ingestion.validate_customers import validate_customers
from src.ingestion.schema_validator import validate_csv_schema
from src.ingestion.save_rejected import save_rejected_records
from src.ingestion.logger_config import get_logger
from src.ingestion.retry import execute_with_retry



logger = get_logger()


INSERT_CUSTOMER = text("""
    INSERT INTO customers (
        customer_id,
        customer_name,
        city,
        signup_source, 
        email
    )
    VALUES (
        :customer_id,
        :customer_name,
        :city,
        :signup_source, 
        :email
    )
    ON CONFLICT (customer_id) DO NOTHING;
""")


def load_customers():

    logger.info("ETL pipeline started.")

    try:

        #STEP :VALIDATE CSV SCHEMA
        validate_csv_schema(CSV_PATH)

        logger.info("CSV schema validation completed successfully.")

        # Step 2: Extract
        records = extract_customers()

        logger.info(
            "Extraction completed. Records extracted: %s",
            len(records),
        )

        # Step 3: Validate
        valid_records, rejected_records = validate_customers(records)

        logger.info(
            "Validation completed. Valid: %s, Rejected: %s",
            len(valid_records),
            len(rejected_records),
        )

        # Step 4: Save rejected records
        save_rejected_records(rejected_records)

        logger.info("Rejected-record handling completed.")

        # Step 5: Load valid records
        engine = None

        try:
            engine = get_engine()

            def insert_records():
                with engine.begin() as connection:
                    result = connection.execute(
                                        INSERT_CUSTOMER,
                                        valid_records,
                                    )

                return result.rowcount

            inserted_count = execute_with_retry(
                operation=insert_records, 
                max_attempts=3, 
                base_delay=1,
            )

        except OperationalError:
            logger.exception("Database connection or operational error ocurred.")
            raise

        except IntegrityError:
            logger.exception("A SQLAlchemy database errr occurred."
            )
            raise
        except SQLAlchemyError:
            logger.exception(
                "A SQLAlchemy database error occurred."
            )
            raise

        finally:
            if engine is not None:
                engine.dispose()
                logger.info("Database engine disposed.")

        logger.info(
            "Database loading completed. Inserted: %s",
            inserted_count,
        )

        logger.info("ETL pipeline completed successfully.")

        print("\n========== ETL PIPELINE REPORT ==========")
        print(f"Total extracted: {len(records)}")
        print(f"Valid records: {len(valid_records)}")
        print(f"Rejected records: {len(rejected_records)}")
        print(f"Successfully inserted: {inserted_count}")
        print("=========================================")

    except Exception:
        logger.exception("ETL pipeline failed.")
        raise


if __name__ == "__main__":
    load_customers()