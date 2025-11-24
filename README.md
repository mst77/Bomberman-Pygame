# Bomberman in Pygame

A modern adaptation of the classic **Bomberman** game built using **Pygame**, rendered entirely using Python code — no sprite graphics required. This game features grid-based movement, player-controlled bombing, destructible blocks, enemies, power-ups, and a HUD for in-game stats.

---

## 🎮 Gameplay Features

* **Movement**: Smooth player movement with arrow keys or WASD.
* **Bombs**: Plant bombs with a timer and customizable explosion range.
* **Enemies**: Simple AI wandering enemies that get destroyed by bombs.
* **Destructible Blocks**: Destroy blocks for path clearing and possible power-up drops.
* **Power-ups**: Gain extra bombs or explosion range.
* **HUD**: Displays player lives, bomb count, explosion range, and score.
* **Chain Reactions**: Bombs in blast radius also explode early.

---

## 🛠️ Installation

**Requirements**:

* Python 3.12 or later
* Pygame (`pip install pygame`)

```bash
pip install pygame
```

Clone the repository and run the game:

```bash
git clone https://github.com/your_username/bomberman-clone.git
cd bomberman-clone
python bomberman_pygame.py
```

---

## ⌨️ Controls

| Action     | Key(s)          |
| ---------- | --------------- |
| Move Up    | Up Arrow / W    |
| Move Down  | Down Arrow / S  |
| Move Left  | Left Arrow / A  |
| Move Right | Right Arrow / D |
| Place Bomb | Space           |
| Quit Game  | Esc / Q         |

---

## 🧠 Code Overview

This game is implemented in a single Python script using Pygame.

### Key Components:

#### 1. **Player Class**

* Tracks player movement, bomb placement, stats.
* Snaps to grid for movement to preserve the classic feel.

#### 2. **Bomb Class**

* Tracks bomb timer and triggers blast.
* Handles chain reaction logic.

#### 3. **Explosion Class**

* Tracks cells affected by an explosion.
* Time-limited visual effect.

#### 4. **Enemy Class**

* Basic AI that randomly walks in valid directions.
* Dies when in explosion range.

#### 5. **Game Class**

* Main controller for gameplay logic, updating all entities.
* Handles collision detection and interactions.
* Draws elements to the Pygame window.
