# Go Screenshot Maker

Generate many randomized Go positions, render each position as an image, and store each case in its own numbered folder with:
- the SGF file
- the matching board image

## Requirements

- Python 3.9+
- Pillow

Install dependency:

```bash
pip install pillow
```

## Basic usage

```bash
python3 generate_go_positions.py --cases 100
```

This creates:

```text
generated_positions/
  case_0001/
    position.sgf
    position.png
  case_0002/
    position.sgf
    position.png
  ...
```

## Browser UI (static)

Use the local command builder in your browser:

```bash
python3 -m http.server 8000
```

Then open:

```text
http://localhost:8000/index.html
```

Set your options, copy the generated command, and run it in the terminal.

## Useful options

- `--output-dir`: output root directory
- `--start-index`: starting case number
- `--board-size`: 9, 13, 19, etc.
- `--min-stones` / `--max-stones`: random density range
- `--black-ratio`: black/white split
- `--seed`: deterministic generation
- `--theme`: `classic`, `slate`, `night`, `mint`
- `--list-themes`: print available themes
- `--show-coordinates`: draw A-T / 19-1 labels
- `--cell-size`, `--margin`, `--line-width`, `--hoshi-radius`, `--stone-padding`: board render controls
- `--supersample`: quality boost (render upscaled then downsample)
- `--image-format`: `png`, `jpeg`, `webp`
- `--quality`: for JPEG/WEBP
- `--png-compress-level`: for PNG
- `--image-name` / `--sgf-name`: custom filenames

## Examples

Generate 500 19x19 positions in JPEG quality 92 using `night` theme:

```bash
python3 generate_go_positions.py \
  --cases 500 \
  --board-size 19 \
  --theme night \
  --image-format jpeg \
  --quality 92 \
  --output-dir dataset_jpeg
```

Generate reproducible 13x13 set with coordinate labels:

```bash
python3 generate_go_positions.py \
  --cases 50 \
  --board-size 13 \
  --min-stones 20 \
  --max-stones 90 \
  --seed 12345 \
  --show-coordinates \
  --theme mint
```
