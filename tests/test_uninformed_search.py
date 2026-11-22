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


# YARDIMCI TEST FONKSİYONLARI


def copy_graph(source):
    """Grafın düğüm ve komşuluk sözlüklerinden bağımsız kopya oluşturur."""
    return {
        node: neighbors.copy()
        for node, neighbors in source.items()
    }


def assert_valid_path(test_graph, path):
    """Yoldaki her ardışık düğüm çiftinin graf üzerinde bağlı olduğunu doğrular."""
    assert path

    for current, neighbor in zip(path, path[1:]):
        assert neighbor in test_graph[current]



# BFS TESTLERİ


def test_bfs_finds_shortest_path():
    """BFS'nin en az bağlantı içeren yolu bulduğunu kontrol eder."""

    result = bfs(graph, "ACIL", "LAB")

    assert result["found"] is True
    assert result["path"] == [
        "ACIL", "K1", "K5", "LAB"
    ]
    assert result["total_cost"] == 85

    assert_valid_path(graph, result["path"])


def test_bfs_start_equals_goal():
    result = bfs(graph, "ACIL", "ACIL")

    assert result["found"] is True
    assert result["path"] == ["ACIL"]
    assert result["total_cost"] == 0
    assert result["expanded_nodes"] == 0


def test_bfs_unreachable_goal():
    blocked_graph = create_scenario(
        blocked_edges=[("K5", "LAB")]
    )

    result = bfs(blocked_graph, "ACIL", "LAB")

    assert result["found"] is False
    assert result["path"] == []
    assert result["total_cost"] is None


def test_bfs_invalid_start():
    with pytest.raises(ValueError, match="Başlangıç"):
        bfs(graph, "OLMAYAN_DUGUM", "LAB")


def test_bfs_invalid_goal():
    with pytest.raises(ValueError, match="Hedef"):
        bfs(graph, "ACIL", "OLMAYAN_DUGUM")


def test_bfs_does_not_modify_graph():
    original_graph = copy_graph(graph)

    bfs(graph, "ACIL", "LAB")

    assert graph == original_graph


def test_bfs_tracks_open_closed_and_expanded_nodes():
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


def test_bfs_result_contains_common_metrics():
    result = bfs(graph, "ACIL", "LAB")

    assert result["algorithm"] == "BFS"

    assert isinstance(result["execution_time"], float)
    assert result["execution_time"] >= 0

    assert isinstance(result["expanded_nodes"], int)
    assert result["expanded_nodes"] >= 0

    assert isinstance(result["open_list"], list)
    assert isinstance(result["closed_list"], list)



# QUEUE TESTLERİ


def test_queue_fifo():
    """İlk eklenen elemanın ilk çıkarıldığını kontrol eder."""

    queue = Queue()

    queue.enqueue("ACIL")
    queue.enqueue("K1")

    assert queue.dequeue() == "ACIL"
    assert queue.dequeue() == "K1"


def test_queue_empty():
    assert Queue().is_empty() is True


def test_queue_to_list_contains_only_waiting_items():
    queue = Queue()

    queue.enqueue("K1")
    queue.enqueue("K2")

    queue.dequeue()

    assert queue.to_list() == ["K2"]


def test_queue_dequeue_empty():
    with pytest.raises(IndexError, match="Kuyruk boş"):
        Queue().dequeue()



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
    assert Stack().is_empty() is True


def test_stack_to_list():
    stack = Stack()

    stack.push("K1")
    stack.push("K2")

    assert stack.to_list() == ["K1", "K2"]


def test_stack_peek_does_not_remove_item():
    stack = Stack()

    stack.push("K1")

    assert stack.peek() == "K1"
    assert stack.to_list() == ["K1"]


def test_stack_pop_empty():
    with pytest.raises(IndexError, match="Yığın boş"):
        Stack().pop()


def test_stack_peek_empty():
    with pytest.raises(IndexError, match="Yığın boş"):
        Stack().peek()



