
from src.search.uninformed_search import (
    bfs, dfs, ucs,
    Queue, Stack, PriorityQueue
)

from src.search.hospital_graph import create_scenario


# Testlerde kullanılacak hastane grafını oluştur.
graph = create_scenario()



# BFS TESTLERİ


def test_bfs_finds_shortest_path():
    """BFS'nin en az kenarlı yolu bulduğunu kontrol eder."""
    result = bfs(graph, "ACIL", "LAB")

    assert result["found"] is True
    assert result["path"] == ["ACIL", "K1", "K5", "LAB"]
    assert result["total_cost"] == 85


def test_bfs_start_equals_goal():
    """Başlangıç ve hedef aynı olduğunda maliyetin sıfır olduğunu kontrol eder."""
    result = bfs(graph, "ACIL", "ACIL")

    assert result["found"] is True
    assert result["path"] == ["ACIL"]
    assert result["total_cost"] == 0


def test_bfs_unreachable_goal():
    """Hedefe ulaşım engellendiğinde yol bulunamadığını kontrol eder."""
    blocked_graph = create_scenario(
        blocked_edges=[("K5", "LAB")]
    )

    result = bfs(blocked_graph, "ACIL", "LAB")

    assert result["found"] is False
    assert result["path"] == []
    assert result["total_cost"] is None


def test_bfs_invalid_start():
    """Graf içinde bulunmayan başlangıç düğümünün hata verdiğini kontrol eder."""
    try:
        bfs(graph, "OLMAYAN_DUGUM", "LAB")
        assert False, "ValueError bekleniyordu."
    except ValueError:
        assert True


def test_bfs_does_not_modify_graph():
    """BFS çalışırken ana grafın değiştirilmediğini kontrol eder."""
    original_graph = {
        node: neighbors.copy()
        for node, neighbors in graph.items()
    }

    bfs(graph, "ACIL", "LAB")

    assert graph == original_graph


def test_bfs_tracks_open_closed_and_expanded_nodes():
    """BFS'nin OPEN, CLOSED ve genişletilen düğüm sayılarını kontrol eder."""
    result = bfs(graph, "ACIL", "LAB")

    assert result["expanded_nodes"] == 8

    assert result["closed_list"] == [
        "ACIL",
        "K1",
        "K2",
        "K3",
        "K5",
        "DEPO",
        "K4",
        "YOGUN_BAKIM",
        "LAB"
    ]

    assert result["open_list"] == ["AMELIYATHANE"]



# QUEUE TESTLERİ


def test_queue_fifo():
    """İlk eklenen elemanın ilk çıkarıldığını kontrol eder."""
    queue = Queue()

    queue.enqueue("ACIL")
    queue.enqueue("K1")

    assert queue.dequeue() == "ACIL"
    assert queue.dequeue() == "K1"


def test_queue_empty():
    """Yeni oluşturulan kuyruğun boş olduğunu kontrol eder."""
    queue = Queue()

    assert queue.is_empty() is True


def test_queue_to_list():
    """Kuyrukta bekleyen elemanların doğru listelendiğini kontrol eder."""
    queue = Queue()

    queue.enqueue("K1")
    queue.enqueue("K2")

    queue.dequeue()

    assert queue.to_list() == ["K2"]


def test_queue_dequeue_empty():
    """Boş kuyruktan eleman çıkarılmaya çalışıldığında hata verdiğini kontrol eder."""
    queue = Queue()

    try:
        queue.dequeue()
        assert False, "IndexError bekleniyordu."
    except IndexError:
        assert True



# STACK TESTLERİ

def test_stack_lifo():
    """Son eklenen elemanın ilk çıkarıldığını kontrol eder."""
    stack = Stack()

    stack.push("ACIL")
    stack.push("K1")
    stack.push("K2")

    assert stack.pop() == "K2"
    assert stack.pop() == "K1"
    assert stack.pop() == "ACIL"


def test_stack_empty():
    """Yeni oluşturulan yığının boş olduğunu kontrol eder."""
    stack = Stack()

    assert stack.is_empty() is True


def test_stack_to_list():
    """Yığındaki elemanların doğru listelendiğini kontrol eder."""
    stack = Stack()

    stack.push("K1")
    stack.push("K2")

    assert stack.to_list() == ["K1", "K2"]


def test_stack_pop_empty():
    """Boş yığından eleman çıkarılmaya çalışıldığında hata verdiğini kontrol eder."""
    stack = Stack()

    try:
        stack.pop()
        assert False, "IndexError bekleniyordu."
    except IndexError:
        assert True



# DFS TESTLERİ

