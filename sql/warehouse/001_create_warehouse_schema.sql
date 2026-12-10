BEGIN;

-- =====================================================
-- 1. CREATE DATA WAREHOUSE SCHEMA
-- =====================================================

CREATE SCHEMA IF NOT EXISTS dw;


-- =====================================================
-- 2. CREATE DATE DIMENSION
-- =====================================================

CREATE TABLE IF NOT EXISTS dw.dim_date (
    date_key INTEGER PRIMARY KEY,
    full_date DATE NOT NULL UNIQUE,

    day_of_month SMALLINT NOT NULL,
    month_number SMALLINT NOT NULL,
    quarter_number SMALLINT NOT NULL,
    year_number INTEGER NOT NULL,

    day_name VARCHAR(9) NOT NULL,
    weekday_number SMALLINT NOT NULL,

    CONSTRAINT chk_dim_date_day
        CHECK (day_of_month BETWEEN 1 AND 31),

    CONSTRAINT chk_dim_date_month
        CHECK (month_number BETWEEN 1 AND 12),

    CONSTRAINT chk_dim_date_quarter
        CHECK (quarter_number BETWEEN 1 AND 4),

    CONSTRAINT chk_dim_date_weekday
        CHECK (weekday_number BETWEEN 1 AND 7)
);


-- =====================================================
-- 3. CREATE CUSTOMER DIMENSION
-- =====================================================

CREATE TABLE IF NOT EXISTS dw.dim_customer (
    customer_key BIGINT GENERATED ALWAYS AS IDENTITY
        PRIMARY KEY,

    customer_id INTEGER NOT NULL,

    customer_name VARCHAR(100) NOT NULL,
    city VARCHAR(100),
    signup_source VARCHAR(50),
    email VARCHAR(255),

    effective_start_at TIMESTAMPTZ NOT NULL
        DEFAULT CURRENT_TIMESTAMP,

    effective_end_at TIMESTAMPTZ,

    is_current BOOLEAN NOT NULL DEFAULT TRUE,

    CONSTRAINT chk_dim_customer_effective_dates
        CHECK (
            effective_end_at IS NULL
            OR effective_end_at > effective_start_at
        ),

    CONSTRAINT chk_dim_customer_current_version
        CHECK (
            (is_current = TRUE AND effective_end_at IS NULL)
            OR
            (is_current = FALSE AND effective_end_at IS NOT NULL)
        )
);


-- =====================================================
-- 4. ENFORCE ONE CURRENT VERSION PER CUSTOMER
-- =====================================================

CREATE UNIQUE INDEX IF NOT EXISTS
    uq_dim_customer_one_current
ON dw.dim_customer (customer_id)
WHERE is_current = TRUE;


COMMIT;
Get-ChildItem .\src\warehouse
