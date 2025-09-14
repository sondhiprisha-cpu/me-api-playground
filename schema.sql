CREATE TABLE IF NOT EXISTS profile (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT NOT NULL,
    education TEXT,
    github TEXT,
    linkedin TEXT,
    portfolio TEXT
);
CREATE TABLE IF NOT EXISTS skills ( id INTEGER PRIMARY KEY, name TEXT UNIQUE );
CREATE TABLE IF NOT EXISTS projects ( id INTEGER PRIMARY KEY, title TEXT NOT NULL, description TEXT, link TEXT );
CREATE TABLE IF NOT EXISTS project_skills ( project_id INTEGER, skill_id INTEGER, PRIMARY KEY(project_id, skill_id) );
CREATE TABLE IF NOT EXISTS work ( id INTEGER PRIMARY KEY, company TEXT NOT NULL, role TEXT NOT NULL, duration TEXT, description TEXT );
