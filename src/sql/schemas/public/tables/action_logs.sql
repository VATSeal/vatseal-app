DROP TABLE IF EXISTS action_logs;

CREATE TABLE action_logs (
	created_at timestamptz DEFAULT CURRENT_TIMESTAMP NOT NULL,
	user_id int4 NOT NULL,
	details jsonb NOT NULL,
	CONSTRAINT action_logs_pkey PRIMARY KEY (created_at, user_id)
);
