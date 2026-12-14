"""Mesures brutes : calcul/JSON local ou vrais minions via QueueManager/HTTP."""

import argparse
import contextlib
import csv
import hashlib
import io
import json
import multiprocessing
import os
import platform
import statistics
import subprocess
import threading
import time
from pathlib import Path

# Ces variables doivent être fixées avant l'import de NumPy, y compris au spawn.
for variable in (
    "OPENBLAS_NUM_THREADS",
    "OMP_NUM_THREADS",
    "MKL_NUM_THREADS",
    "BLIS_NUM_THREADS",
):
    os.environ[variable] = "1"

import numpy as np

from tp_multithreading.integration import run_batch
from tp_multithreading.manager import AUTHKEY, HOST, QueueManager
from tp_multithreading.proxy import make_server
from tp_multithreading.task import Task, validate_result


def dataset(size, count, seed):
    rng = np.random.default_rng(seed)
    tasks = []
    for identifier in range(count):
        task = Task(identifier, size)
        task.a = rng.random((size, size))
        task.a += np.eye(size) * size
        task.b = rng.random(size)
        tasks.append(task)
    return tasks


def python_local(text):
    start = time.perf_counter()
    tasks = [Task.from_dict(data) for data in json.loads(text)]
    parse = time.perf_counter() - start
    for task in tasks:
        task.work()
    serialize_start = time.perf_counter()
    serialized = "[" + ",".join(task.to_json() for task in tasks) + "]"
    serialize = time.perf_counter() - serialize_start
    total = time.perf_counter() - start
    return {
        "results": json.loads(serialized),
        "parse_s": parse,
        "serialize_s": serialize,
        "solve_s": sum(task.time for task in tasks),
        "total_s": total,
    }


def validate(data, originals):
    seen = set()
    expected = {task.identifier: task for task in originals}
    for result in data:
        validate_result(Task.from_dict(result), expected, seen)
    if seen != set(expected):
        raise ValueError("Résultats manquants")


def local_measure(cpp, text, configuration, originals):
    start = time.perf_counter()
    if configuration == "python-local":
        result = python_local(text)
    else:
        threads = int(configuration.rsplit("-", 1)[1])
        process = subprocess.run(
            [cpp, "--batch", str(threads)],
            input=text,
            capture_output=True,
            text=True,
            timeout=180,
            check=True,
        )
        result = json.loads(process.stdout)
        if result["eigen_threads"] != threads:
            raise RuntimeError("Nombre de threads Eigen incorrect")
    wall = time.perf_counter() - start
    validate(result.pop("results"), originals)
    return result, wall


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["local", "distributed"], default="local")
    parser.add_argument("--sizes", nargs="+", type=int, default=[100, 500, 1000])
    parser.add_argument("--tasks", type=int, default=4)
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--cpp", default="build/low_level")
    parser.add_argument("--output", type=Path, default=Path("results/local.csv"))
    args = parser.parse_args()
    if args.repeats < 5 or args.tasks < 1 or min(args.sizes) < 1:
        parser.error("Au moins cinq répétitions, une tâche et des tailles positives")
    cpp = str(Path(args.cpp).resolve(strict=True))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    config_output = io.StringIO()
    with contextlib.redirect_stdout(config_output):
        np.show_config()
    metadata = {
        "python": platform.python_version(),
        "numpy": np.__version__,
        "platform": platform.platform(),
        "cpu_count": os.cpu_count(),
        "cpu": subprocess.run(
            ["lscpu"], capture_output=True, text=True, check=True
        ).stdout,
        "numpy_config": config_output.getvalue(),
        "seed": args.seed,
        "tasks": args.tasks,
        "repeats": args.repeats,
        "sizes": args.sizes,
        "mode": args.mode,
        "blas_threads": 1,
        "date": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "cpp_build": "Release requis (voir commande CMake)",
        "datasets_sha256": {},
    }
    fields = [
        "configuration",
        "size",
        "tasks",
        "repeat",
        "solve_s",
        "parse_s",
        "serialize_s",
        "total_s",
        "wall_s",
    ]
    with args.output.open("w", newline="") as output, contextlib.ExitStack() as stack:
        writer = csv.DictWriter(output, fieldnames=fields)
        writer.writeheader()
        if args.mode == "distributed":
            manager = stack.enter_context(
                QueueManager(
                    address=(HOST, 0),
                    authkey=AUTHKEY,
                    ctx=multiprocessing.get_context("spawn"),
                )
            )
            port = manager.address[1]
            server = stack.enter_context(make_server(0, port))
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            stack.callback(thread.join, 5)
            stack.callback(server.shutdown)
            url = f"http://localhost:{server.server_port}"
        for size in args.sizes:
            originals = dataset(size, args.tasks, args.seed + size)
            text = "[" + ",".join(task.to_json() for task in originals) + "]"
            metadata["datasets_sha256"][str(size)] = hashlib.sha256(
                text.encode()
            ).hexdigest()
            configurations = (
                ["python-local", "cpp-1", "cpp-2", "cpp-4"]
                if args.mode == "local"
                else [
                    "python-minions-1",
                    "python-minions-2",
                    "python-minions-4",
                    "cpp-http-1",
                ]
            )
            for configuration in configurations:
                values = []
                for repeat in range(
                    -1, args.repeats
                ):  # -1 : échauffement non sauvegardé.
                    if args.mode == "local":
                        result, wall = local_measure(
                            cpp, text, configuration, originals
                        )
                        metadata.update(
                            {
                                k: result[k]
                                for k in ("eigen_version", "openmp")
                                if k in result
                            }
                        )
                    else:
                        count = (
                            int(configuration.rsplit("-", 1)[1])
                            if configuration.startswith("python")
                            else 0
                        )
                        start = time.perf_counter()
                        with contextlib.redirect_stdout(io.StringIO()):
                            total, results = run_batch(
                                port, originals, count, cpp if count == 0 else None, url
                            )
                        wall = time.perf_counter() - start
                        result = {
                            "solve_s": sum(task.time for task in results),
                            "total_s": total,
                            "parse_s": "",
                            "serialize_s": "",
                        }
                    if repeat >= 0:
                        row = {
                            key: result[key]
                            for key in ["solve_s", "parse_s", "serialize_s", "total_s"]
                        }
                        row.update(
                            configuration=configuration,
                            size=size,
                            tasks=args.tasks,
                            repeat=repeat,
                            wall_s=wall,
                        )
                        writer.writerow(row)
                        output.flush()
                        values.append(result["total_s"])
                print(
                    f"{configuration}, n={size}: médiane total={statistics.median(values):.6f}s",
                    flush=True,
                )
    args.output.with_suffix(".json").write_text(json.dumps(metadata, indent=2) + "\n")


if __name__ == "__main__":
    main()
