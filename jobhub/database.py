import sqlite3

from .config import ACTIVE_DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
    --- general data
    id INTEGER PRIMARY KEY,
    source TEXT NOT NULL,
    country TEXT NOT NULL,
    external_id TEXT NOT NULL,
    
    --- job data
    title TEXT NOT NULL,
    location TEXT,
    company TEXT,
    url TEXT NOT NULL,
    
    --- timestamps
    first_seen TEXT NOT NULL,
    last_seen TEXT NOT NULL,
    
    UNIQUE (source, country, external_id)
)
"""


#Achtung!! Hier muss man extrem genau auf die korrekte Reihenfolge achten
UPSERT = """
INSERT INTO jobs (
    source, country, external_id,
    title, location, company, url,
    first_seen, last_seen
) VALUES (
    :source, :country, :external_id,
    :title, :location, :company, :url,
    :first_seen, :last_seen
)
ON CONFLICT (source, country, external_id) DO UPDATE SET
    title = excluded.title,
    company = excluded.company,
    url = excluded.url,
    location = excluded.location,
    last_seen = excluded.last_seen
WHERE excluded.last_seen >= jobs.last_seen
"""

def connect_db(db_path=ACTIVE_DB_PATH):
    return sqlite3.connect(db_path)

def initialize_db(connection):
    with connection:
        connection.execute(SCHEMA)

def save_jobs(connection, jobs, seen_at):
    rows = [
        dict(job, first_seen=seen_at, last_seen=seen_at)
        for job in jobs
    ]
    with connection:
        connection.executemany(UPSERT, rows)