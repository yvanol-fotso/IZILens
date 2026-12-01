-- sudo -u postgres psql -f postgres-setup.sql   (changer le mot de passe avant !)
CREATE ROLE izilens_app LOGIN PASSWORD 'MOT_DE_PASSE_FORT';
CREATE DATABASE izilens OWNER izilens_app ENCODING 'UTF8';
