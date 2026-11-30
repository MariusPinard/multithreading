#!/usr/bin/env python3
import time

import numpy as np

from manager import QueueClient
from task import Task


class Boss(QueueClient):
    def __init__(self, nb_tasks: int = 10, **kwargs) -> None:
        super().__init__(**kwargs)
        self.nb_tasks = nb_tasks
        self.tasks: list[Task] = []

    def work(self) -> None:
        start = time.perf_counter()
        self.tasks = []

        for i in range(self.nb_tasks):
            task = Task(identifier=i)
            self.tasks.append(task)
            self.task_queue.put(task)
            print(f"[Boss] Tâche {task.identifier} envoyée (taille {task.size}).")

        self.task_queue.put(None)

        completed_tasks: list[Task] = []
        for _ in range(self.nb_tasks):
            result = self.result_queue.get()
            is_valid = np.allclose(result.a @ result.x, result.b)
            assert is_valid, f"Résultat invalide pour la tâche {result.identifier}"
            completed_tasks.append(result)
            print(
                f"[Boss] Résultat reçu pour la tâche {result.identifier} "
                f"(temps : {result.time:.4f}s, valide : {is_valid})."
            )

        self.tasks = completed_tasks
        total = time.perf_counter() - start
        print(f"[Boss] Toutes les tâches sont validées en {total:.4f}s.")


if __name__ == "__main__":
    boss = Boss(nb_tasks=10)
    boss.work()
