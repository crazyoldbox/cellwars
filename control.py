"""Cellwars control mode. The original sandbox is still available in game.py."""
import math
import random

import pygame

from cell import Cell, World
from constants import CELL_W, IMGDIR
from vec2d import vec2d

SIZE = (1100, 700)
FIELD = pygame.Rect(28, 102, 1044, 516)
RATE = 24
DURATION = RATE * 90
RADIUS = 89
SITES = ((215, 308), (522, 170), (829, 308))
TEAMS = ("blue", "red")
INK = {"blue": "#63edff", "red": "#ff8071", None: "#7495a2"}
PAPER = "#e3f3f5"
MUTED = "#93afba"


class Guard(Cell):
    """Reinforcements cover their landing site for eight seconds unless engaged."""
    hold = RATE * 8

    def primitiveIS(self):
        if self.hold > 0:
            self.hold -= 1
            if not self.attacking and not self.detected:
                self.status = "idle"
                return
        super().primitiveIS()


class Match:
    def __init__(self):
        self.world = World(FIELD.size, list(TEAMS))
        self.world.collisions = True
        self.ticks = self.serial = 0
        self.energy = 3
        self.paused = True
        self.started = False
        self.score = dict.fromkeys(TEAMS, 0)
        self.flashes = []
        for i in range(18):
            x = random.randint(25, 410)
            y = random.randint(24, FIELD.height - 24)
            if self.free((x, y)):
                self.spawn("blue", (x, y))
                self.spawn("red", (FIELD.width - x, y))

    @property
    def finished(self):
        return self.ticks >= DURATION

    def toggle(self):
        if not self.finished:
            self.started = True
            self.paused = not self.paused

    def free(self, pos):
        x, y = pos
        return (15 <= x <= FIELD.width - 15 and 15 <= y <= FIELD.height - 15
                and not self.world.population.inrange(pos, CELL_W))

    def spawn(self, team, pos, recruit=False):
        self.serial += 1
        kind = Guard if recruit else Cell
        cell = kind(self.world, team, team + str(self.serial))
        cell.pos = vec2d(pos)
        self.world.population[cell.name] = cell

    def deploy(self, pos):
        if self.paused or self.finished or not self.energy or not self.free(pos):
            return False
        self.spawn("blue", pos, recruit=True)
        self.energy -= 1
        self.flashes.append((pos, self.ticks, "blue"))
        return True

    def reinforce(self, team, site):
        for i in range(16):
            angle = i * math.pi / 4
            r = 43 if i < 8 else 77
            pos = (round(site[0] + r * math.cos(angle)), round(site[1] + r * math.sin(angle)))
            if self.free(pos):
                if team == "blue":
                    return self.deploy(pos)
                self.spawn(team, pos, recruit=True)
                self.flashes.append((pos, self.ticks, team))
                return True
        return False

    def balance(self, site):
        return sum(1 if c.tipo == "blue" else -1 for c in self.world.population.values()
                   if not c.isDead() and c.pos.get_distance(site) <= RADIUS)

    def advance(self):
        if self.paused or self.finished:
            return
        self.ticks += 1
        self.world.actualizeWorld()
        self.flashes = [f for f in self.flashes if self.ticks - f[1] < RATE]
        if self.ticks % RATE == 0:
            for site in SITES:
                delta = self.balance(site)
                if delta:
                    self.score["blue" if delta > 0 else "red"] += 1
        if not self.finished and self.ticks % (RATE * 4) == 0:
            self.energy = min(3, self.energy + 1)
            # Contest the closest fight instead of stacking an already won objective.
            self.reinforce("red", min(SITES, key=lambda p: abs(self.balance(p) - 1)))


