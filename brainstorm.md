# 🧠 Brainstorm — Comprendre **Fly-in** de A à Z

Ce document est ton guide complet pour maîtriser **100 % du projet**, de la lecture d'une carte jusqu'à l'affichage final, et pour savoir exactement quoi répondre pendant la soutenance 42.

---

## 1. Le problème en une phrase

On a une carte (un **graphe**) avec une zone de départ (`start_hub`), une zone d'arrivée (`end_hub`), et plusieurs **drones** (`D1`, `D2`, ..., `Dn`) tous placés au départ.  
Le but est de **faire arriver tous les drones à l'arrivée en un minimum de tours**, sans jamais dépasser le nombre maximum de drones autorisés dans une zone (`max_drones`) ni sur un lien (`max_link_capacity`).

---

## 2. Vue d'ensemble : le pipeline du programme (de A à Z)

Quand tu lances le programme (`make run` ou `python -m fly_in.main <carte>`), voici le chemin exact de l'exécution :

```text
  [1. CLI]           main.py (argparse : carte, --color, --gui, --stats)
     │
     ▼
  [2. Orchestration] Application.run()  (simulation/runner.py)
     │
     ├──► [3. Parsing]       ParserMap.load_maps()  ──►  MapData (Graph + nb_drones)
     │
     ├──► [4. Simulation]    SimulationEngine.run()
     │         │
     │         ├──► Crée les objets Drone (D1..Dn)
     │         ├──► PathFinding.find_path_dijkstra()        (vérifie qu'un chemin existe)
     │         ├──► PathFinding.find_space_time_path()      (planifie D1, puis D2, ...)
     │         ├──► ReservationTable.reserve_steps()        (bloque les créneaux utilisés)
     │         └──► Construit les tours (TurnRecord)    ──► SimulationResult
     │
     └──► [5. Affichage]
               ├── Par défaut : lignes brutes "D1-zone D2-zone"
               ├── --color    : TerminalVisualizer.render() (couleurs ANSI + résumé)
               └── --gui      : GraphVisualizer.animate()   (animation Pygame 2D)
```

---

## 3. Architecture Orientée Objet (POO) : qui fait quoi ?

Le sujet interdit toute bibliothèque de graphe (`networkx`, `graphlib`) et impose une conception 100 % POO. Le code est découpé en **5 modules** avec chacun une seule responsabilité :

### A. `models/` — Les briques de données du domaine
1. **`ZoneType`** (`src/fly_in/models/zone.py`) : énumération des 4 types de zones :
   - `NORMAL` : coût = `1` tour, accessible.
   - `PRIORITY` : coût = `1` tour, accessible, mais à privilégier en cas d'égalité.
   - `RESTRICTED` : coût = `2` tours (1 tour en vol sur la connexion + arrivée obligatoire au tour suivant).
   - `BLOCKED` : coût = `0`, `is_accessible = False` (mur infranchissable).
2. **`Zone`** (`src/fly_in/models/zone.py`) : représente un sommet du graphe (`name`, `x`, `y`, `zone_type`, `color`, `max_drones`, `is_start`, `is_end`).
   - Sa propriété `capacity` renvoie `float("inf")` si `is_start` ou `is_end` est `True` (car le départ et l'arrivée n'ont pas de limite de capacité), sinon `self.max_drones`.
3. **`Connection`** (`src/fly_in/models/connection.py`) : représente une arête bidirectionnelle entre `zone_a` et `zone_b`, avec `max_link_capacity`.
   - `get_other_zone(zone)` : si on lui donne `zone_a`, elle renvoie `zone_b` (et inversement).
   - `name` : chaîne `"{zone_a.name}-{zone_b.name}"` utilisée pour l'affichage en vol vers une zone restreinte (`D1-hub-roof1`).
   - `edge_key` : tuple trié `(min_name, max_name)` pour identifier l'arête de façon unique, peu importe le sens (`A -> B` ou `B -> A` ont la même `edge_key`).
4. **`Graph`** (`src/fly_in/models/graph.py`) : notre graphe fait maison via une **liste d'adjacence** :
   - `zones: dict[str, Zone]` — accès en $O(1)$ à n'importe quelle zone par son nom.
   - `adjacency: dict[str, list[Connection]]` — pour chaque nom de zone, la liste de ses connexions.
   - `start_zone` et `end_zone` — pointeurs directs vers le départ et l'arrivée.
