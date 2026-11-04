import sqlite3, time
p = "backend/app/data/cartoon_lines.db"
c = sqlite3.connect(p, timeout=30)
t0 = time.time()
c.execute("DROP TABLE IF EXISTS cartoon_fts")
c.execute("CREATE VIRTUAL TABLE cartoon_fts USING fts5(line, content='')")
c.execute("INSERT INTO cartoon_fts(rowid, line) SELECT id, line FROM cartoon_lines")
c.commit()
print("fts rebuilt:", c.execute("SELECT COUNT(*) FROM cartoon_fts").fetchone()[0], "in %.1fs" % (time.time()-t0))
print("zombies in fts:", c.execute("SELECT COUNT(*) FROM cartoon_fts WHERE cartoon_fts MATCH 'zombies'").fetchone()[0])
c.close()
