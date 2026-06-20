from PIL import Image
from scripts.sheet import make_contact_sheet


def _img(path, size=(200, 300), color=(120, 120, 200)):
    Image.new("RGB", size, color).save(path)


def test_contact_sheet_dimensions(tmp_path):
    a = tmp_path / "a.png"; b = tmp_path / "b.png"
    _img(a); _img(b)
    out = tmp_path / "sheet.png"
    make_contact_sheet([a, b], out, cols=3, thumb=(320, 480), pad=16)
    assert out.exists()
    sheet = Image.open(out)
    assert sheet.size == (3 * 320 + 4 * 16, 1 * 480 + 2 * 16)


def test_contact_sheet_missing_image_uses_placeholder(tmp_path):
    out = tmp_path / "sheet.png"
    make_contact_sheet([tmp_path / "nope.png"], out, cols=1, thumb=(100, 100), pad=10)
    assert out.exists()
