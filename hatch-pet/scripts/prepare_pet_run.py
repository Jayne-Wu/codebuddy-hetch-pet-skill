#!/usr/bin/env python3
"""Create a CodeBuddy hatch-pet run folder, prompts, and job manifest."""
from __future__ import annotations

import argparse
import json
import math
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path
from PIL import Image, ImageDraw

ATLAS = {"columns": 8, "rows": 9, "cell_width": 192, "cell_height": 208}
ATLAS["width"] = ATLAS["columns"] * ATLAS["cell_width"]
ATLAS["height"] = ATLAS["rows"] * ATLAS["cell_height"]

ROWS = [
    ("idle", 0, 6, "calm resting, breathing, and blinking loop"),
    ("running-right", 1, 8, "rightward drag movement loop"),
    ("running-left", 2, 8, "leftward drag movement loop"),
    ("waving", 3, 4, "greeting or attention gesture"),
    ("jumping", 4, 5, "hover or playful jump"),
    ("failed", 5, 8, "blocked, failed, or cancelled reaction"),
    ("waiting", 6, 6, "waiting for approval, help, or user input"),
    ("running", 7, 6, "active task work or processing"),
    ("review", 8, 6, "ready or completed output review"),
]

STATE_PROMPTS = {
    "idle": "Calm low-distraction resting loop: subtle breathing, tiny blink, slight head/body bob.",
    "running-right": "Dragging-right loop: show directional movement to the right through body and limb poses.",
    "running-left": "Dragging-left loop: show directional movement to the left through body and limb poses.",
    "waving": "Greeting loop: paw or limb down, raised, tilted, and returning in a friendly gesture.",
    "jumping": "Hover jump loop: anticipation, lift, airborne peak, descent, and settle through body height.",
    "failed": "Blocked/failed loop: slumped or deflated reaction with sad or closed eyes.",
    "waiting": "Needs-input loop: expectant asking pose for approval, help, or user input.",
    "running": "Working loop: focused active-task processing, typing, scanning, or concentration.",
    "review": "Ready-review loop: focused inspection with lean, blink, narrowed eyes, head tilt.",
}

STATE_REQUIREMENTS = {
    "idle": [
        "CRITICAL: idle is the low-distraction baseline state.",
        "Use only subtle idle motion: gentle breathing, tiny blink, slight head/body bob.",
        "Keep pet in same pose, facing direction, silhouette, markings, palette, and prop state.",
        "Do not show waving, walking, running, jumping, talking, or large gestures.",
        "Feet, base, or body anchor should remain planted.",
    ],
    "waving": [
        "Show the greeting through paw, hand, wing, or limb pose only.",
        "Do not draw wave marks, motion arcs, or floating effects.",
    ],
    "jumping": [
        "Show the jump through pose and vertical body position only.",
        "Do not draw ground shadows, contact shadows, or drop shadows.",
        "Keep background perfectly flat chroma key.",
    ],
    "failed": [
        "Show failure through slumped pose, drooping limbs, closed or sad eyes.",
        "Tears or small smoke puffs allowed only if attached to the pet silhouette.",
        "Do not draw red X marks, floating symbols, or detached effects.",
    ],
    "waiting": [
        "Show expectant asking pose for user input.",
        "Keep motion patient and readable, distinct from idle and review.",
    ],
    "running": [
        "Show pet actively working/processing: focused posture, busy hands/paws.",
        "Do not show literal running, jogging, sprinting, speed lines, or dust.",
    ],
    "review": [
        "Show review through lean, blink, narrowed eyes, head tilt, or paw position.",
        "Do not add new props unless they exist in the base pet.",
    ],
    "running-right": [
        "Show directional drag movement to the right through body and limb poses.",
        "Movement cadence must alternate visibly across 8 frames.",
        "Do not draw speed lines, dust clouds, or motion trails.",
    ],
    "running-left": [
        "Show directional drag movement to the left through body and limb poses.",
        "Movement cadence must alternate visibly across 8 frames.",
        "Do not draw speed lines, dust clouds, or motion trails.",
    ],
}

