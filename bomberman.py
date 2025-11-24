"""
Bomberman-like game in Pygame — no sprites (pure rectangles & colors).
Controls:
  - Arrow keys or WASD: move
  - Space: place bomb
  - Esc or Q: quit

Features:
  - Grid-based map with indestructible walls and destructible blocks
  - Bombs with timers and chain reactions
  - Explosion propagation and clearing destructible blocks
  - Simple enemy AI that wanders and dies to explosions
  - Power-up: increase bomb range or max bombs
  - HUD with lives, bombs and range

Drop this file and run: python bomberman_pygame.py
Requires: pygame
"""

import pygame
import random
import sys
from collections import deque

# --- Configuration ---
CELL = 40  # pixels per grid cell
GRID_W = 15
GRID_H = 11
SCREEN_W = GRID_W * CELL
SCREEN_H = GRID_H * CELL + 40  # extra for HUD
FPS = 60

PLAYER_COLOR = (30, 144, 255)
ENEMY_COLOR = (220, 20, 60)
WALL_COLOR = (60, 60, 60)
BLOCK_COLOR = (160, 120, 80)
BOMB_COLOR = (0, 0, 0)
EXPLOSION_COLOR = (255, 180, 0)
POWERUP_COLOR = (34, 139, 34)
BG_COLOR = (200, 200, 200)
HUD_COLOR = (40, 40, 40)

BOMB_TIMER = 180  # frames (~3s at 60fps)
EXPLOSION_TIME = 24  # frames

# Map codes
EMPTY = 0
WALL = 1
BLOCK = 2

pygame.init()
FONT = pygame.font.SysFont(None, 24)
CLOCK = pygame.time.Clock()
SCREEN = pygame.display.set_mode((SCREEN_W, SCREEN_H))
pygame.display.set_caption("Bomberman - No Sprites")

# --- Helpers ---

def grid_to_rect(gx, gy):
    return pygame.Rect(gx * CELL, gy * CELL, CELL, CELL)