5. **`Drone`** & **`DroneStatus`** (`src/fly_in/models/drone.py`) : modélise l'état d'un drone (`WAITING`, `MOVING`, `IN_TRANSIT`, `DELIVERED`), sa position (`current_zone`, `current_connection`), et `turns_elapsed`.
6. **`MapData`** (`src/fly_in/models/map.py`) et **`Path`** (`src/fly_in/models/path.py`) : objets simples (`dataclass`) regroupant le résultat du parseur (`nb_drones`, `graph`, `nb_connection`) et un chemin statique (`zones`, `total_cost`, `priority_count`).

> 💡 **Astuce Python (import circulaire)** : `Zone` a besoin du type `Drone` et `Drone` a besoin du type `Zone`. On résout ça proprement avec `from __future__ import annotations` + `if TYPE_CHECKING:` : à l'exécution, Python n'exécute pas l'import ; seul `mypy` le lit pour vérifier les types.

---

### B. `parser/parser_map.py` — Lecture et validation stricte

La classe `ParserMap` lit le fichier ligne par ligne dans un `with path.open(...)` (context manager obligatoire pour éviter les fuites) et lève une `ValueError` claire avec le **numéro de ligne** à la moindre anomalie :

1. **Nettoyage** : coupe tout ce qui suit `#` (commentaires) et ignore les lignes vides.
2. **Première ligne utile** : doit obligatoirement être `nb_drones: <entier > 0>`.
3. **Zones** (`start_hub:`, `end_hub:`, `hub:`) :
   - Vérifie le format `<nom> <x> <y> [métadonnées]`.
   - Interdit les tirets `-` dans les noms (car le tiret sert de séparateur dans `connection: a-b`).
   - Refuse les doublons de nom ou plusieurs `start_hub` / `end_hub`.
   - Parse les `[...]` dans n'importe quel ordre (`zone=`, `color=`, `max_drones=`).
   - **Règle du sujet** : sur `start_hub` et `end_hub`, `max_drones` est ignoré sans erreur.
4. **Connexions** (`connection: a-b [max_link_capacity=N]`) :
   - Vérifie que `a` et `b` ont déjà été déclarés avant.
   - Interdit les boucles sur soi-même (`a-a`) et les doublons (`a-b` puis `b-a`, vérifiés dans `Graph.add_connection`).
   - Vérifie que `max_link_capacity` est un entier strictement positif.

---

### C. `pathfinding/path_finding.py` — Le cœur algorithmique

C'est ici que se joue l'intelligence du projet.

#### Pourquoi Dijkstra classique ne suffit pas ?
Un Dijkstra classique trouve **un seul meilleur chemin dans l'espace** (`start -> A -> B -> goal`).  
Problème : si tu as 10 drones et que la zone `A` a `max_drones=1`, les 10 drones ne peuvent pas tous entrer dans `A` au tour 1 ! Ils doivent soit :
- **Attendre** au départ (ou dans une zone tampon) que la place se libère,
- Soit **prendre un autre chemin** (parfois un peu plus long, mais libre tout de suite).

#### La solution choisie : **Space-Time Dijkstra (Dijkstra spatio-temporel)**

C'est l'algorithme le plus simple et le plus fiable pour ce problème : **c'est exactement Dijkstra, mais on ajoute le numéro de tour `t` dans l'état**.

Au lieu qu'un nœud soit `zone`, un nœud est maintenant **`(zone, tour)`**.

##### Comment fonctionne la planification ?
On planifie les drones **les uns après les autres** : d'abord `D1`, puis `D2`, puis `D3`, ..., jusqu'à `Dn`.  
Entre deux drones, on partage une **`ReservationTable`** qui mémorise deux compteurs :
- `_zone_usage[(zone_name, tour)]` = combien de drones occupent cette zone à la **fin** de ce tour.
- `_link_usage[(edge_key, tour)]` = combien de drones traversent cette connexion **pendant** ce tour.