class Arena:
    def __init__(self, screen):
        self.screen = screen
        self.match = Match()
        self.fonts = {}
        self.field = pygame.Surface(FIELD.size)
        self.field.fill("#0a1a28")
        for y in range(0, FIELD.height, 18):
            for x in range(0, FIELD.width, 18):
                pygame.draw.circle(self.field, "#1c3b4c", (x, y), 1)
        self.button = pygame.Rect(877, 638, 195, 43)

    def text(self, value, x, y, size=16, color=PAPER, center=False):
        if size not in self.fonts:
            self.fonts[size] = pygame.font.Font(str(IMGDIR.parent / "themes" / "clean" / "Vera.ttf"), size)
        img = self.fonts[size].render(str(value), True, color)
        self.screen.blit(img, img.get_rect(center=(x, y)) if center else (x, y))

    def action(self):
        if self.match.finished:
            self.match = Match()
        self.match.toggle()

    def handle(self, event):
        m = self.match
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_SPACE:
                self.action()
            elif pygame.K_1 <= event.key <= pygame.K_3:
                m.reinforce("blue", SITES[event.key - pygame.K_1])
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.button.collidepoint(event.pos):
                self.action()
            elif FIELD.collidepoint(event.pos):
                m.deploy((event.pos[0] - FIELD.x, event.pos[1] - FIELD.y))

    def draw(self):
        m, screen = self.match, self.screen
        screen.fill("#06111c")
        self.text("CELLWARS", 28, 18, 30)
        self.text("CONTROL   /   90 SECONDS", 30, 60, 13, MUTED)
        self.text("BLUE    %03d" % m.score["blue"], 398, 47, 21, INK["blue"], True)
        self.text("RED    %03d" % m.score["red"], 702, 47, 21, INK["red"], True)
        self.text("%02d:%02d" % divmod(math.ceil((DURATION - m.ticks) / RATE), 60), 550, 46, 34, PAPER, True)
        self.text("DEPLOYMENTS", 918, 18, 13, MUTED)
        for i in range(3):
            pygame.draw.rect(screen, INK["blue"] if i < m.energy else "#28434f", (918+i*51, 43, 45, 10), border_radius=4)
        self.text("+1 every 4 seconds", 917, 63, 13, INK["blue"])
        screen.blit(self.field, FIELD)
        screen.set_clip(FIELD)
        for i, site in enumerate(SITES, 1):
            x, y = site[0]+FIELD.x, site[1]+FIELD.y
            d = m.balance(site)
            team = "blue" if d > 0 else "red" if d < 0 else None
            color = INK[team]
            pygame.draw.circle(screen, {"blue": "#0d3446", "red": "#3e2632", None: "#152735"}[team], (x,y), RADIUS)
            pygame.draw.circle(screen, color, (x, y), RADIUS, 2)
            for a in range(24):
                angle = a * math.pi / 12
                pygame.draw.circle(screen, color, (x+97*math.cos(angle), y+97*math.sin(angle)), 2)
            self.text(f"{i}   {(team or 'TIE').upper()}   +{abs(d)}", x, y-119, 15, color, True)
            self.text(str(i), x, y, 42, "#55717b", True)
        for c in m.world.population.values():
            if c.isDead():
                continue
            x, y = round(c.pos.x)+FIELD.x, round(c.pos.y)+FIELD.y
            color = INK[c.tipo]
            pygame.draw.circle(screen, "#071119", (x, y), 14)
            if isinstance(c, Guard) and c.hold:
                arc = math.tau * c.hold / (8 * RATE)
                pygame.draw.arc(screen, color, (x-17, y-17, 34, 34), 0, arc, 2)
            if c.tipo == "blue":
                pygame.draw.circle(screen, color, (x, y), 11, 3)
                pygame.draw.circle(screen, color, (x, y), 4)
            else:
                pygame.draw.polygon(screen, color, [(x, y-13), (x+13, y), (x, y+13), (x-13, y)], 3)
                pygame.draw.circle(screen, color, (x, y), 3)
            if c.hp < c.hp_max:
                pygame.draw.line(screen, color, (x-10,y-16), (x-10+20*c.hp/c.hp_max,y-16), 2)
        for (x,y), tick, team in m.flashes:
            pygame.draw.circle(screen, INK[team], (x+FIELD.x, y+FIELD.y), 14+2*(m.ticks-tick), 2)
        screen.set_clip(None)
        pygame.draw.rect(screen, "#335563", FIELD, 1, 6)
        self.text("Majority earns 1 pt per zone each second. Reinforcements guard for 8s.", 28, 635, 17)
        self.text("Blue circles are yours. Click a free spot or press 1 / 2 / 3 to reinforce. Space pauses.", 28, 662, 15, MUTED)
        button = "Play again" if m.finished else "Start match" if not m.started else "Resume" if m.paused else "Pause"
        pygame.draw.rect(screen, INK["blue"], self.button, border_radius=8)
        self.text(button, *self.button.center, 18, "#071521", True)
        if m.paused or m.finished:
            title = "Ready to deploy" if not m.started else "Paused"
            if m.finished:
                diff = m.score["blue"] - m.score["red"]
                title = "Blue wins" if diff > 0 else "Red wins" if diff < 0 else "Draw"
            pygame.draw.rect(screen, "#071521", (365,490,370,88), border_radius=10)
            pygame.draw.rect(screen, "#476575", (365,490,370,88), 1, 10)
            self.text(title, 550, 517, 24, PAPER, True)
            self.text("Press Space or use the button below", 550, 553, 15, MUTED, True)


def main():
    pygame.init()
    pygame.display.set_caption("Cellwars / Control")
    arena = Arena(pygame.display.set_mode(SIZE))
    clock = pygame.time.Clock()
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
                pygame.quit()
                return
            arena.handle(event)
        arena.match.advance()
        arena.draw()
        pygame.display.flip()
        clock.tick(RATE)


if __name__ == "__main__":
    main()
