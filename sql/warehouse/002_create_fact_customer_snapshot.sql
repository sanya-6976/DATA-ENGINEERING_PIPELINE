-- Batch 23.6.10C
-- Create customer snapshot fact table.

CREATE TABLE dw.fact_customer_snapshot (
    snapshot_run_id UUID NOT NULL,

    snapshot_date_key INTEGER NOT NULL,

    customer_key BIGINT NOT NULL,

    customer_count INTEGER NOT NULL DEFAULT 1,

    CONSTRAINT pk_fact_customer_snapshot
        PRIMARY KEY (snapshot_run_id, customer_key),

    CONSTRAINT fk_snapshot_date
        FOREIGN KEY (snapshot_date_key)
        REFERENCES dw.dim_date (date_key)
        ON DELETE RESTRICT,

    CONSTRAINT fk_snapshot_customer
        FOREIGN KEY (customer_key)
        REFERENCES dw.dim_customer (customer_key)
        ON DELETE RESTRICT,

    CONSTRAINT chk_snapshot_customer_count
        CHECK (customer_count = 1)
);

-- Supports filtering snapshots by date.
CREATE INDEX idx_snapshot_date
    ON dw.fact_customer_snapshot (snapshot_date_key);

-- Supports analysis by customer.
CREATE INDEX idx_snapshot_customer
    ON dw.fact_customer_snapshot (customer_key);