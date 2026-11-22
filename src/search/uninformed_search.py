from collections.abc import Mapping
from math import isfinite
from numbers import Real
from time import perf_counter



# QUEUE - KUYRUK VERİ YAPISI


class Queue:
    """FIFO (ilk giren ilk çıkar) kuyruk veri yapısı."""

    def __init__(self):
        self.items = []
        self.front = 0

    def enqueue(self, item):
        """Elemanı kuyruğun sonuna ekler."""
        self.items.append(item)

    def dequeue(self):
        """Kuyruğun başındaki elemanı çıkarır."""
        if self.is_empty():
            raise IndexError("Kuyruk boş!")

        item = self.items[self.front]
        self.front += 1
        return item

    def is_empty(self):
        """Kuyrukta bekleyen eleman olup olmadığını döndürür."""
        return self.front >= len(self.items)

    def to_list(self):
        """Yalnızca henüz çıkarılmamış elemanları döndürür."""
        return self.items[self.front:]


# STACK - YIĞIN VERİ YAPISI


class Stack:
    """LIFO (son giren ilk çıkar) yığın veri yapısı."""

    def __init__(self):
        self.items = []

    def push(self, item):
        """Elemanı yığının tepesine ekler."""
        self.items.append(item)

    def pop(self):
        """Yığının tepesindeki elemanı çıkarır."""
        if self.is_empty():
            raise IndexError("Yığın boş!")
        return self.items.pop()

    def peek(self):
        """Yığının tepesindeki elemanı çıkarmadan döndürür."""
        if self.is_empty():
            raise IndexError("Yığın boş!")
        return self.items[-1]

    def is_empty(self):
        """Yığında bekleyen eleman olup olmadığını döndürür."""
        return len(self.items) == 0

    def to_list(self):
        """Yığın elemanlarını tabandan tepeye doğru döndürür."""
        return self.items.copy()



# PRIORITY QUEUE - ÖNCELİK KUYRUĞU


class PriorityQueue:
    """En düşük öncelik değerini önce çıkaran öncelik kuyruğu.

    Aynı önceliğe sahip elemanlar eklenme sırasına göre çıkarılır.
    """

    def __init__(self):
        self.items = []  # (öncelik, sıra numarası, eleman)
        self.counter = 0

    def enqueue(self, item, priority):
        """Elemanı verilen öncelikle kuyruğa ekler."""
        self.items.append((priority, self.counter, item))
        self.counter += 1

    def dequeue(self):
        """En düşük öncelikli elemanı (öncelik, eleman) olarak çıkarır."""
        if self.is_empty():
            raise IndexError("Öncelik kuyruğu boş!")

        min_index = 0

        for index in range(1, len(self.items)):
            if self.items[index][:2] < self.items[min_index][:2]:
                min_index = index

        priority, _, item = self.items.pop(min_index)
        return priority, item

    def remove(self, item):
        """Kuyrukta bekleyen ilk eşleşen elemanı kaldırır.

        UCS, bir düğüme daha düşük maliyetli yeni bir yol bulduğunda eski
        öncelik kaydını kaldırmak için bu metodu kullanır.
        Eleman bulunursa True, bulunamazsa False döndürür.
        """
        for index, (_, _, queued_item) in enumerate(self.items):
            if queued_item == item:
                self.items.pop(index)
                return True
        return False

    def is_empty(self):
        """Öncelik kuyruğunun boş olup olmadığını döndürür."""
        return len(self.items) == 0

    def to_list(self):
        """Bekleyen elemanları öncelik sırasına göre döndürür."""
        ordered_items = sorted(
            self.items,
            key=lambda entry: (entry[0], entry[1])
        )
        return [item for _, _, item in ordered_items]


# ORTAK GİRDİ KONTROLÜ


def _validate_search_input(graph, start, goal):
    """Ortak graf sözleşmesini ve başlangıç/hedef düğümlerini doğrular.

    Hastane grafı sözleşmesi tüm kenar maliyetlerinin pozitif sayısal
    değerler olmasını ve her komşu düğümün graf içinde tanımlı olmasını ister.
    """

    if not isinstance(graph, Mapping):
        raise ValueError(
            "Graf, düğüm-komşuluk sözlüğü biçiminde olmalıdır."
        )

    if not isinstance(start, str) or start not in graph:
        raise ValueError(
            f"Başlangıç düğümü graf içinde bulunamadı: {start}"
        )

    if not isinstance(goal, str) or goal not in graph:
        raise ValueError(
            f"Hedef düğüm graf içinde bulunamadı: {goal}"
        )

    for node, neighbors in graph.items():

        if not isinstance(node, str):
            raise ValueError(
                "Graf içindeki düğüm kimlikleri str olmalıdır."
            )

        if not isinstance(neighbors, Mapping):
            raise ValueError(
                f"'{node}' düğümünün komşuları sözlük biçiminde olmalıdır."
            )

        for neighbor, cost in neighbors.items():

            if not isinstance(neighbor, str) or neighbor not in graph:
                raise ValueError(
                    f"'{node}' düğümünün tanımsız komşusu bulunuyor: {neighbor}"
                )

            if (
                isinstance(cost, bool)
                or not isinstance(cost, Real)
                or not isfinite(float(cost))
                or cost <= 0
            ):
                raise ValueError(
                    f"'{node}' - '{neighbor}' bağlantısının maliyeti "
                    "pozitif ve sonlu bir sayı olmalıdır."
                )


# YARDIMCI FONKSİYONLAR


def _reconstruct_path(parent, start, goal):
    """Ebeveyn sözlüğünden başlangıç-hedef yolunu oluşturur."""

    path = [goal]
    current = goal

    while current != start:

        if current not in parent:
            raise RuntimeError(
                "Yol oluşturulamadı: ebeveyn kaydı eksik."
            )

        current = parent[current]
        path.append(current)

    path.reverse()
    return path


