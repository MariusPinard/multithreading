import multiprocessing
import unittest

import numpy as np

from boss import Boss
from manager import (
    AUTHKEY,
    HOST,
    QueueClient,
    QueueManager,
    get_result_queue,
    get_task_queue,
)
from minion import Minion


def _run_minion(port: int) -> None:
    minion = Minion(host=HOST, port=port, authkey=AUTHKEY)
    minion.work()


class TestDistributedQueue(unittest.TestCase):
    def setUp(self) -> None:
        QueueManager.register("get_task_queue", callable=get_task_queue)
        QueueManager.register("get_result_queue", callable=get_result_queue)
        self.manager = QueueManager(address=(HOST, 0), authkey=AUTHKEY)
        self.manager.start()
        self.port = self.manager.address[1]

    def tearDown(self) -> None:
        self.manager.shutdown()

    def test_queue_client_connection(self) -> None:
        client = QueueClient(host=HOST, port=self.port, authkey=AUTHKEY)
        client.task_queue.put("ping")
        self.assertEqual(client.task_queue.get(), "ping")

    def test_boss_and_minions_workflow(self) -> None:
        nb_tasks = 4
        minions = [
            multiprocessing.Process(target=_run_minion, args=(self.port,))
            for _ in range(2)
        ]
        for p in minions:
            p.start()

        boss = Boss(nb_tasks=nb_tasks, host=HOST, port=self.port, authkey=AUTHKEY)
        boss.work()

        for p in minions:
            p.join(timeout=10)
            self.assertFalse(p.is_alive())

        self.assertEqual(len(boss.results), nb_tasks)
        for res in boss.results:
            self.assertGreater(res.time, 0.0)
            for res in boss.results:
                self.assertGreater(res.time, 0.0)
                np.testing.assert_allclose(res.a @ res.x, res.b)


if __name__ == "__main__":
    unittest.main()
