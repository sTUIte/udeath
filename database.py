import sqlite3
from pathlib import Path
from datetime import datetime as datetime_t
from datetime import timezone

class UDeathDatabase:
    def __init__(self, path: str, **kwargs):
        self.sql_instance = sqlite3.connect(path)
        self.cursor = self.sql_instance.cursor()

    def initialize(self):
        version = self.cursor.execute(
            "PRAGMA user_version"
        ).fetchone()[0]

        if version < 1:
            self.cursor.execute("""
                CREATE TABLE IF NOT EXISTS deadlines(
                    id INTEGER PRIMARY KEY,
                    title TEXT NOT NULL UNIQUE,
                    description TEXT,
                    deadline INTEGER NOT NULL,
                    completed INTEGER NOT NULL DEFAULT 0
                )
            """)

            self.cursor.execute("PRAGMA user_version=1")
    
        self.sql_instance.commit()

    def add_deadline(self, deadline: datetime_t, title: str, desc: str = ""):
        if deadline.tzinfo is None or deadline.utcoffset() is None:
            raise ValueError("deadline must be timezone-aware")

        self.cursor.execute(
            "INSERT INTO deadlines (title, description, deadline) VALUES (?,?,?)",
            (title, desc, int(deadline.astimezone(timezone.utc).timestamp()))
        )

        self.sql_instance.commit()

    def remove_deadline(self, id: int = -1, title: str = ""):
        if id == -1 and title == "":
            raise ValueError("there must be an id or a title to remove")
    
        conditions = []
        params = []
        
        if id != -1:
            conditions.append("id = ?")
            params.append(id)
    
        if title:
            conditions.append("title = ?")
            params.append(title)
    
        query = f"""
            DELETE FROM deadlines
            WHERE {" AND ".join(conditions)}
        """

        self.cursor.execute(query, params)
        self.sql_instance.commit()
    
        return self.cursor.rowcount > 0

    def complete_deadline(self, id: int):
        self.cursor.execute(
            "UPDATE deadlines SET completed = 1 WHERE id = ?",
            (id,)
        )
        self.sql_instance.commit()
    
        return self.cursor.rowcount > 0

    def get_pending(self):
        return self.cursor.execute("""
            SELECT * FROM deadlines 
            WHERE completed = 0 
            ORDER BY deadline ASC
        """).fetchall()

    def get_completed(self):
        return self.cursor.execute("""
            SELECT * FROM deadlines 
            WHERE completed = 1 
            ORDER BY deadline ASC
        """).fetchall()

    def get_deadline(self, id: int):
        return self.cursor.execute(
            "SELECT * FROM deadlines WHERE id = ?",
            (id,)
        ).fetchone()
