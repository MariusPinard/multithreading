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


class QueueClient:
    def __init__(
        self,
        host: str = HOST,
        port: int = PORT,
        authkey: bytes = AUTHKEY,
    ) -> None:
        QueueManager.register("get_task_queue")
        QueueManager.register("get_result_queue")
        self.manager = QueueManager(address=(host, port), authkey=authkey)
        self.manager.connect()
        self.task_queue = self.manager.get_task_queue()
        self.result_queue = self.manager.get_result_queue()


if __name__ == "__main__":
    QueueManager.register("get_task_queue", callable=get_task_queue)
    QueueManager.register("get_result_queue", callable=get_result_queue)
    manager = QueueManager(address=(HOST, PORT), authkey=AUTHKEY)
    server = manager.get_server()
    print(f"QueueManager démarré sur {HOST}:{PORT}...")
    server.serve_forever()
