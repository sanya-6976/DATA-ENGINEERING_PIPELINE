from src.ingestion.schema_validator import validate_schema 

def run_test(test_name , columns , should_pass):
    print(f"\nRunning: {test_name}")

    try:
        result = validate_schema(columns)

        if should_pass and result is True:
            print("RESULT: PASSED")
            return True

        print("RESULT: FAILED")
        return False
    except ValueError as error:
        if not should_pass:
            print("EXPECTED ERROR:", error)
            print("RESULT: PASSED")
            return True

        print("UNEXPECTED ERROR:", error)
        print("RESULT: FAILED")
        return False

if __name__ == "__main__":

    tests = [
        (
            "Valid schema without optional column",
            ["customer_id", "customer_name", "city", "signup_source"],
            True,
        ),
        (
            "Valid schema with optional email",
            ["customer_id", "customer_name", "city", "signup_source", "email"],
            True,
        ),
        (
            "Missing required column",
            ["customer_id", "customer_name", "city"],
            False,
        ),
        (
            "Unexpected column",
            ["customer_id", "customer_name", "city", "signup_source", "phone"],
            False,
        ),
    ]

    passed = 0

    for test_name , columns , should_pass in tests:
        if run_test(test_name, columns, should_pass):
            passed += 1

    print("\n========== SCHEMA TEST REPORT ==========")
    print(f"Total tests: {len(tests)}")
    print(f"Passed: {passed}")
    print(f"Failed: {len(tests) - passed}")
    print("========================================")

    if passed != len(tests):
        raise SystemExit("Schema validation tests failed.")



