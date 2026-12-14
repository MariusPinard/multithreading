# Calcul distribué Python / C++ — KUSR9AC3

Ce projet rassemble les quatre TP de Guilhem Saurel à UPSSITECH. Il résout des systèmes linéaires `Ax = b` en répartissant des tâches indépendantes entre plusieurs workers Python ou C++. La question étudiée est la suivante : **dans quelles conditions la parallélisation et l'ajout d'un composant C++ réduisent-ils le temps de traitement complet ?**

| TP | Objectif mis en pratique |
|---|---|
| 1 — Organisation du projet | Git, package Python, dépendances verrouillées, tests, pre-commit et intégration continue |
| 2 — Multiprocessing | Distribuer les tâches avec un manager et plusieurs minions Python |
| 3 — JSON | Échanger les données numériques et les résultats dans un format commun |
| 4 — C++ et HTTP | Intégrer un worker Eigen derrière un proxy HTTP et mesurer les performances |

Ces notions servent dans les traitements de données, les simulations ou les logiciels mêlant orchestration Python et composants natifs. Le packaging et les contrôles automatisés facilitent le travail collectif ; les mesures permettent de choisir une architecture selon le coût réel du calcul, des conversions et des communications.

## Fonctionnement

```mermaid
flowchart LR
    B[Boss Python] -->|tâches| M[QueueManager]
    M -->|tâche| P[Minion Python]
    P -->|résultat| M
    M -->|résultats| B
    M -->|tâche| H[Proxy HTTP]
    H -->|JSON GET| C[Minion C++]
    C -->|JSON POST| H
    H -->|résultat| M
```

Le Boss envoie dix tâches par défaut. Chaque `Task` contient un identifiant, la matrice `a`, le second membre `b`, la solution `x` (initialement absente), le temps de résolution et le nom du worker. Le `QueueManager` expose deux files sur `127.0.0.1:50000`. Chaque minion disponible prend la prochaine tâche : la répartition est dynamique, sans garantie d'équilibrage exact.

Les minions Python utilisent `numpy.linalg.solve`. Le proxy, sur `127.0.0.1:8000`, traduit les objets Python en JSON pour le worker C++ : CPR assure HTTP, nlohmann/json les conversions et `Eigen::PartialPivLU` la résolution, sans inverse explicite. Les matrices et vecteurs sont conservés en double précision et renvoyés avec la solution.

Le Boss vérifie les identifiants, les doublons, les dimensions, l'intégrité des données et le résidu avec `rtol=1e-5`, `atol=1e-8`. Il dépose un marqueur `None` par worker : chacun consomme le sien et s'arrête. Côté HTTP, une file temporairement vide donne 204 ; la fin du lot donne 200 avec `null`. Pour un autre lot, on relance les workers et le Boss en conservant le manager et le proxy. Après un échec, il faut redémarrer le manager pour vider les travaux restants ; aucune reprise automatique n'est prévue.

Le multiprocessing utilise plusieurs processus indépendants. Les threads internes de NumPy/BLAS ou d'Eigen parallélisent certains calculs dans un même processus. Les expériences limitent BLAS à un thread par processus pour éviter de multiplier les deux niveaux de parallélisme. L'ensemble est prévu pour une utilisation locale de TP.

## Installation et utilisation

