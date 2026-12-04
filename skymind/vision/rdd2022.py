"""RDD2022 (Pascal VOC XML) -> YOLO etiket formati donusumu. Veri seti indirilmez; kullanici kendi indirir:
https://github.com/sekilab/RoadDamageDetector (veri baglantilari orada). Sinifler: D00 boyuna, D10 enine, D20 timsah, D40 cukur."""
from __future__ import annotations
import xml.etree.ElementTree as ET
from pathlib import Path

RDD_TO_CLASS = {"D00": "boyuna_catlak", "D10": "enine_catlak", "D20": "timsah_catlak", "D40": "cukur"}
CLASS_NAMES = ["boyuna_catlak", "enine_catlak", "timsah_catlak", "cukur"]


def voc_to_yolo_lines(xml_path: str | Path) -> list[str]:
    root = ET.parse(xml_path).getroot()
    w, h = int(root.findtext("size/width")), int(root.findtext("size/height"))
    lines = []
    for obj in root.iter("object"):
        cls = RDD_TO_CLASS.get(obj.findtext("name", "").strip())
        if cls is None:      # D43/D44 gibi digerleri atlanir
            continue
        bb = obj.find("bndbox")
        x1, y1, x2, y2 = (float(bb.findtext(k)) for k in ("xmin", "ymin", "xmax", "ymax"))
        cx, cy, bw, bh = (x1 + x2) / 2 / w, (y1 + y2) / 2 / h, (x2 - x1) / w, (y2 - y1) / h
        lines.append(f"{CLASS_NAMES.index(cls)} {cx:.6f} {cy:.6f} {bw:.6f} {bh:.6f}")
    return lines


def convert_dir(xml_dir: str | Path, out_dir: str | Path) -> int:
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    n = 0
    for x in sorted(Path(xml_dir).glob("*.xml")):
        (out / f"{x.stem}.txt").write_text("\n".join(voc_to_yolo_lines(x)) + "\n")
        n += 1
    return n


def write_dataset_yaml(path: str | Path, root: str) -> None:
    names = "\n".join(f"  {i}: {n}" for i, n in enumerate(CLASS_NAMES))
    Path(path).write_text(f"path: {root}\ntrain: images/train\nval: images/val\nnames:\n{names}\n")
