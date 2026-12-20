import os
import random
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame
from control import Arena, DURATION, FIELD, Match, RATE, SITES, SIZE
from smartcells import Poscells


class ControlTest(unittest.TestCase):
    def setUp(self):
        random.seed(41)
        pygame.init()
        self.screen = pygame.display.set_mode(SIZE)

    def tearDown(self):
        pygame.quit()

    def test_control_requires_a_living_majority(self):
        m = Match()
        m.world.population = Poscells(world=m.world)
        site = SITES[0]
        m.spawn("blue", site)
        m.spawn("red", (site[0]+54, site[1]))
        self.assertEqual(m.balance(site), 0)
        red = next(c for c in m.world.population.values() if c.tipo == "red")
        red.hp = 0
        self.assertEqual(m.balance(site), 1)
        m.toggle()
        m.ticks = RATE - 1
        m.advance()
        self.assertEqual(m.score, {"blue":1, "red":0})

    def test_budget_pause_and_refill(self):
        m = Match()
        self.assertFalse(m.deploy((20,20)))
        m.toggle()
        self.assertFalse(m.deploy((-1,20)))
        for site in SITES:
            self.assertTrue(m.reinforce("blue", site))
        self.assertFalse(m.reinforce("blue", SITES[0]))
        for _ in range(4*RATE):
            m.advance()
        self.assertEqual(m.energy, 1)
        m.toggle()
        m.advance()
        self.assertEqual(m.ticks, 4*RATE)

    def test_reinforcements_guard_then_move(self):
        m = Match()
        m.world.population = Poscells(world=m.world)
        m.toggle()
        m.deploy(SITES[1])
        guard = next(iter(m.world.population.values()))
        guard.repr_rate = -1
        for _ in range(8*RATE):
            guard.primitiveIS()
        self.assertEqual(guard.pos.get_distance(SITES[1]), 0)
        guard.primitiveIS()
        self.assertGreater(guard.pos.get_distance(SITES[1]), 0)

    def test_controls_finish_and_replay(self):
        a = Arena(self.screen)
        space = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE)
        a.handle(space)
        m = a.match
        m.world.population = Poscells(world=m.world)
        click = pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=FIELD.center)
        a.handle(click)
        a.handle(click)
        self.assertEqual(m.energy, 2)
        a.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_1))
        self.assertEqual(m.energy, 1)
        a.draw()
        m.ticks = DURATION - 1
        m.advance()
        a.draw()
        self.assertTrue(m.finished)
        m.advance()
        self.assertEqual(m.ticks, DURATION)
        self.assertFalse(m.deploy((100, 100)))
        a.handle(space)
        self.assertIsNot(a.match, m)
        self.assertEqual(a.match.ticks, 0)
        self.assertFalse(a.match.paused)