##### Les 3 transitions possibles depuis un état `(u, t)` :
1. **Attendre sur place** : `(u, t) ──► (u, t + 1)`
   - Possible si `_zone_usage[(u, t + 1)] < u.capacity`.
   - N'ajoute **pas** de point `priority` (sinon un drone attendrait exprès sur une zone `priority` pour gonfler son score !).
2. **Bouger vers un voisin `NORMAL` ou `PRIORITY`** (coût `1` tour) : `(u, t) ──► (v, t + 1)`
   - Impossible si `v` est `BLOCKED`.
   - Possible si la connexion est libre au tour `t + 1` (`can_use_link(conn, t + 1)`) **ET** la zone `v` est libre au tour `t + 1` (`can_enter_zone(v, t + 1)`).
   - Ajoute `+1` au compteur `priority` si `v` est `PRIORITY`.
3. **Bouger vers un voisin `RESTRICTED`** (coût `2` tours) : `(u, t) ──► (v, t + 2)`
   - Tour `t + 1` : le drone est **en vol sur la connexion** (`in_transit=True`), donc on vérifie `can_use_link(conn, t + 1)`.
   - Tour `t + 2` : le drone **doit arriver dans `v`**, donc on vérifie `can_enter_zone(v, t + 2)`.
   - Cela garantit par construction qu'un drone **n'attend jamais** sur une connexion vers une zone restreinte (règle stricte du sujet).

##### Quel est l'ordre de priorité dans la file `heapq` ?
Chaque élément de la file de priorité est :
```python
(turn, -priority_count, unique_id, zone_name)
```
1. **`turn` d'abord** : garantit qu'on arrive à `end_zone` au **tour le plus tôt possible**.
2. **`-priority_count` ensuite** : si deux chemins arrivent au même tour `turn`, on préfère celui qui passe par le **plus de zones `priority`** (le `-` sert à transformer la min-heap `heapq` en max-heap sur `priority_count`).
3. **`unique_id` (`itertools.count()`)** : évite que Python essaie de comparer deux `str` ou objets en cas d'égalité parfaite.

---

### 4. Exemple déroulé pas à pas à la main

Prenons la carte `maps/easy/02_simple_fork.txt` (4 drones) :
- `start` (cap $\infty$) $\rightarrow$ `junction` (`max_drones=2`) via lien `max_link_capacity=2`
- `junction` $\rightarrow$ `path_a` (`max_drones=1`) $\rightarrow$ `goal` (cap $\infty$)
- `junction` $\rightarrow$ `path_b` (`max_drones=1`) $\rightarrow$ `goal` (cap $\infty$)

Voyons ce que fait Space-Time Dijkstra :
1. **Planification de `D1`** :
   - Tour 1 : `start` $\rightarrow$ `junction` (réserve `junction` au tour 1 : `1/2`, lien `start-junction` au tour 1 : `1/2`).
   - Tour 2 : `junction` $\rightarrow$ `path_a` (réserve `path_a` au tour 2 : `1/1`, lien au tour 2 : `1/1`).
   - Tour 3 : `path_a` $\rightarrow$ `goal` (réserve lien `path_a-goal` au tour 3 : `1/1`). **Arrivé en 3 tours !**
2. **Planification de `D2`** :
   - Tour 1 : `junction` est à `1/2`, le lien `start-junction` est à `1/2` $\rightarrow$ `D2` peut aussi aller en `junction` au tour 1 (`2/2`) !
   - Tour 2 : `path_a` est plein (`1/1`) au tour 2 $\rightarrow$ `D2` bifurque automatiquement vers `path_b` (`1/1`) !
   - Tour 3 : `path_b` $\rightarrow$ `goal`. **Arrivé en 3 tours !**
3. **Planification de `D3`** :
   - Tour 1 : `junction` est plein (`2/2`) au tour 1 $\rightarrow$ `D3` **attend** à `start` au tour 1 (`(start, 0) -> (start, 1)`).
   - Tour 2 : `D1` et `D2` ont quitté `junction` au tour 2, donc `_zone_usage[("junction", 2)] == 0` ! **La place est libérée le même tour** $\rightarrow$ `D3` entre dans `junction` au tour 2.
   - Tour 3 : `D3` prend `path_a`.
   - Tour 4 : `D3` arrive à `goal`.
4. **Planification de `D4`** :
   - Suit `D3` avec 1 tour de décalage en prenant `path_b` au tour 3 et arrive à `goal` au tour 4.