# DFS TESTLERİ


def test_dfs_finds_path():
    """DFS'nin başlangıçtan hedefe ulaşan geçerli bir yol bulduğunu kontrol eder."""

    result = dfs(graph, "ACIL", "LAB")

    assert result["found"] is True
    assert result["path"][0] == "ACIL"
    assert result["path"][-1] == "LAB"
    assert result["total_cost"] > 0

    assert_valid_path(graph, result["path"])


def test_dfs_start_equals_goal():
    result = dfs(graph, "ACIL", "ACIL")

    assert result["found"] is True
    assert result["path"] == ["ACIL"]
    assert result["total_cost"] == 0
    assert result["expanded_nodes"] == 0


def test_dfs_unreachable_goal():
    blocked_graph = create_scenario(
        blocked_edges=[("K5", "LAB")]
    )

    result = dfs(blocked_graph, "ACIL", "LAB")

    assert result["found"] is False
    assert result["path"] == []
    assert result["total_cost"] is None


def test_dfs_invalid_start():
    with pytest.raises(ValueError, match="Başlangıç"):
        dfs(graph, "OLMAYAN_DUGUM", "LAB")


def test_dfs_invalid_goal():
    with pytest.raises(ValueError, match="Hedef"):
        dfs(graph, "ACIL", "OLMAYAN_DUGUM")


def test_dfs_does_not_modify_graph():
    original_graph = copy_graph(graph)

    dfs(graph, "ACIL", "LAB")

    assert graph == original_graph


def test_dfs_uses_depth_first_order_with_cross_edges():
    """Çapraz kenarın, derinlemesine ilerlemeyi engellemediğini doğrular."""

    small_graph = {
        "A": {"B": 1, "C": 1},
        "B": {"A": 1, "C": 1, "D": 1},
        "C": {"A": 1, "B": 1},
        "D": {"B": 1},
    }

    result = dfs(small_graph, "A", "C")

    # Alfabetik sıralı komşularla DFS önce B'ye iner
    # ve C'ye B üzerinden ulaşır.
    assert result["closed_list"] == ["A", "B", "C"]
    assert result["path"] == ["A", "B", "C"]


def test_dfs_handles_cycles_without_revisiting_nodes():
    cyclic_graph = {
        "A": {"B": 1, "C": 1},
        "B": {"A": 1, "C": 1},
        "C": {"A": 1, "B": 1, "D": 1},
        "D": {"C": 1},
    }

    result = dfs(cyclic_graph, "A", "D")

    assert result["found"] is True

    assert len(result["closed_list"]) == len(
        set(result["closed_list"])
    )

    assert_valid_path(cyclic_graph, result["path"])


def test_dfs_tracks_open_closed_and_expanded_nodes():
    result = dfs(graph, "ACIL", "LAB")

    assert result["closed_list"][0] == "ACIL"
    assert result["closed_list"][-1] == "LAB"

    assert result["expanded_nodes"] == (
        len(result["closed_list"]) - 1
    )

    assert isinstance(result["open_list"], list)

    assert all(
        node in graph
        for node in result["open_list"]
    )


def test_dfs_result_contains_common_metrics():
    result = dfs(graph, "ACIL", "LAB")

    assert result["algorithm"] == "DFS"

    assert isinstance(result["execution_time"], float)
    assert result["execution_time"] >= 0

    assert isinstance(result["expanded_nodes"], int)


# PRIORITY QUEUE TESTLERİ


def test_priority_queue_order():
    """Öncelik kuyruğunun maliyet sırasına göre çalıştığını kontrol eder."""

    queue = PriorityQueue()

    queue.enqueue("K1", 30)
    queue.enqueue("K2", 10)
    queue.enqueue("K3", 20)

    assert queue.dequeue() == (10, "K2")
    assert queue.dequeue() == (20, "K3")
    assert queue.dequeue() == (30, "K1")