# --- Game objects ---
class Player:
    def __init__(self, x, y):
        self.gx = x
        self.gy = y
        self.x = x * CELL
        self.y = y * CELL
        self.speed = 2
        self.max_bombs = 1
        self.range = 2
        self.lives = 3
        self.alive = True
        self.width = CELL - 8
        self.height = CELL - 8

    def rect(self):
        return pygame.Rect(self.x + 4, self.y + 4, self.width, self.height)

    def move(self, dx, dy, game):
        # per-axis movement with collision resolution and snapping to tile edges.
        # Move X first, resolve collisions, then move Y. This prevents "phasing"
        # when moving diagonally or when colliding with corners.
        # store previous position (kept for safety / potential rollback)
        prev_x, prev_y = self.x, self.y

        # Horizontal movement
        if dx != 0:
            self.x += dx * self.speed
            # clamp to play area
            self.x = max(0, min(self.x, SCREEN_W - CELL))
            r = self.rect()
            for gx, gy in cells_in_rect(r):
                if game.map[gy][gx] in (WALL, BLOCK):
                    # collided horizontally — snap to the tile edge
                    if dx > 0:
                        # moving right: align player's right to left of block
                        self.x = gx * CELL - (self.width + 4)
                    else:
                        # moving left: align player's left to right of block
                        self.x = (gx + 1) * CELL - 4
                    break

        # Vertical movement
        if dy != 0:
            self.y += dy * self.speed
            # clamp to play area
            self.y = max(0, min(self.y, SCREEN_H - CELL - 40))
            r = self.rect()
            for gx, gy in cells_in_rect(r):
                if game.map[gy][gx] in (WALL, BLOCK):
                    # collided vertically — snap to the tile edge
                    if dy > 0:
                        # moving down: align player's bottom to top of block
                        self.y = gy * CELL - (self.height + 4)
                    else:
                        # moving up: align player's top to bottom of block
                        self.y = (gy + 1) * CELL - 4
                    break

    def center_cell(self):
        return int((self.x + CELL/2) // CELL), int((self.y + CELL/2) // CELL)


class Bomb:
    def __init__(self, gx, gy, owner):
        self.gx = gx
        self.gy = gy
        self.timer = BOMB_TIMER
        self.owner = owner
        self.rect = grid_to_rect(gx, gy)
        self.exploded = False


class Explosion:
    def __init__(self, cells):
        self.cells = cells  # list of (gx,gy)
        self.timer = EXPLOSION_TIME


class Enemy:
    def __init__(self, gx, gy):
        self.gx = gx
        self.gy = gy
        self.x = gx * CELL
        self.y = gy * CELL
        self.dir = random.choice([(1,0),(-1,0),(0,1),(0,-1)])
        self.speed = 1
        self.width = CELL - 10
        self.height = CELL - 10
        self.alive = True

    def rect(self):
        return pygame.Rect(self.x + 5, self.y + 5, self.width, self.height)

    def update(self, game):
        if not self.alive:
            return
        dx, dy = self.dir
        # attempt to move; if collision, pick new dir
        self.x += dx * self.speed
        self.y += dy * self.speed
        if self.x < 0 or self.x > SCREEN_W - CELL or self.y < 0 or self.y > SCREEN_H - CELL - 40:
            self.x = max(0, min(self.x, SCREEN_W - CELL))
            self.y = max(0, min(self.y, SCREEN_H - CELL - 40))
            self.dir = random.choice([(1,0),(-1,0),(0,1),(0,-1)])
        else:
            r = self.rect()
            overlapped = cells_in_rect(r)
            blocked = False
            for gx, gy in overlapped:
                if game.map[gy][gx] == WALL or game.map[gy][gx] == BLOCK:
                    blocked = True
                    break
            if blocked:
                # revert
                self.x -= dx * self.speed
                self.y -= dy * self.speed
                self.dir = random.choice([(1,0),(-1,0),(0,1),(0,-1)])
            else:
                # occasionally change direction
                if random.random() < 0.02:
                    self.dir = random.choice([(1,0),(-1,0),(0,1),(0,-1)])
        # update grid pos
        self.gx = int((self.x + CELL/2) // CELL)
        self.gy = int((self.y + CELL/2) // CELL)


# --- Utility functions ---

def cells_in_rect(rect):
    left = max(0, int(rect.left // CELL))
    right = min(GRID_W - 1, int((rect.right - 1) // CELL))
    top = max(0, int(rect.top // CELL))
    bottom = min(GRID_H - 1, int((rect.bottom - 1) // CELL))
    cells = []
    for gy in range(top, bottom + 1):
        for gx in range(left, right + 1):
            cells.append((gx, gy))
    return cells


def generate_map():
    # generate base map with walls on border and checkerboard walls
    m = [[EMPTY for _ in range(GRID_W)] for _ in range(GRID_H)]
    for y in range(GRID_H):
        for x in range(GRID_W):
            if x == 0 or x == GRID_W - 1 or y == 0 or y == GRID_H - 1:
                m[y][x] = WALL
            elif x % 2 == 0 and y % 2 == 0:
                m[y][x] = WALL
            else:
                # place destructible blocks randomly
                if random.random() < 0.6:
                    m[y][x] = BLOCK
    # clear starting area for player and nearby cells
    safe = [(1,1),(2,1),(1,2)]
    for sx, sy in safe:
        m[sy][sx] = EMPTY
    return m


# --- Game class ---
class Game:
    def __init__(self):
        self.map = generate_map()
        self.player = Player(1, 1)
        self.bombs = []
        self.explosions = []
        self.enemies = []
        self.powerups = {}  # (gx,gy) -> type
        self.spawn_enemies(6)
        self.score = 0

    def spawn_enemies(self, n):
        spawned = 0
        attempts = 0
        while spawned < n and attempts < 2000:
            gx = random.randint(1, GRID_W - 2)
            gy = random.randint(1, GRID_H - 2)
            if self.map[gy][gx] == EMPTY and (gx,gy) not in [(1,1),(2,1),(1,2)]:
                self.enemies.append(Enemy(gx, gy))
                spawned += 1
            attempts += 1

    def update(self):
        # update bombs
        for bomb in list(self.bombs):
            bomb.timer -= 1
            if bomb.timer <= 0:
                self.explode_bomb(bomb)
        # update explosions
        for expl in list(self.explosions):
            expl.timer -= 1
            if expl.timer <= 0:
                self.explosions.remove(expl)
        # update enemies
        for e in self.enemies:
            e.update(self)
        # check explosion collisions with enemies and player
        self.handle_explosion_damage()
        # remove dead enemies
        self.enemies = [e for e in self.enemies if e.alive]

    def handle_explosion_damage(self):
        all_cells = set()
        for ex in self.explosions:
            for c in ex.cells:
                all_cells.add(tuple(c))
        # enemies
        for e in self.enemies:
            if (e.gx, e.gy) in all_cells:
                e.alive = False
                self.score += 100
        # player
        pgx, pgy = self.player.center_cell()
        if (pgx, pgy) in all_cells:
            # lose a life and respawn
            self.player.lives -= 1
            if self.player.lives <= 0:
                self.player.alive = False
            else:
                # respawn player at start
                self.player.x = 1 * CELL
                self.player.y = 1 * CELL

    def explode_bomb(self, bomb):
        # remove bomb from list
        if bomb in self.bombs:
            self.bombs.remove(bomb)
        # create explosion cells: center + 4 directions
        cells = [(bomb.gx, bomb.gy)]
        # chain reaction: explode any bombs in range
        # function to add line in direction
        for dx, dy in [(1,0),(-1,0),(0,1),(0,-1)]:
            for r in range(1, bomb.owner.range + 1):
                nx = bomb.gx + dx * r
                ny = bomb.gy + dy * r
                if nx < 0 or nx >= GRID_W or ny < 0 or ny >= GRID_H:
                    break
                if self.map[ny][nx] == WALL:
                    break
                cells.append((nx, ny))
                # chain: if there's a bomb here, explode it
                for other in list(self.bombs):
                    if other.gx == nx and other.gy == ny:
                        other.timer = 0
                if self.map[ny][nx] == BLOCK:
                    # destroy block and maybe spawn powerup
                    self.map[ny][nx] = EMPTY
                    if random.random() < 0.12:
                        # powerup types: 'b' = bombs, 'r' = range
                        self.powerups[(nx,ny)] = random.choice(['b','r'])
                    break
        # reduce owner's placed bombs availability
        # (owner had placed it, we implicitly allow placing up to max_bombs)
        self.explosions.append(Explosion(cells))

    def place_bomb(self):
        gx, gy = self.player.center_cell()
        # check if already a bomb
        if sum(1 for b in self.bombs if b.owner == self.player) >= self.player.max_bombs:
            return
        for b in self.bombs:
            if b.gx == gx and b.gy == gy:
                return
        # cannot place on wall or block
        if self.map[gy][gx] != EMPTY:
            return
        self.bombs.append(Bomb(gx, gy, self.player))

    def try_pick_powerup(self):
        gx, gy = self.player.center_cell()
        if (gx, gy) in self.powerups:
            t = self.powerups.pop((gx,gy))
            if t == 'b':
                self.player.max_bombs += 1
            elif t == 'r':
                self.player.range += 1


# --- Main loop ---

def draw(game):
    SCREEN.fill(BG_COLOR)
    # draw map
    for y in range(GRID_H):
        for x in range(GRID_W):
            cell = game.map[y][x]
            rect = grid_to_rect(x, y)
            if cell == WALL:
                pygame.draw.rect(SCREEN, WALL_COLOR, rect)
            elif cell == BLOCK:
                pygame.draw.rect(SCREEN, BLOCK_COLOR, rect)
            else:
                pygame.draw.rect(SCREEN, (220,220,220), rect)
            # grid lines
            pygame.draw.rect(SCREEN, (200,200,200), rect, 1)
    # draw bombs
    for b in game.bombs:
        r = grid_to_rect(b.gx, b.gy)
        inner = r.inflate(-12, -12)
        pygame.draw.ellipse(SCREEN, BOMB_COLOR, inner)
        # timer bar
        frac = b.timer / BOMB_TIMER
        pygame.draw.rect(SCREEN, (180,180,180), (r.left+4, r.bottom-6, CELL-8, 4))
        pygame.draw.rect(SCREEN, (255,0,0), (r.left+4, r.bottom-6, int((CELL-8)* (1-frac)), 4))
    # draw explosions
    for ex in game.explosions:
        for gx, gy in ex.cells:
            r = grid_to_rect(gx, gy)
            pygame.draw.rect(SCREEN, EXPLOSION_COLOR, r)
    # draw powerups
    for (gx,gy), t in game.powerups.items():
        r = grid_to_rect(gx, gy).inflate(-16, -16)
        pygame.draw.rect(SCREEN, POWERUP_COLOR, r)
        label = 'B' if t=='b' else 'R'
        txt = FONT.render(label, True, (255,255,255))
        SCREEN.blit(txt, (r.left + 6, r.top + 4))
    # draw player
    if game.player.alive:
        pygame.draw.rect(SCREEN, PLAYER_COLOR, game.player.rect())
    # draw enemies
    for e in game.enemies:
        if e.alive:
            pygame.draw.rect(SCREEN, ENEMY_COLOR, e.rect())
    # draw HUD
    hud_rect = pygame.Rect(0, SCREEN_H - 40, SCREEN_W, 40)
    pygame.draw.rect(SCREEN, HUD_COLOR, hud_rect)
    hud_text = f"Lives: {game.player.lives}   Bombs: {game.player.max_bombs}   Range: {game.player.range}   Score: {game.score}"
    txt = FONT.render(hud_text, True, (255,255,255))
    SCREEN.blit(txt, (8, SCREEN_H - 30))
    pygame.display.flip()


def main():
    game = Game()
    moving = {"left":False,"right":False,"up":False,"down":False}

    while True:
        CLOCK.tick(FPS)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_ESCAPE, pygame.K_q):
                    pygame.quit(); sys.exit()
                if event.key in (pygame.K_LEFT, pygame.K_a):
                    moving['left'] = True
                if event.key in (pygame.K_RIGHT, pygame.K_d):
                    moving['right'] = True
                if event.key in (pygame.K_UP, pygame.K_w):
                    moving['up'] = True
                if event.key in (pygame.K_DOWN, pygame.K_s):
                    moving['down'] = True
                if event.key == pygame.K_SPACE:
                    game.place_bomb()
            if event.type == pygame.KEYUP:
                if event.key in (pygame.K_LEFT, pygame.K_a):
                    moving['left'] = False
                if event.key in (pygame.K_RIGHT, pygame.K_d):
                    moving['right'] = False
                if event.key in (pygame.K_UP, pygame.K_w):
                    moving['up'] = False
                if event.key in (pygame.K_DOWN, pygame.K_s):
                    moving['down'] = False

        # movement: build dx,dy
        dx = (1 if moving['right'] else 0) - (1 if moving['left'] else 0)
        dy = (1 if moving['down'] else 0) - (1 if moving['up'] else 0)
        # normalize diagonal
        if dx != 0 and dy != 0:
            dx *= 0.7071
            dy *= 0.7071
        game.player.move(dx, dy, game)
        # check for picking powerup
        game.try_pick_powerup()
        # update game
        game.update()
        # draw
        draw(game)

if __name__ == '__main__':
    main()

