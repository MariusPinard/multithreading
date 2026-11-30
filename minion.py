#!/usr/bin/env python3
from manager import QueueClient
from task import Task


class Minion(QueueClient):
    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self.task: Task | None = None

    def work(self) -> None:
        while True:
            self.task = self.task_queue.get()
            if self.task is None:
                self.task_queue.put(None)
                break
            print(
                f"[Minion] Traitement de la tâche {self.task.identifier} "
                f"(taille {self.task.size})..."
            )
            self.task.work()
            self.result_queue.put(self.task)
            print(
                f"[Minion] Tâche {self.task.identifier} terminée "
                f"en {self.task.time:.4f}s."
            )


if __name__ == "__main__":
    minion = Minion()
    minion.work()
