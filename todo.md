# 🛸 Fly-in — Roadmap & Suivi de Projet (TODO)

> **Règle de collaboration** : Tu es le seul développeur et auteur du code. Je ne touche/modifie jamais ton code source directement. Mon rôle est de t'accompagner comme architecte logiciel et mentor : conception POO, choix d'algorithmes, explications théoriques, relecture conceptuelle et préparation à la soutenance 42.

---

## 📋 Table des matières
1. [Phase 0 : Environnement de travail & Outillage](#phase-0--environnement-de-travail--outillage)
2. [Phase 1 : Architecture POO & Modélisation du Domaine](#phase-1--architecture-poo--modélisation-du-domaine)
3. [Phase 2 : Analyseur syntaxique (Parser) & Gestion d'erreurs](#phase-2--analyseur-syntaxique-parser--gestion-derreurs)
4. [Phase 3 : Moteur de Simulation & Mécaniques de Tour](#phase-3--moteur-de-simulation--mécaniques-de-tour)
5. [Phase 4 : Algorithmes de Pathfinding & Ordonnancement](#phase-4--algorithmes-de-pathfinding--ordonnancement)
6. [Phase 5 : Visualisation & Interface Utilisateur](#phase-5--visualisation--interface-utilisateur)
7. [Phase 6 : Optimisation & Benchmarks (Easy, Medium, Hard, Challenger)](#phase-6--optimisation--benchmarks-easy-medium-hard-challenger)
8. [Phase 7 : Documentation (README.md obligatoire) & Soutenance](#phase-7--documentation-readmemd-obligatoire--soutenance)

---

## Phase 0 : Environnement de travail & Outillage

L'objectif de cette phase est de poser un cadre de développement propre, robuste et conforme aux normes 42 (PEP 8 via `flake8`, typesafe via `mypy`, et Makefile obligatoire).

- [ ] **0.1 Environnement virtuel & Dépendances**
  - [ ] Créer et activer un environnement virtuel (`python3 -m venv venv` ou via `uv`).
  - [ ] Créer un fichier `requirements.txt` ou `pyproject.toml` listant :
    - `flake8`
    - `mypy`
    - `pytest`
  - [ ] Mettre en place le `.gitignore` (ignorer `venv/`, `__pycache__/`, `.mypy_cache/`, `.pytest_cache/`).

- [ ] **0.2 Makefile obligatoire**
  - [ ] Règle `install` : installe les dépendances requises dans l'environnement.
  - [ ] Règle `run` : exécute le script principal avec une carte par défaut ou argument (ex: `python3 -m src.main`).
  - [ ] Règle `debug` : exécute le script en mode débogueur interactif (`python3 -m pdb ...`).
  - [ ] Règle `clean` : nettoie les fichiers caches (`__pycache__`, `.mypy_cache`, etc.).
  - [ ] Règle `lint` : exécute `flake8 .` et `mypy . --warn-return-any --warn-unused-ignores --ignore-missing-imports --disallow-untyped-defs --check-untyped-defs`.
  - [ ] Règle `lint-strict` : exécute `flake8 .` et `mypy . --strict`.

- [ ] **0.3 Arborescence initiale du projet**
  - [ ] Structurer les dossiers (exemple recommandé) :
    ```text
    Fly-in/
    ├── Makefile
    ├── requirements.txt
    ├── .gitignore
    ├── README.md
    ├── todo.md
    ├── maps/
    ├── src/
    │   ├── __init__.py
    │   ├── main.py
    │   ├── models/
    │   ├── parser/
    │   ├── simulation/
    │   ├── pathfinding/
    │   └── visualization/
    └── tests/
        ├── __init__.py
        ├── test_parser.py
        ├── test_simulation.py
        └── test_pathfinding.py
    ```

---

## Phase 1 : Architecture POO & Modélisation du Domaine

Le sujet exige une approche **100% orientée objet** sans aucune bibliothèque externe de graphe (`networkx`, `graphlib` interdits).

- [ ] **1.1 Définition des types et énumérations**
  - [ ] Créer une énumération `ZoneType(Enum)` avec :
    - `NORMAL` (coût : 1 tour)
    - `RESTRICTED` (coût : 2 tours)
    - `PRIORITY` (coût : 1 tour, prioritaire à la recherche)
    - `BLOCKED` (inaccessible)

- [ ] **1.2 Modélisation des entités du graphe**
  - [ ] Classe `Zone` (ou `Hub`) :
    - Attributs : `name: str`, `x: int`, `y: int`, `zone_type: ZoneType`, `color: Optional[str]`, `max_drones: int`.
    - Propriétés d'état : drones actuellement présents, capacité restante.
    - Particularité : `start_hub` et `end_hub` ont une capacité infinie.
  - [ ] Classe `Connection` (arête bidirectionnelle) :
    - Attributs : `zone_a: Zone`, `zone_b: Zone`, `max_link_capacity: int`.
    - État : suivi des drones en transit sur cette connexion (pour les zones restreintes).
  - [ ] Classe `Graph` (Graphe orienté ou non-orienté fait maison) :
    - Stockage interne (ex: table d'adjacence `dict[str, list[Connection]]` ou `dict[str, Zone]`).
    - Méthodes d'accès sécurisées, validation d'existence des nœuds, lookup par nom.
    - Références explicites vers `start_zone` et `end_zone`.

- [ ] **1.3 Modélisation des agents et de l'état**
  - [ ] Classe `Drone` :
    - Identifiant unique : `id: int` (format d'affichage `D<id>`).
    - État courant : position actuelle (`Zone` ou `Connection`), statut (en attente, en transit, arrivé).
    - Compteur de tours restants en transit (essentiel pour les zones restreintes : 2 tours).
  - [ ] Classe d'exceptions personnalisées :
    - `FlyInError` (classe de base).
    - `ParsingError` (incluant le numéro de ligne et le motif exact).
    - `SimulationError` / `CapacityExceededError`.

---

## Phase 2 : Analyseur syntaxique (Parser) & Gestion d'erreurs

Le parser doit être blindé, ne jamais crasher de manière non contrôlée, et remonter des messages précis avec numéro de ligne.

- [ ] **2.1 Lecture sécurisée des fichiers**
  - [ ] Utiliser un context manager (`with open(...) as f:`) pour garantir la libération des ressources.
  - [ ] Nettoyage des commentaires (`#`) et gestion des lignes vides.

- [ ] **2.2 Validation des directives du fichier**
  - [ ] `nb_drones: <positive_integer>` (première directive obligatoire, doit supporter n'importe quel entier positif).
  - [ ] Zones :
    - Syntaxe : `<type_hub>: <name> <x> <y> [metadata]` avec `type_hub` ∈ {`start_hub`, `end_hub`, `hub`}.
    - Unicité absolue : exactement un `start_hub` et un `end_hub`.
    - Nom de zone : caractères valides, **aucun tiret `-` ni espace**.
    - Coordonnées : entiers valides.
    - Métadonnées entre crochets `[...]` dans n'importe quel ordre :
      - `zone=<normal|blocked|restricted|priority>` (défaut : `normal`).
      - `color=<valeur>` (défaut : `none`).
      - `max_drones=<entier>` (défaut : `1`, ignoré pour start et end).
  - [ ] Connexions :
    - Syntaxe : `connection: <name1>-<name2> [metadata]`.
    - Ne relie que des zones préalablement déclarées.
    - Pas de doublon (ex : `a-b` et `b-a` sont considérés identiques).
    - Métadonnée optionnelle : `max_link_capacity=<entier>` (défaut : `1`).

- [ ] **2.3 Gestion fine des erreurs et tests unitaires du Parser**
  - [ ] Lever une `ParsingError` claire avec `(ligne, message)` en cas de syntaxe invalide, type inconnu, capacité <= 0, etc.
  - [ ] Écrire une suite de tests unitaires (`pytest tests/test_parser.py`) :
    - Cartes valides (easy, medium, hard).
    - Erreurs de syntaxe, doublons de zone, zones non déclarées dans connection.
    - Présence de tirets dans les noms de hubs.
    - Entiers négatifs ou nuls pour le nombre de drones / capacités.

---

## Phase 3 : Moteur de Simulation & Mécaniques de Tour

La simulation s'exécute par tours discrets en respectant des règles de concurrence et de capacité très strictes.

- [ ] **3.1 Cycle de vie d'un tour de simulation (`SimulationEngine`)**
  - [ ] Ordonnancement des mouvements simultanés :
    - Règle de libération : un drone qui quitte une zone **libère sa place pour le même tour**.
    - Les arrivées ne peuvent pas dépasser la capacité nette restante.
  - [ ] Gestion des zones restreintes (`restricted`) :
    - Coût de 2 tours.
    - Tour 1 : le drone s'engage sur la connexion (occupe la capacité `max_link_capacity` de la liaison).
    - Tour 2 : le drone **doit impérativement** atteindre la zone de destination (interdiction d'attendre sur la liaison).
  - [ ] Gestion de la capacité des liaisons (`max_link_capacity`) :
    - Limite le nombre de drones empruntant simultanément une même arête.

- [ ] **3.2 Format de sortie standard (stdout)**
  - [ ] Une ligne par tour de simulation.
  - [ ] Mouvements séparés par un espace.
  - [ ] Format : `D<ID>-<zone>` ou `D<ID>-<connection>` (pour les drones en transit vers une zone restreinte).
  - [ ] Omission des drones immobiles ce tour-ci.
  - [ ] Sortie des drones arrivés à `end_hub` (considérés livrés, plus affichés aux tours suivants).
  - [ ] Fin de simulation dès que 100% des drones ont atteint `end_hub`.

- [ ] **3.3 Validation de conformité de la simulation**
  - [ ] Créer un vérificateur d'invariants (sanity checker) interne ou de test pour s'assurer qu'aucune contrainte n'est violée.

---

## Phase 4 : Algorithmes de Pathfinding & Ordonnancement

Le cœur du projet. L'objectif est de minimiser le nombre total de tours de simulation tout en évitant les congestions et deadlocks.

- [ ] **4.1 Recherche de chemins de base (Single-path / Dijkstra / BFS pondéré)**
  - [ ] Implémenter un algorithme de plus court chemin respectant les coûts des zones :
    - Normal : coût 1.
    - Restricted : coût 2.
    - Priority : coût 1 (pondération favorisée).
    - Blocked : ignoré / infini.
  - [ ] Valider sur les cartes faciles (ex : `01_linear_path.txt`).

- [ ] **4.2 Gestion multi-chemins & Chemins disjoints**
  - [ ] Comprendre le problème de flux dynamique / multi-agents (MAPF).
  - [ ] Trouver plusieurs chemins disjoints en sommets / arêtes (variante de Suurballe ou de Ford-Fulkerson / Edmonds-Karp / Dinic adapté).
  - [ ] Répartir judicieusement les drones entre les différents chemins selon leurs longueurs respectives (mécanisme de reservoir / équilibrage de charge pour minimiser la date d'arrivée du dernier drone).

- [ ] **4.3 Résolution des conflits spatio-temporels**
  - [ ] Intégrer une table de réservation spatio-temporelle `(zone, tour)` et `(connection, tour)` ou Space-Time A*.
  - [ ] Gérer l'attente stratégique (*wait*) quand une zone est temporairement saturée.
  - [ ] Éviter les boucles infinies et les deadlocks (notamment sur `01_dead_end_trap.txt` et `02_circular_loop.txt`).

---

## Phase 5 : Visualisation & Interface Utilisateur

Le sujet demande un retour visuel pour comprendre le comportement de la simulation et l'état des zones.

- [ ] **5.1 Rendu Terminal coloré (Obligatoire)**
  - [ ] Utiliser les codes d'échappement ANSI pour colorer les zones en fonction de leur métadonnée `color=...`.
  - [ ] Proposer un mode pas-à-pas ou un résumé visuel de l'occupation des hubs tour par tour (options de flag CLI, ex: `--visual` ou `--step`).
  - [ ] Affichage des métriques secondaires (drones déplacés par tour, coût total, moyenne de tours par drone).

- [ ] **5.2 (Optionnel / Bonus) Interface Graphique**
  - [ ] Affichage 2D des hubs selon leurs coordonnées `(x, y)` et animation des drones.

---

## Phase 6 : Optimisation & Benchmarks

Vérifier que les algorithmes respectent les critères de performance fixés par le sujet.

- [ ] **6.1 Cartes Faciles (Easy Maps)**
  - [ ] `01_linear_path.txt` (2 drones) : Cible $\le 6$ tours.
  - [ ] `02_simple_fork.txt` (4 drones) : Cible $\le 8$ tours.
  - [ ] `03_basic_capacity.txt` (4 drones) : Cible $\le 6$ tours.
  - [ ] *Objectif global Easy* : résolu en moins de 10 tours.

- [ ] **6.2 Cartes Moyennes (Medium Maps)**
  - [ ] `01_dead_end_trap.txt` (5 drones) : Cible $\le 12$ tours.
  - [ ] `02_circular_loop.txt` (6 drones) : Cible $\le 15$ tours.
  - [ ] `03_priority_puzzle.txt` (5 drones) : Cible $\le 12$ tours.
  - [ ] *Objectif global Medium* : résolu entre 10 et 30 tours.

- [ ] **6.3 Cartes Difficiles (Hard Maps)**
  - [ ] `01_maze_nightmare.txt` (8 drones) : Cible $\le 30$ tours.
  - [ ] `02_capacity_hell.txt` (12 drones) : Cible $\le 35$ tours.
  - [ ] `03_ultimate_challenge.txt` (15 drones) : Cible $\le 45$ tours.
  - [ ] *Objectif global Hard* : résolu en moins de 60 tours.

- [ ] **6.4 Carte Challenger (Bonus / Recherche)**
  - [ ] `01_the_impossible_dream.txt` (25 drones) : Viser à battre le record de référence de **45 tours**.

---

## Phase 7 : Documentation (README.md obligatoire) & Soutenance

Le README est un livrable critique avec des exigences formelles strictes (en anglais).

- [ ] **7.1 Rédaction du README.md (en anglais)**
  - [ ] Première ligne exacte en italique :
    `*This project has been created as part of the 42 curriculum by <login>.*`
  - [ ] Section **Description** : présentation claire des objectifs du projet.
  - [ ] Section **Instructions** : compilation, installation des dépendances, exécution via le Makefile.
  - [ ] Section **Resources** : documentation, articles d'algorithmique, et **déclaration transparente de l'utilisation de l'IA** (indiquer précisément quelles tâches ont été assistées par l'IA : conception de l'architecture, élaboration de la roadmap, explications mathématiques).
  - [ ] Section **Algorithm Choices & Strategy** : explication détaillée de l'approche algorithmique, complexité spatiale et temporelle, compromis effectués.
  - [ ] Section **Visual Representation** : explication du fonctionnement de l'affichage coloré/graphique.
  - [ ] Section **Example Input & Output** : exemples concrets de carte et d'exécution pas-à-pas.

- [ ] **7.2 Préparation à la Peer-Evaluation**
  - [ ] Vérifier que `make lint` passe sans aucun avertissement ni erreur flake8 et mypy.
  - [ ] Maîtriser l'explication de chaque classe et chaque méthode POO.
  - [ ] Être capable de modifier du code en direct pendant la soutenance (ex: changer une règle de coût, ajouter une métrique, ajuster un affichage).

