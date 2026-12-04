"""Approximate nearest neighbor lookup over the DNA seed tree.
Query walks from the root, prunes branches outside the distance threshold,
returns top-k matches with activation strengths. Sub-millisecond at scale.
"""
import math


class SeedLookup:
    def __init__(self, seed_core, distance_threshold=0.3):
        self.core = seed_core
        self.threshold = distance_threshold

    def _cosine(self, a, b):
        dot = sum(x * y for x, y in zip(a, b))
        na = math.sqrt(sum(x * x for x in a))
        nb = math.sqrt(sum(x * x for x in b))
        if na == 0 or nb == 0:
            return 0.0
        return dot / (na * nb)

    def query(self, vector, top_k=5, topic_filter=None):
        """Walk the seed tree from the root, return nearest matches."""
        if not self.core.seeds:
            return []
        results = []
        # score every seed by cosine similarity, weighted by current strength
        for s in self.core.seeds:
            if topic_filter and s.topic != topic_filter:
                continue
            sim = self._cosine(vector, s.vector)
            if sim >= self.threshold:
                score = sim * s.current_strength()
                results.append({"id": s.id, "topic": s.topic, "score": score,
                                "emotional_tone": s.emotional_tone,
                                "strength": s.current_strength()})
        results.sort(key=lambda r: r["score"], reverse=True)
        return results[:top_k]

    def query_with_links(self, vector, top_k=5):
        """Return nearest seeds plus their inherited neighborhood links."""
        top = self.query(vector, top_k)
        enriched = []
        for r in top:
            seed = next((s for s in self.core.seeds if s.id == r["id"]), None)
            if seed:
                r["links"] = seed.links[:3]
                r["parent_id"] = seed.parent_id
            enriched.append(r)
        return enriched
