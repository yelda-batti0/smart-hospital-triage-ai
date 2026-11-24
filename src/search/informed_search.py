"""Bilgili (Sezgisel) Arama Algoritmaları (Rol 4).

Greedy Best-First Search ve A* algoritmaları ile Manhattan ve
Kuş Uçuşu (SLD / Öklid) sezgisel fonksiyonlarını içerir.
"""

from math import sqrt
from time import perf_counter

from src.search.hospital_graph import nodes as default_nodes
from src.search.uninformed_search import PriorityQueue


# SEZGİSEL FONKSİYONLAR - h(n)

def manhattan_distance(node_a, node_b, nodes=default_nodes):
    """İki düğüm arasındaki Manhattan mesafesini hesaplar: |x1 - x2| + |y1 - y2|"""
    x1, y1 = nodes[node_a]["x"], nodes[node_a]["y"]
    x2, y2 = nodes[node_b]["x"], nodes[node_b]["y"]
    return abs(x1 - x2) + abs(y1 - y2)


def sld_distance(node_a, node_b, nodes=default_nodes):
    """İki düğüm arasındaki Kuş Uçuşu (Öklid / SLD) mesafesini hesaplar."""
    x1, y1 = nodes[node_a]["x"], nodes[node_a]["y"]
    x2, y2 = nodes[node_b]["x"], nodes[node_b]["y"]
    return sqrt((x1 - x2) ** 2 + (y1 - y2) ** 2)


def calculate_heuristic(node, goal, heuristic="manhattan", nodes=default_nodes):
    """Seçilen metriğe göre h(n) değerini döndürür."""
    if node not in nodes or goal not in nodes:
        raise ValueError(f"Koordinat bilgisi bulunamadı: {node} veya {goal}")

    if heuristic == "manhattan":
        return manhattan_distance(node, goal, nodes)
    elif heuristic == "sld":
        return sld_distance(node, goal, nodes)
    else:
        raise ValueError(f"Desteklenmeyen sezgisel fonksiyon: {heuristic}")


def _build_path_and_cost(graph, parent, start, goal):
    """Hedeften başlangıca doğru yolu ve gerçek toplam maliyeti oluşturur."""
    path = []
    seen = set()
    current = goal

    while current != start:
        if current in seen:
            raise ValueError(f"Ebeveyn zincirinde döngü tespit edildi: {current}")
        if current not in parent:
            raise ValueError(f"Ebeveyn zinciri kopuk: '{current}' için üst düğüm bulunamadı.")

        seen.add(current)
        path.append(current)
        current = parent[current]

    path.append(start)
    path.reverse()

    total_cost = 0
    for i in range(len(path) - 1):
        total_cost += graph[path[i]][path[i + 1]]

    return path, total_cost


# GREEDY BEST-FIRST SEARCH - f(n) = h(n)

def greedy_best_first(graph, start, goal, heuristic="manhattan", nodes=default_nodes):
    """Açgözlü En İyi Öncelikli Arama: Sadece hedefe tahmini mesafeye h(n) bakar."""
    if start not in graph:
        raise ValueError(f"Başlangıç düğümü graf içinde bulunamadı: {start}")
    if goal not in graph:
        raise ValueError(f"Hedef düğüm graf içinde bulunamadı: {goal}")

    start_time = perf_counter()

    open_list = PriorityQueue()
    closed_list = []
    visited = set()
    parent = {}

    h_start = calculate_heuristic(start, goal, heuristic, nodes)
    open_list.enqueue(start, h_start)
    visited.add(start)

    expanded_nodes = 0
    found = False

    while not open_list.is_empty():
        _, current = open_list.dequeue()
        closed_list.append(current)

        if current == goal:
            found = True
            break

        expanded_nodes += 1

        for neighbor in sorted(graph[current]):
            if neighbor not in visited:
                visited.add(neighbor)
                parent[neighbor] = current
                h_val = calculate_heuristic(neighbor, goal, heuristic, nodes)
                open_list.enqueue(neighbor, h_val)

    if found:
        path, total_cost = _build_path_and_cost(graph, parent, start, goal)
    else:
        path, total_cost = [], None

    execution_time = perf_counter() - start_time

    return {
        "algorithm": f"Greedy Best-First ({heuristic})",
        "found": found,
        "path": path,
        "total_cost": total_cost,
        "execution_time": execution_time,
        "expanded_nodes": expanded_nodes,
        "open_list": open_list.to_list(),
        "closed_list": closed_list,
    }


# A* (A-STAR) ALGORİTMASI - f(n) = g(n) + h(n)

def a_star(graph, start, goal, heuristic="manhattan", nodes=default_nodes):
    """A* Arama: Gerçek yol maliyeti g(n) ile sezgisel tahmini h(n) toplar."""
    if start not in graph:
        raise ValueError(f"Başlangıç düğümü graf içinde bulunamadı: {start}")
    if goal not in graph:
        raise ValueError(f"Hedef düğüm graf içinde bulunamadı: {goal}")

    start_time = perf_counter()

    open_list = PriorityQueue()
    closed_list = []
    parent = {}
    g_cost = {start: 0}  # Başlangıçtan her düğüme bilinen en düşük gerçek maliyet

    f_start = calculate_heuristic(start, goal, heuristic, nodes)
    open_list.enqueue(start, f_start)

    expanded_nodes = 0
    found = False

    while not open_list.is_empty():
        _, current = open_list.dequeue()

        # Daha önce işlenip kapatılan düğümü tekrar genişletme
        if current in closed_list:
            continue

        closed_list.append(current)

        if current == goal:
            found = True
            break

        expanded_nodes += 1

        for neighbor in sorted(graph[current]):
            tentative_g = g_cost[current] + graph[current][neighbor]

            # Komşuya daha düşük gerçek maliyetle ulaşıldıysa güncelle
            if tentative_g < g_cost.get(neighbor, float("inf")):
                g_cost[neighbor] = tentative_g
                parent[neighbor] = current
                f_score = tentative_g + calculate_heuristic(neighbor, goal, heuristic, nodes)
                open_list.enqueue(neighbor, f_score)

    if found:
        path, total_cost = _build_path_and_cost(graph, parent, start, goal)
    else:
        path, total_cost = [], None

    execution_time = perf_counter() - start_time

    return {
        "algorithm": f"A* ({heuristic})",
        "found": found,
        "path": path,
        "total_cost": total_cost,
        "execution_time": execution_time,
        "expanded_nodes": expanded_nodes,
        "open_list": open_list.to_list(),
        "closed_list": closed_list,
    }





