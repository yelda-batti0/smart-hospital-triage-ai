
from time import perf_counter

class Queue:

    def __init__(self):
        self.items = []       # Kuyruk elemanlarını tutar.
        self.front = 0        # Kuyruğun sıradaki ilk elemanını gösterir.

    def enqueue(self, item):
        """Kuyruğun sonuna eleman ekler."""
        self.items.append(item)

    def dequeue(self):
        """Kuyruğun başındaki elemanı çıkarır."""
        if self.is_empty():
            raise IndexError("Kuyruk boş!")

        item = self.items[self.front]
        self.front += 1
        return item

    def is_empty(self):
        """Kuyrukta eleman kalıp kalmadığını kontrol eder."""
        return self.front >= len(self.items)

    def to_list(self):
        """Kuyrukta bekleyen elemanları liste olarak döndürür."""
        return self.items[self.front:]



# STACK - YIĞIN VERİ YAPISI

class Stack:

    def __init__(self):
        self.items = []       # Yığın elemanlarını tutar.

    def push(self, item):
        """Yığının üzerine eleman ekler."""
        self.items.append(item)

    def pop(self):
        """Yığının en üstündeki elemanı çıkarır."""
        if self.is_empty():
            raise IndexError("Yığın boş!")

        return self.items.pop()

    def is_empty(self):
        """Yığında eleman kalıp kalmadığını kontrol eder."""
        return len(self.items) == 0

    def to_list(self):
        """Yığındaki elemanları liste olarak döndürür."""
        return self.items.copy()



# PRIORITY QUEUE - ÖNCELİK KUYRUĞU


class PriorityQueue:

    def __init__(self):
        self.items = []       # (öncelik, sıra numarası, eleman)
        self.counter = 0      # Eşit önceliklerde eklenme sırasını korur.

    def enqueue(self, item, priority):
        """Elemanı önceliğiyle birlikte kuyruğa ekler."""
        self.items.append((priority, self.counter, item))
        self.counter += 1

    def dequeue(self):
        """En düşük öncelikli elemanı çıkarır."""
        if self.is_empty():
            raise IndexError("Öncelik kuyruğu boş!")

        min_index = 0

        # Listedeki en düşük öncelikli elemanı bul.
        # Eşit önceliklerde sıra numarası kullanılır.
        for i in range(1, len(self.items)):
            if self.items[i][:2] < self.items[min_index][:2]:
                min_index = i

        priority, _, item = self.items.pop(min_index)

        return priority, item

    def is_empty(self):
        """Öncelik kuyruğunun boş olup olmadığını kontrol eder."""
        return len(self.items) == 0

    def to_list(self):
        """Kuyrukta bekleyen elemanları öncelik sırasıyla döndürür."""
        ordered_items = sorted(self.items)
        return [item for _, _, item in ordered_items]


# BFS - BREADTH FIRST SEARCH

def bfs(graph, start, goal):

    # Başlangıç ve hedef düğümlerinin graf içinde olup olmadığını kontrol et.
    if start not in graph:
        raise ValueError(f"Başlangıç düğümü graf içinde bulunamadı: {start}")

    if goal not in graph:
        raise ValueError(f"Hedef düğüm graf içinde bulunamadı: {goal}")

    start_time = perf_counter()

    open_list = Queue()       # Ziyaret edilmeyi bekleyen düğümler.
    closed_list = []          # Ziyaret edilen düğümler.
    visited = set()           # Tekrar ziyaretleri önler.
    parent = {}                # Yolun geriye doğru kurulmasını sağlar.

    # Başlangıç düğümünü kuyruğa ekle.
    open_list.enqueue(start)
    visited.add(start)

    expanded_nodes = 0
    found = False

    while not open_list.is_empty():

        # Kuyruğun başındaki düğümü al.
        current = open_list.dequeue()
        closed_list.append(current)

        # Hedefe ulaşıldıysa aramayı bitir.
        if current == goal:
            found = True
            break

        expanded_nodes += 1

        # Komşuları alfabetik sırayla incele.
        for neighbor in sorted(graph[current]):

            if neighbor not in visited:
                visited.add(neighbor)
                parent[neighbor] = current
                open_list.enqueue(neighbor)

    path = []

    if found:
        # Hedeften başlayarak ebeveynler üzerinden yolu oluştur.
        current = goal

        while current != start:
            path.append(current)
            current = parent[current]

        path.append(start)
        path.reverse()

        # Bulunan yolun gerçek maliyetini hesapla.
        total_cost = 0

        for i in range(len(path) - 1):
            total_cost += graph[path[i]][path[i + 1]]

    else:
        total_cost = None

    execution_time = perf_counter() - start_time

    return {
        "algorithm": "BFS",
        "found": found,
        "path": path,
        "total_cost": total_cost,
        "execution_time": execution_time,
        "expanded_nodes": expanded_nodes,
        "open_list": open_list.to_list(),
        "closed_list": closed_list
    }


