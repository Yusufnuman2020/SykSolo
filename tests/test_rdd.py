from skymind.vision.rdd2022 import voc_to_yolo_lines, convert_dir

XML = """<annotation><size><width>600</width><height>600</height></size>
<object><name>D40</name><bndbox><xmin>100</xmin><ymin>200</ymin><xmax>200</xmax><ymax>300</ymax></bndbox></object>
<object><name>D44</name><bndbox><xmin>0</xmin><ymin>0</ymin><xmax>10</xmax><ymax>10</ymax></bndbox></object>
<object><name>D00</name><bndbox><xmin>0</xmin><ymin>0</ymin><xmax>600</xmax><ymax>60</ymax></bndbox></object>
</annotation>"""


def test_voc_to_yolo(tmp_path):
    (tmp_path / "a.xml").write_text(XML)
    lines = voc_to_yolo_lines(tmp_path / "a.xml")
    assert lines[0] == "3 0.250000 0.416667 0.166667 0.166667"
    assert lines[1].startswith("0 0.500000 0.050000 1.000000") and len(lines) == 2   # D44 atlandi
    assert convert_dir(tmp_path, tmp_path / "out") == 1
