"""Validation réseau réelle, à lancer après compilation C++."""

import argparse
import multiprocessing
import subprocess
import threading
from pathlib import Path
from queue import Empty

from tp_multithreading.boss import Boss
from tp_multithreading.manager import AUTHKEY, HOST, QueueClient, QueueManager
from tp_multithreading.minion import Minion
from tp_multithreading.proxy import make_server
from tp_multithreading.task import Task


def run_minion(port: int) -> None:
    Minion(port=port, timeout=30).work()


def run_batch(
    port: int,
    tasks: list[Task],
    python_workers: int,
    cpp: str | None = None,
    url: str | None = None,
) -> tuple[float, list[Task]]:
    """Démarre, attend et nettoie tous les workers, même en cas d'échec."""
    processes = []
    native = None
    try:
        for _ in range(python_workers):
            process = multiprocessing.get_context("spawn").Process(
                target=run_minion, args=(port,)
            )
            process.start()
            processes.append(process)
        if cpp:
            native = subprocess.Popen([cpp, url], stdout=subprocess.DEVNULL)
        boss = Boss(
            port=port, workers=python_workers + int(cpp is not None), timeout=120
        )
        total = boss.work(tasks)
        for process in processes:
            process.join(timeout=15)
            if process.exitcode != 0:
                raise RuntimeError(f"Minion Python : exitcode={process.exitcode}")
        if native and native.wait(timeout=15) != 0:
            raise RuntimeError("Échec du minion C++")
        for queue in [boss.task_queue, boss.result_queue]:
            try:
                queue.get_nowait()
            except Empty:
                continue
            raise RuntimeError("File non vide après le lot")
        return total, boss.tasks
    finally:
        for process in processes:
            if process.is_alive():
                process.terminate()
                process.join(timeout=5)
        if native and native.poll() is None:
            native.terminate()
            try:
                native.wait(timeout=5)
            except subprocess.TimeoutExpired:
                native.kill()
                native.wait()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cpp", default="build/low_level")
    args = parser.parse_args()
    cpp = str(Path(args.cpp).resolve(strict=True))
    with QueueManager(
        address=(HOST, 0), authkey=AUTHKEY, ctx=multiprocessing.get_context("spawn")
    ) as manager:
        port = manager.address[1]
        with make_server(0, port) as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            url = f"http://localhost:{server.server_port}"
            try:
                client = QueueClient(port=port)
                # GET isolé : curl consomme cette tâche, aucun Boss n'est actif.
                sample = Task(99, 3)
                client.task_queue.put(sample)
                response = subprocess.run(
                    ["curl", "--fail", "--silent", "--max-time", "5", url],
                    check=True,
                    capture_output=True,
                    text=True,
                )
                if Task.from_json(response.stdout) != sample:
                    raise RuntimeError("GET curl invalide")
                for workers, executable in [
                    (1, None),
                    (2, None),
                    (4, None),
                    (0, cpp),
                    (1, cpp),
                ]:
                    for _ in range(2):
                        run_batch(
                            port,
                            [Task(i, 100) for i in range(10)],
                            workers,
                            executable,
                            url,
                        )
                print(
                    "Intégration validée : curl, Python 1/2/4, C++ réel, mixte ; deux lots par configuration."
                )
            finally:
                server.shutdown()
                thread.join(timeout=5)


if __name__ == "__main__":
    main()