NON_DERIVABLE_STATES = {"waving", "jumping", "failed", "waiting", "running", "review"}
PET_SAFE_STYLE = "Pet-safe sprite: compact full-body mascot, readable in a 192x208 cell."

STYLE_PRESETS = {
    "auto": "Infer the most appropriate pet-safe style from the request and reference images.",
    "pixel": "Pixel-art-adjacent digital mascot with chunky silhouette, simple dark outline, limited palette.",
    "plush": "Soft plush toy mascot with rounded stitched forms, fuzzy fabric feel.",
    "clay": "Handmade clay mascot with rounded sculpted forms, soft material texture.",
    "sticker": "Polished sticker mascot with bold clean shapes, crisp outline, flat colors.",
    "flat-vector": "Flat vector-style mascot with simple geometric forms, crisp color areas.",
    "3d-toy": "Stylized 3D toy mascot with smooth rounded forms, simple materials.",
    "painterly": "Painterly mascot with simplified brush texture, readable forms.",
    "brand-inspired": "Brand-inspired mascot using approved public brand cues, avoiding readable text or logos.",
}

CHROMA_KEY_CANDIDATES = [
    ("magenta", "#FF00FF"), ("cyan", "#00FFFF"), ("yellow", "#FFFF00"),
    ("blue", "#0000FF"), ("orange", "#FF7F00"), ("green", "#00FF00"),
]

DEFAULT_PET_NAME = "Sprout"
CANONICAL_BASE_PATH = "references/canonical-base.png"
LAYOUT_GUIDE_DIR = "references/layout-guides"
LAYOUT_GUIDE_SAFE_MARGIN_X = 18
LAYOUT_GUIDE_SAFE_MARGIN_Y = 16


def slugify(value: str) -> str:
    value = re.sub(r"[^a-z0-9]+", "-", value.strip().lower())
    return re.sub(r"-{2,}", "-", value).strip("-")


def display_from_slug(value: str) -> str:
    words = [w for w in re.split(r"[^a-zA-Z0-9]+", value.strip()) if w]
    return " ".join(w.capitalize() for w in words)


def concept_words(value: str) -> list[str]:
    stop_words = {"a", "an", "and", "app", "based", "codex", "digital", "for",
                  "from", "in", "of", "on", "the", "to", "with"}
    return [w.lower() for w in re.findall(r"[a-zA-Z0-9]+", value) if w.lower() not in stop_words]


def infer_name(args: argparse.Namespace, reference_paths: list[Path]) -> str:
    for raw in [args.display_name, args.pet_name]:
        if raw.strip():
            return raw.strip()
    if args.pet_id.strip():
        d = display_from_slug(args.pet_id)
        if d:
            return d
    for raw in [args.pet_notes, args.description, args.brand_name]:
        words = concept_words(raw)
        if words:
            return words[0].capitalize()
    for path in reference_paths:
        d = display_from_slug(path.stem)
        if d:
            return d
    return DEFAULT_PET_NAME


def sentence(value: str) -> str:
    value = " ".join(value.strip().split())
    if value and value[-1] not in ".!?":
        value += "."
    return value


def infer_description(args: argparse.Namespace, reference_paths: list[Path]) -> str:
    if args.description.strip():
        return sentence(args.description)
    if args.pet_notes.strip():
        return sentence(f"A compact CodeBuddy pet: {args.pet_notes}")
    if args.brand_name.strip():
        return sentence(f"A compact CodeBuddy pet inspired by {args.brand_name}")
    if reference_paths:
        return "A compact CodeBuddy pet based on the provided reference image."
    return "A compact original CodeBuddy pet ready for animation."


