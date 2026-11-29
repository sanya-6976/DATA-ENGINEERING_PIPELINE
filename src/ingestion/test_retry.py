from sqlalchemy.exc import OperationalError 
from src.ingestion.retry import execute_with_retry

attempt_count = 0

def simulated_database_operation():

    global attempt_count
    attempt_count += 1
    print(f"Executing simulated operation: {attempt_count}")

    if attempt_count < 3: 
        raise OperationalError(
            "SELECT 1", 
            {}, 
            Exception("Temporaray databse connection failure"),
        )