#!/usr/bin/env python3
"""Generate randomized Go positions as SGF + rendered image pairs."""

from __future__ import annotations

import argparse
import math
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

try:
    from PIL import Image, ImageColor, ImageDraw
except ImportError as exc:  # pragma: no cover
    raise SystemExit(
        "Pillow is required. Install with: pip install pillow"
    ) from exc


Coord = Tuple[int, int]


@dataclass(frozen=True)
class Theme:
    board: str
    line: str
    hoshi: str
    black_stone: str
    white_stone: str
    black_outline: str
    white_outline: str
    shadow: str


THEMES: Dict[str, Theme] = {
    "classic": Theme(
        board="#E0B76E",
        line="#3D2A10",
        hoshi="#3D2A10",
        black_stone="#151515",
        white_stone="#F4F4F4",
        black_outline="#000000",
        white_outline="#A8A8A8",
        shadow="#00000044",
    ),
    "slate": Theme(
        board="#D4D8DC",
        line="#2B3136",
        hoshi="#2B3136",
        black_stone="#1D2226",
        white_stone="#FBFCFF",
        black_outline="#050708",
        white_outline="#A9B1BA",
        shadow="#0000003A",
    ),
    "night": Theme(
        board="#2C2F36",
        line="#C7CCD5",
        hoshi="#C7CCD5",
        black_stone="#0C0D10",
        white_stone="#F2F4F8",
        black_outline="#000000",
        white_outline="#BBC1CB",
        shadow="#0000006A",
    ),
    "mint": Theme(
        board="#BFDCC5",
        line="#1D4030",
        hoshi="#1D4030",
        black_stone="#142119",
        white_stone="#F2FFF5",
        black_outline="#030604",
        white_outline="#9EBAA5",
        shadow="#0000003A",
    ),
}


SGF_LETTERS = "abcdefghijklmnopqrstuvwxyz"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate random Go positions and export SGF + image in numbered folders."
    )
    parser.add_argument("--cases", type=int, default=20, help="How many positions to generate.")
    parser.add_argument(
        "--output-dir", type=Path, default=Path("generated_positions"), help="Output root directory."
    )
    parser.add_argument("--start-index", type=int, default=1, help="Case numbering start.")
    parser.add_argument("--board-size", type=int, default=19, help="Board size (e.g., 9, 13, 19).")
    parser.add_argument("--min-stones", type=int, default=30, help="Minimum total stones.")
    parser.add_argument("--max-stones", type=int, default=180, help="Maximum total stones.")
    parser.add_argument("--black-ratio", type=float, default=0.5, help="Black stone ratio [0,1].")
    parser.add_argument("--seed", type=int, default=None, help="Random seed for reproducibility.")

    parser.add_argument(
        "--theme",
        choices=sorted(THEMES.keys()),
        default="classic",
        help="Named visual theme.",
    )
    parser.add_argument("--list-themes", action="store_true", help="Print available themes and exit.")
    parser.add_argument("--show-coordinates", action="store_true", help="Draw coordinate labels around board.")

    parser.add_argument("--cell-size", type=int, default=48, help="Pixels per board cell before supersampling.")
    parser.add_argument("--margin", type=int, default=54, help="Outer margin around board in pixels.")
    parser.add_argument("--line-width", type=int, default=2, help="Grid line width in pixels.")
    parser.add_argument("--hoshi-radius", type=int, default=4, help="Star point dot radius in pixels.")
    parser.add_argument("--stone-padding", type=float, default=0.09, help="Stone padding as fraction of cell.")
    parser.add_argument("--supersample", type=int, default=2, help="Render upscaled then downsample for quality.")

    parser.add_argument(
        "--image-format",
        choices=["png", "jpeg", "webp"],
        default="png",
        help="Output image format.",
    )
    parser.add_argument("--quality", type=int, default=95, help="JPEG/WEBP quality (1-100).")
    parser.add_argument("--png-compress-level", type=int, default=3, help="PNG compression level (0-9).")

    parser.add_argument("--image-name", default="position", help="Image filename stem.")
    parser.add_argument("--sgf-name", default="position", help="SGF filename stem.")
    return parser.parse_args()


