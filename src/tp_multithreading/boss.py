#!/usr/bin/env python3
import argparse
import time
from queue import Empty

from tp_multithreading.manager import QueueClient
from tp_multithreading.task import Task, validate_result


class Boss(QueueClient):
    def __init__(
        self, nb_tasks: int = 10, workers: int = 1, timeout: float = 120, **kwargs
    ) -> None:
        super().__init__(**kwargs)
        if workers < 1 or nb_tasks < 1 or timeout <= 0:
            raise ValueError(
                "Nombre de tâches, workers et timeout strictement positifs"
            )
        self.nb_tasks = nb_tasks
        self.workers = workers
        self.timeout = timeout
        self.tasks: list[Task] = []

    def work(self, tasks: list[Task] | None = None) -> float:
        start = time.perf_counter()
        submitted = (
            tasks if tasks is not None else [Task(i) for i in range(self.nb_tasks)]
        )
        expected = {task.identifier: task for task in submitted}
        if not submitted or len(expected) != len(submitted):
            raise ValueError("Les identifiants doivent être uniques et le lot non vide")
        for task in submitted:
            self.task_queue.put(task)
        # Un marqueur consommé définitivement par travailleur, Python ou C++.
        for _ in range(self.workers):
            self.task_queue.put(None)
        self.tasks = []
        seen: set[int] = set()
        deadline = time.monotonic() + self.timeout
        for _ in submitted:
            try:
                result = self.result_queue.get(
                    timeout=max(0, deadline - time.monotonic())
                )
            except Empty as exc:
                raise TimeoutError(
                    f"Résultats manquants : {set(expected) - seen}"
                ) from exc
            validate_result(result, expected, seen)
            self.tasks.append(result)
            print(
                f"[Boss] Tâche {result.identifier} validée ({result.worker}, {result.time:.6f}s)."
            )
        total = time.perf_counter() - start
        print(f"[Boss] {len(seen)} tâches validées en {total:.4f}s.")
        return total


def main() -> None:
    parser = argparse.ArgumentParser(description="Envoyer dix tâches aux minions")
    parser.add_argument(
        "--workers", type=int, default=1, help="Total des minions Python et C++"
    )
    parser.add_argument(
        "--size", type=int, help="Taille fixe ; sinon tailles aléatoires du TP"
    )
    parser.add_argument("--timeout", type=float, default=120)
    args = parser.parse_args()
    boss = Boss(workers=args.workers, timeout=args.timeout)
    boss.work([Task(i, args.size) for i in range(10)])


if __name__ == "__main__":
    main()
