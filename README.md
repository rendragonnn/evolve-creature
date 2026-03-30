# 🧬 Evolve Creature

> Watch creatures evolve to walk from nothing.

Procedurally generated 2D creatures learn to walk using **NEAT neuroevolution** and **Pymunk physics simulation**. Each generation, creatures are born with random body morphologies—bipeds, quadrupeds, worms, and spiders—and must figure out how to move forward using only their neural networks.

<!-- add demo.gif here -->

## ✨ Features

- 🦿 **Procedural Bodies** — 4 morphology types (biped, quadruped, worm, spider) with randomized bone lengths and joint configurations
- 🧠 **NEAT Neuroevolution** — Evolving neural network topologies that learn locomotion from scratch
- ⚡ **Real-time Simulation** — 50 creatures per generation running in parallel with Pymunk physics
- 📊 **Live Dashboard** — Neural network visualizer, fitness graph, best creature spotlight
- 🎮 **Interactive Controls** — Speed up, pause, save/load genomes, toggle debug mode
- 🎬 **Showcase Mode** — Load the best genome and watch it walk in cinematic slow-mo
- 📈 **Fitness Tracking** — Best and average fitness per generation with all-time best line

## 🔬 How It Works

### Procedural Body Generation
Each creature is built from a random seed derived from its genome key. The builder creates a skeleton of rigid bones connected by motorized joints. The morphology type determines the body plan: bipeds get 2 legs with knee joints, quadrupeds get 4, worms are chains of segments, and spiders have 6 legs radiating from a central torso.

### NEAT Neuroevolution
[NEAT](http://nn.cs.utexas.edu/downloads/papers/stanley.neat02.pdf) (NeuroEvolution of Augmenting Topologies) evolves both the weights AND structure of neural networks. Starting from minimal networks, NEAT adds neurons and connections through mutation while protecting innovation through speciation. This means creatures don't just optimize fixed architectures—they can discover entirely new control strategies.

### Fitness Function
Creatures are rewarded for horizontal distance traveled. Bonuses kick in at 300px and 800px milestones. Penalties apply for falling over (torso angle > 60° for too long) or moving backward. This creates pressure to find stable, forward-moving gaits.

### Why Some Fail, Why Some Succeed
Early generations produce random twitching—muscles fire with no coordination. Over time, NEAT discovers that alternating leg movements and maintaining torso balance are key. Successful creatures often develop surprisingly elegant (and sometimes hilarious) gaits that exploit physics in unexpected ways.

## 🎯 What to Expect

| Generation | Behavior |
|------------|----------|
| 1–5 | Creatures collapse, twitch, or flop awkwardly |
| 6–15 | First signs of forward movement, tentative shuffling |
| 16–30 | Recognizable locomotion patterns emerge |
| 30+ | Efficient (and often hilarious) gaits lock in |

## 🚀 Installation

```bash
git clone https://github.com/rendragonnn/evolve-creature
cd evolve-creature
pip install -r requirements.txt
python main.py
```

**Requirements:** Python 3.10+

## 🎮 Controls

| Key | Action |
|-----|--------|
| `SPACE` | Pause / Resume |
| `UP` / `DOWN` | Speed ×1 → ×2 → ×5 → ×10 → ×20 |
| `R` | Restart from generation 1 |
| `S` | Save best genome → `best_genome.pkl` |
| `L` | Load genome → Showcase mode |
| `C` | Toggle camera follow |
| `D` | Toggle debug mode (wireframe physics) |
| `ESC` | Quit (or exit showcase mode) |

## ⚙️ Configuration Guide

Edit `config-feedforward.txt` to tune evolution:

| Parameter | Default | Effect |
|-----------|---------|--------|
| `pop_size` | 50 | More creatures = slower but better exploration |
| `node_add_prob` | 0.3 | Higher = more complex networks faster |
| `conn_add_prob` | 0.4 | Higher = denser connections |
| `weight_mutate_rate` | 0.8 | Higher = more weight variation |
| `max_stagnation` | 15 | Generations before stagnant species die |
| `survival_threshold` | 0.25 | Fraction of species that reproduce |

## 📁 Project Structure

```
evolve-creature/
├── main.py                    # Main game loop
├── creature/
│   ├── body.py                # Creature body data structures
│   ├── builder.py             # Procedural body generator
│   └── muscle.py              # Muscle contraction logic
├── physics/
│   ├── world.py               # Pymunk space setup
│   └── renderer.py            # Physics body rendering
├── ai/
│   ├── brain.py               # Neural network I/O mapping
│   ├── neat_runner.py         # NEAT evolution manager
│   └── genome_store.py        # Genome save/load
├── ui/
│   ├── camera.py              # Smooth-follow camera
│   ├── hud.py                 # HUD overlay
│   ├── visualizer.py          # Neural network visualizer
│   └── stats_panel.py         # Fitness history graph 
├── utils/
│   ├── colors.py              # Color constants
│   └── fonts.py               # Font loading helper
├── config-feedforward.txt     # NEAT configuration
├── requirements.txt           # Python dependencies
└── README.md
```

## 📄 License

MIT License — do whatever you want with it.