def validate_args(args: argparse.Namespace) -> None:
    if args.cases < 1:
        raise SystemExit("--cases must be >= 1")
    if args.board_size < 2:
        raise SystemExit("--board-size must be >= 2")
    if args.board_size > len(SGF_LETTERS):
        raise SystemExit(f"--board-size must be <= {len(SGF_LETTERS)}")
    max_points = args.board_size * args.board_size
    if args.min_stones < 0 or args.max_stones < 0:
        raise SystemExit("--min-stones and --max-stones must be >= 0")
    if args.min_stones > args.max_stones:
        raise SystemExit("--min-stones must be <= --max-stones")
    if args.max_stones > max_points:
        raise SystemExit("--max-stones cannot exceed board area")
    if not 0 <= args.black_ratio <= 1:
        raise SystemExit("--black-ratio must be in [0, 1]")
    if args.cell_size < 8:
        raise SystemExit("--cell-size must be >= 8")
    if args.margin < 0:
        raise SystemExit("--margin must be >= 0")
    if args.line_width < 1:
        raise SystemExit("--line-width must be >= 1")
    if args.hoshi_radius < 1:
        raise SystemExit("--hoshi-radius must be >= 1")
    if not 0 <= args.stone_padding < 0.5:
        raise SystemExit("--stone-padding must be in [0, 0.5)")
    if args.supersample < 1:
        raise SystemExit("--supersample must be >= 1")
    if not 1 <= args.quality <= 100:
        raise SystemExit("--quality must be in [1, 100]")
    if not 0 <= args.png_compress_level <= 9:
        raise SystemExit("--png-compress-level must be in [0, 9]")


def sgf_coord(x: int, y: int) -> str:
    return f"{SGF_LETTERS[x]}{SGF_LETTERS[y]}"


def create_position(rng: random.Random, board_size: int, min_stones: int, max_stones: int, black_ratio: float) -> Tuple[List[Coord], List[Coord]]:
    all_coords = [(x, y) for y in range(board_size) for x in range(board_size)]
    rng.shuffle(all_coords)

    total = rng.randint(min_stones, max_stones)
    picked = all_coords[:total]

    black_count = int(round(total * black_ratio))
    black_count = max(0, min(total, black_count))

    rng.shuffle(picked)
    black = picked[:black_count]
    white = picked[black_count:]
    return black, white


def build_sgf(board_size: int, black: Sequence[Coord], white: Sequence[Coord], seed: int | None, case_num: int) -> str:
    parts = ["(;FF[4]GM[1]CA[UTF-8]AP[go-position-generator:1.0]", f"SZ[{board_size}]", "KM[6.5]", "RU[Japanese]"]
    if seed is not None:
        parts.append(f"C[seed={seed};case={case_num}]")

    black_nodes = "".join(f"AB[{sgf_coord(x, y)}]" for x, y in sorted(black))
    white_nodes = "".join(f"AW[{sgf_coord(x, y)}]" for x, y in sorted(white))
    parts.append(black_nodes)
    parts.append(white_nodes)
    parts.append(")")
    return "".join(parts)


def star_points(board_size: int) -> List[Coord]:
    if board_size < 7:
        return []
    if board_size % 2 == 1:
        c = board_size // 2
    else:
        c = None

    if board_size >= 19:
        low = 3
    elif board_size >= 13:
        low = 3
    else:
        low = 2

    high = board_size - 1 - low
    points: List[Coord] = [(low, low), (low, high), (high, low), (high, high)]
    if c is not None:
        points.extend([(c, low), (c, high), (low, c), (high, c), (c, c)])

    dedup = sorted(set(points))
    return [p for p in dedup if 0 <= p[0] < board_size and 0 <= p[1] < board_size]


