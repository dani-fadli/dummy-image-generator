from __future__ import annotations

import random
from abc import ABC, abstractmethod

from PIL import Image


class Renderer(ABC):
    name: str = "base"

    @abstractmethod
    def render(self, width: int, height: int, rng: random.Random) -> Image.Image:
        ...
