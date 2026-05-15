---
name: hatch-pet
description: >
  Generate animated Codex-compatible pet sprite sheets (8x9 animation atlas)
  from text descriptions, reference images, or brand/mascot concepts.
  This skill should be used when the user wants to create, fix, validate,
  or package animated pet sprites with multiple animation states.
---

# hatch-pet — Animated Pet Sprite Sheet Generator

Generate a complete 8-column × 9-row animated pet sprite sheet (atlas) with
transparent backgrounds, frame-by-frame validation, QA contact sheet, and
a `pet.json` metadata package.

## When to Use This Skill

This skill should be triggered when the user asks to:
- Create an animated pet/mascot/character sprite sheet
- Generate a Codex-compatible animation atlas (8×9 grid, 192×208 cells)
- Create a brand mascot or corporate character for use in applications
- Fix, repair, or regenerate specific animation states for an existing pet
- Validate and QA a sprite sheet for correctness

## Prerequisites

1. Python 3.8+ with Pillow installed:
   ```bash
   pip install Pillow
   ```
2. The skill's scripts directory is located at `{SKILL_DIR}/scripts/`.
   Resolve it at runtime relative to the skill installation path.

## Workflow Overview

The full workflow consists of these phases:

1. **Initialize** — Create run directory, prompts, layout guides, and job manifest
2. **Generate Base** — Generate the canonical base pet image
3. **Generate Animation Strips** — Generate 9 animation state strips
4. **Extract Frames** — Extract individual 192×208 frames from strips
5. **Inspect & Validate** — Check frame correctness
6. **Compose Atlas** — Assemble final 1536×1872 sprite sheet
7. **QA & Package** — Create contact sheet, animation previews, and pet.json

---

## Step-by-Step Instructions

### Step 1: Setup Skill Context Variables

At the start of the workflow, resolve the skill directory path:

```python
# The skill is installed at the user's skill directory
import os
SKILL_DIR = os.path.expanduser("~/.codebuddy/skills/hatch-pet")
```

### Step 2: Initialize the Run

Use `prepare_pet_run.py` to create the project directory, prompts, and job manifest.

**For a text-only concept (no reference images):**
```bash
python "{SKILL_DIR}/scripts/prepare_pet_run.py" \
  --pet-name "MyPet" \
  --pet-notes "a cute fox mascot with a curly tail, wearing a wizard hat" \
  --output-dir ./output/hatch-pet/my-pet-run \
  --style-preset flat-vector
```

**For a brand mascot:**
```bash
python "{SKILL_DIR}/scripts/prepare_pet_run.py" \
  --brand-name "ExampleCorp" \
  --brand-brief "professional, blue-themed, approachable tech company" \
  --output-dir ./output/hatch-pet/examplecorp-mascot
```

**With reference images:**
```bash
python "{SKILL_DIR}/scripts/prepare_pet_run.py" \
  --pet-name "BrandMascot" \
  --reference /path/to/reference.png \
  --output-dir ./output/hatch-pet/brand-mascot
```

This creates:
- `pet_request.json` — Pet metadata and configuration
- `imagegen-jobs.json` — Job manifest with all generation tasks
- `prompts/` — Markdown prompt files for each generation task
- `references/` — Layout guides and reference images
- `decoded/` — Empty directory for generated strips

### Step 3: Read the Job Manifest

Read `imagegen-jobs.json` to understand the ordered job list:

```bash
type output/hatch-pet/my-pet-run/imagegen-jobs.json
```

The jobs are ordered: `base` → `idle`, `running-right` → `running-left`, `waving`, `jumping`, `failed`, `waiting`, `running`, `review`.

### Step 4: Generate the Base Pet Image

Use the CodeBuddy `image_gen` tool to generate the base pet image.

1. Read the prompt from `prompts/base-pet.md`
2. If reference images exist in `references/`, include them
3. Generate using `image_gen` tool with the prompt
4. Save the result to `output/hatch-pet/my-pet-run/decoded/base.png`
5. Update `imagegen-jobs.json`: mark the `base` job as complete

### Step 5: Generate Animation Row Strips

For each animation state (in dependency order), generate the strip image:

**Order:**
1. `idle` (depends on: base)
2. `running-right` (depends on: base)
3. `running-left` (depends on: base, running-right)
4. `waving` (depends on: base)
5. `jumping` (depends on: base)
6. `failed` (depends on: base)
7. `waiting` (depends on: base)
8. `running` (depends on: base)
9. `review` (depends on: base)

For each state:
1. Read the prompt from `prompts/rows/{state}.md`
2. Use the `image_gen` tool with the prompt
3. Save to `decoded/{state}.png`
4. Update `imagegen-jobs.json`: mark job as complete

**Special case — running-left:**
After `running-right` is generated and validated, check if mirroring is appropriate.
If the pet is horizontally symmetric enough, use:
```bash
python "{SKILL_DIR}/scripts/derive_running_left_from_running_right.py" \
  --run-dir ./output/hatch-pet/my-pet-run \
  --confirm-appropriate-mirror \
  --decision-note "pet is horizontally symmetric, mirroring safe"
```

Otherwise generate `running-left` independently.

### Step 6: Extract Frames from Strips

After all strips are generated, extract individual 192×208 frames:

```bash
python "{SKILL_DIR}/scripts/extract_strip_frames.py" \
  --decoded-dir ./output/hatch-pet/my-pet-run/decoded \
  --output-dir ./output/hatch-pet/my-pet-run/frames \
  --method auto
```

