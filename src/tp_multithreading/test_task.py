import json
import unittest
from unittest.mock import patch

import numpy as np

from tp_multithreading.task import Task, validate_result


class TestTask(unittest.TestCase):
    def test_solve(self) -> None:
        task = Task(size=100)
        task.work()
        np.testing.assert_allclose(task.a @ task.x, task.b, rtol=1e-5, atol=1e-8)

    def test_json_equality(self) -> None:
        task = Task(identifier=37, size=5)
        self.assertIsNone(Task.from_json(task.to_json()).x)
        self.assertEqual(task, Task.from_json(task.to_json()))
        task.work()
        restored = Task.from_json(task.to_json())
        self.assertEqual(task, restored)
        self.assertIsInstance(restored.a, np.ndarray)
        self.assertIsInstance(restored.b, np.ndarray)
        self.assertIsInstance(restored.x, np.ndarray)

    def test_known_system(self):
        task = Task(size=2)
        task.a = np.array([[3.0, 1.0], [1.0, 2.0]])
        task.b = np.array([9.0, 8.0])
        task.work()
        np.testing.assert_allclose(task.x, [2.0, 3.0], atol=1e-12)

    def test_json_preserves_precision(self):
        task = Task(size=2)
        task.a[0, 0] = 0.12345678901234567
        task.time = 0.12345678901234567
        self.assertEqual(task, Task.from_json(task.to_json()))

    def test_json_does_not_generate_random_matrix(self):
        text = Task(size=2).to_json()
        with patch("numpy.random.rand", side_effect=AssertionError("allocation")):
            Task.from_json(text)

    def test_json_rejects_bad_dimensions(self):
        data = json.loads(Task(size=2).to_json())
        data["b"] = [1.0]
        with self.assertRaises(ValueError):
            Task.from_json(json.dumps(data))

    def test_json_rejects_nonfinite(self):
        data = json.loads(Task(size=2).to_json())
        data["time"] = float("nan")
        with self.assertRaises(ValueError):
            Task.from_json(json.dumps(data))

    def test_invalid_size(self):
        for size in [0, -1]:
            with self.assertRaises(ValueError):
                Task(size=size)

    def test_equality_other_type_and_shape(self):
        self.assertNotEqual(Task(size=2), object())
        self.assertNotEqual(Task(size=2), Task(size=3))


class TestResultValidation(unittest.TestCase):
    def setUp(self):
        self.original = Task(identifier=4, size=3)
        self.result = Task.from_json(self.original.to_json())
        self.result.work()
        self.expected = {4: self.original}

    def test_valid(self):
        seen = set()
        validate_result(self.result, self.expected, seen)
        self.assertEqual(seen, {4})

    def test_unknown_identifier(self):
        self.result.identifier = 999
        with self.assertRaises(ValueError):
            validate_result(self.result, self.expected, set())

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            validate_result(self.result, self.expected, {4})

    def test_changed_input(self):
        self.result.a[0, 0] += 1
        with self.assertRaises(ValueError):
            validate_result(self.result, self.expected, set())

    def test_wrong_dimensions(self):
        self.result.x = np.zeros(2)
        with self.assertRaises(ValueError):
            validate_result(self.result, self.expected, set())

    def test_wrong_solution(self):
        self.result.x[:] = 0
        with self.assertRaises(ValueError):
            validate_result(self.result, self.expected, set())

    def test_missing_solution(self):
        self.result.x = None
        with self.assertRaises(ValueError):
            validate_result(self.result, self.expected, set())


if __name__ == "__main__":
    unittest.main()
