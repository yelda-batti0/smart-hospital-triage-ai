import pytest

from src.search.uninformed_search import (
    bfs,
    dfs,
    ucs,
    Queue,
    Stack,
    PriorityQueue,
)

from src.search.hospital_graph import create_scenario


# Testlerde kullanılacak hastane grafı.
graph = create_scenario()


# Grafın bağımsız bir kopyasını oluşturur.
def copy_graph(source):
    return {
        node: neighbors.copy()
        for node, neighbors in source.items()
    }


# Bulunan yolun graf üzerindeki bağlantılara uygunluğunu kontrol eder.
def assert_valid_path(test_graph, path):
    assert path

    for current, neighbor in zip(path, path[1:]):
        assert neighbor in test_graph[current]


# BFS testleri

def test_bfs_finds_shortest_path():
    # BFS'nin en az bağlantı içeren yolu bulduğunu kontrol eder.
    result = bfs(graph, "ACIL", "LAB")

    assert result["found"] is True
    assert result["path"] == ["ACIL", "K1", "K5", "LAB"]
    assert result["total_cost"] == 85
    assert_valid_path(graph, result["path"])


def test_bfs_start_equals_goal():
    # Başlangıç ve hedef aynı olduğunda BFS'nin hemen bitmesini kontrol eder.
    result = bfs(graph, "ACIL", "ACIL")

    assert result["found"] is True
    assert result["path"] == ["ACIL"]
    assert result["total_cost"] == 0
    assert result["expanded_nodes"] == 0


def test_bfs_unreachable_goal():
    # Hedefe ulaşılamadığında BFS'nin yol bulamadığını kontrol eder.
    blocked_graph = create_scenario(
        blocked_edges=[("K5", "LAB")]
    )

    result = bfs(blocked_graph, "ACIL", "LAB")

    assert result["found"] is False
    assert result["path"] == []
    assert result["total_cost"] is None


def test_bfs_invalid_start():
    # Geçersiz başlangıç düğümünde hata oluştuğunu kontrol eder.
    with pytest.raises(ValueError, match="Başlangıç"):
        bfs(graph, "OLMAYAN_DUGUM", "LAB")


def test_bfs_invalid_goal():
    # Geçersiz hedef düğümünde hata oluştuğunu kontrol eder.
    with pytest.raises(ValueError, match="Hedef"):
        bfs(graph, "ACIL", "OLMAYAN_DUGUM")


def test_bfs_does_not_modify_graph():
    # BFS çalışırken grafın değiştirilmediğini kontrol eder.
    original_graph = copy_graph(graph)

    bfs(graph, "ACIL", "LAB")

    assert graph == original_graph


def test_bfs_tracks_open_closed_and_expanded_nodes():
    # BFS'nin OPEN, CLOSED ve genişletilen düğümlerini kontrol eder.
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
        "LAB",
    ]

    assert result["open_list"] == ["AMELIYATHANE"]
    assert isinstance(result["execution_time"], float)
    assert result["execution_time"] >= 0


# Queue testleri

def test_queue_fifo():
    # Kuyruğun ilk giren ilk çıkar mantığıyla çalıştığını kontrol eder.
    queue = Queue()

    queue.enqueue("ACIL")
    queue.enqueue("K1")

    assert queue.dequeue() == "ACIL"
    assert queue.dequeue() == "K1"


def test_queue_empty():
    # Yeni oluşturulan kuyruğun boş olduğunu kontrol eder.
    assert Queue().is_empty() is True


def test_queue_to_list_contains_only_waiting_items():
    # Kuyruk listesinin yalnızca bekleyen elemanları içerdiğini kontrol eder.
    queue = Queue()

    queue.enqueue("K1")
    queue.enqueue("K2")
    queue.dequeue()

    assert queue.to_list() == ["K2"]


def test_queue_dequeue_empty():
    # Boş kuyruktan eleman çıkarıldığında hata oluştuğunu kontrol eder.
    with pytest.raises(IndexError, match="Kuyruk boş"):
        Queue().dequeue()


# Stack testleri

def test_stack_lifo():
    # Yığının son giren ilk çıkar mantığıyla çalıştığını kontrol eder.
    stack = Stack()

    stack.push("ACIL")
    stack.push("K1")
    stack.push("K2")

    assert stack.pop() == "K2"
    assert stack.pop() == "K1"
    assert stack.pop() == "ACIL"


def test_stack_empty():
    # Yeni oluşturulan yığının boş olduğunu kontrol eder.
    assert Stack().is_empty() is True


def test_stack_to_list():
    # Yığındaki elemanların doğru sırada listelendiğini kontrol eder.
    stack = Stack()

    stack.push("K1")
    stack.push("K2")

    assert stack.to_list() == ["K1", "K2"]