Use `--method stable-slots` if frames show motion jitter.

### Step 7: Inspect Frames

Run frame inspection to catch errors before atlas composition:

```bash
python "{SKILL_DIR}/scripts/inspect_frames.py" \
  --frames-root ./output/hatch-pet/my-pet-run/frames \
  --json-out ./output/hatch-pet/my-pet-run/qa/review.json
```

Check `qa/review.json` for errors. If failures exist, regenerate only the
failing state(s) and re-extract frames.

### Step 8: Compose the Atlas

Compose the final 1536×1872 sprite sheet:

```bash
python "{SKILL_DIR}/scripts/compose_atlas.py" \
  --frames-root ./output/hatch-pet/my-pet-run/frames \
  --output ./output/hatch-pet/my-pet-run/final/spritesheet.png \
  --webp-output ./output/hatch-pet/my-pet-run/final/spritesheet.webp
```

### Step 9: Validate the Atlas

Verify the atlas meets all requirements:

```bash
python "{SKILL_DIR}/scripts/validate_atlas.py" \
  ./output/hatch-pet/my-pet-run/final/spritesheet.webp \
  --json-out ./output/hatch-pet/my-pet-run/final/validation.json
```

### Step 10: Generate QA Materials

Create the contact sheet and animation previews:

```bash
# Contact sheet
python "{SKILL_DIR}/scripts/make_contact_sheet.py" \
  ./output/hatch-pet/my-pet-run/final/spritesheet.webp \
  --output ./output/hatch-pet/my-pet-run/qa/contact-sheet.png

# Animation previews (GIFs)
python "{SKILL_DIR}/scripts/render_animation_previews.py" \
  --frames-root ./output/hatch-pet/my-pet-run/frames \
  --output-dir ./output/hatch-pet/my-pet-run/qa/previews
```

### Step 11: Visual QA

View the generated QA materials:
- `qa/contact-sheet.png` — Grid overview of all frames
- `qa/previews/*.gif` — Per-state animation previews

Check for:
- Identity drift across states
- Frame errors, clipping, or jitter
- Prohibited effects (motion lines, shadows, detached effects)
- Unused cells that should be transparent

### Step 12: Package the Pet

Create the final pet package:

```bash
# Create pet directory
$PET_ID = (Get-Content ./output/hatch-pet/my-pet-run/pet_request.json | ConvertFrom-Json).pet_id
$PET_DIR = "./output/hatch-pet/packages/$PET_ID"
New-Item -ItemType Directory -Force -Path $PET_DIR
Copy-Item ./output/hatch-pet/my-pet-run/final/spritesheet.webp -Destination "$PET_DIR/spritesheet.webp"

# Create pet.json metadata
$REQUEST = Get-Content ./output/hatch-pet/my-pet-run/pet_request.json | ConvertFrom-Json
@{
    id = $REQUEST.pet_id
    displayName = $REQUEST.display_name
    description = $REQUEST.description
    spritesheetPath = "spritesheet.webp"
} | ConvertTo-Json | Set-Content "$PET_DIR/pet.json"
```

## Repair Workflows

### Fix a Single Failed State

If a specific animation state fails QA, regenerate only that state:

1. Re-read the prompt from `prompts/rows/{state}.md`
2. Use `image_gen` tool to regenerate just that strip
3. Re-run extract, inspect, compose, and validate steps

### Fix Frame Jitter

If frames show size jitter or baseline shift, re-extract with stable-slots:
```bash
python "{SKILL_DIR}/scripts/extract_strip_frames.py" \
  --decoded-dir ./output/hatch-pet/my-pet-run/decoded \
  --output-dir ./output/hatch-pet/my-pet-run/frames \
  --method stable-slots
```

Then re-run inspect, compose, and validate.

## Image Generation Tips

- Use the `image_gen` tool for generating all pet and strip images
- Always include the canonical base image as reference for strip generation
- For pets, request a clean chroma-key background (bright uniform color not present in the pet)
- Keep prompts focused and concise per the prompt files
- Do not include QA rules, general strategies, or unrelated instructions in image prompts

## Output Structure

```
output/hatch-pet/<pet-id>/                     # Run directory
├── pet_request.json                            # Pet configuration
├── imagegen-jobs.json                          # Generation job manifest
├── prompts/                                    # Generation prompts
│   ├── base-pet.md
│   └── rows/{state}.md
├── decoded/                                    # Generated strips
├── frames/                                     # Extracted frames
├── final/
│   ├── spritesheet.png                         # PNG atlas
│   ├── spritesheet.webp                        # WebP atlas
│   └── validation.json                         # Validation results
├── qa/
│   ├── contact-sheet.png                       # Visual QA overview
│   ├── previews/{state}.gif                    # Per-state animation
│   └── review.json                             # Frame inspection
└── references/                                 # Layout guides, base ref

output/hatch-pet/packages/<pet-id>/             # Final package
├── pet.json
└── spritesheet.webp
```

## Acceptance Criteria

The final pet must satisfy:
1. Atlas is 1536×1872, PNG or WebP, with valid alpha channel
2. Used cells are non-empty; unused cells are fully transparent
3. Contact sheet and animation previews exist and pass visual QA
4. No identity drift across states; consistent style, palette, proportions
5. pet.json and spritesheet.webp packaged together