def infer_pet_notes(args: argparse.Namespace, reference_paths: list[Path]) -> str:
    if args.pet_notes.strip():
        return args.pet_notes.strip()
    if args.description.strip():
        return args.description.strip().rstrip(".")
    if args.brand_name.strip():
        return f"a compact mascot inspired by {args.brand_name.strip()}"
    if reference_paths:
        return "the pet shown in the reference image(s)"
    return "a compact original CodeBuddy pet"


def default_output_dir(pet_id: str) -> Path:
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return Path.cwd() / "output" / "hatch-pet" / f"{pet_id}-{ts}"


def image_metadata(path: Path) -> dict:
    with Image.open(path) as img:
        return {"path": str(path), "width": img.width, "height": img.height, "mode": img.mode, "format": img.format}


def draw_dashed_line(draw: ImageDraw.ImageDraw, start: tuple[int, int], end: tuple[int, int],
                     *, fill: str, dash: int = 8, gap: int = 6) -> None:
    x1, y1 = start
    x2, y2 = end
    step = dash + gap
    if x1 == x2:
        for y in range(min(y1, y2), max(y1, y2), step):
            draw.line((x1, y, x2, min(y + dash, max(y1, y2))), fill=fill)
    elif y1 == y2:
        for x in range(min(x1, x2), max(x1, x2), step):
            draw.line((x, y1, min(x + dash, max(x1, x2)), y2), fill=fill)
    else:
        raise ValueError("only horizontal or vertical lines supported")


def create_layout_guide(path: Path, state: str, frames: int) -> dict:
    width = frames * ATLAS["cell_width"]
    height = ATLAS["cell_height"]
    image = Image.new("RGB", (width, height), "#f7f7f7")
    draw = ImageDraw.Draw(image)
    cell_width = ATLAS["cell_width"]
    for idx in range(frames):
        left = idx * cell_width
        right = left + cell_width - 1
        draw.rectangle((left, 0, right, height - 1), outline="#111111", width=2)
        safe_left = left + LAYOUT_GUIDE_SAFE_MARGIN_X
        safe_top = LAYOUT_GUIDE_SAFE_MARGIN_Y
        safe_right = right - LAYOUT_GUIDE_SAFE_MARGIN_X
        safe_bottom = height - 1 - LAYOUT_GUIDE_SAFE_MARGIN_Y
        draw.rectangle((safe_left, safe_top, safe_right, safe_bottom), outline="#2f80ed", width=2)
        cx = left + cell_width // 2
        cy = height // 2
        draw_dashed_line(draw, (cx, safe_top), (cx, safe_bottom), fill="#b8b8b8")
        draw_dashed_line(draw, (safe_left, cy), (safe_right, cy), fill="#b8b8b8")
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)
    return {"state": state, "path": str(path), "width": width, "height": height, "frames": frames,
            "cell_width": ATLAS["cell_width"], "cell_height": ATLAS["cell_height"],
            "safe_margin_x": LAYOUT_GUIDE_SAFE_MARGIN_X, "safe_margin_y": LAYOUT_GUIDE_SAFE_MARGIN_Y}


def create_layout_guides(run_dir: Path) -> list[dict]:
    guide_dir = run_dir / LAYOUT_GUIDE_DIR
    return [create_layout_guide(guide_dir / f"{state}.png", state, frames) for state, _row, frames, _ in ROWS]


def parse_hex_color(value: str) -> tuple[int, int, int]:
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", value):
        raise SystemExit(f"invalid chroma key: {value}; expected #RRGGBB")
    return tuple(int(value[i:i + 2], 16) for i in (1, 3, 5))


def rgb_to_hex(rgb: tuple[int, int, int]) -> str:
    return f"#{rgb[0]:02X}{rgb[1]:02X}{rgb[2]:02X}"


def color_distance(left: tuple[int, int, int], right: tuple[int, int, int]) -> float:
    return math.sqrt(sum((left[i] - right[i]) ** 2 for i in range(3)))


