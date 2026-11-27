-- Schema MySQL 8 sinh từ SQLAlchemy metadata. Dùng migration để vận hành.

CREATE DATABASE IF NOT EXISTS fraud_monitoring_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE fraud_monitoring_db;


CREATE TABLE business_rules (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	code VARCHAR(16) NOT NULL, 
	`condition` VARCHAR(16) NOT NULL, 
	name VARCHAR(180) NOT NULL, 
	description TEXT NOT NULL, 
	threshold FLOAT NOT NULL, 
	weight INTEGER NOT NULL, 
	severity VARCHAR(32) NOT NULL, 
	enabled BOOL NOT NULL, 
	version INTEGER NOT NULL, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (code)
)

;


CREATE TABLE dashboard_aggregates (
	`key` VARCHAR(80) NOT NULL, 
	value JSON NOT NULL, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (`key`)
)

;


CREATE TABLE model_versions (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	name VARCHAR(64) NOT NULL, 
	version VARCHAR(80) NOT NULL, 
	artifact VARCHAR(128) NOT NULL, 
	checksum VARCHAR(64) NOT NULL, 
	active BOOL NOT NULL, 
	metadata_json JSON NOT NULL, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (name)
)

;


CREATE TABLE roles (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	name VARCHAR(32) NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (name)
)

;


CREATE TABLE system_settings (
	`key` VARCHAR(80) NOT NULL, 
	value JSON NOT NULL, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (`key`)
)

;


CREATE TABLE users (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	email VARCHAR(180) NOT NULL, 
	name VARCHAR(120) NOT NULL, 
	password_hash VARCHAR(255) NOT NULL, 
	role_id INTEGER NOT NULL, 
	active BOOL NOT NULL, 
	token_version INTEGER NOT NULL, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(role_id) REFERENCES roles (id)
)

;

CREATE UNIQUE INDEX ix_users_email ON users (email);


CREATE TABLE audit_logs (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	user_id INTEGER, 
	action VARCHAR(100) NOT NULL, 
	detail TEXT NOT NULL, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
)

;

CREATE INDEX ix_audit_logs_action ON audit_logs (action);


CREATE TABLE rule_versions (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	rule_id INTEGER NOT NULL, 
	user_id INTEGER NOT NULL, 
	version INTEGER NOT NULL, 
	config JSON NOT NULL, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(rule_id) REFERENCES business_rules (id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
)

;


CREATE TABLE transaction_imports (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	filename VARCHAR(255) NOT NULL, 
	sha256 VARCHAR(64) NOT NULL, 
	status VARCHAR(32) NOT NULL, 
	`rows` INTEGER NOT NULL, 
	error TEXT, 
	user_id INTEGER NOT NULL, 
	source VARCHAR(255) NOT NULL, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (sha256), 
	FOREIGN KEY(user_id) REFERENCES users (id)
)

;


CREATE TABLE transactions (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	import_id INTEGER, 
	source_row INTEGER, 
	step INTEGER NOT NULL, 
	type VARCHAR(20) NOT NULL, 
	amount FLOAT NOT NULL, 
	`nameOrig` VARCHAR(64) NOT NULL, 
	`nameDest` VARCHAR(64) NOT NULL, 
	`isFraud` INTEGER, 
	status VARCHAR(32) NOT NULL, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (import_id, source_row), 
	FOREIGN KEY(import_id) REFERENCES transaction_imports (id)
)

;

CREATE INDEX ix_transactions_amount ON transactions (amount);

CREATE INDEX ix_transactions_step ON transactions (step);

CREATE INDEX `ix_transactions_nameOrig` ON transactions (`nameOrig`);

CREATE INDEX ix_transactions_status ON transactions (status);

CREATE INDEX ix_transactions_type ON transactions (type);

CREATE INDEX ix_tx_step_type ON transactions (step, type);


CREATE TABLE risk_predictions (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	transaction_id INTEGER NOT NULL, 
	model_id INTEGER NOT NULL, 
	ml_probability FLOAT NOT NULL, 
	rule_score FLOAT NOT NULL, 
	hybrid_score FLOAT NOT NULL, 
	risk_level VARCHAR(32) NOT NULL, 
	model_version VARCHAR(80) NOT NULL, 
	details JSON NOT NULL, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(transaction_id) REFERENCES transactions (id), 
	FOREIGN KEY(model_id) REFERENCES model_versions (id)
)

;

CREATE UNIQUE INDEX ix_risk_predictions_transaction_id ON risk_predictions (transaction_id);

CREATE INDEX ix_risk_predictions_risk_level ON risk_predictions (risk_level);

CREATE INDEX ix_risk_predictions_hybrid_score ON risk_predictions (hybrid_score);


CREATE TABLE fraud_alerts (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	prediction_id INTEGER NOT NULL, 
	status VARCHAR(32) NOT NULL, 
	conclusion VARCHAR(32) NOT NULL, 
	owner_id INTEGER, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (prediction_id), 
	FOREIGN KEY(prediction_id) REFERENCES risk_predictions (id), 
	FOREIGN KEY(owner_id) REFERENCES users (id)
)

;

CREATE INDEX ix_fraud_alerts_status ON fraud_alerts (status);


CREATE TABLE rule_triggers (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	prediction_id INTEGER NOT NULL, 
	rule_id INTEGER NOT NULL, 
	rule_version INTEGER NOT NULL, 
	reason VARCHAR(512) NOT NULL, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(prediction_id) REFERENCES risk_predictions (id), 
	FOREIGN KEY(rule_id) REFERENCES business_rules (id)
)

;


CREATE TABLE alert_histories (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	alert_id INTEGER NOT NULL, 
	user_id INTEGER NOT NULL, 
	event TEXT NOT NULL, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(alert_id) REFERENCES fraud_alerts (id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
)

;

CREATE INDEX ix_alert_histories_alert_id ON alert_histories (alert_id);


CREATE TABLE alert_notes (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	alert_id INTEGER NOT NULL, 
	user_id INTEGER NOT NULL, 
	content TEXT NOT NULL, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(alert_id) REFERENCES fraud_alerts (id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
)

;

CREATE INDEX ix_alert_notes_alert_id ON alert_notes (alert_id);