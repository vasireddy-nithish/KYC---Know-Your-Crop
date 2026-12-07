CREATE TABLE IF NOT EXISTS recommendation_results (
    prediction_id BIGINT UNSIGNED NOT NULL,
    rank_position SMALLINT UNSIGNED NOT NULL,
    recommendation_key VARCHAR(100) NOT NULL,
    model_score DOUBLE NOT NULL,
    PRIMARY KEY (prediction_id, rank_position),
    FOREIGN KEY (prediction_id) REFERENCES prediction_history (prediction_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
