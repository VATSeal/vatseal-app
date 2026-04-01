DROP TABLE IF EXISTS "user";

CREATE TABLE "user" (
	id serial4 NOT NULL,
	email text NOT NULL,
	firstname text NOT NULL,
	lastname text NOT NULL,
	sha_pass text NULL,
	sha_pass_reset_data jsonb NULL,
	roles jsonb NULL,
	created_at timestamptz DEFAULT CURRENT_TIMESTAMP NOT NULL,
	updated_at timestamptz DEFAULT CURRENT_TIMESTAMP NOT NULL,
	CONSTRAINT users_pkey PRIMARY KEY (id)
);
