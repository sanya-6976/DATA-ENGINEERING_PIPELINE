from sqlalchemy.exc import OperationalError 
from src.ingestion.retry import execute_with_retry

attempt_count = 0

def simulated_database_operation():

    global attempt_count
    attempt_count += 1
    print(f"Executing simulated operation: {attempt_count}")

    raise OperationalError(
        "SELECT 1", 
        {}, 
        Exception("Database remians unavialable"),
    )
if __name__ == "__main__":
    try:
        result = execute_with_retry(
                operation=simulated_database_operation,
                max_attempts=3,
                base_delay=0,
            )
    except OperationalError:
        print("\n========== RETRY TEST REPORT ==========")
        print(f"Total attempts: {attempt_count}")
        print("Final status: FAILED AS EXPECTED")
        print("Exception correctly propagated.")
        print("=======================================")

    