def sampled_reference_pixels(paths: list[Path]) -> list[tuple[int, int, int]]:
    pixels = []
    for path in paths:
        with Image.open(path) as opened:
            image = opened.convert("RGBA")
            image.thumbnail((128, 128), Image.Resampling.LANCZOS)
            data = image.tobytes()
            for i in range(0, len(data), 4):
                r, g, b, a = data[i:i + 4]
                if a > 16:
                    pixels.append((r, g, b))
    non_bg = [p for p in pixels if not (p[0] > 244 and p[1] > 244 and p[2] > 244)]
    return non_bg or pixels


def choose_chroma_key(reference_paths: list[Path], requested: str) -> dict:
    if requested.lower() != "auto":
        rgb = parse_hex_color(requested)
        return {"hex": rgb_to_hex(rgb), "rgb": list(rgb), "name": "user-selected", "selection": "manual"}
    pixels = sampled_reference_pixels(reference_paths)
    if not pixels:
        rgb = parse_hex_color("#FF00FF")
        return {"hex": "#FF00FF", "rgb": list(rgb), "name": "magenta", "selection": "fallback"}
    scored = []
    for pref_idx, (name, hx) in enumerate(CHROMA_KEY_CANDIDATES):
        rgb = parse_hex_color(hx)
        dists = sorted(color_distance(rgb, p) for p in pixels)
        pct = dists[max(0, min(len(dists) - 1, int(len(dists) * 0.01)))]
        scored.append((pct, -pref_idx, name, rgb))
    score, _, name, rgb = max(scored)
    return {"hex": rgb_to_hex(rgb), "rgb": list(rgb), "name": name, "selection": "auto", "score": round(score, 2)}


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.rstrip() + "\n", encoding="utf-8")


def resolved_style_contract(style_preset: str, raw_style_notes: str) -> str:
    style_preset = style_preset.strip().lower()
    if style_preset not in STYLE_PRESETS:
        raise SystemExit(f"invalid style preset: {style_preset}; expected: {', '.join(sorted(STYLE_PRESETS))}")
    raw_style_notes = raw_style_notes.strip()
    preset = STYLE_PRESETS[style_preset]
    if not raw_style_notes:
        return f"{PET_SAFE_STYLE} Style `{style_preset}`: {preset}"
    return f"{PET_SAFE_STYLE} Style `{style_preset}`: {preset} User style notes: {raw_style_notes}."


def compact(value: str) -> str:
    return " ".join(value.strip().split())


def brand_inspiration_line(args: argparse.Namespace) -> str:
    brand_name = compact(args.brand_name)
    brand_brief = compact(args.brand_brief)
    if not brand_name and not brand_brief:
        return ""
    prefix = f"{brand_name}: " if brand_name else ""
    if brand_brief:
        return f"{prefix}{brand_brief} Use only broad mascot-safe cues."
    return f"{prefix}Use only broad mascot-safe brand cues."


def base_pet_prompt(args: argparse.Namespace) -> str:
    style_contract = resolved_style_contract(args.style_preset, args.style_notes)
    brand_line = brand_inspiration_line(args)
    brand_block = f"\nBrand inspiration: {brand_line}\n" if brand_line else "\n"
    chroma_key = args.chroma_key["hex"]
    chroma_name = args.chroma_key["name"]
    return (f"Create one clean full-body reference sprite for CodeBuddy pet {args.display_name}. "
            f"Pet identity: {args.pet_notes}. Style: {style_contract} {brand_block} "
            f"Place a single centered pose on a perfectly flat pure {chroma_name} {chroma_key} chroma-key background. "
            f"Keep the full pet visible, compact, readable at 192x208. "
            f"No scenery, text, borders, shadows, glows, or detached effects.")


