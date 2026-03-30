"""Save/load best genome as pickle."""
import pickle
import os

DEFAULT_PATH = "best_genome.pkl"


def save_genome(genome, config, path=None, generation=0, fitness=0):
    """Save a genome to a pickle file with metadata."""
    if path is None:
        path = DEFAULT_PATH

    data = {
        "genome": genome,
        "config": config,
        "generation": generation,
        "fitness": fitness,
    }

    with open(path, "wb") as f:
        pickle.dump(data, f)
    print(f"[SAVE] Genome saved to {path} (gen={generation}, fitness={fitness:.1f})")


def load_genome(path=None):
    """Load a genome from a pickle file. Returns (genome, config, generation, fitness) or None."""
    if path is None:
        path = DEFAULT_PATH

    if not os.path.exists(path):
        print(f"[LOAD] No genome file found at {path}")
        return None

    with open(path, "rb") as f:
        data = pickle.load(f)

    genome = data.get("genome")
    config = data.get("config")
    generation = data.get("generation", 0)
    fitness = data.get("fitness", 0)

    print(f"[LOAD] Genome loaded from {path} (gen={generation}, fitness={fitness:.1f})")
    return genome, config, generation, fitness
