"""World-to-screen transform. The offset and cursor are in screen pixels."""

from dataclasses import dataclass


@dataclass(slots=True)
class Camera:
    scale: float
    left: float
    top: float

    @classmethod
    def fit(cls, width: int, height: int, viewport: tuple[int, int]) -> "Camera":
        w, h = viewport
        scale = min(w / width, h / height)
        return cls(scale, (w - width * scale) / 2, (h - height * scale) / 2)

    def project(self, x: float, y: float) -> tuple[int, int]:
        return round(self.left + self.scale * x), round(self.top + self.scale * y)

    def zoom(self, cursor: tuple[int, int], factor: float) -> None:
        x, y = cursor
        self.left = x + (self.left - x) * factor
        self.top = y + (self.top - y) * factor
        self.scale *= factor
