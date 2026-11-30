import unittest

import numpy as np

from task import Task


class TestTask(unittest.TestCase):
    def test_solve(self) -> None:
        task = Task(size=100)
        task.work()
        np.testing.assert_allclose(task.a @ task.x, task.b, rtol=1e-5, atol=1e-8)

    def test_json_equality(self) -> None:
        a = Task()
        txt = a.to_json()
        b = Task.from_json(txt)
        self.assertEqual(a, b)

        a.work()
        b_solved = Task.from_json(a.to_json())
        self.assertEqual(a, b_solved)


if __name__ == "__main__":
    unittest.main()
