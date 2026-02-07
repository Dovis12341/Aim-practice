# NES Tetris (1989) Specifications - Implemented

## Board
- Visible Area: 10 columns by 20 rows.
- Internal Grid: 10x20.

## Tetrominoes (Pieces)
- 7 types: I, J, L, O, S, T, Z.
- Colors: Level-dependent palettes (Primary, Secondary, and White).

## Rotation System
- Nintendo Rotation System (Right-handed).
- No Wall Kicks.
- Rotation states: 4 states for T, J, L; 2 states for I, S, Z; 1 state for O.

## Scoring (Level n)
- Single line: 40 * (n + 1)
- Double line: 100 * (n + 1)
- Triple line: 300 * (n + 1)
- Tetris (4 lines): 1200 * (n + 1)
- Soft Drop: 1 point per cell dropped.

## Gravity (Speed)
- Level increases every 10 lines.
- Gravity based on NES frame counts (e.g., Level 0 = 48 frames).

## Gameplay Mechanics
- Next piece preview window.
- Piece statistics tracking (Left sidebar).
- NES Randomizer: Rerolls once if the piece is the same as the last; avoids S/Z on first spawn.
- DAS (Delayed Auto-Shift): 16 frame initial delay, 6 frame repeat.
- ARE (Entry Delay): 10 frame delay before next piece spawns.
- No Ghost piece, No Hold piece, No Hard Drop.
