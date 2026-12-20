"""Aspect guard: a photo must NEVER be stretched or squeezed (owner 2026-12-15, the "skev" Andersson Widén post).

Every tool that scales a photo goes through this module:
  cover(im, W, H, fx, fy)   crop to the target ratio around a focus point, then scale. Never distorts.
  scale(im, (w, h), what)   scale, but stop with a clear error if the ratio changes more than TOL (1 %).
  check(src, dst, what)     the bare ratio comparison, for sizes computed elsewhere (ffmpeg, HTML, ...).
  save_jpeg(im, path)       save a finished post image with the ASPECT-OK stamp that ig_publish.py requires.
  verify_post(data, kind)   what ig_publish.py runs on the downloaded image before it uploads anything.
"""
import io, sys
from PIL import Image

TOL = 0.01  # max relative difference between source and output width/height ratio
STAMP = b'ASPECT-OK v1'  # JPEG comment written only by save_jpeg()
SIZES = {'feed': (1080, 1350), 'story': (1080, 1920)}


class AspectError(SystemExit):
    """Raised (as a SystemExit, so CLI tools stop with a non-zero code) when a photo would be distorted."""


def ratio_error(src, dst):
    (sw, sh), (dw, dh) = src, dst
    if min(sw, sh, dw, dh) <= 0:
        raise AspectError(f'ASPECT GUARD: invalid size {src} -> {dst}')
    return abs((sw / sh) / (dw / dh) - 1)


def check(src, dst, what='photo'):
    e = ratio_error(src, dst)
    if e > TOL:
        raise AspectError(
            f'ASPECT GUARD: {what} would be distorted {e:.1%} ({src[0]}x{src[1]} -> {dst[0]}x{dst[1]}). '
            f'Do NOT publish. Crop to the target ratio first (tools/aspect.py cover()), never resize to a new ratio.')
    return e


def scale(im, size, what='photo', resample=Image.LANCZOS):
    size = (int(size[0]), int(size[1]))
    check(im.size, size, what)
    return im.resize(size, resample)


def cover(im, W, H, fx=0.5, fy=0.5, what='photo'):
    """Centre-crop (around focus fx, fy as fractions of the source) to W:H, then scale to exactly W x H."""
    sw, sh = im.size
    if sw / sh > W / H:
        cw, ch = round(sh * W / H), sh
    else:
        cw, ch = sw, round(sw * H / W)
    l = min(max(round(fx * sw - cw / 2), 0), sw - cw)
    u = min(max(round(fy * sh - ch / 2), 0), sh - ch)
    return scale(im.crop((l, u, l + cw, u + ch)), (W, H), what)


def save_jpeg(im, path, **kw):
    """Save a FINISHED post image (photo already scaled through this module) with the stamp ig_publish checks."""
    kw.setdefault('quality', 92)
    kw.setdefault('subsampling', 0)
    im.convert('RGB').save(path, 'JPEG', comment=STAMP, **kw)
    return path


def verify_post(data, kind='feed'):
    """Pre-upload check on the exact bytes Instagram will fetch. Returns (w, h) or raises AspectError."""
    try:
        im = Image.open(io.BytesIO(data))
        im.load()
    except Exception as e:
        raise AspectError(f'ASPECT GUARD: could not read the image ({e}). Not published.')
    want = SIZES[kind]
    if im.size != want:
        raise AspectError(f'ASPECT GUARD: {kind} image is {im.size[0]}x{im.size[1]}, must be {want[0]}x{want[1]}. '
                          f'Instagram would crop or letterbox it. Not published.')
    if STAMP not in (im.info.get('comment') or b''):
        raise AspectError('ASPECT GUARD: image lacks the ASPECT-OK stamp, so it was not made by a guarded tool '
                          '(make_post/make_quote/make_history/kantlöpning via tools/aspect.py save_jpeg). '
                          'Re-render it with the tools. Not published.')
    return im.size


if __name__ == '__main__':  # python3 tools/aspect.py <image> [feed|story]: check a local file
    print(verify_post(open(sys.argv[1], 'rb').read(), sys.argv[2] if len(sys.argv) > 2 else 'feed'))
