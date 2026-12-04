"""DNA Seed Core — fractal self-similar memory propagation.
Each memory is a seed: vector, timestamp, decay rate, link list.
New seeds sprout from the nearest existing seed, inheriting its neighborhood.
The tree grows from the root; deep branches carry fine detail, the trunk holds broad strokes.
"""
import time
import math
import uuid


class Seed:
    def __init__(self, vector, parent_id=None, topic="", emotional_tone=0.0):
        self.id = str(uuid.uuid4())[:8]
        self.vector = vector
        self.parent_id = parent_id
        self.topic = topic
        self.emotional_tone = emotional_tone
        self.timestamp = time.time()
        self.decay_rate = 0.01
        self.strength = 1.0
        self.children = []
        self.links = []

    def age(self):
        return time.time() - self.timestamp

    def current_strength(self):
        return self.strength * math.exp(-self.decay_rate * self.age())

    def link(self, other_seed_id, weight=1.0):
        self.links.append({"id": other_seed_id, "weight": weight})


class DNASeedCore:
    def __init__(self, dimensions=64):
        self.dimensions = dimensions
        self.seeds = []
        self.root = None

    def _cosine(self, a, b):
        dot = sum(x * y for x, y in zip(a, b))
        na = math.sqrt(sum(x * x for x in a))
        nb = math.sqrt(sum(x * x for x in b))
        if na == 0 or nb == 0:
            return 0.0
        return dot / (na * nb)

    def _nearest(self, vector):
        if not self.seeds:
            return None
        best = None
        best_sim = -2.0
        for s in self.seeds:
            sim = self._cosine(vector, s.vector)
            if sim > best_sim:
                best_sim = sim
                best = s
        return best

    def plant(self, vector, topic="", emotional_tone=0.0):
        """Plant a new seed. It sprouts from the nearest existing seed."""
        parent = self._nearest(vector)
        parent_id = parent.id if parent else None
        seed = Seed(vector, parent_id, topic, emotional_tone)
        if parent:
            parent.children.append(seed.id)
            # inherit neighborhood links from parent
            for link in parent.links[:3]:
                seed.link(link["id"], link["weight"] * 0.5)
            parent.link(seed.id, 0.5)
        self.seeds.append(seed)
        if self.root is None:
            self.root = seed
        return seed

    def strengthen(self, seed_id, amount=0.1):
        for s in self.seeds:
            if s.id == seed_id:
                s.strength += amount
                return s
        return None

    def get_tree_depth(self):
        if not self.seeds:
            return 0
        depths = {s.id: 0 for s in self.seeds}
        changed = True
        while changed:
            changed = False
            for s in self.seeds:
                if s.parent_id and s.parent_id in depths:
                    new_depth = depths[s.parent_id] + 1
                    if new_depth > depths[s.id]:
                        depths[s.id] = new_depth
                        changed = True
        return max(depths.values()) if depths else 0