def test_priority_queue_preserves_insertion_order_for_equal_priorities():
    queue = PriorityQueue()

    queue.enqueue("K1", 10)
    queue.enqueue("K2", 10)
    queue.enqueue("K3", 10)

    assert queue.dequeue() == (10, "K1")
    assert queue.dequeue() == (10, "K2")
    assert queue.dequeue() == (10, "K3")


def test_priority_queue_remove_pending_item():
    queue = PriorityQueue()

    queue.enqueue("K1", 30)
    queue.enqueue("K2", 20)

    assert queue.remove("K1") is True
    assert queue.to_list() == ["K2"]

    assert queue.remove("OLMAYAN") is False


def test_priority_queue_empty():
    assert PriorityQueue().is_empty() is True


def test_priority_queue_dequeue_empty():
    with pytest.raises(IndexError, match="Öncelik kuyruğu boş"):
        PriorityQueue().dequeue()



# UCS TESTLERİ


def test_ucs_finds_lowest_cost_path():
    """UCS'nin toplam maliyeti en düşük olan yolu bulduğunu kontrol eder."""

    result = ucs(graph, "ACIL", "LAB")

    assert result["found"] is True

    assert result["path"] == [
        "ACIL",
        "K1",
        "K3",
        "K4",
        "K5",
        "LAB",
    ]

    assert result["total_cost"] == 60

    assert_valid_path(graph, result["path"])


def test_ucs_finds_alternative_route_when_corridor_is_blocked():
    blocked_graph = create_scenario(
        blocked_edges=[("K3", "K4")]
    )

    result = ucs(blocked_graph, "ACIL", "LAB")

    assert result["found"] is True

    assert result["path"] == [
        "ACIL",
        "K1",
        "K2",
        "K5",
        "LAB",
    ]

    assert result["total_cost"] == 70


def test_ucs_start_equals_goal():
    result = ucs(graph, "ACIL", "ACIL")

    assert result["found"] is True
    assert result["path"] == ["ACIL"]
    assert result["total_cost"] == 0
    assert result["expanded_nodes"] == 0


def test_ucs_unreachable_goal():
    blocked_graph = create_scenario(
        blocked_edges=[("K5", "LAB")]
    )

    result = ucs(blocked_graph, "ACIL", "LAB")

    assert result["found"] is False
    assert result["path"] == []
    assert result["total_cost"] is None


def test_ucs_invalid_start():
    with pytest.raises(ValueError, match="Başlangıç"):
        ucs(graph, "OLMAYAN_DUGUM", "LAB")


def test_ucs_invalid_goal():
    with pytest.raises(ValueError, match="Hedef"):
        ucs(graph, "ACIL", "OLMAYAN_DUGUM")


def test_ucs_does_not_modify_graph():
    original_graph = copy_graph(graph)

    ucs(graph, "ACIL", "LAB")

    assert graph == original_graph


def test_ucs_open_list_has_no_duplicates_or_closed_nodes():
    result = ucs(graph, "ACIL", "LAB")

    assert len(result["open_list"]) == len(
        set(result["open_list"])
    )

    assert set(result["open_list"]).isdisjoint(
        result["closed_list"]
    )


def test_ucs_rejects_non_positive_edge_costs():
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
    invalid_graph = {
        "A": {"B": 5}
    }

    with pytest.raises(ValueError, match="tanımsız komşu"):
        ucs(invalid_graph, "A", "A")


def test_ucs_result_contains_common_metrics():
    result = ucs(graph, "ACIL", "LAB")

    assert result["algorithm"] == "UCS"

    assert isinstance(result["execution_time"], float)
    assert result["execution_time"] >= 0

    assert isinstance(result["expanded_nodes"], int)
    assert result["expanded_nodes"] >= 0

    assert isinstance(result["open_list"], list)
    assert isinstance(result["closed_list"], list)