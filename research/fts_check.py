import sqlite3
c = sqlite3.connect("backend/app/data/cartoon_lines.db")
print("fts has zombies:", c.execute("SELECT COUNT(*) FROM cartoon_fts WHERE cartoon_fts MATCH 'zombies'").fetchone()[0])
print("fts total:", c.execute("SELECT COUNT(*) FROM cartoon_fts").fetchone()[0])
print("db total:", c.execute("SELECT COUNT(*) FROM cartoon_lines").fetchone()[0])
print("db adventure:", c.execute("SELECT COUNT(*) FROM cartoon_lines WHERE video_key IS NOT NULL AND video_key != ''").fetchone()[0])
