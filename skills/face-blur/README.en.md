# Face mosaic (face-blur)

[中文](README.md) | **English**

Finds the faces in a picture or a film with the face detector built into Windows 10/11 (Windows.Media.FaceAnalysis.FaceDetector) and covers them with a mosaic. It is called through PowerShell: no model to download, and pictures and films are never uploaded anywhere.

## What it does

- `blur_faces_in_image(src, dst)`: covers the faces in one picture with a mosaic and saves it as a new file; the original is not touched. A very wide picture is first shrunk to 960 pixels wide for detection (small faces need enough pixels, but a large picture is slow) and the positions found are mapped back to the original. A cut-out PNG keeps its transparency.
- `blur_faces(src, dst)`: covers the faces in a film with a mosaic (output is H.264); the sound is copied unchanged. One frame is checked every 0.2 s; the frames between two samples are covered with the faces of both samples, with the boxes enlarged a little, so a face that moves between samples stays covered.
- All samples go to the detector in one batch (PowerShell is started only once).
- The mosaic covers 30% more than the face box, a little more upwards for the forehead and hair; the blocks are about a ninth of the covered width (at least 6 pixels).
- Honest reporting: for a film it reports how many frames were checked and how many had faces; it **never claims "every face was covered"**. When the detector cannot be run (not Windows, detector unusable) it says why: for a picture no file is written; for a film an unchanged copy is written and the result says it was not done.

## Where to use it

- Covering passers-by's faces before sharing event photos, street scenes or shop videos.
- A "privacy" step in an editing workflow.
- Anywhere photos must be processed entirely on the computer and cannot be sent to the cloud.

## Install

```bash
pip install -r requirements.txt
```

Needs `numpy` and `Pillow`; films (`blur_faces`) also need `av` (PyAV). The detection itself is Windows' own feature: Windows 10 or 11 with PowerShell (built in). Some Windows N editions need the "Media Feature Pack" installed first.

Copy the `face_blur/` folder into your project and import it.

## Quick start

```python
from face_blur import blur_faces_in_image, blur_faces

print(blur_faces_in_image("group.jpg", "group_blurred.jpg"))
# {'ok': True, 'faces': 3, 'boxes': [(412, 180, 96, 96), ...], 'path': 'group_blurred.jpg'}

print(blur_faces("street.mp4", "street_blurred.mp4"))
# {'ok': True, 'samples': 150, 'with_faces': 121, 'faces': 2}
```

You can also run `python example.py` (it shows the mosaic and runs the detector once on a picture with no face), or `python example.py your_photo.jpg` to process a photo of your own.

## API

### `available() -> bool`

`True` on Windows.

### `blur_faces_in_image(src, dst, *, grow=0.3) -> dict`

Covers the faces in `src` with a mosaic and saves the result as `dst` (format by extension; transparency is dropped when saving a JPG). On success:

```python
{"ok": True, "faces": 2, "boxes": [(x, y, w, h), ...], "path": "out.png"}
```

`faces` of 0 means the detector ran but found no face; `dst` is still written (the same picture as the original). On failure nothing is written:

```python
{"ok": False, "reason": "not_windows"}
```

`reason` is one of: `not_windows`, `no_detector` (the detector could not be run), `not_an_image`, `same_file` (`dst` is `src`; overwriting the original is refused).

### `blur_faces(src, dst) -> dict`

Processes a film; needs PyAV. Returns:

```python
{"ok": True, "samples": 50, "with_faces": 31, "faces": 2}
```

`samples` is how many frames were checked, `with_faces` how many of them had faces, and `faces` the most faces seen in one frame. When the detector cannot be run, `dst` is an unchanged copy of `src` and the result is `{"ok": False, "reason": "no_detector" or "not_windows", "samples": n}`.

### `detect(pictures, *, timeout=900.0) -> list[list[tuple]] | None`

Hands a list of PIL images to the Windows detector and returns, for each picture, its face boxes `(x, y, w, h)`; `None` when it cannot be run.

### `pixelate(img, box, *, grow=0.3)`

Covers, on the RGB uint8 numpy array `img`, the area of `box` (x, y, w, h) enlarged by `grow` with a mosaic, **rewriting `img` in place**. An area that is too small (under 4 pixels) is left alone.

### `grown_box(box, shape, *, grow=0.3) -> tuple | None`

The area the mosaic actually covers, `(x0, y0, x1, y1)`, clipped to a picture of `shape` (height, width); `None` when the area is too small.

### `scale_boxes(boxes, factor) -> list`

Maps face boxes found on a shrunk picture back to the original's pixels.

### `parse_frames(data, count) -> list | None`

Reads the JSON the PowerShell script writes (handling PowerShell unwrapping one-element lists); when the number of pictures does not match it returns `None`, never "no faces". Usually not called directly.

### Constants

- `SAMPLE_EVERY = 0.2`: seconds between the frames checked in a film.
- `DETECT_WIDTH = 960`: the width a picture is shrunk to before detection.

## Limits and notes

- Detection works only on Windows 10/11; on other systems you only get the reason, and no mosaic.
- Faces the detector cannot see are not covered: profiles, small faces far away, half-hidden faces, masks or unusual angles may all be missed. **Where privacy matters, always check the result yourself.**
- Only faces are detected; number plates, house numbers, text on screens and other personal details are not handled.
- A film is checked only every 0.2 s, so a very fast-moving face may briefly show between samples.
- A film is re-encoded as H.264 (CRF 21) with a slight loss of quality; frames without faces are not redrawn but are still re-encoded.
- For detection, pictures are written in grey to the system temporary folder and deleted afterwards.
- Differences from the original code:
  - The original only had `blur_faces` for films; this adds `blur_faces_in_image` for a single picture, and splits reading the detector's answer (`parse_frames`), the covered area (`grown_box`) and the coordinate mapping (`scale_boxes`) into functions that can be tested on their own.
  - The original reported `no_detector` whenever the detector could not be run; here it reports `not_windows` when the system is not Windows.

## Running the tests

From the repository root or inside this folder:

```bash
python -m pytest skills/face-blur     # from the repository root
python -m pytest                      # inside skills/face-blur
```

The mosaic drawing, box handling and the picture and film flows (with the detector stood in) run on any system; the film tests need PyAV and are skipped without it. The test that really calls the Windows detector runs only on Windows and only checks that "a picture with no face has no face found"; no photo of a real person is included in the tests.

## Origin and licence

This skill comes from the "Xiaoyan AI" (小言 AI) project and is released under the MIT licence. The original module is `app/media/face_blur.py`. Detection uses Windows' own Windows.Media.FaceAnalysis API; this repository neither contains nor distributes any detection model.
