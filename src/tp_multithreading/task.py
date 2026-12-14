import json
import time

import numpy as np


class Task:
    def __init__(self, identifier: int = 0, size: int | None = None) -> None:
        self.identifier = identifier
        self.size = int(np.random.randint(300, 3_000)) if size is None else size
        if not isinstance(self.size, int) or self.size <= 0:
            raise ValueError("La taille doit être un entier strictement positif")
        self.a = np.random.rand(self.size, self.size)
        self.b = np.random.rand(self.size)
        self.x = None
        self.time = 0.0
        self.worker = ""

    def work(self) -> None:
        start = time.perf_counter()
        self.x = np.linalg.solve(self.a, self.b)
        self.time = time.perf_counter() - start

    def to_json(self) -> str:
        return json.dumps(
            {
                "identifier": self.identifier,
                "size": self.size,
                "a": self.a.tolist(),
                "b": self.b.tolist(),
                "x": self.x.tolist() if self.x is not None else None,
                "time": self.time,
                "worker": self.worker,
            },
            allow_nan=False,
        )

    @staticmethod
    def from_json(text: str) -> "Task":
        return Task.from_dict(json.loads(text))

    @staticmethod
    def from_dict(data: dict) -> "Task":
        # Pas de génération aléatoire ni d'allocation d'une matrice supplémentaire.
        task = Task.__new__(Task)
        task.identifier = data["identifier"]
        task.size = data["size"]
        if (
            type(task.identifier) is not int
            or type(task.size) is not int
            or task.size <= 0
        ):
            raise ValueError("Identifiant ou taille invalide")
        task.a = np.asarray(data["a"], dtype=float)
        task.b = np.asarray(data["b"], dtype=float)
        task.x = np.asarray(data["x"], dtype=float) if data["x"] is not None else None
        task.time = float(data["time"])
        task.worker = data.get("worker", "")
        task.check_dimensions()
        return task

    def check_dimensions(self) -> None:
        for array, shape in [(self.a, (self.size, self.size)), (self.b, (self.size,))]:
            if array.shape != shape or not np.isfinite(array).all():
                raise ValueError("Dimensions ou valeurs invalides")
        if self.x is not None and (
            self.x.shape != (self.size,) or not np.isfinite(self.x).all()
        ):
            raise ValueError("Solution invalide")
        if not np.isfinite(self.time) or self.time < 0:
            raise ValueError("Temps invalide")

    def __eq__(self, other: "Task") -> bool:
        if not isinstance(other, Task):
            return False
        return (
            self.identifier == other.identifier
            and self.size == other.size
            and self.time == other.time
            and np.array_equal(self.a, other.a)
            and np.array_equal(self.b, other.b)
            and np.array_equal(self.x, other.x)
            and self.worker == other.worker
        )


def validate_result(result: Task, expected: dict[int, Task], seen: set[int]) -> None:
    """Vérifie l'identité, les données et le résidu avant d'accepter un résultat."""
    if not isinstance(result, Task) or result.identifier not in expected:
        raise ValueError("Identifiant inconnu")
    if result.identifier in seen:
        raise ValueError("Résultat dupliqué")
    original = expected[result.identifier]
    result.check_dimensions()
    if (
        result.size != original.size
        or not np.array_equal(result.a, original.a)
        or not np.array_equal(result.b, original.b)
    ):
        raise ValueError("Les données ne correspondent pas à la tâche envoyée")
    if result.x is None or not np.allclose(
        original.a @ result.x, original.b, rtol=1e-5, atol=1e-8
    ):
        raise ValueError("Résidu Ax - B invalide")
    seen.add(result.identifier)