def test_stack_peek_does_not_remove_item():
    # Peek metodunun elemanı çıkarmadan gösterdiğini kontrol eder.
    stack = Stack()
    stack.push("K1")

    assert stack.peek() == "K1"
    assert stack.to_list() == ["K1"]


def test_stack_pop_empty():
    # Boş yığından eleman çıkarıldığında hata oluştuğunu kontrol eder.
    with pytest.raises(IndexError, match="Yığın boş"):
        Stack().pop()


# DFS testleri

def test_dfs_finds_path():
    # DFS'nin başlangıçtan hedefe ulaşan bir yol bulduğunu kontrol eder.
    result = dfs(graph, "ACIL", "LAB")

    assert result["found"] is True
    assert result["path"][0] == "ACIL"
    assert result["path"][-1] == "LAB"
    assert result["total_cost"] > 0
    assert_valid_path(graph, result["path"])


def test_dfs_start_equals_goal():
    # Başlangıç ve hedef aynı olduğunda DFS'nin hemen bitmesini kontrol eder.
    result = dfs(graph, "ACIL", "ACIL")

    assert result["found"] is True
    assert result["path"] == ["ACIL"]
    assert result["total_cost"] == 0
    assert result["expanded_nodes"] == 0


def test_dfs_unreachable_goal():
    # Hedefe ulaşılamadığında DFS'nin yol bulamadığını kontrol eder.
    blocked_graph = create_scenario(
        blocked_edges=[("K5", "LAB")]
    )

    result = dfs(blocked_graph, "ACIL", "LAB")

    assert result["found"] is False
    assert result["path"] == []
    assert result["total_cost"] is None


def test_dfs_invalid_start():
    # Geçersiz başlangıç düğümünde hata oluştuğunu kontrol eder.
    with pytest.raises(ValueError, match="Başlangıç"):
        dfs(graph, "OLMAYAN_DUGUM", "LAB")


def test_dfs_invalid_goal():
    # Geçersiz hedef düğümünde hata oluştuğunu kontrol eder.
    with pytest.raises(ValueError, match="Hedef"):
        dfs(graph, "ACIL", "OLMAYAN_DUGUM")


def test_dfs_does_not_modify_graph():
    # DFS çalışırken grafın değiştirilmediğini kontrol eder.
    original_graph = copy_graph(graph)

    dfs(graph, "ACIL", "LAB")

    assert graph == original_graph


def test_dfs_tracks_open_closed_and_expanded_nodes():
    # DFS'nin OPEN, CLOSED ve genişletilen düğümlerini kontrol eder.
    result = dfs(graph, "ACIL", "LAB")

    assert result["closed_list"][0] == "ACIL"
    assert result["closed_list"][-1] == "LAB"
    assert result["expanded_nodes"] == len(result["closed_list"]) - 1
    assert isinstance(result["open_list"], list)
    assert all(node in graph for node in result["open_list"])


def test_dfs_result_contains_common_metrics():
    # DFS sonuçlarında performans ölçütlerinin bulunduğunu kontrol eder.
    result = dfs(graph, "ACIL", "LAB")

    assert result["algorithm"] == "DFS"
    assert isinstance(result["execution_time"], float)
    assert result["execution_time"] >= 0
    assert isinstance(result["expanded_nodes"], int)


# PriorityQueue testleri

def test_priority_queue_order():
    # Öncelik kuyruğunun maliyet sırasına göre çalıştığını kontrol eder.
    queue = PriorityQueue()

    queue.enqueue("K1", 30)
    queue.enqueue("K2", 10)
    queue.enqueue("K3", 20)

    assert queue.dequeue() == (10, "K2")
    assert queue.dequeue() == (20, "K3")
    assert queue.dequeue() == (30, "K1")


def test_priority_queue_preserves_insertion_order_for_equal_priorities():
    # Eşit öncelikli elemanların eklenme sırasını koruduğunu kontrol eder.
    queue = PriorityQueue()

    queue.enqueue("K1", 10)
    queue.enqueue("K2", 10)
    queue.enqueue("K3", 10)

    assert queue.dequeue() == (10, "K1")
    assert queue.dequeue() == (10, "K2")
    assert queue.dequeue() == (10, "K3")


def test_priority_queue_remove_pending_item():
    # Öncelik kuyruğundan bekleyen elemanın kaldırılabildiğini kontrol eder.
    queue = PriorityQueue()

    queue.enqueue("K1", 30)
    queue.enqueue("K2", 20)

    assert queue.remove("K1") is True
    assert queue.to_list() == ["K2"]
    assert queue.remove("OLMAYAN") is False


