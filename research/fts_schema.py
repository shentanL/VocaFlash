import sqlite3
c = sqlite3.connect("backend/app/data/cartoon_lines.db")
print(c.execute("PRAGMA table_info(cartoon_fts)").fetchall())