def _calculate_path_cost(graph, path):
    """Bulunan yol üzerindeki bağlantı maliyetlerini toplar."""

    return sum(
        graph[path[index]][path[index + 1]]
        for index in range(len(path) - 1)
    )



# BFS - BREADTH FIRST SEARCH


def bfs(graph, start, goal):
    """Genişlik Öncelikli Arama.

    BFS, kenar maliyetlerinden bağımsız olarak en az sayıda bağlantı içeren
    yolu bulur. Komşular alfabetik sırayla incelenerek sonuç tekrarlanabilir
    hâle getirilir.
    """

    _validate_search_input(graph, start, goal)
    start_time = perf_counter()

    open_list = Queue()
    closed_list = []
    visited = {start}
    parent = {}

    open_list.enqueue(start)

    expanded_nodes = 0
    found = False

    while not open_list.is_empty():

        current = open_list.dequeue()
        closed_list.append(current)

        if current == goal:
            found = True
            break

        expanded_nodes += 1

        for neighbor in sorted(graph[current]):

            if neighbor not in visited:
                visited.add(neighbor)
                parent[neighbor] = current
                open_list.enqueue(neighbor)

    path = _reconstruct_path(parent, start, goal) if found else []

    total_cost = (
        _calculate_path_cost(graph, path)
        if found
        else None
    )

    execution_time = perf_counter() - start_time

    return {
        "algorithm": "BFS",
        "found": found,
        "path": path,
        "total_cost": total_cost,
        "execution_time": execution_time,
        "expanded_nodes": expanded_nodes,
        "open_list": open_list.to_list(),
        "closed_list": closed_list,
    }



# DFS - DEPTH FIRST SEARCH


def dfs(graph, start, goal):
    """Derinlik Öncelikli Arama.

    Yığında düğümle birlikte o düğümün komşu yineleyicisi tutulur.
    Böylece algoritma bir düğümün ilk komşusunu derinlemesine izler.

    Kardeş düğümler önceden ziyaret edilmiş işaretlenmediği için çapraz
    bağlantılar doğru DFS dolaşımını engellemez.
    """

    _validate_search_input(graph, start, goal)
    start_time = perf_counter()

    open_list = Stack()
    closed_list = [start]
    visited = {start}
    parent = {}

    expanded_nodes = 0
    found = start == goal

    if not found:
        expanded_nodes += 1
        open_list.push(
            (start, iter(sorted(graph[start])))
        )

    while not open_list.is_empty() and not found:

        current, neighbor_iterator = open_list.peek()

        try:
            neighbor = next(neighbor_iterator)

        except StopIteration:
            open_list.pop()
            continue

        if neighbor in visited:
            continue

        visited.add(neighbor)
        parent[neighbor] = current
        closed_list.append(neighbor)

        if neighbor == goal:
            found = True
            break

        expanded_nodes += 1

        open_list.push(
            (neighbor, iter(sorted(graph[neighbor])))
        )

    path = _reconstruct_path(parent, start, goal) if found else []

    total_cost = (
        _calculate_path_cost(graph, path)
        if found
        else None
    )

    execution_time = perf_counter() - start_time

    return {
        "algorithm": "DFS",
        "found": found,
        "path": path,
        "total_cost": total_cost,
        "execution_time": execution_time,
        "expanded_nodes": expanded_nodes,
        "open_list": [
            node for node, _ in open_list.to_list()
        ],
        "closed_list": closed_list,
    }



# UCS - UNIFORM COST SEARCH


def ucs(graph, start, goal):
    """Eşit Maliyetli Arama (Uniform Cost Search).

    Pozitif kenar maliyetleri altında toplam yol maliyetini en aza indirir.

    Aynı düğüme daha düşük maliyetli yol bulunduğunda önceki OPEN kaydı
    kuyruktan kaldırılır. Böylece OPEN listesinde yinelenen veya eski
    maliyetli kayıt kalmaz.
    """

    _validate_search_input(graph, start, goal)
    start_time = perf_counter()

    open_list = PriorityQueue()
    closed_list = []
    closed_set = set()

    parent = {}
    best_cost = {start: 0}
    open_cost = {start: 0}

    open_list.enqueue(start, 0)

    expanded_nodes = 0
    found = False

    while not open_list.is_empty():

        current_cost, current = open_list.dequeue()

        # Yalnızca OPEN sözlüğündeki güncel kayıt işlenir.
        if open_cost.get(current) != current_cost:
            continue

        del open_cost[current]

        if current in closed_set:
            continue

        closed_set.add(current)
        closed_list.append(current)

        if current == goal:
            found = True
            break

        expanded_nodes += 1

        for neighbor in sorted(graph[current]):

            if neighbor in closed_set:
                continue

            new_cost = current_cost + graph[current][neighbor]

            if new_cost < best_cost.get(neighbor, float("inf")):

                # Aynı düğüm daha önce OPEN içindeyse eski kaydı sil.
                if neighbor in open_cost:
                    open_list.remove(neighbor)

                best_cost[neighbor] = new_cost
                open_cost[neighbor] = new_cost
                parent[neighbor] = current

                open_list.enqueue(neighbor, new_cost)

    path = _reconstruct_path(parent, start, goal) if found else []

    total_cost = best_cost[goal] if found else None

    execution_time = perf_counter() - start_time

    return {
        "algorithm": "UCS",
        "found": found,
        "path": path,
        "total_cost": total_cost,
        "execution_time": execution_time,
        "expanded_nodes": expanded_nodes,
        "open_list": open_list.to_list(),
        "closed_list": closed_list,
    }