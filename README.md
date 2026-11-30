# TP Multithreading & Multiprocessing

Ce dépôt contient les travaux pratiques de calcul parallèle et distribué en Python (UPSSITECH - KUPR9BC3).

## Architecture du projet

Le projet repose sur une architecture producteur / consommateur distribuée à l'aide du module standard `multiprocessing` (`BaseManager`) :

* **`task.py` (`Task`)** : définit une tâche de calcul consistant à résoudre un système linéaire $Ax = B$ via NumPy tout en mesurant le temps d'exécution (`work()`).
* **`manager.py` (`QueueManager` & `QueueClient`)** :
  * `QueueManager` hérite de `BaseManager` et expose sur le réseau deux files partagées : `task_queue` et `result_queue`.
  * `QueueClient` gère la connexion au `QueueManager` et fournit l'accès aux deux files aux processus clients.
* **`minion.py` (`Minion`)** : hérite de `QueueClient`. Consomme les tâches disponibles dans `task_queue`, exécute `task.work()`, puis dépose la tâche résolue dans `result_queue`.
* **`boss.py` (`Boss`)** : hérite de `QueueClient`. Génère un ensemble de tâches, les envoie dans `task_queue`, puis collecte et affiche les résultats depuis `result_queue`.
* **`test_task.py`** : tests unitaires vérifiant la résolution mathématique d'une tâche individuelle ($Ax = B$).
* **`test_queue.py`** : tests unitaires d'intégration validant la connexion via `QueueClient` ainsi que l'exécution parallèle complète entre un `Boss` et plusieurs `Minion`.

## Installation

Ce projet utilise **`uv`** pour la gestion de l'environnement virtuel et des dépendances :

```bash
# Installer les dépendances du projet et de développement
uv sync --dev

# Installer les hooks pre-commit
uv run pre-commit install
```

## Exécution (TP 2)

Pour exécuter le système distribué, ouvrez **trois terminaux** à la racine du projet et lancez les composants dans l'ordre suivant :

1. **Terminal 1 — Démarrer le gestionnaire de files (`QueueManager`) :**
   ```bash
   uv run python manager.py
   ```
2. **Terminal 2 — Lancer un ou plusieurs travailleurs (`Minion`) :**
   ```bash
   uv run python minion.py
   ```
   *(Vous pouvez ouvrir d'autres terminaux et exécuter la même commande pour paralléliser le traitement sur plusieurs processus).*
3. **Terminal 3 — Lancer le producteur de tâches (`Boss`) :**
   ```bash
   uv run python boss.py
   ```

## Exécution des tests et vérifications

### Tests unitaires

Pour exécuter l'ensemble des tests unitaires avec `unittest` :

```bash
uv run python -m unittest -v
```

#### Résultats des tests

```text
PS C:\Users\pnm4536a\Documents\multithreading> uv run python -m unittest -v
test_boss_and_minions_workflow (test_queue.TestDistributedQueue.test_boss_and_minions_workflow) ... [Boss] Tâche 0 envoyée (taille 2916).
[Boss] Tâche 1 envoyée (taille 1474).
[Minion] Traitement de la tâche 1 (taille 1474)...
[Minion] Traitement de la tâche 0 (taille 2916)...
[Boss] Tâche 2 envoyée (taille 2468).
[Boss] Tâche 3 envoyée (taille 2638).
[Minion] Tâche 1 terminée en 3.6995s.
[Boss] Résultat reçu pour la tâche 1 (temps de calcul : 3.6995s).
[Minion] Traitement de la tâche 2 (taille 2468)...
[Minion] Tâche 0 terminée en 3.7243s.
[Minion] Traitement de la tâche 3 (taille 2638)...
[Boss] Résultat reçu pour la tâche 0 (temps de calcul : 3.7243s).
[Minion] Tâche 2 terminée en 4.2433s.
[Minion] Tâche 3 terminée en 4.0889s.
[Boss] Résultat reçu pour la tâche 2 (temps de calcul : 4.2433s).
[Boss] Résultat reçu pour la tâche 3 (temps de calcul : 4.0889s).
[Boss] Toutes les tâches sont terminées en 8.5564s.
ok
test_queue_client_connection (test_queue.TestDistributedQueue.test_queue_client_connection) ... ok
test_solve (test_task.TestTask.test_solve) ... ok

----------------------------------------------------------------------
Ran 3 tests in 8.919s

OK
```

### Qualité du code et formatage

L'intégration continue vérifie automatiquement le respect des conventions de style (`ruff`, fin de fichiers, espaces en fin de ligne) via `pre-commit` :

```bash
uv run pre-commit run -a
```
