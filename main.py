# main.py
# Works on desktop (pygame-ce) and on the web via pygbag.
# Run locally:    python main.py
# Run in browser: pygbag main.py   → open http://localhost:8000
import asyncio
import math
import random
import sys

import pygame  # pygame-ce recommended

WIDTH, HEIGHT = 900, 600
FPS = 60

PADDLE_W, PADDLE_H = 120, 18
BALL_R = 10

BG_COLOR = (18, 22, 30)
FG_COLOR = (230, 230, 235)
ACCENT = (80, 200, 255)
WARN = (255, 90, 90)

TITLE = "Open Game (pygbag demo)"


# --------- Helpers ---------
def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def circle_rect_collide(cx, cy, r, rect: pygame.Rect):
    # Find the closest point to the circle within the rectangle
    closest_x = clamp(cx, rect.left, rect.right)
    closest_y = clamp(cy, rect.top, rect.bottom)
    dx = cx - closest_x
    dy = cy - closest_y
    return (dx * dx + dy * dy) <= r * r


# --------- Game Objects ---------
class Paddle:
    def __init__(self):
        self.rect = pygame.Rect((WIDTH - PADDLE_W) // 2, HEIGHT - 60, PADDLE_W, PADDLE_H)
        self.speed = 520  # px/s

    def update(self, dt, keys):
        move = 0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            move -= 1
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            move += 1
        self.rect.x += int(move * self.speed * dt)
        self.rect.x = clamp(self.rect.x, 0, WIDTH - self.rect.width)

    def draw(self, surf):
        pygame.draw.rect(surf, FG_COLOR, self.rect, border_radius=8)


class Ball:
    def __init__(self):
        self.reset(hard=True)

    def reset(self, hard=False):
        self.x = WIDTH * 0.5
        self.y = HEIGHT * 0.45 if hard else HEIGHT * 0.7
        angle = random.uniform(math.radians(25), math.radians(60))
        direction = random.choice([-1, 1])
        speed = random.uniform(320, 420)
        self.vx = math.cos(angle) * speed * direction
        self.vy = -math.sin(angle) * speed
        self.r = BALL_R
        self.combo = 0

    def update(self, dt, paddle: Paddle, bricks):
        # Move
        self.x += self.vx * dt
        self.y += self.vy * dt

        # Walls
        if self.x - self.r < 0:
            self.x = self.r
            self.vx = abs(self.vx)
        elif self.x + self.r > WIDTH:
            self.x = WIDTH - self.r
            self.vx = -abs(self.vx)
        if self.y - self.r < 0:
            self.y = self.r
            self.vy = abs(self.vy)

        # Paddle
        if self.vy > 0 and circle_rect_collide(self.x, self.y, self.r, paddle.rect):
            # Reflect with angle depending on where it hit the paddle
            hit_pos = (self.x - paddle.rect.centerx) / (paddle.rect.width / 2)
            hit_pos = clamp(hit_pos, -1, 1)
            angle = hit_pos * math.radians(60)  # spread
            speed = min(560, math.hypot(self.vx, self.vy) * 1.03 + 5)
            self.vx = math.sin(angle) * speed
            self.vy = -abs(math.cos(angle) * speed)
            self.combo = 0  # reset combo after paddle touch

        # Bricks
        destroyed = None
        for b in bricks:
            if not b.alive:
                continue
            if circle_rect_collide(self.x, self.y, self.r, b.rect):
                destroyed = b
                # Decide bounce axis based on overlap
                overlap_x = min(abs(self.x - b.rect.left), abs(self.x - b.rect.right))
                overlap_y = min(abs(self.y - b.rect.top), abs(self.y - b.rect.bottom))
                if overlap_x < overlap_y:
                    self.vx = -self.vx
                else:
                    self.vy = -self.vy
                break
        if destroyed:
            destroyed.alive = False
            self.combo += 1
            # slight speed up on combos
            spd = math.hypot(self.vx, self.vy) * (1.0 + min(0.12, 0.02 * self.combo))
            ang = math.atan2(self.vy, self.vx)
            self.vx, self.vy = math.cos(ang) * spd, math.sin(ang) * spd

        # Fell below screen?
        if self.y - self.r > HEIGHT:
            return "lost_ball"
        return None

    def draw(self, surf):
        pygame.draw.circle(surf, ACCENT, (int(self.x), int(self.y)), self.r)


class Brick:
    def __init__(self, x, y, w, h, color):
        self.rect = pygame.Rect(x, y, w, h)
        self.color = color
        self.alive = True

    def draw(self, surf):
        if not self.alive:
            return
        pygame.draw.rect(surf, self.color, self.rect, border_radius=6)
        pygame.draw.rect(surf, (0, 0, 0), self.rect, width=2, border_radius=6)


def make_bricks(rows=6, cols=10, top=80, gap=8):
    bricks = []
    pad = 24
    w = (WIDTH - pad * 2 - gap * (cols - 1)) // cols
    h = 24
    palette = [
        (255, 154, 162),
        (255, 183, 178),
        (255, 218, 193),
        (226, 240, 203),
        (181, 234, 215),
        (199, 206, 234),
    ]
    for r in range(rows):
        for c in range(cols):
            x = pad + c * (w + gap)
            y = top + r * (h + gap)
            bricks.append(Brick(x, y, w, h, palette[r % len(palette)]))
    return bricks


# --------- Scenes ---------
async def main():
    pygame.init()
    pygame.display.set_caption(TITLE)
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    clock = pygame.time.Clock()
    font_big = pygame.font.SysFont(None, 64)
    font = pygame.font.SysFont(None, 28)

    # Game state
    paddle = Paddle()
    ball = Ball()
    bricks = make_bricks()
    score = 0
    lives = 3
    paused = False
    started = False
    game_over = False

    # For deterministic dt upper bound on slow frames
    max_dt = 1.0 / 20.0

    while True:
        # --- Events ---
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                return
            if e.type == pygame.KEYDOWN:
                if e.key in (pygame.K_ESCAPE, pygame.K_q):
                    return
                if e.key == pygame.K_p and started and not game_over:
                    paused = not paused
                if e.key in (pygame.K_SPACE, pygame.K_RETURN):
                    if not started:
                        started = True
                    elif game_over:
                        # restart
                        paddle = Paddle()
                        ball = Ball()
                        bricks = make_bricks()
                        score = 0
                        lives = 3
                        paused = False
                        started = True
                        game_over = False

        dt = min(clock.tick(FPS) / 1000.0, max_dt)
        keys = pygame.key.get_pressed()

        # --- Update ---
        if started and not paused and not game_over:
            paddle.update(dt, keys)
            result = ball.update(dt, paddle, bricks)

            # scoring
            destroyed_count = sum(1 for b in bricks if not b.alive)
            score = destroyed_count * 10

            if result == "lost_ball":
                lives -= 1
                if lives <= 0:
                    game_over = True
                else:
                    ball.reset(hard=False)

            # win condition
            if all(not b.alive for b in bricks):
                # make a new harder wave
                bricks = make_bricks(rows=7, cols=11)
                ball.reset(hard=True)
                lives = min(5, lives + 1)

        # --- Draw ---
        screen.fill(BG_COLOR)

        if not started:
            title = font_big.render("Breakout Mini", True, FG_COLOR)
            tip = font.render("Press SPACE or ENTER to start • Move with A/D or ←/→ • P to pause • Q to quit", True, FG_COLOR)
            screen.blit(title, title.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 40)))
            screen.blit(tip, tip.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 20)))
        elif game_over:
            over = font_big.render("Game Over", True, WARN)
            sc = font.render(f"Score: {score}", True, FG_COLOR)
            tip = font.render("Press SPACE to play again • Q to quit", True, FG_COLOR)
            screen.blit(over, over.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 30)))
            screen.blit(sc, sc.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 10)))
            screen.blit(tip, tip.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 44)))
        else:
            # active game
            for b in bricks:
                b.draw(screen)
            paddle.draw(screen)
            ball.draw(screen)

            hud = font.render(f"Score: {score}   Lives: {lives}", True, FG_COLOR)
            screen.blit(hud, (16, 14))

            if paused:
                ptxt = font_big.render("Paused", True, ACCENT)
                screen.blit(ptxt, ptxt.get_rect(center=(WIDTH // 2, HEIGHT // 2)))

        pygame.display.flip()
        # Required for cooperative multitasking on WebAssembly
        await asyncio.sleep(0)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except RuntimeError:
        # Some environments (older event loops) may already be running.
        # Fallback for such cases (mostly unnecessary with pygbag).
        loop = asyncio.get_event_loop()
        loop.run_until_complete(main())
