BEGIN;

CREATE TABLE dw.snapshot_run (
    snapshot_run_id UUID PRIMARY KEY,
    snapshot_date_key INTEGER NOT NULL,
    expected_customer_count INTEGER NOT NULL,
    inserted_customer_count INTEGER NOT NULL DEFAULT 0,
    status VARCHAR(20) NOT NULL DEFAULT 'running',
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMPTZ,

    CONSTRAINT uq_snapshot_run_id_date
        UNIQUE (snapshot_run_id, snapshot_date_key),

    CONSTRAINT fk_snapshot_run_date
        FOREIGN KEY (snapshot_date_key)
        REFERENCES dw.dim_date(date_key)
        ON DELETE RESTRICT,

    CONSTRAINT chk_snapshot_expected_count
        CHECK (expected_customer_count > 0),

    CONSTRAINT chk_snapshot_inserted_count
        CHECK (
            inserted_customer_count >= 0
            AND inserted_customer_count <= expected_customer_count
        ),

    CONSTRAINT chk_snapshot_run_status
        CHECK (status IN ('running', 'completed')),

    CONSTRAINT chk_snapshot_run_completion
        CHECK (
            (
                status = 'running'
                AND completed_at IS NULL
            )
            OR
            (
                status = 'completed'
                AND inserted_customer_count = expected_customer_count
                AND completed_at IS NOT NULL
            )
        )
);

ALTER TABLE dw.fact_customer_snapshot
    ADD CONSTRAINT fk_snapshot_run_date
    FOREIGN KEY (snapshot_run_id, snapshot_date_key)
    REFERENCES dw.snapshot_run (
        snapshot_run_id,
        snapshot_date_key
    )
    ON DELETE RESTRICT;

COMMIT;