Résultat affiché sur la sortie standard :
```text
D1-junction D2-junction
D1-path_a D2-path_b D3-junction D4-junction
D1-goal D2-goal D3-path_a D4-path_b
D3-goal D4-goal
```
Total : **4 tours** (cible du sujet : $\le 8$).

---

### D. `simulation/engine.py` & `simulation/runner.py` — Exécution

1. `SimulationEngine._plan_all_drones()` vérifie d'abord qu'un chemin statique existe (`find_path_dijkstra`) — si la carte est impossible/déconnectée, on s'arrête tout de suite avec une `ValueError` sans tourner dans le vide.
2. Sinon, on fixe un horizon `max_turns = len(zones) * 2 + nb_drones * 4 + 20`, et on planifie chaque drone dans `ReservationTable`.
3. Ensuite, `SimulationEngine.run()` déroule les tours `1..total_turns` :
   - Met à jour chaque objet `Drone` (`enter_transit`, `move_to`, `wait`, `deliver`).
   - Enregistre uniquement les mouvements réels (`moved=True`) dans `TurnRecord.moves` (les drones qui attendent ou sont déjà livrés sont omis de la ligne, conformément au sujet).
   - Calcule les coordonnées `(x, y)` de chaque drone actif pour l'interface graphique (au milieu du segment `(A + B) / 2` s'il est en vol sur une connexion).
4. `Application.run()` affiche soit les lignes brutes du sujet, soit le mode `--color`, et lance éventuellement la fenêtre Pygame si `--gui` est demandé.

---

### E. `visualisation/` — Retour visuel

- **`TerminalVisualizer`** (`terminal.py`, flag `--color` / `make visual`) : lit l'attribut `zone.color` (ex: `red`, `green`, `blue`, `gold`, `cyan`...) et colorie chaque mouvement `D1-zone` avec les codes ANSI du terminal + affiche un résumé (`turns`, `moves`, `avg turns/drone`).
- **`GraphVisualizer`** (`visualizer.py`, flag `--gui` / `make gui`) :
  - Importé **paresseusement** (uniquement quand `--gui` est activé) pour que le programme fonctionne même sans serveur graphique ou sans Pygame en ligne de commande pure.
  - Centre et met automatiquement le graphe à l'échelle dans une fenêtre `1400x900`.
  - Dessine les zones par forme et couleur (`start` = carré, `end` = étoile, `blocked` = croix, autres = cercles), les capacités (`cap:N`, `C:N`), et anime les drones jaunes `D1`, `D2`... tour par tour (`SPACE` pour pause, flèches `LEFT`/`RIGHT` pour avancer/reculer manuellement).

---

## 5. Complexité & Performances

Soit $V$ le nombre de zones, $E$ le nombre de connexions, $D$ le nombre de drones et $T$ l'horizon de tours (`max_turns`).

- **Complexité temporelle** : pour 1 drone, Dijkstra explore au plus $V \times T$ états et $E \times T$ transitions $\implies \mathcal{O}((V + E) \cdot T \log(V \cdot T))$. Pour $D$ drones :
  $$\mathcal{O}(D \cdot (V + E) \cdot T \log(V \cdot T))$$
- **Complexité spatiale** : $\mathcal{O}((V + E) \cdot T)$ pour `ReservationTable`, `best_priority` et `parents`.
- **Recalcul ou mise en cache ?** Chaque drone est planifié **une seule fois** avant de lancer la boucle d'affichage (pas de recalcul à chaque tour pendant la simulation).

| Catégorie | Carte | Drones | Tours obtenus | Cible sujet |
| :--- | :--- | :---: | :---: | :---: |
| Easy | `01_linear_path.txt` | 2 | **4** | $\le 6$ |
| Easy | `02_simple_fork.txt` | 4 | **4** | $\le 8$ |
| Easy | `03_basic_capacity.txt` | 4 | **4** | $\le 6$ |
| Medium | `01_dead_end_trap.txt` | 5 | **8** | $\le 12$ |
| Medium | `02_circular_loop.txt` | 6 | **10** | $\le 15$ |
| Medium | `03_priority_puzzle.txt` | 5 | **6** | $\le 12$ |
| Hard | `01_maze_nightmare.txt` | 8 | **13** | $\le 30$ |
| Hard | `02_capacity_hell.txt` | 12 | **16** | $\le 35$ |
| Hard | `03_ultimate_challenge.txt` | 15 | **26** | $\le 45$ |

