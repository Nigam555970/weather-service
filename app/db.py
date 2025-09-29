import sqlite3
from typing import List, Tuple, Dict
from datetime import datetime, timedelta

DB_FILE = "weather.db"

def get_db_connection(db_file: str = DB_FILE):
    """Establishes and returns a SQLite connection."""
    conn = sqlite3.connect(db_file)
    conn.row_factory = sqlite3.Row
    return conn

def create_db_table(db_file: str = DB_FILE):
    """Creates the weather data table if it doesn't exist."""
    conn = get_db_connection(db_file)
    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS weather_data (
                timestamp TEXT PRIMARY KEY,
                temperature_2m REAL,
                relative_humidity_2m REAL
            );
        """)
        conn.commit()
    finally:
        conn.close()

def insert_weather_data(data: List[Tuple[str, float, float]], db_file: str = DB_FILE):
    """Inserts or replaces a batch of weather records."""
    conn = get_db_connection(db_file)
    try:
        conn.executemany("""
            INSERT OR REPLACE INTO weather_data (timestamp, temperature_2m, relative_humidity_2m)
            VALUES (?, ?, ?);
        """, data)
        conn.commit()
    finally:
        conn.close()

def fetch_last_48_hours(db_file: str = DB_FILE) -> List[Dict]:
    """Fetches data from the last 48 hours."""
    limit_time = (datetime.now() - timedelta(hours=48)).isoformat(timespec='seconds')
    conn = get_db_connection(db_file)
    try:
        cursor = conn.execute("""
            SELECT timestamp, temperature_2m, relative_humidity_2m 
            FROM weather_data 
            WHERE timestamp >= ?
            ORDER BY timestamp ASC;
        """, (limit_time,))
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()