def row_prompt(args: argparse.Namespace, state: str, row: int, frames: int, purpose: str) -> str:
    style_contract = resolved_style_contract(args.style_preset, args.style_notes)
    chroma_key = args.chroma_key["hex"]
    chroma_name = args.chroma_key["name"]
    state_prompt = STATE_PROMPTS[state]
    state_reqs = "\n".join(f"- {line}" for line in STATE_REQUIREMENTS[state])
    return (f"Create one horizontal animation strip for CodeBuddy pet `{args.pet_id}`, state `{state}`. "
            f"Use the attached canonical base for identity. Use the attached layout guide only for slot count. "
            f"Output exactly {frames} full-body frames in one left-to-right row on flat pure {chroma_name} {chroma_key}. "
            f"Same pet in every frame: {args.pet_notes}. Style: {style_contract} "
            f"State action: {state_prompt}\nState requirements:\n{state_reqs}\n"
            f"Crisp opaque edges, safe padding, no text, shadows, or effects.")


def retry_row_prompt(args: argparse.Namespace, state: str, row: int, frames: int, purpose: str) -> str:
    chroma_key = args.chroma_key["hex"]
    chroma_name = args.chroma_key["name"]
    state_prompt = STATE_PROMPTS[state]
    state_reqs = "\n".join(f"- {line}" for line in STATE_REQUIREMENTS[state])
    return (f"Create CodeBuddy pet row `{state}` for `{args.pet_id}`: exactly {frames} full-body frames "
            f"in one horizontal strip on flat pure {chroma_name} {chroma_key}. "
            f"Same pet in every frame: {args.pet_notes}. Action: {state_prompt}\n"
            f"State requirements:\n{state_reqs}\n"
            f"No text, boxes, guide marks, or {chroma_key} colors in the pet.")


