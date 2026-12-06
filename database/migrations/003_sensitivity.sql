CREATE TABLE IF NOT EXISTS sensitivity_results (
    prediction_id BIGINT UNSIGNED NOT NULL,
    feature_name VARCHAR(32) NOT NULL,
    low_value DOUBLE NOT NULL,
    high_value DOUBLE NOT NULL,
    low_crop VARCHAR(80) NOT NULL,
    high_crop VARCHAR(80) NOT NULL,
    probability_range_pp DOUBLE NOT NULL,
    PRIMARY KEY (prediction_id, feature_name),
    FOREIGN KEY (prediction_id) REFERENCES robustness_results (prediction_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
