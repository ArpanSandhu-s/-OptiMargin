-- Run once in pgAdmin Query Tool connected to postgres as your local admin.
-- Use your own password, not the example below.
CREATE ROLE optimargin_app WITH LOGIN PASSWORD 'CHANGE_THIS_PASSWORD';
-- Execute CREATE DATABASE separately if pgAdmin wraps the first statement in a transaction.
CREATE DATABASE optimargin OWNER optimargin_app;
