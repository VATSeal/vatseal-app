DO $$
DECLARE
    max_id integer;
BEGIN
    -- 🔹 Renommer la clé primaire avant de renommer la table
    ALTER TABLE public."user" RENAME CONSTRAINT users_pkey TO user_old_pkey;
    -- 🔹 Renommer l'ancienne table user pour la conserver temporairement
    ALTER TABLE public."user" RENAME TO user_old;

    -- 🔹 Créer la nouvelle table user avec la bonne structure et l'ordre des colonnes respecté
    CREATE TABLE public."user" (
        id INT,  
        email text NOT NULL,
        firstname text NOT NULL,
        lastname text NOT NULL,
        api_key uuid NULL,  -- Nouvelle colonne après lastname
        api_key_expiration_date date NULL,  -- Nouvelle colonne après api_key
        sha_pass text NULL,
        sha_pass_reset_data jsonb NULL,
        roles jsonb NULL,
        created_at timestamptz DEFAULT CURRENT_TIMESTAMP NOT NULL,
        updated_at timestamptz DEFAULT CURRENT_TIMESTAMP NOT NULL
    );

    -- 🔹 Insérer les anciens utilisateurs en conservant leur `id`
    INSERT INTO public."user" (id, email, firstname, lastname, sha_pass, sha_pass_reset_data, roles, created_at, updated_at)
    SELECT id, email, firstname, lastname, sha_pass, sha_pass_reset_data, roles, created_at, updated_at 
    FROM public.user_old;

    -- Récupérer la valeur maximale de l'ID actuel
    SELECT MAX(id) INTO max_id FROM public."user";

    -- 🔹 Réassocier la séquence `user_id_seq` à la colonne `id` pour éviter que SERIAL recommence à 1
    DROP SEQUENCE IF EXISTS user_id_seq CASCADE;

	-- Créer une nouvelle séquence
	CREATE SEQUENCE user_id_seq;
	
	
	-- Initialiser la séquence pour commencer à une valeur spécifique
	PERFORM setval('user_id_seq', COALESCE((SELECT MAX(id) FROM public."user"), 1), false);
		
    -- 🔹 Corriger la séquence `user_id_seq` pour s'assurer que les nouveaux `id` commencent au bon numéro
    -- Mettre à jour la séquence `user_id_seq` pour commencer après le maximum actuel
    IF max_id IS NOT NULL THEN
        EXECUTE 'SELECT setval(''user_id_seq'', ' || max_id + 1 || ', false)';
    ELSE
        EXECUTE 'SELECT setval(''user_id_seq'', 1, false)';
    END IF;
	
    ALTER TABLE public."user" ALTER COLUMN id SET DEFAULT nextval('user_id_seq');
    ALTER TABLE public."user" ALTER COLUMN id SET NOT NULL;



    -- 🔹 Insérer les nouveaux utilisateurs avec `DEFAULT` pour `id` pour éviter les conflits
    INSERT INTO public."user" (email, firstname, lastname, api_key, api_key_expiration_date, sha_pass, roles, created_at, updated_at)
    SELECT 
        LOWER(CONCAT('noreply.', username, '.apikey@advizeo.io')) AS email,
        'ApiKey' AS firstname,
        username AS lastname,
        api_key,
        expiration_date,
        'NO_LOGIN' AS sha_pass,
        '["niagara_hypervisor_api_user"]'::jsonb AS roles,
        CURRENT_TIMESTAMP AS created_at,
        CURRENT_TIMESTAMP AS updated_at
    FROM public.api_key;

    -- 🔹 Réactiver la clé primaire après l'insertion des données
   ALTER TABLE public."user" ADD PRIMARY KEY (id);

    -- 🔹 Supprimer l'ancienne table user_old
    DROP TABLE IF EXISTS public.user_old;

    -- 🔹 Supprimer la table api_key
    DROP TABLE IF EXISTS public.api_key;

EXCEPTION
    -- 🔹 En cas d'erreur, rollback toutes les modifications
    WHEN OTHERS THEN
        ROLLBACK;
        RAISE;
END $$;
