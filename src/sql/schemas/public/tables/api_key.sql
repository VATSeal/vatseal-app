DROP TABLE IF EXISTS api_key;

CREATE TABLE api_key (
	api_key UUID NOT NULL DEFAULT uuid_generate_v4() PRIMARY KEY,
	username text NOT NULL,
	expiration_date date NULL,
	created_at timestamptz DEFAULT CURRENT_TIMESTAMP NOT NULL,
	updated_at timestamptz DEFAULT CURRENT_TIMESTAMP NOT NULL
);
