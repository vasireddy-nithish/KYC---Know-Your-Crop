CREATE TABLE IF NOT EXISTS dataset_imports (
    dataset_name VARCHAR(64) PRIMARY KEY,
    source_sha256 CHAR(64) NOT NULL,
    row_count INT UNSIGNED NOT NULL,
    imported_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS plants (
    plant_id VARCHAR(100) PRIMARY KEY,
    catalogue_order INT UNSIGNED NOT NULL UNIQUE,
    common_name VARCHAR(255) NOT NULL,
    scientific_name VARCHAR(255) NOT NULL,
    category VARCHAR(80) NOT NULL,
    confidence VARCHAR(40) NOT NULL,
    attributes JSON NOT NULL,
    INDEX idx_plant_category (category)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS field_crop_samples (
    sample_id INT UNSIGNED PRIMARY KEY,
    nitrogen DOUBLE NOT NULL,
    phosphorus DOUBLE NOT NULL,
    potassium DOUBLE NOT NULL,
    temperature DOUBLE NOT NULL,
    humidity DOUBLE NOT NULL,
    ph DOUBLE NOT NULL,
    rainfall DOUBLE NOT NULL,
    crop_label VARCHAR(80) NOT NULL,
    INDEX idx_crop_label (crop_label)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS prediction_history (
    prediction_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    module_name VARCHAR(24) NOT NULL,
    action_name VARCHAR(24) NOT NULL,
    model_name VARCHAR(80) NOT NULL,
    inputs JSON NOT NULL,
    result JSON NOT NULL,
    INDEX idx_module_time (module_name, created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