# DFS - DEPTH FIRST SEARCH

def dfs(graph, start, goal):

    # Başlangıç ve hedef düğümlerini doğrula.
    if start not in graph:
        raise ValueError(f"Başlangıç düğümü graf içinde bulunamadı: {start}")

    if goal not in graph:
        raise ValueError(f"Hedef düğüm graf içinde bulunamadı: {goal}")

    start_time = perf_counter()

    open_list = Stack()       # Ziyaret edilmeyi bekleyen düğümler.
    closed_list = []          # Ziyaret edilen düğümler.
    visited = set()           # Tekrar ziyaretleri önler.
    parent = {}                # Yolun kurulması için ebeveyn bilgisi.

    # Başlangıç düğümünü yığına ekle.
    open_list.push(start)
    visited.add(start)

    expanded_nodes = 0
    found = False

    while not open_list.is_empty():

        # Yığının en üstündeki düğümü al.
        current = open_list.pop()
        closed_list.append(current)

        # Hedef bulunduysa aramayı bitir.
        if current == goal:
            found = True
            break

        expanded_nodes += 1

        # Stack LIFO çalıştığı için alfabetik sırada ziyaret
        # edebilmek amacıyla komşuları ters sırada ekle.
        for neighbor in sorted(graph[current], reverse=True):

            if neighbor not in visited:
                visited.add(neighbor)
                parent[neighbor] = current
                open_list.push(neighbor)

    path = []

    if found:
        # Ebeveyn bilgilerini kullanarak yolu oluştur.
        current = goal

        while current != start:
            path.append(current)
            current = parent[current]

        path.append(start)
        path.reverse()

        # Bulunan yolun toplam maliyetini hesapla.
        total_cost = 0

        for i in range(len(path) - 1):
            total_cost += graph[path[i]][path[i + 1]]

    else:
        total_cost = None

    execution_time = perf_counter() - start_time

    return {
        "algorithm": "DFS",
        "found": found,
        "path": path,
        "total_cost": total_cost,
        "execution_time": execution_time,
        "expanded_nodes": expanded_nodes,
        "open_list": open_list.to_list(),
        "closed_list": closed_list
    }


# UCS - UNIFORM COST SEARCH

def ucs(graph, start, goal):

    # Başlangıç ve hedef düğümlerini doğrula.
    if start not in graph:
        raise ValueError(f"Başlangıç düğümü graf içinde bulunamadı: {start}")

    if goal not in graph:
        raise ValueError(f"Hedef düğüm graf içinde bulunamadı: {goal}")

    start_time = perf_counter()

    open_list = PriorityQueue()   # Düşük maliyetli düğümler önce çıkar.
    closed_list = []              # Genişletilen düğümler.
    parent = {}                   # En iyi yolun ebeveyn bilgisi.
    best_cost = {start: 0}        # Her düğüme bilinen en düşük maliyet.

    # Başlangıç düğümünün maliyeti sıfırdır.
    open_list.enqueue(start, 0)

    expanded_nodes = 0
    found = False

    while not open_list.is_empty():

        # En düşük maliyetli düğümü al.
        current_cost, current = open_list.dequeue()

        # Daha önce daha düşük maliyetle ulaşılan eski kayıtları atla.
        if current_cost != best_cost.get(current):
            continue

        # Daha önce kapatılmış düğümü tekrar genişletme.
        if current in closed_list:
            continue

        closed_list.append(current)

        # Hedef düğüme ulaşıldıysa aramayı bitir.
        if current == goal:
            found = True
            break

        expanded_nodes += 1

        # Komşuları alfabetik sırayla incele.
        for neighbor in sorted(graph[current]):

            # Mevcut düğüm üzerinden komşuya ulaşmanın maliyeti.
            new_cost = current_cost + graph[current][neighbor]

            # Daha düşük maliyet bulunduysa bilgileri güncelle.
            if new_cost < best_cost.get(neighbor, float("inf")):

                best_cost[neighbor] = new_cost
                parent[neighbor] = current

                # Komşuyu yeni maliyetiyle öncelik kuyruğuna ekle.
                open_list.enqueue(neighbor, new_cost)

    path = []

    if found:
        # Hedeften başlangıca doğru ebeveynleri takip et.
        current = goal

        while current != start:
            path.append(current)
            current = parent[current]

        path.append(start)
        path.reverse()

        # UCS'nin bulduğu en düşük toplam maliyet.
        total_cost = best_cost[goal]

    else:
        total_cost = None

    execution_time = perf_counter() - start_time

    return {
        "algorithm": "UCS",
        "found": found,
        "path": path,
        "total_cost": total_cost,
        "execution_time": execution_time,
        "expanded_nodes": expanded_nodes,
        "open_list": open_list.to_list(),
        "closed_list": closed_list
    }
