from manager import QueueClient


class Minion(QueueClient):
    def work(self) -> None:
        while True:
            task = self.task_queue.get()
            if task is None:
                # Remet le signal d'arrêt pour d'éventuels autres minions
                self.task_queue.put(None)
                break
            print(
                f"[Minion] Traitement de la tâche {task.identifier} (taille {task.size})..."
            )
            task.work()
            self.result_queue.put(task)
            print(f"[Minion] Tâche {task.identifier} terminée en {task.time:.4f}s.")


if __name__ == "__main__":
    minion = Minion()
    minion.work()
