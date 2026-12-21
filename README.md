cellwars
========

## Control

Run `python control.py` with Python 3 and pygame-ce 2.5.8.
You command the blue circles. Red diamonds contest three zones. Each second,
the side with more live cells inside a zone earns one point. Ties score zero.
Finish ahead after 90 seconds to win.

- Click a free position to deploy, or press **1**, **2** or **3** to reinforce a zone.
- You start with three deployments. One recharges every four seconds.
- Reinforcements hold their ground for eight seconds unless engaged. Their ring shows the guard time left.
- Press **Space** to start, pause, resume or play again. **Esc** exits.

## Sandbox

Run `python game.py` for the original simulation. Both modes use the same
population, movement, collision and combat logic. Run `python -m unittest -v`
for the headless checks.