def test_priority_queue_empty():
    # Yeni oluşturulan öncelik kuyruğunun boş olduğunu kontrol eder.
    assert PriorityQueue().is_empty() is True


def test_priority_queue_dequeue_empty():
    # Boş öncelik kuyruğundan eleman çıkarıldığında hata oluştuğunu kontrol eder.
    with pytest.raises(IndexError, match="Öncelik kuyruğu boş"):
        PriorityQueue().dequeue()


# UCS testleri

def test_ucs_finds_lowest_cost_path():
    # UCS'nin toplam maliyeti en düşük olan yolu bulduğunu kontrol eder.
    result = ucs(graph, "ACIL", "LAB")

    assert result["found"] is True
    assert result["path"] == [
        "ACIL", "K1", "K3", "K4", "K5", "LAB"
    ]
    assert result["total_cost"] == 60
    assert_valid_path(graph, result["path"])


def test_ucs_finds_alternative_route_when_corridor_is_blocked():
    # Bir bağlantı kapatıldığında UCS'nin alternatif yol bulduğunu kontrol eder.
    blocked_graph = create_scenario(
        blocked_edges=[("K3", "K4")]
    )

    result = ucs(blocked_graph, "ACIL", "LAB")

    assert result["found"] is True
    assert result["path"] == [
        "ACIL", "K1", "K2", "K5", "LAB"
    ]
    assert result["total_cost"] == 70


def test_ucs_start_equals_goal():
    # Başlangıç ve hedef aynı olduğunda UCS'nin hemen bitmesini kontrol eder.
    result = ucs(graph, "ACIL", "ACIL")

    assert result["found"] is True
    assert result["path"] == ["ACIL"]
    assert result["total_cost"] == 0
    assert result["expanded_nodes"] == 0


def test_ucs_unreachable_goal():
    # Hedefe ulaşılamadığında UCS'nin yol bulamadığını kontrol eder.
    blocked_graph = create_scenario(
        blocked_edges=[("K5", "LAB")]
    )

    result = ucs(blocked_graph, "ACIL", "LAB")

    assert result["found"] is False
    assert result["path"] == []
    assert result["total_cost"] is None


def test_ucs_invalid_start():
    # Geçersiz başlangıç düğümünde hata oluştuğunu kontrol eder.
    with pytest.raises(ValueError, match="Başlangıç"):
        ucs(graph, "OLMAYAN_DUGUM", "LAB")


def test_ucs_invalid_goal():
    # Geçersiz hedef düğümünde hata oluştuğunu kontrol eder.
    with pytest.raises(ValueError, match="Hedef"):
        ucs(graph, "ACIL", "OLMAYAN_DUGUM")


def test_ucs_does_not_modify_graph():
    # UCS çalışırken grafın değiştirilmediğini kontrol eder.
    original_graph = copy_graph(graph)

    ucs(graph, "ACIL", "LAB")

    assert graph == original_graph


def test_ucs_open_list_has_no_duplicates_or_closed_nodes():
    # UCS'nin OPEN ve CLOSED listelerinin tutarlılığını kontrol eder.
    result = ucs(graph, "ACIL", "LAB")

    assert len(result["open_list"]) == len(set(result["open_list"]))
    assert set(result["open_list"]).isdisjoint(result["closed_list"])


def test_ucs_rejects_non_positive_edge_costs():
    # UCS'nin pozitif olmayan kenar maliyetlerini reddettiğini kontrol eder.
    negative_graph = {
        "A": {"B": -1},
        "B": {"A": -1},
    }

    zero_graph = {
        "A": {"B": 0},
        "B": {"A": 0},
    }

    with pytest.raises(ValueError, match="pozitif"):
        ucs(negative_graph, "A", "B")

    with pytest.raises(ValueError, match="pozitif"):
        ucs(zero_graph, "A", "B")


def test_ucs_rejects_unknown_neighbor():
    # Graf içinde tanımlanmayan komşunun reddedildiğini kontrol eder.
    invalid_graph = {
        "A": {"B": 5}
    }

    with pytest.raises(ValueError, match="tanımsız komşu"):
        ucs(invalid_graph, "A", "A")


def test_ucs_result_contains_common_metrics():
    # UCS sonuçlarında performans ölçütlerinin bulunduğunu kontrol eder.
    result = ucs(graph, "ACIL", "LAB")

    assert result["algorithm"] == "UCS"
    assert isinstance(result["execution_time"], float)
    assert result["execution_time"] >= 0
    assert isinstance(result["expanded_nodes"], int)
    assert result["expanded_nodes"] >= 0
    assert isinstance(result["open_list"], list)
    assert isinstance(result["closed_list"], list)