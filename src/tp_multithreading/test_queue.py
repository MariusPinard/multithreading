import multiprocessing
import unittest
from queue import Empty, Queue

import numpy as np

from tp_multithreading.boss import Boss
from tp_multithreading.manager import AUTHKEY, HOST, QueueClient, QueueManager
from tp_multithreading.minion import Minion
from tp_multithreading.task import Task


def _run_minion(port: int) -> None:
    Minion(port=port, timeout=10).work()


class TestDistributedQueue(unittest.TestCase):
    def setUp(self) -> None:
        self.manager = QueueManager(
            address=(HOST, 0),
            authkey=AUTHKEY,
            ctx=multiprocessing.get_context("spawn"),
        )
        self.manager.start()
        self.addCleanup(self.manager.shutdown)
        self.port = self.manager.address[1]

    def test_queue_client_connection(self) -> None:
        client = QueueClient(port=self.port)
        client.task_queue.put("ping")
        self.assertEqual(client.task_queue.get(timeout=2), "ping")

    def test_boss_and_minions_workflow(self) -> None:
        # Même manager pour six lots : 1, 2, 4 workers, deux fois chacun.
        for count in (1, 2, 4):
            for run in range(2):
                with self.subTest(workers=count, run=run):
                    workers = [
                        multiprocessing.get_context("spawn").Process(
                            target=_run_minion, args=(self.port,)
                        )
                        for _ in range(count)
                    ]
                    try:
                        for process in workers:
                            process.start()
                        boss = Boss(workers=count, port=self.port, timeout=20)
                        boss.work([Task(i, 20) for i in range(10)])
                        self.assertEqual(len(boss.tasks), 10)
                        for result in boss.tasks:
                            self.assertGreater(result.time, 0)
                            np.testing.assert_allclose(
                                result.a @ result.x, result.b, rtol=1e-5, atol=1e-8
                            )
                        for process in workers:
                            process.join(timeout=10)
                            self.assertEqual(process.exitcode, 0)
                        with self.assertRaises(Empty):
                            boss.task_queue.get_nowait()
                        with self.assertRaises(Empty):
                            boss.result_queue.get_nowait()
                    finally:
                        for process in workers:
                            if process.is_alive():
                                process.terminate()
                                process.join(timeout=5)


class TestQueueLifecycle(unittest.TestCase):
    def test_minion_consumes_sentinel_once(self):
        minion = Minion.__new__(Minion)
        minion.task_queue = Queue()
        minion.result_queue = Queue()
        minion.timeout = 0.01
        minion.task_queue.put(None)
        minion.work()
        self.assertTrue(minion.task_queue.empty())

    def test_idle_minion_exits(self):
        minion = Minion.__new__(Minion)
        minion.task_queue = Queue()
        minion.timeout = 0.001
        minion.work()

    def test_boss_timeout(self):
        boss = Boss.__new__(Boss)
        boss.task_queue = Queue()
        boss.result_queue = Queue()
        boss.workers = 2
        boss.timeout = 0.001
        with self.assertRaises(TimeoutError):
            boss.work([Task(0, 2)])
        self.assertIsInstance(boss.task_queue.get_nowait(), Task)
        self.assertIsNone(boss.task_queue.get_nowait())
        self.assertIsNone(boss.task_queue.get_nowait())
        self.assertTrue(boss.task_queue.empty())


if __name__ == "__main__":
    unittest.main()
