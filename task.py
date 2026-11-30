import json
import time

import numpy as np


class Task:
    def __init__(self, identifier: int = 0, size: int | None = None) -> None:
        self.identifier = identifier
        self.size = size or np.random.randint(300, 3_000)
        self.a = np.random.rand(self.size, self.size)
        self.b = np.random.rand(self.size)
        self.x = np.zeros(self.size)
        self.time = 0.0

    def work(self) -> None:
        start = time.perf_counter()
        self.x = np.linalg.solve(self.a, self.b)
        self.time = time.perf_counter() - start

    def to_json(self) -> str:
        data = {
            "identifier": self.identifier,
            "size": self.size,
            "a": self.a.tolist(),
            "b": self.b.tolist(),
            "x": self.x.tolist() if self.x is not None else None,
            "time": self.time,
        }
        return json.dumps(data)

    @staticmethod
    def from_json(text: str) -> "Task":
        data = json.loads(text)
        task = Task(identifier=data["identifier"], size=data["size"])
        task.a = np.array(data["a"], dtype=float)
        task.b = np.array(data["b"], dtype=float)
        task.x = np.array(data["x"], dtype=float) if data["x"] is not None else None
        task.time = float(data["time"])
        return task

    def __eq__(self, other: "Task") -> bool:
        if not isinstance(other, Task):
            return False
        if self.x is None or other.x is None:
            same_x = self.x is other.x
        else:
            same_x = bool(np.allclose(self.x, other.x))
        return (
            self.identifier == other.identifier
            and self.size == other.size
            and bool(np.isclose(self.time, other.time))
            and bool(np.allclose(self.a, other.a))
            and bool(np.allclose(self.b, other.b))
            and same_x
        )
