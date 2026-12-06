CREATE TABLE IF NOT EXISTS user_roles (
    role_code VARCHAR(32) CHARACTER SET ascii COLLATE ascii_bin PRIMARY KEY,
    title VARCHAR(80) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
INSERT IGNORE INTO user_roles (role_code, title) VALUES
    ('farmer', 'Farmer'),
    ('home_gardener', 'Home Gardener'),
    ('extension_officer', 'Agricultural Extension Officer'),
    ('administrator', 'Administrator');
CREATE TABLE IF NOT EXISTS users (
    user_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(254) CHARACTER SET ascii COLLATE ascii_bin NOT NULL UNIQUE,
    password_hash VARCHAR(255) CHARACTER SET ascii NOT NULL,
    role_code VARCHAR(32) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_user_role (role_code, active),
    FOREIGN KEY (role_code) REFERENCES user_roles (role_code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS user_profiles (
    user_id BIGINT UNSIGNED PRIMARY KEY,
    display_name VARCHAR(100) NOT NULL,
    location VARCHAR(120) NOT NULL DEFAULT '',
    bio VARCHAR(1000) NOT NULL DEFAULT '',
    FOREIGN KEY (user_id) REFERENCES users (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS auth_sessions (
    token_hash BINARY(32) PRIMARY KEY,
    user_id BIGINT UNSIGNED NOT NULL,
    csrf_hash BINARY(32) NOT NULL,
    expires_at DATETIME NOT NULL,
    INDEX idx_session_expiry (expires_at),
    FOREIGN KEY (user_id) REFERENCES users (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS auth_rate_limits (
    rate_key BINARY(32) PRIMARY KEY,
    window_started DATETIME NOT NULL,
    attempts SMALLINT UNSIGNED NOT NULL,
    INDEX idx_rate_window (window_started)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS saved_profiles (
    profile_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    user_id BIGINT UNSIGNED NOT NULL,
    module_name ENUM('field', 'garden') NOT NULL,
    name VARCHAR(100) NOT NULL,
    inputs JSON NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY ux_saved_profile_name (user_id, module_name, name),
    FOREIGN KEY (user_id) REFERENCES users (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS user_predictions (
    prediction_id BIGINT UNSIGNED PRIMARY KEY,
    user_id BIGINT UNSIGNED NOT NULL,
    hidden_at DATETIME DEFAULT NULL,
    UNIQUE KEY ux_user_prediction (user_id, prediction_id),
    INDEX idx_user_history (user_id, hidden_at, prediction_id),
    FOREIGN KEY (user_id) REFERENCES users (user_id),
    FOREIGN KEY (prediction_id) REFERENCES prediction_history (prediction_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS recommendation_results (
    prediction_id BIGINT UNSIGNED NOT NULL,
    rank_position SMALLINT UNSIGNED NOT NULL,
    recommendation_key VARCHAR(100) NOT NULL,
    model_score DOUBLE NOT NULL,
    PRIMARY KEY (prediction_id, rank_position),
    FOREIGN KEY (prediction_id) REFERENCES prediction_history (prediction_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS robustness_results (
    prediction_id BIGINT UNSIGNED PRIMARY KEY,
    trials SMALLINT UNSIGNED NOT NULL,
    top1_retention DOUBLE DEFAULT NULL,
    FOREIGN KEY (prediction_id) REFERENCES prediction_history (prediction_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS saved_predictions (
    saved_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    user_id BIGINT UNSIGNED NOT NULL,
    prediction_id BIGINT UNSIGNED NOT NULL,
    label VARCHAR(100) NOT NULL,
    notes VARCHAR(2000) NOT NULL DEFAULT '',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY ux_saved_prediction (user_id, prediction_id),
    FOREIGN KEY (user_id, prediction_id) REFERENCES user_predictions (user_id, prediction_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS stakeholder_feedback (
    feedback_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    user_id BIGINT UNSIGNED NOT NULL,
    subject VARCHAR(100) NOT NULL,
    message VARCHAR(2000) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_user_feedback (user_id, feedback_id),
    FOREIGN KEY (user_id) REFERENCES users (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS shared_cases (
    case_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    farmer_id BIGINT UNSIGNED NOT NULL,
    prediction_id BIGINT UNSIGNED NOT NULL,
    officer_id BIGINT UNSIGNED NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY ux_case_recipient (farmer_id, prediction_id, officer_id),
    INDEX idx_officer_cases (officer_id, case_id),
    FOREIGN KEY (farmer_id, prediction_id) REFERENCES user_predictions (user_id, prediction_id),
    FOREIGN KEY (officer_id) REFERENCES users (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS advisory_notes (
    note_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    case_id BIGINT UNSIGNED NOT NULL,
    message VARCHAR(2000) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_case_notes (case_id, note_id),
    FOREIGN KEY (case_id) REFERENCES shared_cases (case_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