def draw_go_board(
    board_size: int,
    black: Sequence[Coord],
    white: Sequence[Coord],
    theme: Theme,
    cell_size: int,
    margin: int,
    line_width: int,
    hoshi_radius: int,
    stone_padding: float,
    supersample: int,
    show_coordinates: bool,
) -> Image.Image:
    scale = supersample
    cell = cell_size * scale
    m = margin * scale
    lw = line_width * scale
    hr = hoshi_radius * scale

    board_px = (board_size - 1) * cell
    w = board_px + 2 * m
    h = board_px + 2 * m

    image = Image.new("RGBA", (w, h), ImageColor.getrgb(theme.board))
    draw = ImageDraw.Draw(image, "RGBA")

    line_rgb = ImageColor.getrgb(theme.line)
    hoshi_rgb = ImageColor.getrgb(theme.hoshi)

    for i in range(board_size):
        p = m + i * cell
        draw.line([(m, p), (m + board_px, p)], fill=line_rgb, width=lw)
        draw.line([(p, m), (p, m + board_px)], fill=line_rgb, width=lw)

    for x, y in star_points(board_size):
        cx = m + x * cell
        cy = m + y * cell
        draw.ellipse([(cx - hr, cy - hr), (cx + hr, cy + hr)], fill=hoshi_rgb)

    stone_r = int(cell * (0.5 - stone_padding))
    shadow_offset = max(1, int(cell * 0.04))

    def draw_stones(stones: Sequence[Coord], fill: str, outline: str) -> None:
        fill_rgb = ImageColor.getrgb(fill)
        outline_rgb = ImageColor.getrgb(outline)
        shadow = ImageColor.getcolor(theme.shadow, "RGBA")

        for x, y in stones:
            cx = m + x * cell
            cy = m + y * cell
            shadow_box = [
                (cx - stone_r + shadow_offset, cy - stone_r + shadow_offset),
                (cx + stone_r + shadow_offset, cy + stone_r + shadow_offset),
            ]
            draw.ellipse(shadow_box, fill=shadow)
            stone_box = [(cx - stone_r, cy - stone_r), (cx + stone_r, cy + stone_r)]
            draw.ellipse(stone_box, fill=fill_rgb, outline=outline_rgb, width=max(1, lw // 2))

    draw_stones(black, theme.black_stone, theme.black_outline)
    draw_stones(white, theme.white_stone, theme.white_outline)

    if show_coordinates:
        labels = [chr(ord("A") + i + (1 if i >= 8 else 0)) for i in range(board_size)]
        text_color = line_rgb
        for i, label in enumerate(labels):
            x = m + i * cell
            draw.text((x - cell * 0.15, m - cell * 0.8), label, fill=text_color)
            draw.text((x - cell * 0.15, m + board_px + cell * 0.25), label, fill=text_color)
        for i in range(board_size):
            val = str(board_size - i)
            y = m + i * cell
            draw.text((m - cell * 0.8, y - cell * 0.2), val, fill=text_color)
            draw.text((m + board_px + cell * 0.25, y - cell * 0.2), val, fill=text_color)

    if supersample > 1:
        image = image.resize((w // supersample, h // supersample), Image.Resampling.LANCZOS)

    return image.convert("RGB")


def save_image(image: Image.Image, target: Path, image_format: str, quality: int, png_compress_level: int) -> None:
    fmt = image_format.upper()
    kwargs = {}
    if image_format == "png":
        kwargs["compress_level"] = png_compress_level
    elif image_format in {"jpeg", "webp"}:
        kwargs["quality"] = quality

    image.save(target, format=fmt, **kwargs)


def print_themes() -> None:
    for name, t in THEMES.items():
        print(
            f"{name}: board={t.board} line={t.line} black={t.black_stone} white={t.white_stone}"
        )


def main() -> None:
    args = parse_args()
    if args.list_themes:
        print_themes()
        return

    validate_args(args)

    rng = random.Random(args.seed)
    out_root = args.output_dir
    out_root.mkdir(parents=True, exist_ok=True)

    digits = max(4, len(str(args.start_index + args.cases - 1)))

    for i in range(args.cases):
        case_number = args.start_index + i
        folder = out_root / f"case_{case_number:0{digits}d}"
        folder.mkdir(parents=True, exist_ok=True)

        black, white = create_position(
            rng=rng,
            board_size=args.board_size,
            min_stones=args.min_stones,
            max_stones=args.max_stones,
            black_ratio=args.black_ratio,
        )

        sgf = build_sgf(
            board_size=args.board_size,
            black=black,
            white=white,
            seed=args.seed,
            case_num=case_number,
        )
        sgf_path = folder / f"{args.sgf_name}.sgf"
        sgf_path.write_text(sgf, encoding="utf-8")

        image = draw_go_board(
            board_size=args.board_size,
            black=black,
            white=white,
            theme=THEMES[args.theme],
            cell_size=args.cell_size,
            margin=args.margin,
            line_width=args.line_width,
            hoshi_radius=args.hoshi_radius,
            stone_padding=args.stone_padding,
            supersample=args.supersample,
            show_coordinates=args.show_coordinates,
        )

        ext = "jpg" if args.image_format == "jpeg" else args.image_format
        img_path = folder / f"{args.image_name}.{ext}"
        save_image(
            image=image,
            target=img_path,
            image_format=args.image_format,
            quality=args.quality,
            png_compress_level=args.png_compress_level,
        )

    print(f"Generated {args.cases} case folders in: {out_root}")


if __name__ == "__main__":
    main()
