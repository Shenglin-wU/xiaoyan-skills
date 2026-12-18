# Text effects (text-effects)

[中文](README.md) | **English**

Draws the letters themselves as variety-show text, neon, gradient, 3D, sticker, soft glow or white-with-black-outline effects. Nothing depends on a colour block behind the words, so the text stays readable over any picture.

## What it does

- Seven letter effects (`LOOKS`), all built by stacking the same set of glyph silhouettes: offsets give 3D depth, blur gives a glow, a vertical gradient gives the fill:

| Name | Chinese name | Look |
|---|---|---|
| `variety` | 綜藝字 (variety-show text) | thick white outline + dark 3D drop shadow + inner stroke |
| `neon` | 霓虹發光字 (neon glow) | two layers of glow in the main colour + a thin bright edge |
| `gradient` | 漸層字 (gradient) | gradient fill, light at the top and dark at the bottom + dark edge + soft drop shadow |
| `extrude` | 立體字 (extruded 3D) | solid sides stacked towards the lower right |
| `sticker` | 貼紙字 (sticker) | thick white rim + drop shadow; white text is switched to a vivid main colour automatically |
| `glow` | 柔光字 (soft glow) | a soft dark glow, readable even on a flat picture |
| `outline` | 白字黑邊 (white with black outline) | the most common subtitle style (dark text gets a white outline instead) |

- "Gleam": any effect can add a diagonal flash of light sweeping across the letters; `shine` goes step by step from 0 to `SHINE_STEPS-1`, left to right.
- `render_text`: give it the text, font, size and effect, and it returns an RGBA image on a transparent background. It automatically finds a font that can display Chinese on Windows / macOS / Linux.
- `choose`: picks the effects for the title and the subtitles from what a video contains (kind, pace, mood, brightness of the picture).
- `compose`: the lower-level function that lets you apply the effects to your own layout (per-character colours, typewriter effect, letters bouncing one by one).

## Where to use it

- Short-video subtitles, big opening titles, cover titles.
- Any image generator where text sits right on a photo and must stay clear (posters, thumbnails, memes).

## Install

```bash
pip install -r requirements.txt   # numpy, Pillow
```

Chinese text needs a Chinese font on the computer: Windows ships with Microsoft JhengHei (msjh.ttc / msjhbd.ttc);
macOS ships with PingFang; on Linux install Noto Sans CJK (for example `apt install fonts-noto-cjk`).
You can also name a font file with the environment variable `TEXT_EFFECTS_FONT`, or pass its path straight to `render_text`.

## Quick start

```python
from text_effects import render_text

img = render_text("今晚夜市真的超好吃", size=96, look="variety", tone="#ff4fa0")
img.save("title.png")                         # PNG with a transparent background

photo.alpha_composite(img, (40, 600))         # overlay it on an RGBA photo
```

(The sample text 「今晚夜市真的超好吃」 means "The night market tonight is super tasty".)

Run the example (writes every effect, how each looks over a busy background, and a few steps of the gleam sweeping across, to `out/` in this folder):

```bash
python example.py
```

## API

### `render_text(text, font_path=None, size=96, look="variety", *, fill=(255,255,255), tone=(255,79,160), shine=-1, align="center", line_gap=None, font_index=0, trim=True)`

- `text`: one or more lines of text (`"\n"` between lines).
- `font_path`: path to a font file (.ttf / .otf / .ttc). With `None` it looks one up with `find_cjk_font(bold=True)`,
  and if none is found it uses Pillow's built-in font (letters and digits only).
- `size`: the type size in pixels, at least 4.
- `look`: one of `LOOKS`; any other name raises `ValueError`.
- `fill`: the colour of the letters; `tone`: the main colour, from which the outline, 3D depth and glow are derived. Both accept `"#rrggbb"`,
  `"#rrggbbaa"`, `(r, g, b)` or `(r, g, b, a)`.
- `shine`: the gleam position, `0` to `SHINE_STEPS-1`; `-1` means no gleam.
- `align`: for several lines, `"left"`, `"center"` or `"right"`.
- `line_gap`: line spacing in pixels, by default a quarter of the text height.
- `font_index`: which font in a .ttc font collection.
- `trim`: with `True`, crops the empty space around it (leaving 2 px); with `False`, keeps the full margins for the outline, depth and glow.
- Returns: a `PIL.Image` in `RGBA` mode.

