DROP TABLE IF EXISTS action_logs;

CREATE TABLE action_logs (
	created_at timestamptz DEFAULT CURRENT_TIMESTAMP NOT NULL,
	user_id int4 NOT NULL,
	details jsonb NOT NULL,
	CONSTRAINT action_logs_pkey PRIMARY KEY (created_at, user_id)
);

DROP TABLE IF EXISTS "role";

CREATE TABLE "role" (
	tag text NOT NULL,
	"name" text NOT NULL,
	description text NULL,
	created_at timestamptz DEFAULT CURRENT_TIMESTAMP NOT NULL,
	updated_at timestamptz DEFAULT CURRENT_TIMESTAMP NOT NULL,
	CONSTRAINT role_pkey PRIMARY KEY (tag)
);

INSERT INTO public."role" (tag, "name", description, created_at, updated_at) VALUES('admin', 'Administrateur', 'Rôle disposant d''un accès total à l''application. Ce rôle ne peut pas être affecté ou retiré via l''interface d''administration des utilisateurs', '2023-04-09 23:56:00.792', '2024-04-05 22:53:15.319');
INSERT INTO public."role" (tag, "name", description, created_at, updated_at) VALUES('super_admin', 'Super Administrateur', 'Rôle super administrateur', '2023-04-09 23:56:00.792', '2024-04-05 22:53:15.319');
INSERT INTO public."role" (tag, "name", description, created_at, updated_at) VALUES('users_manager', 'Gestion des utilisateurs', 'Rôle permettant de gérer les utilisateurs', '2024-08-06 18:47:06.318', '2024-08-06 18:47:06.318');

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
