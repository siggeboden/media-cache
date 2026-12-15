"""Aspect guard tests (owner 2026-12-15: a landscape press photo was published squeezed to 4:5).
run: python3 -m pytest -q tests/"""
import io, os, subprocess, sys, json
import pytest
from PIL import Image, ImageDraw
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(R, 'tools'))
import aspect


def circle_photo(w, h):
    """A photo with a perfect circle in the middle: if anything stretches it, it stops being round."""
    im = Image.new('RGB', (w, h), (200, 200, 200))
    d = ImageDraw.Draw(im); r = min(w, h) // 4
    d.ellipse((w // 2 - r, h // 2 - r, w // 2 + r, h // 2 + r), fill=(0, 0, 0))
    return im


def circle_wh(im):
    """Width and height of the dark blob (the circle) in an image."""
    g = im.convert('L').point(lambda v: 255 if v < 60 else 0)
    l, t, r, b = g.getbbox()
    return r - l, b - t


def test_cover_crops_landscape_without_distortion():
    out = aspect.cover(circle_photo(1500, 1000), 1080, 1350)
    assert out.size == (1080, 1350)
    w, h = circle_wh(out)
    assert abs(w / h - 1) < 0.02  # still a circle


@pytest.mark.parametrize('src', [(1500, 1000), (800, 2000), (1080, 1350), (4000, 3000)])
def test_cover_any_shape(src):
    assert aspect.cover(circle_photo(*src), 1080, 1350).size == (1080, 1350)


def test_scale_refuses_the_old_bug():
    with pytest.raises(aspect.AspectError, match='distorted'):
        aspect.scale(circle_photo(1500, 1000), (1080, 1350))  # exactly what happened on 2026-12-15


def test_scale_allows_rounding():
    aspect.scale(circle_photo(1501, 1000), (1080, 720))  # < 1 %, fine


def jpeg(im, stamped):
    b = io.BytesIO()
    if stamped: aspect.save_jpeg(im, b)
    else: im.save(b, 'JPEG')
    return b.getvalue()


def test_verify_post():
    ok = Image.new('RGB', (1080, 1350))
    assert aspect.verify_post(jpeg(ok, True)) == (1080, 1350)
    with pytest.raises(aspect.AspectError, match='stamp'):
        aspect.verify_post(jpeg(ok, False))
    with pytest.raises(aspect.AspectError, match='must be 1080x1350'):
        aspect.verify_post(jpeg(Image.new('RGB', (1080, 1080)), True))
    assert aspect.verify_post(jpeg(Image.new('RGB', (1080, 1920)), True), 'story') == (1080, 1920)


def test_fx_keeps_landscape_photo_round(tmp_path):
    src = tmp_path / 'src.jpg'; out = tmp_path / 'bg.jpg'
    circle_photo(1500, 1000).save(src)
    subprocess.run([sys.executable, os.path.join(R, 'tools/fx.py'), str(src), str(out)], check=True)
    im = Image.open(out)
    assert im.size == (1080, 1350)
    w, h = circle_wh(im.crop((150, 150, 930, 1200)))  # skip the vignette edges
    assert abs(w / h - 1) < 0.03


def render(tmp_path, img_css):
    circle_photo(1500, 1000).save(tmp_path / 'p.jpg')
    (tmp_path / 'p.html').write_text(f'<html><body style="margin:0"><img src="p.jpg" style="display:block;width:1080px;height:1350px;{img_css}"></body></html>')
    return subprocess.run(['node', os.path.join(R, 'tools/render.js'), str(tmp_path / 'p.html'), str(tmp_path / 'p.png')],
                          capture_output=True, text=True)


def test_render_refuses_stretched_img(tmp_path):
    r = render(tmp_path, '')
    assert r.returncode == 3 and 'ASPECT GUARD' in r.stderr
    assert not (tmp_path / 'p.png').exists()


def test_render_allows_object_fit_cover(tmp_path):
    r = render(tmp_path, 'object-fit:cover')
    assert r.returncode == 0, r.stderr


def test_make_post_landscape_photo_is_stamped_and_round(tmp_path):
    src = tmp_path / 'landscape.jpg'; circle_photo(1500, 1000).save(src)
    spec = dict(slug='zz-test-aspect', tag='Klart', deal='In', name='Test<br>Spelare', position='Mittfältare', age=25,
                third_label='FRÅN', third='Testklubben', photo=str(src))
    (tmp_path / 's.json').write_text(json.dumps(spec))
    out = os.path.join(R, 'posts', 'zz-test-aspect.jpg')
    try:
        subprocess.run([sys.executable, os.path.join(R, 'tools/make_post.py'), str(tmp_path / 's.json')], check=True)
        assert aspect.verify_post(open(out, 'rb').read()) == (1080, 1350)
    finally:
        if os.path.exists(out): os.remove(out)


def test_ig_publish_stops_before_upload(tmp_path):
    bad = tmp_path / 'bad.jpg'; Image.new('RGB', (1080, 1350)).save(bad)  # unstamped
    cap = tmp_path / 'c.txt'; cap.write_text('x')
    r = subprocess.run([sys.executable, os.path.join(R, 'tools/ig_publish.py'), bad.as_uri(), str(cap)],
                       capture_output=True, text=True, env={**os.environ, 'HTTPS_PROXY': 'http://127.0.0.1:9'})
    assert r.returncode != 0 and 'ASPECT GUARD' in r.stderr  # never reached graph.facebook.com
