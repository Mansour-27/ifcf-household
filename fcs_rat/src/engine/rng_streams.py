"""Deterministic sub-seeds for paired threat-stream replay."""

from __future__ import annotations

import hashlib
import random
from typing import Union


def subseed(master_seed: int, event_id: str, decision_type: str) -> int:
  payload = f"{master_seed}:{event_id}:{decision_type}".encode("utf-8")
  digest = hashlib.sha256(payload).digest()
  return int.from_bytes(digest[:8], "big") % (2**31 - 1)


def rng_for(master_seed: int, event_id: str, decision_type: str) -> random.Random:
  return random.Random(subseed(master_seed, event_id, decision_type))


def uniform(master_seed: int, event_id: str, decision_type: str) -> float:
  return rng_for(master_seed, event_id, decision_type).random()


def bernoulli(master_seed: int, event_id: str, decision_type: str, p: float) -> bool:
  p = max(0.0, min(1.0, p))
  return uniform(master_seed, event_id, decision_type) < p
