# AagoRunner

A fullscreen 2D endless runner built with Python and Pygame. Dodge incoming fireballs, rack up distance, and beat your high score across four scrolling backgrounds.

## Gameplay

- Move your character with the **arrow keys** (up, down, left, right)
- Fireballs fly in from the right — dodge them to survive
- Score increases as you move right; speed up by running further
- Every **1 500 units** of distance you transition to a new background area
- You have **3 HP**; each fireball hit costs one (with brief invulnerability after each hit)
- Fireballs spawn faster and travel quicker as your score grows
- Your high score is saved automatically to `highest_score.txt`

## Controls

| Key | Action |
|-----|--------|
| Arrow keys | Move player |
| Enter / Space | Start game (from menu) |
| R / Enter | Restart after game over |
| M | Return to menu after game over |
| Esc (in-game) | Return to menu |
| Esc (menu) / Q | Quit |

## Requirements

- Python 3.10+
- [Pygame](https://www.pygame.org/) 2.x

Install dependencies:

```bash
pip install pygame
```

## Running

```bash
python main.py
```

The game launches in fullscreen automatically.

## Project Structure

```
Endless_runner/
├── main.py             # All game logic
├── highest_score.txt   # Persisted high score
├── bg1.png – bg4.png   # Scrolling background images
├── bgload.png          # Area transition screen
├── Walk.png            # Player sprite sheet (8 frames)
├── fireball.png        # Fireball sprite
├── bgm.wav             # Background music (loops)
└── hit.wav             # Hit sound effect
```