def make_jobs(run_dir: Path, copied_refs: list[dict]) -> list[dict]:
    reference_inputs = [{"path": str(Path(ref["copied_path"]).relative_to(run_dir)), "role": "pet reference"}
                        for ref in copied_refs]
    jobs = [{"id": "base", "kind": "base-pet", "status": "pending",
             "prompt_file": "prompts/base-pet.md",
             "input_images": reference_inputs,
             "output_path": "decoded/base.png",
             "depends_on": []}]
    for state, _row, frames, _purpose in ROWS:
        depends_on = ["base"]
        extra_inputs = []
        derivation_policy = {"may_derive": False, "reason": "state requires own generated semantics"}
        if state == "running-left":
            depends_on.append("running-right")
            extra_inputs.append({"path": "decoded/running-right.png",
                                 "role": "rightward gait reference"})
            derivation_policy = {"may_derive": True, "may_derive_from": "running-right",
                                 "derivation": "framewise-horizontal-mirror-preserving-order",
                                 "requires_explicit_approval": True}
        jobs.append({"id": state, "kind": "row-strip", "status": "pending",
                      "prompt_file": f"prompts/rows/{state}.md",
                      "retry_prompt_file": f"prompts/row-retries/{state}.md",
                      "input_images": [*reference_inputs,
                                       {"path": f"{LAYOUT_GUIDE_DIR}/{state}.png",
                                        "role": f"layout guide for {frames} slots"},
                                       {"path": CANONICAL_BASE_PATH,
                                        "role": "canonical identity reference"},
                                       *extra_inputs],
                      "output_path": f"decoded/{state}.png",
                      "depends_on": depends_on,
                      "derivation_policy": derivation_policy})
    return jobs


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pet-name", default="")
    parser.add_argument("--pet-id", default="")
    parser.add_argument("--display-name", default="")
    parser.add_argument("--description", default="")
    parser.add_argument("--reference", action="append", default=[])
    parser.add_argument("--output-dir", default="")
    parser.add_argument("--pet-notes", default="")
    parser.add_argument("--brand-name", default="")
    parser.add_argument("--brand-brief", default="")
    parser.add_argument("--brand-source", action="append", default=[])
    parser.add_argument("--brand-discovery-file", default="")
    parser.add_argument("--style-preset", default="auto", choices=sorted(STYLE_PRESETS))
    parser.add_argument("--style-notes", default="")
    parser.add_argument("--chroma-key", default="auto")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    raw_reference_paths = [Path(p).expanduser().resolve() for p in args.reference]
    raw_brand_discovery_path = Path(args.brand_discovery_file).expanduser().resolve() if args.brand_discovery_file.strip() else None

    args.display_name = infer_name(args, raw_reference_paths)
    args.pet_name = (args.pet_name or args.display_name).strip()
    args.description = infer_description(args, raw_reference_paths)
    args.pet_notes = infer_pet_notes(args, raw_reference_paths)
    args.pet_id = slugify(args.pet_id or args.pet_name or args.display_name)
    args.style_preset = args.style_preset.strip().lower()
    args.brand_name = compact(args.brand_name)
    args.brand_brief = compact(args.brand_brief)

    if not args.pet_id:
        raise SystemExit("pet id must contain at least one letter or digit")

    run_dir = Path(args.output_dir).expanduser().resolve() if args.output_dir else default_output_dir(args.pet_id).resolve()
    if run_dir.exists() and any(run_dir.iterdir()) and not args.force:
        raise SystemExit(f"{run_dir} already exists; pass --force to reuse it")
    run_dir.mkdir(parents=True, exist_ok=True)

    ref_dir = run_dir / "references"
    prompt_dir = run_dir / "prompts"
    for d in [ref_dir, prompt_dir, prompt_dir / "rows", prompt_dir / "row-retries",
              run_dir / "decoded", run_dir / "qa"]:
        d.mkdir(parents=True, exist_ok=True)

    copied_refs, copied_ref_paths = [], []
    for idx, source in enumerate(raw_reference_paths, start=1):
        if not source.is_file():
            raise SystemExit(f"reference not found: {source}")
        copied = ref_dir / f"reference-{idx:02d}{source.suffix.lower() or '.png'}"
        shutil.copy2(source, copied)
        meta = image_metadata(copied)
        meta["source_path"] = str(source)
        meta["copied_path"] = str(copied)
        copied_refs.append(meta)
        copied_ref_paths.append(copied)

    if raw_brand_discovery_path and raw_brand_discovery_path.is_file():
        shutil.copy2(raw_brand_discovery_path, run_dir / CANONICAL_BASE_PATH.replace("references/", "references/brand-discovery.md"))

    args.chroma_key = choose_chroma_key(copied_ref_paths, args.chroma_key)
    layout_guides = create_layout_guides(run_dir)

    request = {"pet_id": args.pet_id, "display_name": args.display_name, "description": args.description,
               "created_at": datetime.now(timezone.utc).isoformat(), "atlas": ATLAS,
               "rows": [{"state": s, "row": r, "frames": f, "purpose": p} for s, r, f, p in ROWS],
               "chroma_key": args.chroma_key, "pet_notes": args.pet_notes,
               "style_preset": args.style_preset, "style_notes": args.style_notes,
               "brand_name": args.brand_name, "brand_brief": args.brand_brief}
    (run_dir / "pet_request.json").write_text(json.dumps(request, indent=2) + "\n", encoding="utf-8")

    write_text(prompt_dir / "base-pet.md", base_pet_prompt(args))
    for state, row, frames, purpose in ROWS:
        write_text(prompt_dir / "rows" / f"{state}.md", row_prompt(args, state, row, frames, purpose))
        write_text(prompt_dir / "row-retries" / f"{state}.md", retry_row_prompt(args, state, row, frames, purpose))

    jobs = {"schema_version": 1, "created_at": datetime.now(timezone.utc).isoformat(),
            "run_dir": str(run_dir), "jobs": make_jobs(run_dir, copied_refs)}
    (run_dir / "imagegen-jobs.json").write_text(json.dumps(jobs, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"ok": True, "run_dir": str(run_dir), "request": str(run_dir / "pet_request.json"),
                       "jobs": str(run_dir / "imagegen-jobs.json"), "ready_jobs": ["base"]}, indent=2))


if __name__ == "__main__":
    main()
