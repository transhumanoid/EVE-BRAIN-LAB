"""Sparse Distributed Memory index.
Fixed-size address space. Patterns written as distributed activations.
No weights to retrain — adding knowledge strengthens addresses, never overwrites.
Hebbian updates bump co-activated addresses on repeat patterns.
"""
import math
import random


class SDMIndex:
    def __init__(self, address_count=1000, dimensions=64, activation_radius=0.4):
        self.address_count = address_count
        self.dimensions = dimensions
        self.activation_radius = activation_radius
        # each address: (center_vector, strength_map)
        self.addresses = []
        for _ in range(address_count):
            center = [random.uniform(-1.0, 1.0) for _ in range(dimensions)]
            self.addresses.append({"center": center, "strengths": {}})

    def _cosine(self, a, b):
        dot = sum(x * y for x, y in zip(a, b))
        na = math.sqrt(sum(x * x for x in a))
        nb = math.sqrt(sum(x * x for x in b))
        if na == 0 or nb == 0:
            return 0.0
        return dot / (na * nb)

    def _active_addresses(self, pattern):
        """Return addresses within activation radius of the pattern."""
        active = []
        for i, addr in enumerate(self.addresses):
            sim = self._cosine(pattern, addr["center"])
            if sim >= self.activation_radius:
                active.append(i)
        return active

    def write(self, pattern, label):
        """Write a pattern into the SDM. Strengthens co-activated addresses."""
        active = self._active_addresses(pattern)
        for i in active:
            addr = self.addresses[i]
            if label not in addr["strengths"]:
                addr["strengths"][label] = 0.0
            addr["strengths"][label] += 1.0
        return len(active)

    def read(self, pattern, top_k=3):
        """Read the nearest labels by summed activation strength."""
        active = self._active_addresses(pattern)
        totals = {}
        for i in active:
            for label, strength in self.addresses[i]["strengths"].items():
                totals[label] = totals.get(label, 0.0) + strength
        ranked = sorted(totals.items(), key=lambda x: x[1], reverse=True)
        return ranked[:top_k]

    def hebbian_update(self, pattern_a, pattern_b, label_a, label_b, boost=0.5):
        """Strengthen addresses where both patterns co-activate."""
        active_a = set(self._active_addresses(pattern_a))
        active_b = set(self._active_addresses(pattern_b))
        shared = active_a & active_b
        for i in shared:
            addr = self.addresses[i]
            addr["strengths"][label_a] = addr["strengths"].get(label_a, 0.0) + boost
            addr["strengths"][label_b] = addr["strengths"].get(label_b, 0.0) + boost
        return len(shared)
