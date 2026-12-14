import io
import unittest
from queue import Queue
from types import SimpleNamespace
from unittest.mock import Mock

from tp_multithreading.proxy import Proxy
from tp_multithreading.task import Task


class TestProxy(unittest.TestCase):
    def setUp(self):
        self.handler = Proxy.__new__(Proxy)
        self.tasks = Queue()
        self.results = Queue()
        self.handler.server = SimpleNamespace(
            client=SimpleNamespace(task_queue=self.tasks, result_queue=self.results)
        )
        self.handler.respond = Mock()

    def test_get_consumes_stop(self):
        self.tasks.put(None)
        self.handler.do_GET()
        self.handler.respond.assert_called_once_with(200, "null")
        self.assertTrue(self.tasks.empty())

    def test_get_empty_is_not_stop(self):
        self.handler.do_GET()
        self.handler.respond.assert_called_once_with(204, "")

    def test_get_task(self):
        task = Task(1, 2)
        self.tasks.put(task)
        self.handler.do_GET()
        self.handler.respond.assert_called_once_with(200, task.to_json())

    def post(self, content):
        self.handler.headers = {"Content-Length": str(len(content))}
        self.handler.rfile = io.BytesIO(content)
        self.handler.do_POST()

    def test_post_task(self):
        task = Task(1, 2)
        task.work()
        self.post(task.to_json().encode())
        self.assertEqual(self.results.get_nowait(), task)
        self.assertEqual(self.handler.respond.call_args.args[0], 200)

    def test_post_bad_json(self):
        self.post(b"{")
        self.assertEqual(self.handler.respond.call_args.args[0], 400)
        self.assertTrue(self.results.empty())


if __name__ == "__main__":
    unittest.main()