---

## 6. Limites assumées de cette approche (utile en soutenance)

1. **Dépendance à l'ordre des drones (`D1`, `D2`, ...)** : la planification séquentielle (Prioritized Planning) est très rapide et simple, mais pas toujours globalement optimale à 100 % sur des cas pathologiques (par exemple sur la carte Challenger à 25 drones où une recherche conjointe ou du réordonnancement de priorités serait nécessaire). Pour toutes les cartes Easy, Medium et Hard, elle bat largement les cibles demandées.
2. **Croisement frontal** : comme `_link_usage` utilise `edge_key = tuple(sorted((a, b)))`, deux drones ne peuvent pas traverser le même lien en sens inverse au même tour si `max_link_capacity == 1`, ce qui évite toute collision frontale.

---

## 7. Anti-sèche rapide pour les questions de soutenance 42

* **« Comment tu garantis qu'un drone qui quitte une zone libère sa place au même tour ? »**  
  Parce que `_zone_usage[(zone, t)]` compte uniquement les drones présents dans `zone` **à la fin du tour `t`**. Si `D1` était dans `A` au tour `1` et part vers `B` au tour `2`, `D1` réserve `(A, 1)` et `(B, 2)`, mais pas `(A, 2)`. Donc `D2` voit `_zone_usage[(A, 2)] == 0` et peut entrer dans `A` dès le tour `2`.

* **« Comment tu gères les zones `restricted` (coût 2) sans attendre sur le lien ? »**  
  La transition saute directement de `(u, t)` à `(v, t + 2)`. Elle vérifie et réserve la connexion au tour `t + 1` (en vol) **et** la zone de destination `v` au tour `t + 2`. Il n'existe aucune transition qui permettrait de rester sur la connexion entre `t + 1` et `t + 2`.

* **« Comment tu gères les culs-de-sac (`dead_end`) et les boucles (`circular_loop`) ? »**  
  Dijkstra explore toujours les états par `turn` croissant. Une boucle ou un cul-de-sac augmente `turn` sans rapprocher de `end_zone`, donc `goal_state` est toujours trouvé avant par le chemin utile (et `best_priority` empêche de revisiter un même état `(zone, turn)` avec un score inférieur ou égal).

* **« Comment tu gères les zones `priority` ? »**  
  Dans la `heapq`, la clé est `(turn, -priority_count, uid, zone_name)`. On minimise d'abord `turn`, et en cas d'égalité exacte sur le nombre de tours, on maximise `priority_count`. Et l'attente sur place n'incrémente pas `priority_count`.

* **« Comment as-tu évité les imports circulaires et respecté `mypy --strict` ? »**  
  En utilisant `from __future__ import annotations` et `if TYPE_CHECKING:` dans `models/zone.py`, `models/connection.py` et `models/drone.py`, et en typant explicitement chaque fonction, attribut et retour.





```
def _display_zone_states(self, drones: list[Drone]) -> None:
    """Display current occupancy and capacity of every zone."""
    Console.log("ZONE STATES:")

    for zone in self.graph.zones.values():
        occupied = sum(
            1 for drone in drones
            if not drone.is_delivered
            and drone.current_connection is None
            and drone.current_zone == zone
        )

        capacity = (
            "inf"
            if zone.capacity == float("inf")
            else str(zone.capacity)
        )

        Console.log(
            f"  {zone.name:<20}: {occupied}/{capacity}"
        )


def _display_link_states(self, drones: list[Drone]) -> None:
    """Display current occupancy and capacity of every connection."""
    Console.log("LINK STATES:")

    # Avoid duplicate connections in the undirected graph.
    connections = {
        connection.edge_key: connection
        for edges in self.graph.adjacency.values()
        for connection in edges
    }

    for connection in connections.values():
        occupied = sum(
            1 for drone in drones
            if drone.current_connection == connection
        )

        Console.log(
            f"  {connection.name:<25}: "
            f"{occupied}/{connection.max_link_capacity}"
        )
```