```python
img = render_text("限時特價", look="neon", tone=(0, 200, 255), size=80)
img.size    # e.g. (419, 181), depending on the font
```

(「限時特價」 means "limited-time offer".)

### `find_cjk_font(bold=False)`

Returns the path (a string) of a font file that can display Chinese, or `None` when none is found.
Order: the `TEXT_EFFECTS_FONT` environment variable → on Windows msjh / msyh / MingLiU / NSimSun →
on macOS PingFang / Heiti / Hiragino → on Linux Noto Sans CJK / WenQuanYi. With `bold=True` bold faces come first.

```python
find_cjk_font()          # 'C:\\Windows\\Fonts\\msjh.ttc'
find_cjk_font(bold=True) # 'C:\\Windows\\Fonts\\msjhbd.ttc'
```

### `compose(paint, size, look, fill, hot, tone, px, shine=-1)`

The lower-level function. You supply `paint(draw, colour, stroke_width, stroke_colour, dx, dy)`, which draws the text in its place on
`draw` (a `PIL.ImageDraw`): when `colour` is `None`, use the text's own colours (`fill`, or `hot` for words you want to stress);
when a colour is given, draw the "silhouette" of the whole text in that colour with a stroke of `stroke_width`; `dx`, `dy` are the offset.
`size` is the canvas `(width, height)` and `px` is the type size (which sets the outline thickness, depth and glow size).
Returns an RGBA image of size `size`. This lets you keep your own layout (per-character colours, a typewriter reveal, letters bouncing one by one).

### `choose(kind, energy, mood, luma, key_seed)`

Picks `(title effect, subtitle effect)` from what a video contains:

- `kind`: the kind of video, for example `"montage"`, `"talking_head"`, `"narrated"`, `"scenic"`, `"screen"`.
- `energy`: `"high"`, `"low"`, `"calm"`, and so on.
- `mood`: `"cheerful"`, `"calm"`, `"tech"`, `"warm"`, and so on.
- `luma`: the average brightness of the subtitle area, 0 to 255; below 60 counts as a dark picture and leans towards neon or glow.
- `key_seed`: an integer. Use the same value for the same video and the result stays fixed; a different value switches between the few effects that suit.

```python
choose("montage", "high", "cheerful", 120, 3)   # ('sticker', 'extrude')
```

### `vivid(tone)`, `pop_colour(tone)`, `body_fill(look, fill, tone)`

- `vivid`: turns the main colour into a vivid one suitable for 3D depth and outlines (yellows and olives become orange-red so they don't look muddy).
- `pop_colour`: the colour for words to stress, distinct from the main colour (warm red when the main colour is yellow, otherwise yellow).
- `body_fill`: when sticker text is white it is switched to the vivid main colour (white letters on a white rim would vanish); other effects keep the original colour.

### Constants

- `LOOKS`: the names of the seven effects.
- `ZH`: a Chinese description of each effect.
- `SHINE_STEPS = 12`: how many steps the gleam takes to sweep across.

## Limits and caveats

- Emoji are not handled: ordinary Chinese fonts have no emoji and draw them as boxes. The original project has a separate module that draws emoji with Windows' "Segoe UI Emoji",
  which was not ported here because it is Windows-only.
- There is no automatic line wrapping; break lines yourself with `"\n"`.
- When no Chinese font is found, Pillow's built-in font is used and Chinese turns into boxes; install a font or pass `font_path`.
- The `glow` effect's glow is dark, so on a transparent background it looks like a shadow; the effect only shows once it is laid over a photo.
- Each call draws several silhouette layers and applies a Gaussian blur; a long line of large text (200 px or more) takes about 0.1 to 0.5 seconds per image.

## Running the tests

```bash
# from the repo root
python -m pytest skills/text-effects
# or inside this folder
python -m pytest
```

## Origin and licence

This skill comes from the "Xiaoyan AI" (小言 AI) project and is released under the MIT licence. The effects code is original; no third-party code was ported.
The weights in `choose` are based on Xiaoyan AI's observation of the subtitle styles in 100 high-view short videos (white with a black outline was the most common, followed by coloured outlines and variety-show text).
The fonts used by the example come from your operating system, are not distributed with this skill, and are licensed as each font is.
