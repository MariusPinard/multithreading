#!/usr/bin/env python3
from multiprocessing.managers import BaseManager
from queue import Queue

HOST = "127.0.0.1"
PORT = 50000
AUTHKEY = b"secret"

task_queue: Queue = Queue()
result_queue: Queue = Queue()


def get_task_queue() -> Queue:
    return task_queue


def get_result_queue() -> Queue:
    return result_queue


class QueueManager(BaseManager):
    pass


QueueManager.register("get_task_queue", callable=get_task_queue)
QueueManager.register("get_result_queue", callable=get_result_queue)


class QueueClient:
    def __init__(
        self,
        host: str = HOST,
        port: int = PORT,
        authkey: bytes = AUTHKEY,
    ) -> None:
        self.manager = QueueManager(address=(host, port), authkey=authkey)
        self.manager.connect()
        self.task_queue = self.get_task_queue()
        self.result_queue = self.get_result_queue()

    def get_task_queue(self):
        return self.manager.get_task_queue()

    def get_result_queue(self):
        return self.manager.get_result_queue()


def main() -> None:
    manager = QueueManager(address=(HOST, PORT), authkey=AUTHKEY)
    server = manager.get_server()
    print(f"QueueManager démarré sur {HOST}:{PORT}...")
    server.serve_forever()


if __name__ == "__main__":
    main()
