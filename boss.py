import time

from manager import QueueClient
from task import Task


class Boss(QueueClient):
    def __init__(self, nb_tasks: int = 10, **kwargs) -> None:
        super().__init__(**kwargs)
        self.nb_tasks = nb_tasks
        self.results: list[Task] = []

    def work(self) -> None:
        start = time.perf_counter()
        self.results = []

        for i in range(self.nb_tasks):
            task = Task(identifier=i)
            self.task_queue.put(task)
            print(f"[Boss] Tâche {task.identifier} envoyée (taille {task.size}).")

        self.task_queue.put(None)

        for _ in range(self.nb_tasks):
            result = self.result_queue.get()
            self.results.append(result)
            print(
                f"[Boss] Résultat reçu pour la tâche {result.identifier} "
                f"(temps de calcul : {result.time:.4f}s)."
            )

        total = time.perf_counter() - start
        print(f"[Boss] Toutes les tâches sont terminées en {total:.4f}s.")


if __name__ == "__main__":
    boss = Boss(nb_tasks=10)
    boss.work()
