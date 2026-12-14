#!/usr/bin/env python3
import argparse
import os
from queue import Empty

from tp_multithreading.manager import QueueClient
from tp_multithreading.task import Task


class Minion(QueueClient):
    def __init__(self, timeout: float = 300, **kwargs) -> None:
        super().__init__(**kwargs)
        self.timeout = timeout
        self.task: Task | None = None

    def work(self) -> None:
        while True:
            try:
                self.task = self.task_queue.get(timeout=self.timeout)
            except Empty:
                return
            if self.task is None:
                return
            self.task.work()
            self.task.worker = f"python-{os.getpid()}"
            self.result_queue.put(self.task)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--timeout", type=float, default=300)
    args = parser.parse_args()
    Minion(timeout=args.timeout).work()


if __name__ == "__main__":
    main()
