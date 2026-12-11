import sqlite3
from pathlib import Path
DATABASE = Path(__file__).parent / "database" / "slay_the_spire_2_offline.db"

# The _get_character_id method might be able to replaced by inner Join, not quite sure

def create_database(db_path=DATABASE):
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON")
    cur = conn.cursor()

    # Characters
    cur.execute("""
    CREATE TABLE IF NOT EXISTS characters (
        id INTEGER PRIMARY KEY,
        name TEXT UNIQUE NOT NULL
    )
    """)

    # Runs
    cur.execute("""
    CREATE TABLE IF NOT EXISTS runs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,

        character_id INTEGER NOT NULL,

        won INTEGER NOT NULL,
        floor_reached INTEGER NOT NULL,
        run_time_seconds INTEGER NOT NULL,
        ascension INTEGER NOT NULL,
        file_name TEXT NOT NULL,

        FOREIGN KEY(character_id)
            REFERENCES characters(id)
    )
    """)

    # Card statistics
    cur.execute("""
    CREATE TABLE IF NOT EXISTS card_stats (
        card_name TEXT NOT NULL,
        character_id INTEGER NOT NULL,

        times_picked INTEGER NOT NULL DEFAULT 0,
        times_skipped INTEGER NOT NULL DEFAULT 0,

        deck_wins INTEGER NOT NULL DEFAULT 0,
        deck_losses INTEGER NOT NULL DEFAULT 0,

        PRIMARY KEY (card_name, character_id),

        FOREIGN KEY(character_id)
            REFERENCES characters(id)
    )
    """)

    # Enemy death statistics
    cur.execute("""
    CREATE TABLE IF NOT EXISTS enemy_deaths (
        character_id INTEGER NOT NULL,
        enemy_name TEXT NOT NULL,

        death_count INTEGER NOT NULL DEFAULT 0,

        PRIMARY KEY (character_id, enemy_name),

        FOREIGN KEY(character_id)
            REFERENCES characters(id)
    )
    """)

    # Files Holder for no repeat file reads
    cur.execute("""
    CREATE TABLE IF NOT EXISTS handled_files(
        file_path TEXT PRIMARY KEY,
        processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # Indexes

    # Website will frequently query runs by character
    cur.execute("""
    CREATE INDEX IF NOT EXISTS idx_runs_character
    ON runs(character_id)
    """)

    # Website will frequently query card stats by character
    cur.execute("""
    CREATE INDEX IF NOT EXISTS idx_card_stats_character
    ON card_stats(character_id)
    """)

    # Populate characters
    cur.executemany("""
    INSERT OR IGNORE INTO characters (id, name)
    VALUES (?, ?)
    """, [
        (1, "Ironclad"),
        (2, "Silent"),
        (3, "Defect"),
        (4, "Regent"),
        (5, "Necrobinder"),
        (6, "Curse"),
        (7, "Colorless"),
        (8, "Event"),
        (9, "Quest"),
    ])

    conn.commit()
    conn.close()

def insert_run_data(data, file_name, db_path=DATABASE):
    con = sqlite3.connect(db_path)
    cur = con.cursor()
    _store_run_data(data, cur, file_name)
    _store_enemy_death(data, cur)
    _store_card_stats(data, cur) #This is done but need to populate table first

    con.commit()
    con.close()

def _store_run_data(data, cursor: sqlite3.Cursor, file_name: str):
    id = _get_character_id(data["character_name"], cursor)
    cursor.execute("""
        INSERT INTO runs (character_id, floor_reached, run_time_seconds, ascension, won, file_name)
        VALUES (?, ?, ?, ?, ?, ?)
         """, (id, data["floor_reached"], data["run_time_sec"], data["ascension"], data["won"], file_name.stem))
    
def _store_enemy_death(data, cursor:sqlite3.Cursor):
    # Get the enemy name and character id related to the death
    c_id = _get_character_id(data["character_name"], cursor)
    enemy = data["enemy_name"].replace("ENCOUNTER.", "")

    cursor.execute("""
        INSERT INTO enemy_deaths (character_id, enemy_name, death_count)
        VALUES (?, ?, 1)
        ON CONFLICT(character_id, enemy_name)
        DO UPDATE SET
        death_count = death_count + 1
                   """, (c_id, enemy))

def _store_card_stats(data, cursor: sqlite3.Cursor):
    #c_id = _get_character_id(data["character_name"], cursor)
    won = 0
    loss = 0
    if data["won"]:
        won += 1
    else:
        loss += 1
        
    for card in data["cards"]:  
        name = card["name"].replace("CARD.", "")
        multi_name = name.split("_")
        new_name: str = ""
        for n in multi_name:
            new_name = new_name + n.capitalize()  
        if card["picked"]:
            cursor.execute("""
                UPDATE card_stats
                SET times_picked = times_picked + ?,
                deck_wins = deck_wins + ?,
                deck_losses = deck_losses + ?
                WHERE ? = card_name
                """, (1, won, loss, new_name))
        else:
            cursor.execute("""
                UPDATE card_stats
                SET times_skipped = times_skipped + ?
                WHERE ? = card_name
                """, (1, new_name))
   
# This could just be an sql procdeure but a method does the same thing i think
def _get_character_id(character_name: str, cursor: sqlite3.Cursor):
    name = character_name.replace("CHARACTER.", "").capitalize()
    cursor.execute("""
        SELECT id
        FROM characters
        WHERE name = ?
                   """, (name,))
    return cursor.fetchone()[0]

def insert_card_data(card_name, character_name, cursor):
    id = _get_character_id(character_name, cursor)
    cursor.execute("""
    INSERT OR IGNORE INTO card_stats (card_name, character_id)
    VALUES(?,?)
     """, (card_name, id))