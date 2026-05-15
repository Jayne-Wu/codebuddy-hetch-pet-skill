# Animation Row Specifications

## Atlas Structure

- Dimensions: 1536×1872 (8 columns × 192px × 9 rows × 208px)
- Cell size: 192×208 pixels
- Format: PNG or WebP with alpha channel
- Unused cells must be fully transparent (all RGBA channels zero)

## Row Layout

| Row | State         | Frames | Description                                           |
|-----|---------------|--------|-------------------------------------------------------|
| 0   | idle          | 6      | Calm resting, breathing, and blinking loop            |
| 1   | running-right | 8      | Rightward drag movement loop                          |
| 2   | running-left  | 8      | Leftward drag movement loop                           |
| 3   | waving        | 4      | Greeting or attention gesture                         |
| 4   | jumping       | 5      | Hover or playful jump                                 |
| 5   | failed        | 8      | Blocked, failed, or cancelled reaction                |
| 6   | waiting       | 6      | Waiting for approval, help, or user input             |
| 7   | running       | 6      | Active task work or processing                        |
| 8   | review        | 6      | Ready or completed output review                      |

## Cell Usage

Each row uses `frames` cells starting from column 0.
Unused cells (column Frames..7) must be fully transparent.

Example: `idle` row uses columns 0-5, columns 6-7 are unused.

## Animation Requirements

### Idle (row 0, 6 frames)
- Low-distraction baseline state
- Only subtle motion: breathing, blink, slight body bob
- First frame used as reduced-motion static pet
- Last frame must loop smoothly back to first

### Running-right (row 1, 8 frames)
- Directional drag movement to the right
- Visible alternating movement cadence
- No motion lines, dust, or detached effects

### Running-left (row 2, 8 frames)
- Directional drag movement to the left
- May be derived by mirroring running-right if horizontally symmetric
- Same requirements as running-right

### Waving (row 3, 4 frames)
- Greeting through paw/hand/wing pose changes only
- No wave marks, motion arcs, or floating effects

### Jumping (row 4, 5 frames)
- Vertical body position changes: anticipation, lift, peak, descent, settle
- No shadows, landing marks, or ground effects

### Failed (row 5, 8 frames)
- Slumped/deflated posture with sad expression
- Attached effects only (tears, small smoke puffs)
- No detached effects or red X marks

### Waiting (row 6, 6 frames)
- Expectant asking pose
- Distinct from idle and review

### Running (row 7, 6 frames)
- Active work/processing pose
- Not literal running - think typing, scanning, thinking
- No speed lines or motion effects

### Review (row 8, 6 frames)
- Focused inspection pose
- Lean, narrowed eyes, head tilt, paw gestures
- No added props unless in base identity

## Frame Extraction Methods

### Components (preferred)
Uses connected-component analysis to find individual sprite instances.
Best results when sprites are separated by chroma-key background.

### Slots (fallback)
Divides strip into equal-width slots.
Useful when sprites are tightly packed or overlapping.

### Stable-slots (for jitter correction)
Like slots but uses per-row viewport stabilization.
Use when frames show size jumping or baseline drift.
