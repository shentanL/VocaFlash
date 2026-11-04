import yaml, sys
sys.path.insert(0, "backend")
from pathlib import Path
data = yaml.safe_load(Path(r"backend/.venv/Lib/site-packages/rapidocr/default_models.yaml").read_text(encoding="utf-8"))
rec = data["onnxruntime"]["PP-OCRv5"]["rec"]
for k in ("ch_PP-OCRv5_rec_server", "ch_PP-OCRv5_rec_mobile", "ch_PP-OCRv5_det_server"):
    v = rec.get(k) or data["onnxruntime"]["PP-OCRv5"]["det"].get(k)
    if v:
        print(k, "->", v)
