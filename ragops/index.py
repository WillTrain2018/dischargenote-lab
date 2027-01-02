"""Builds search indexes side by side. One row, in live_index, says which is in use."""
import json
from datetime import date

from app.settings import ROOT, SETTINGS
from ragops.embed import SIZE, embed

TABLES = f"""
CREATE TABLE guidelines (
    doc_id text, version int, title text, body text,
    status text,               -- draft, current or superseded
    owner text,
    expires_on date,           -- NULL means no end date
    PRIMARY KEY (doc_id, version)
);
CREATE TABLE builds (
    id serial PRIMARY KEY, note text, embedding text,
    status text DEFAULT 'building',      -- building, finished or bad
    created_at timestamptz DEFAULT now()
);
CREATE TABLE passages (
    build_id int REFERENCES builds, doc_id text, version int,
    body text, embedding vector({SIZE}),
    PRIMARY KEY (build_id, doc_id, version)
);
CREATE TABLE live_index (
    only_row boolean PRIMARY KEY DEFAULT true CHECK (only_row),
    build_id int NOT NULL REFERENCES builds
);
CREATE TABLE switch_log (
    id serial PRIMARY KEY, from_build int, to_build int NOT NULL,
    who text NOT NULL, reason text NOT NULL, at timestamptz DEFAULT now()
);
"""

# Which guidelines belong in a new index? This goes after WHERE in the queries below.
# %(today)s is filled in with today's date.
# --- gap 11a ---
BELONGS = """
    status = 'current'
    AND (expires_on IS NULL OR expires_on > %(today)s)
"""
# --- end 11a ---


def load(name):
    return [json.loads(line) for line in open(ROOT / "data" / name) if line.strip()]


def setup(db):
    """Start again: empty tables, the guidelines, and build 1 already live."""
    # Name the schema, or PostgreSQL may find and drop a table of the same name somewhere else.
    schema = db.execute("SELECT current_schema()").fetchone()[0]
    for table in ("switch_log", "live_index", "passages", "builds", "guidelines"):
        db.execute(f'DROP TABLE IF EXISTS "{schema}".{table}')
    db.execute(TABLES)
    rows = [{**g, "version": 2, "status": "current", "owner": "Clinical education", "expires_on": None}
            for g in load("guidelines.jsonl")]
    for g in rows + load("guideline_history.jsonl"):
        add_guideline(db, g)


def add_guideline(db, g):
    db.execute("INSERT INTO guidelines VALUES (%s, %s, %s, %s, %s, %s, %s)",
               (g["id"], g["version"], g["title"], g["text"], g["status"], g["owner"], g["expires_on"]))


def first_build(db):
    """The index an old script made, before anyone had rules. It copies everything."""
    build_id = build(db, "made by the old script", belongs="TRUE")
    db.execute("INSERT INTO live_index (build_id) VALUES (%s)", (build_id,))
    db.execute("INSERT INTO switch_log (to_build, who, reason) VALUES (%s, 'old script', 'first index')", (build_id,))
    return build_id


def update_guideline(db, name):
    """Publish a new version of a guideline, from data/guideline_updates.jsonl."""
    g = next(u for u in load("guideline_updates.jsonl") if u["name"] == name)
    with db.transaction():
        db.execute("UPDATE guidelines SET status = 'superseded' WHERE doc_id = %s AND status = 'current'", (g["id"],))
        version = db.execute("SELECT max(version) + 1 FROM guidelines WHERE doc_id = %s", (g["id"],)).fetchone()[0]
        add_guideline(db, {**g, "version": version, "status": "current"})
    return f"{g['id']} version {version}"


def build(db, note, embedding=None, belongs=None, stop_after=None):
    """Make a new index beside the live one, and return its number. Users see no change."""
    embedding = embedding or SETTINGS["rag"]["embedding"]
    build_id = db.execute("INSERT INTO builds (note, embedding) VALUES (%s, %s) RETURNING id",
                          (note, embedding)).fetchone()[0]
    rows = db.execute("SELECT doc_id, version, title, body FROM guidelines "
                      f"WHERE {belongs or BELONGS} ORDER BY doc_id, version", {"today": date.today()}).fetchall()
    for done, (doc_id, version, title, body) in enumerate(rows):
        if done == stop_after:
            return build_id                      # as if the job had crashed: still 'building'
        text = f"{title}: {body}"
        db.execute("INSERT INTO passages VALUES (%s, %s, %s, %s, %s)",
                   (build_id, doc_id, version, text, embed(text, embedding)))
    db.execute("UPDATE builds SET status = 'finished' WHERE id = %s", (build_id,))
    return build_id


def live_build(db):
    return db.execute("SELECT build_id FROM live_index").fetchone()[0]


def search(db, task, k=3, build_id=None, embedding=None):
    """The k closest passages in one build, or in the live one. <=> is pgvector's distance."""
    vector = embed(task, embedding or SETTINGS["rag"]["embedding"])
    return db.execute("""
        SELECT doc_id, version, body, round((1 - (embedding <=> %(v)s::vector))::numeric, 2)::float AS score
        FROM passages
        WHERE build_id = %(build)s
        ORDER BY embedding <=> %(v)s::vector, doc_id, version
        LIMIT %(k)s""", {"v": vector, "build": build_id or live_build(db), "k": k}).fetchall()


def missing_documents(db, build_id):
    """Guidelines that belong in the index but are not in this build, as a sorted list of ids."""
    # --- gap 11b ---
    rows = db.execute(f"""
        SELECT g.doc_id
        FROM guidelines g
        LEFT JOIN passages p
               ON p.doc_id = g.doc_id AND p.version = g.version AND p.build_id = %(build)s
        WHERE {BELONGS}
          AND p.doc_id IS NULL
        ORDER BY g.doc_id
    """, {"build": build_id, "today": date.today()})
    return [row[0] for row in rows]
    # --- end 11b ---
