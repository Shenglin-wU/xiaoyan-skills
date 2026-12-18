# Clear pictures for print (image-enhance)

[中文](README.md) | **English**

Brings blurred or too-small posters, flyers, photos and illustrations up to print quality: real pixels are added (not just a DPI label), the file is saved at 300 DPI, and you can ask directly for a print size in centimetres. **No generative AI is used**, so text is never rewritten.

## What it does

- Four ways of processing:
  - `poster` (posters, flyers, slides - pictures with words): softened edges are only made steep again, and the result always lies between the darkest and lightest pixel nearby - no white halo and no new strokes; the words stay the words. Generative AI enlargers "guess" strokes and have been seen turning 「全台」 into 「金台」 and 「2026」 into 「2020」, so text pictures are never given to AI.
  - `photo`: enlarged in doubling steps up to the target size (no jaggies), then sharpened by size; a cut-out PNG keeps its transparency, and the colour junk left under its transparent pixels is cleaned away (otherwise it bleeds into the hair as a coloured fringe once enlarged).
  - `illustration`: non-local-means denoising in tiles; measured colour change about 0.5% and edge correlation about 0.97 - blotches go, shapes stay.
  - `auto`: decided by a "text reader" function you pass in: 4 or more characters read means a poster, anything else a photo.
- How much un-blurring is applied follows how blurred the picture already is (`blur_score`): forcing sharpness onto an already sharp low-resolution picture (an AI-made poster, say) only makes ripples around the text, so it gets almost none.
- The size is given as a factor, a long edge in pixels, or "the long side of the print in cm"; pictures are only enlarged, never shrunk.
- Saving: text, line art and cut-outs are saved as PNG (JPG rings around strokes and cannot keep transparency), plain photos as high-quality JPG; all are marked 300 DPI.
- **The original is not touched**: the result is a new file, and when a file of that name already exists `_1`, `_2`... is used instead - nothing is ever overwritten.
- Print-size check (`print_check`): is this picture clear enough at this size? The DPI needed follows the viewing distance (up to A3, held in the hand, needs 300 DPI; a large canvas seen from about three times its size needs far less).
- Vector tracing (`vectorize`, needs vtracer): traces an illustration with flat colours into an SVG that scales without limit, and adds a `viewBox` so Illustrator, Canva and print software can scale it.

## Where to use it

- A client's poster or flyer is too small and blurred; bring it to 300 DPI before sending it to print.
- Photos downloaded or taken with a phone to be printed at A4, A3 or large format.
- AI-made illustrations with blotches, to be cleaned before printing.
- Turning a shop logo into a vector file.

## Install

```bash
pip install -r requirements.txt
```

Needs `numpy`, `Pillow` and `opencv-python`; `vectorize` also needs `vtracer` (without it only vector tracing is unavailable, and it says why). Copy the `image_enhance/` folder into your project and import it.

## Quick start

```python
from image_enhance import enhance_file, print_check

print(print_check((600, 250), 20.0))     # good enough to print 20 cm wide?
# {'actual_dpi': 76, 'needed_dpi': 300, 'enough': False, 'scale_needed': 3.94, ...}

r = enhance_file("poster.jpg", kind="poster", print_cm=20)
print(r["path"], r["new_width"], r["new_height"], r["print_cm"], r["dpi"])
# poster_clear_2362x984.png 2362 984 (20.0, 8.3) 300
```

`kind="auto"` needs a text reader, for example this repository's [windows-ocr](../windows-ocr) skill:

```python
from windows_ocr import read_lines
r = enhance_file("unknown.jpg", kind="auto", print_cm=30, read_text=read_lines)
print(r["kind"], r["chosen_by"])         # poster text_found
```

You can also run `python example.py` (it draws a small blurred poster and makes it printable at 20 cm), or `python example.py your_picture.jpg` (the result is saved beside the original).

## API

### `enhance_file(src, dst=None, *, kind="auto", scale=None, long_edge=None, print_cm=None, strength=0.6, denoise=3, dpi=300, read_text=None) -> dict`

Processes one picture and saves it as a new file. Give one of three sizes: `scale` (factor), `long_edge` (long edge in pixels) or `print_cm` (long side of the print in cm, converted at `dpi`). Without `dst` the result goes beside the original, named `<name>_clear_<w>x<h>.png/.jpg` (`_tidy_` for illustrations). Returns:

```python
{"width": 600, "height": 250, "new_width": 2362, "new_height": 984, "transparent": False,
 "kind": "poster", "scale": 3.937, "sharpness_before": 0.69, "deblur": 0.7,
 "sharpness_after": 0.95, "path": "...", "dpi": 300, "print_cm": (20.0, 8.3)}
```

A cut-out photo adds `edge_cleaned: True`; an illustration returns `colour_change_pct` (mean colour change in percent), `edge_correlation` (likeness of the lines) and `denoise`; `auto` adds `chosen_by` (`text_found`, `no_text`, `text_not_readable`, `no_text_reader`).