Prérequis : Git, [uv](https://docs.astral.sh/uv/), Python ≥ 3.10, CMake ≥ 3.24, un compilateur C++17 avec OpenMP et libcurl. Sous Ubuntu :

```bash
git clone https://github.com/MariusPinard/multithreading.git
cd multithreading
uv sync --locked
sudo apt-get update
sudo apt-get install -y cmake g++ libcurl4-openssl-dev curl
cmake -B build -S . -DCMAKE_BUILD_TYPE=Release
cmake --build build --parallel 2
```

CMake télécharge Eigen 3.4.0, nlohmann/json 3.11.3 et CPR 1.10.5 ; la première compilation nécessite Internet. Le package Python se trouve dans `src/tp_multithreading/`. Les scripts `manager.py`, `minion.py`, `boss.py` et `proxy.py` à la racine délèguent au package installé et restent utilisables avec `uv run python`.

Pour deux minions Python, définir les variables suivantes dans chaque terminal, puis lancer les commandes dans l'ordre indiqué :

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1

# Terminal 1
uv run python -m tp_multithreading.manager
# Terminaux 2 et 3 : une instance par terminal
uv run python -m tp_multithreading.minion
# Terminal 4 : dix systèmes de taille 100
uv run python -m tp_multithreading.boss --workers 2 --size 100
```

Sans `--size`, les tailles sont aléatoires entre 300 et 2999. Adapter le nombre de minions et `--workers` pour les configurations à un ou quatre processus. Le délai de collecte du Boss est de 120 secondes, réglable avec `--timeout` ; un minion inactif s'arrête après 300 secondes.

Pour C++, lancer le manager, le proxy, le worker et le Boss dans quatre terminaux :

```bash
uv run python -m tp_multithreading.manager
uv run python -m tp_multithreading.proxy
./build/low_level http://localhost:8000 1
uv run python -m tp_multithreading.boss --workers 1 --size 100
```

Le dernier argument du worker fixe le nombre de threads Eigen. Pour une configuration mixte, lancer aussi un minion Python et passer `--workers 2`. Ce nombre doit toujours correspondre au total des workers Python et C++. Arrêter le manager et le proxy avec Ctrl+C après utilisation.

## Résultats fonctionnels et vérification

La validation finale sur Ubuntu a réussi : **26 tests Python et 4 tests C++**, compilation C++ depuis zéro et intégration réelle avec 1, 2 et 4 minions Python, un worker C++ via HTTP et une configuration mixte Python/C++. Chaque configuration a traité deux lots successifs sur le même manager, avec contrôle des résultats, de l'arrêt des workers et des files vides. L'intégration vérifie aussi un GET avec curl.

```bash
uv run python -m unittest discover -s src -v
ctest --test-dir build --output-on-failure --no-tests=error
uv run python -m tp_multithreading.integration --cpp build/low_level
uv build
uv run pre-commit run --all-files
git diff --check
```

Les tests couvrent notamment le calcul, les conversions JSON, les données invalides, les doublons, les timeouts et la fin des lots. La roue Python est installable et les imports utilisent le package. GitHub Actions est configuré pour Python 3.10 à 3.15 et pour la compilation, les tests C++ et l'intégration mixte ; l'exécution distante de cette version du dépôt restera à consulter après un push autorisé.

## Expériences

### Machine et protocole

Les seules mesures retenues sont celles du 14 décembre 2026 sur Ubuntu : [recheck-local.csv](results/recheck-local.csv) et [distributed.csv](results/distributed.csv). Les fichiers JSON associés conservent les versions, la configuration NumPy, la topologie CPU, les paramètres et les empreintes des jeux de données.

- AMD Ryzen 5 5600H, 6 cœurs physiques et 12 processeurs logiques, Ubuntu 24.04, Python 3.13.18.
- NumPy 2.5.4 avec OpenBLAS 0.3.34.106.0 ; Eigen 3.4.0, nlohmann/json 3.11.3, CPR 1.10.5, GCC 13.3.0 et CMake 3.28.3.
- Compilation Release (`-O3 -DNDEBUG`), OpenMP activé (`-fopenmp`, `_OPENMP=201511`), sans `-march=native`. BLAS limité à un thread ; Eigen configuré à 1, 2 ou 4 threads en local, un pour HTTP.
- Quatre tâches par lot, tailles 100, 500 et 1000 ; graine `2026 + taille`. Les mêmes matrices et seconds membres sont réutilisés dans les deux campagnes, avec une diagonale renforcée pour obtenir des systèmes bien conditionnés.
- Un lot d'échauffement écarté, puis cinq répétitions par configuration : 60 lignes par CSV. Tous les résultats sont vérifiés. Les tableaux donnent les médianes, en secondes, pour le lot de quatre tâches.

Pour reproduire les campagnes, les scripts lancent eux-mêmes les services nécessaires. Utiliser un autre nom de sortie pour conserver les mesures définitives :

```bash
uv run python -m tp_multithreading.benchmark --mode local \
  --cpp build/low_level --sizes 100 500 1000 --tasks 4 --repeats 5 \
  --output results/new-local.csv
uv run python -m tp_multithreading.benchmark --mode distributed \
  --cpp build/low_level --sizes 100 500 1000 --tasks 4 --repeats 5 \
  --output results/new-distributed.csv
```

### Ce que mesurent les colonnes

`solve_s` additionne les durées de résolution des quatre tâches. Avec plusieurs minions, cette somme n'est pas le temps écoulé du lot, puisque les calculs peuvent se chevaucher.

En local, `parse_s` inclut l'analyse JSON, la reconstruction des tableaux et leurs contrôles ; `serialize_s` inclut la conversion des résultats complets en texte JSON. `total_s` couvre ces phases et le calcul, ainsi que le contrôle du résidu en C++. Python s'exécute dans le processus du benchmark ; C++ reçoit le lot par son entrée standard dans un nouveau processus. `wall_s` inclut aussi la relecture du JSON de sortie et, pour C++, le lancement et les échanges par tubes. La génération des entrées et la validation finale par le benchmark sont exclues.

En distribué, `total_s` est chronométré par le Boss : envoi dans les files, attente, réception et validation des résultats. `wall_s` englobe aussi le lancement des workers, la connexion du Boss, l'arrêt des workers et le contrôle des files. La préparation des données et le lancement du manager/proxy sont exclus. Les conversions JSON ne sont pas instrumentées séparément dans ce mode : les cellules vides du CSV ne signifient pas un coût nul.

### Temps locaux avec conversions JSON (`total_s`)

| Taille | Python | C++ 1 thread | C++ 2 threads | C++ 4 threads |
|---|---:|---:|---:|---:|
| 100 | 0.022946 | 0.012608 | 0.012131 | 0.012555 |
| 500 | 0.581058 | 0.305169 | 0.297771 | 0.305033 |
| 1000 | 2.577996 | 1.336786 | 1.264171 | 1.222486 |

À taille 1000, les phases se décomposent ainsi :

| Configuration | Résolution (`solve_s`) | Analyse JSON | Sérialisation JSON | Temps appelant (`wall_s`) |
|---|---:|---:|---:|---:|
| Python | 0.060897 | 0.873980 | 1.640290 | 3.351639 |
| C++ 1 thread | 0.152890 | 0.768185 | 0.412167 | 2.744034 |
| C++ 2 threads | 0.094325 | 0.762663 | 0.401909 | 2.642147 |
| C++ 4 threads | 0.073073 | 0.760594 | 0.393339 | 2.597381 |

Les médianes des phases sont calculées séparément : leur somme peut différer de la médiane totale. À taille 1000, quatre threads divisent le temps de résolution Eigen par **2,09**, soit une efficacité de **52,3 %** (`speedup / nombre de threads`). Pourtant le total ne baisse que de **8,6 %** : les conversions JSON occupent l'essentiel du traitement et ne bénéficient pas de ce parallélisme. À taille 100, le calcul est trop court pour dégager un gain utile ; à 500, quatre threads n'améliorent pas le total face à un thread. Le gain n'est donc pas proportionnel au nombre de threads.

Le traitement local C++ avec JSON est environ **1,8 à 1,9 fois plus rapide** que Python avec un thread C++, et **2,1 fois** à taille 1000 avec quatre threads. La décomposition montre surtout une sérialisation beaucoup plus courte dans cette implémentation C++. Sur la résolution seule, NumPy reste plus rapide à taille 1000, même face à quatre threads Eigen. Le rapport des temps internes avec JSON ne vaut pas pour le temps appelant : à taille 1000, celui-ci passe de 3,352 s en Python à 2,744 s en C++ à un thread.

### Temps distribués (`total_s`)

| Taille | Python 1 minion | Python 2 minions | Python 4 minions | C++ HTTP |
|---|---:|---:|---:|---:|
| 100 | 0.145409 | 0.146682 | 0.153979 | 0.389794 |
| 500 | 0.197548 | 0.203234 | 0.223711 | 1.291210 |
| 1000 | 0.423899 | 0.363621 | 0.383595 | 4.309071 |

À taille 1000, les autres colonnes distinguent le calcul et les coûts du parcours complet :

| Configuration | Somme des résolutions (`solve_s`) | Temps appelant (`wall_s`) |
|---|---:|---:|
| Python 1 minion | 0.071852 | 0.905617 |
| Python 2 minions | 0.087703 | 0.845957 |
| Python 4 minions | 0.132313 | 0.855576 |
| C++ HTTP | 0.145440 | 4.811886 |

Pour les petites matrices, ajouter des minions ne présente pas d'intérêt dans ces mesures : le calcul est court face aux coûts des files, des copies et de la coordination. À taille 100, la somme des résolutions avec un minion ne représente que 0,001276 s pour 0,145409 s de temps total. À taille 500 également, un seul minion reste le plus rapide.

À taille 1000, **deux minions constituent la meilleure configuration distribuée mesurée** : réduction du total de **14,2 %** face à un minion (speedup 1,17), et temps inférieur de **5,2 %** à celui de quatre minions. Le chevauchement des calculs devient utile, mais quatre tâches offrent peu de travail à répartir ; le manager et les transferts restent communs. La somme des temps de résolution augmente avec le nombre de workers, ce qui est compatible avec une contention des ressources et des coûts de concurrence. Ces mesures n'isolent toutefois pas la contribution précise des caches, de la mémoire ou de l'ordonnancement.

Le worker C++ HTTP est plus lent que le multiprocessing Python malgré son avantage local avec JSON. À taille 1000, seulement 0,145440 s de résolution sont mesurées pour 4,309071 s au total. Le chemin Python échange directement des objets NumPy via le manager ; le chemin C++ ajoute un proxy, des conversions JSON dans les deux langages et des requêtes GET/POST pour chaque tâche. Il transporte aussi les matrices complètes au retour. Ces différences expliquent la structure du surcoût observé, mais les colonnes ne permettent pas d'attribuer une durée exacte à HTTP seul ou à chaque conversion.

### Limites et enseignements

Les écarts portent sur des implémentations et des architectures différentes. NumPy appelle déjà des noyaux natifs BLAS/LAPACK ; Eigen utilise ses propres noyaux de LU à pivot partiel. Les conversions, le protocole et les périmètres chronométrés diffèrent aussi. Ces résultats ne prouvent donc pas qu'un langage est intrinsèquement plus rapide qu'un autre, ni que le distribué est toujours préférable au local.

Les expériences concernent une seule machine et des échanges sur localhost, avec quatre tâches bien conditionnées et cinq répétitions. Les cœurs et la fréquence ne sont pas réservés ; les configurations passent successivement. La dispersion reste visible : à taille 1000, les totaux Python avec deux minions vont de 0,349 à 0,402 s, et avec quatre de 0,346 à 0,411 s. Le classement des médianes ne constitue pas une preuve de supériorité statistique générale. Le scénario mixte est validé fonctionnellement, sans campagne de performance dédiée ; aucun résultat multi-machine n'est revendiqué.

Dans un vrai projet, ces observations invitent à profiler toute la chaîne avant de réécrire un calcul, à conserver une exécution simple pour les petites tâches et à régler le nombre de workers selon la charge. Pour des volumes importants, réduire les données échangées, regrouper les tâches ou étudier un format binaire pourrait être plus utile qu'ajouter des threads. Ces pistes demanderaient de nouvelles mesures et une adaptation du protocole.

## Conclusion

Les quatre TP aboutissent à une chaîne fonctionnelle et reproductible, depuis le package testé jusqu'aux workers Python/C++ interopérables. La parallélisation réduit le temps lorsque le calcul à répartir compense ses coûts : ici, deux minions améliorent le traitement des matrices de taille 1000, tandis que les petites matrices n'en bénéficient pas. C++ accélère le traitement local avec JSON, mais son parcours HTTP reste pénalisé par les échanges et conversions. Le choix d'architecture doit donc s'appuyer sur le temps complet et sur la charge visée, plutôt que sur le langage ou le nombre de workers seuls.
