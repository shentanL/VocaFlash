import io
# 1) core: random_line
p = "backend/app/core/cartoon.py"
s = io.open(p, encoding="utf-8").read()
anchor = "    def videos_list(self) -> list[dict]:"
fn = '''    def random_line(self, with_video_only: bool = False) -> Optional[dict]:
        """随机一条真实台词（with_video_only=True 优先带原声片段的）。"""
        conn = self._get_conn()
        if conn is None:
            return None
        where = "WHERE line NOT LIKE '%/%'"
        if with_video_only:
            where += " AND video_key IS NOT NULL AND video_key != '' AND start_time IS NOT NULL"
        try:
            row = conn.execute(
                "SELECT show, season, episode, title, year, line, video_key, start_time, end_time "
                "FROM cartoon_lines " + where + " ORDER BY RANDOM() LIMIT 1").fetchone()
        except Exception:
            return None
        if not row:
            return None
        return {"show": row[0], "season": row[1], "episode": row[2], "title": row[3],
                "year": row[4], "line": row[5], "score": 0,
                "video_key": row[6], "start_time": row[7], "end_time": row[8]}

'''
assert anchor in s
s = s.replace(anchor, fn + anchor, 1)
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("core random_line OK")

# 2) router: /random
p2 = "backend/app/routers/cartoon.py"
s2 = io.open(p2, encoding="utf-8").read()
anchor2 = '@router.get("/clip")'
add = '''@router.get("/random")
def random_line(request: Request, with_video: int = 0):
    """随机一条真实台词（with_video=1 时优先带原声片段）。"""
    return _svc(request).random_line(with_video_only=bool(with_video))


'''
assert anchor2 in s2
s2 = s2.replace(anchor2, add + anchor2, 1)
io.open(p2, "w", encoding="utf-8", newline="").write(s2)
print("router /random OK")