Errors (file not found, not a picture, unknown kind, `strength` outside 0-1, a result that would overwrite the original, over 200 megapixels once enlarged) raise `EnhanceError` with a Traditional Chinese message saying what to do.

### `enhance(path, *, kind="poster", scale=1.0, strength=0.6, denoise=3, read_text=None) -> (PIL.Image, dict)`

Processes without saving, returning the result and its description. `strength` is the clarity (0.6 recommended; above 0.8 white edges appear round the letters), `denoise` the illustration denoising strength (1-12).

### `choose_kind(path, read_text=None) -> (kind, why)`

The `auto` decision: `read_text(path)` returns lines of text (or `None` when it cannot read). 4 or more characters → `("poster", "text_found")`; without a reader the picture is always treated as a photo and the reason says so - it never guesses.

### `save(img, target, *, kind, dpi=300) -> Path`

Saves and marks the DPI. Only an RGB picture saved as `.jpg/.jpeg` becomes a JPG (quality 97, no chroma subsampling); everything else is saved as PNG (the extension becomes `.png`).

### `target_scale(size, *, scale=None, long_edge=None, print_cm=None, dpi=300) -> float`

The enlargement factor, never below 1. Example: `target_scale((1000, 500), print_cm=42)` → `4.961` (A3's long side, 42 cm, is 4961 pixels at 300 DPI).

### `print_check(size, width_cm, height_cm=None, distance_m=None) -> dict`

```python
{"width_cm": 21.0, "height_cm": 29.7, "actual_dpi": 300, "needed_dpi": 300, "enough": True,
 "distance_m": 0.89, "pixels_needed": (2480, 3508), "scale_needed": 1.0}
```

Without a height, the picture's own proportions are used; without a viewing distance, anything with a long side up to 50 cm counts as held in the hand (300 DPI), and larger pieces are judged from three times their long side.

### Other functions

- `printable_cm(size, dpi=300)`: how many centimetres these pixels print at the given DPI.
- `dpi_for_distance(distance_m)`: the DPI needed from that distance (the eye resolves about one arc minute; twice that as a margin).
- `vectorize(path, out, *, colors=8, speckle=4, corner=90, segment=6.0)`: traces into an SVG and returns the number of paths, the file size and `photo_like` (`True` when the picture looks like a photo: a photo traces into rings of flat colour, so this warns first).
- `add_viewbox(path, w, h)`, `photo_likeness(img)`, `blur_score(img)`, `deblur_dose(score)`, `crisp(arr, strength)`, `clean_edge(rgb, alpha)`, `enlarge(img, w, h)`, `change_report(before, after)`, `load(path)`: the building blocks of the steps above, usable on their own.

### Constants

- `DPI = 300`, `KINDS = ("poster", "photo", "illustration")`, `AUTO = "auto"`, `IMAGE_SUFFIXES` (supported extensions).

## Limits and notes

- This is not AI super-resolution: the added pixels come from smooth enlarging plus edge treatment, and **no detail the original lacks is invented**. A very blurred or very small original still looks soft once enlarged - just without jaggies or obviously soft edges.
- Text pictures are not guaranteed to be unchanged: the processing only steepens edges and never redraws strokes, but words already too blurred to read stay unreadable. To check, read the text with OCR before and after and compare (for example `compare` from the windows-ocr skill).
- `auto` needs a text reader passed in; this skill does no text recognition itself.
- No AI face restoration or AI enlarging (such as GFPGAN or Real-ESRGAN), and no colour management, CMYK conversion or bleed; follow your print shop's specifications before printing.
- Vector tracing suits illustrations and logos with flat colours only; a photo traces into rings of flat colour.
- Very large pictures use a lot of memory (illustration denoising is already done in tiles); anything over 200 megapixels once enlarged is refused.
- Differences from the original code:
  - In the original, the `auto` decision lived in the caller and was tied to Windows OCR; here it is `choose_kind` with a `read_text` parameter, so any way of reading text can be used.
  - `enhance_file` is new: it wraps "work out the size, process, save as a new file, never overwrite" into one step, which was in the caller.
  - `vtracer` is optional: without it only `vectorize` is unavailable, and it says why.
  - The original compared the text read by OCR before and after processing and put that in its reply; that is not included here (see above to combine it yourself).

## Running the tests

From the repository root or inside this folder:

```bash
python -m pytest skills/image-enhance     # from the repository root
python -m pytest                          # inside skills/image-enhance
```

The tests use posters, photos, cut-outs and illustrations drawn by the program, and check that the output really is 300 DPI, the pixel size matches the print size in centimetres, the original has not changed by a single byte, the junk under a cut-out's edge is cleaned away, an illustration's colours hardly change, and no file is overwritten. The vector tracing test needs vtracer and is skipped without it.

## Origin and licence

This skill comes from the "Xiaoyan AI" (小言 AI) project and is released under the MIT licence. The original module is `app/media/image_enhance.py`. The runtime dependencies numpy, Pillow, opencv-python and vtracer are under their own licences and are installed by the user.