def test_dfs_finds_path():
    """DFS'nin başlangıçtan hedefe ulaşan bir yol bulduğunu kontrol eder."""
    result = dfs(graph, "ACIL", "LAB")

    assert result["found"] is True
    assert result["path"][0] == "ACIL"
    assert result["path"][-1] == "LAB"
    assert result["total_cost"] > 0


def test_dfs_start_equals_goal():
    """Başlangıç ve hedef aynı olduğunda yolun tek düğümden oluştuğunu kontrol eder."""
    result = dfs(graph, "ACIL", "ACIL")

    assert result["found"] is True
    assert result["path"] == ["ACIL"]
    assert result["total_cost"] == 0


def test_dfs_unreachable_goal():
    """Hedefe ulaşım engellendiğinde DFS'nin yol bulamadığını kontrol eder."""
    blocked_graph = create_scenario(
        blocked_edges=[("K5", "LAB")]
    )

    result = dfs(blocked_graph, "ACIL", "LAB")

    assert result["found"] is False
    assert result["path"] == []
    assert result["total_cost"] is None


def test_dfs_invalid_start():
    """Geçersiz başlangıç düğümünün hata verdiğini kontrol eder."""
    try:
        dfs(graph, "OLMAYAN_DUGUM", "LAB")
        assert False, "ValueError bekleniyordu."
    except ValueError:
        assert True


def test_dfs_does_not_modify_graph():
    """DFS çalışırken ana grafın değiştirilmediğini kontrol eder."""
    original_graph = {
        node: neighbors.copy()
        for node, neighbors in graph.items()
    }

    dfs(graph, "ACIL", "LAB")

    assert graph == original_graph


def test_dfs_tracks_open_closed():
    """DFS'nin OPEN ve CLOSED listelerini oluşturduğunu kontrol eder."""
    result = dfs(graph, "ACIL", "LAB")

    assert result["closed_list"][0] == "ACIL"
    assert result["closed_list"][-1] == "LAB"
    assert result["expanded_nodes"] >= 0
    assert isinstance(result["open_list"], list)



# PRIORITY QUEUE TESTLERİ

def test_priority_queue_order():
    """Öncelik kuyruğunun elemanları maliyet sırasına göre çıkardığını kontrol eder."""
    queue = PriorityQueue()

    queue.enqueue("K1", 30)
    queue.enqueue("K2", 10)
    queue.enqueue("K3", 20)

    assert queue.dequeue() == (10, "K2")
    assert queue.dequeue() == (20, "K3")
    assert queue.dequeue() == (30, "K1")


def test_priority_queue_empty():
    """Yeni oluşturulan öncelik kuyruğunun boş olduğunu kontrol eder."""
    queue = PriorityQueue()

    assert queue.is_empty() is True


def test_priority_queue_dequeue_empty():
    """Boş öncelik kuyruğundan eleman çıkarıldığında hata verdiğini kontrol eder."""
    queue = PriorityQueue()

    try:
        queue.dequeue()
        assert False, "IndexError bekleniyordu."
    except IndexError:
        assert True



# UCS TESTLERİ

def test_ucs_finds_lowest_cost_path():
    """UCS'nin toplam maliyeti en düşük olan yolu bulduğunu kontrol eder."""
    result = ucs(graph, "ACIL", "LAB")

    assert result["found"] is True
    assert result["path"] == [
        "ACIL", "K1", "K3", "K4", "K5", "LAB"
    ]
    assert result["total_cost"] == 60


def test_ucs_start_equals_goal():
    """Başlangıç ve hedef aynı olduğunda toplam maliyetin sıfır olduğunu kontrol eder."""
    result = ucs(graph, "ACIL", "ACIL")

    assert result["found"] is True
    assert result["path"] == ["ACIL"]
    assert result["total_cost"] == 0


def test_ucs_unreachable_goal():
    """Hedefe ulaşım engellendiğinde UCS'nin yol bulamadığını kontrol eder."""
    blocked_graph = create_scenario(
        blocked_edges=[("K5", "LAB")]
    )

    result = ucs(blocked_graph, "ACIL", "LAB")

    assert result["found"] is False
    assert result["path"] == []
    assert result["total_cost"] is None


def test_ucs_invalid_start():
    """Geçersiz başlangıç düğümünün hata verdiğini kontrol eder."""
    try:
        ucs(graph, "OLMAYAN_DUGUM", "LAB")
        assert False, "ValueError bekleniyordu."
    except ValueError:
        assert True


def test_ucs_does_not_modify_graph():
    """UCS çalışırken ana grafın değiştirilmediğini kontrol eder."""
    original_graph = {
        node: neighbors.copy()
        for node, neighbors in graph.items()
    }

    ucs(graph, "ACIL", "LAB")

    assert graph == original_graph
