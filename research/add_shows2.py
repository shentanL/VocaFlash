import io
# 1) router: /shows
p = "backend/app/routers/cartoon.py"
s = io.open(p, encoding="utf-8").read()
anchor2 = '@router.get("/random")'
add = '''@router.get("/shows")
def shows(request: Request):
    """扫描 cartoon_videos/ 全部剧集（整集观看用）。"""
    return {"shows": _svc(request).list_shows()}


'''
assert anchor2 in s
s = s.replace(anchor2, add + anchor2, 1)
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("router /shows OK")

# 2) main.py 挂载 cartoon_videos 静态
p2 = "backend/app/main.py"
s2 = io.open(p2, encoding="utf-8").read()
old = "        media_dir = Path(__file__).resolve().parent.parent / \"media_clips\"  # backend/media_clips（与 cartoon.py 一致）"
new = ("        video_dir = Path(__file__).resolve().parent.parent / \"cartoon_videos\"  # 整集动漫视频\n"
       "        video_dir.mkdir(exist_ok=True)\n"
       "        app.mount(\"/cartoon_videos\", StaticFiles(directory=str(video_dir)), name=\"cartoon_videos\")\n"
       "        media_dir = Path(__file__).resolve().parent.parent / \"media_clips\"  # backend/media_clips（与 cartoon.py 一致）")
assert old in s2
s2 = s2.replace(old, new, 1)
io.open(p2, "w", encoding="utf-8", newline="").write(s2)
print("main.py mount cartoon_videos OK")
