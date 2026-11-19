"""
Hastane Grafı ve Koridor Kapatma Modeli Testleri (Rol 2)

Kapsam:
    - Graf geçerliliği (düğümler, kenarlar, simetri, pozitif maliyetler)
    - Sezgisel uyum: her kenarda t(u,v) >= Manhattan(u,v) / v_max
    - h(goal) = 0 ve farklı hedefler için sezgisel tutarlılık
    - Yeni düğümlerin ACIL'den erişilebilirliği
    - Ana grafın korunması ve bağımsız senaryo kopyaları
    - Mevcut üç LAB senaryosunun korunması
    - Yeni AMELIYATHANE ve YOGUN_BAKIM rota örnekleri
    - Geçersiz girdi işleme
"""

import os
import sys
import unittest

# Proje ana dizinini Python arama yoluna ekle
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.search.hospital_graph import nodes, graph, start, goal, create_scenario


# ---------------------------------------------------------------------------
# Küçük test yardımcısı: BFS/UCS olmadan basit rota maliyet hesabı.
# Verilen düğüm dizisini izler; bağlantı yoksa AssertionError verir.
# Üretim arama algoritması içermez; yalnızca bağlantıları doğrular.
# ---------------------------------------------------------------------------
def _route_cost(g, path):
    """path listesindeki düğüm sırasını izleyerek toplam maliyeti döndürür."""
    cost = 0
    for i in range(len(path) - 1):
        u, v = path[i], path[i + 1]
        assert v in g[u], f"Rota geçersiz: {u} -> {v} bağlantısı yok"
        cost += g[u][v]
    return cost


V_MAX = 1  # m/s — SENARYO_VE_VARSAYIMLAR.md §7 ile tutarlı


class TestHospitalGraph(unittest.TestCase):
    """Hastane grafı ve create_scenario fonksiyonu için test senaryoları."""

    # ------------------------------------------------------------------
    # 1. DÜĞÜM VE KENAR GEÇERLİLİĞİ
    # ------------------------------------------------------------------
    def test_nodes_and_edges_validity(self):
        """Bütün komşular geçerli düğümler; maliyetler pozitif ve ters bağlantılar eşit."""
        # Başlangıç ve hedef düğümlerinin varlığı (örnek varsayılanlar)
        self.assertIn(start, nodes)
        self.assertIn(goal, nodes)
        self.assertEqual(start, "ACIL")
        self.assertEqual(goal, "LAB")

        # Yeni düğümlerin nodes içinde bulunması
        self.assertIn("AMELIYATHANE", nodes)
        self.assertIn("YOGUN_BAKIM", nodes)

        # Düğümlerin alanları ve koordinat tipleri
        for node_id, data in nodes.items():
            self.assertIn("name", data)
            self.assertIn("x", data)
            self.assertIn("y", data)
            self.assertIn("floor", data)
            self.assertEqual(data["floor"], 0, f"{node_id}: floor = 0 olmalıdır.")
            self.assertIsInstance(data["x"], (int, float))
            self.assertIsInstance(data["y"], (int, float))

        # Graf geçerliliği, pozitif maliyetler ve simetri
        for u, neighbors in graph.items():
            self.assertIn(u, nodes, f"Graf anahtarı '{u}' nodes içinde tanımlı olmalıdır.")
            for v, cost in neighbors.items():
                self.assertIn(v, nodes, f"Komşu '{v}' nodes içinde geçerli bir düğüm olmalıdır.")
                self.assertGreater(cost, 0, f"Bağlantı maliyeti pozitif olmalıdır: {u} -> {v} = {cost}")
                # Ters bağlantı kontrolü (simetri)
                self.assertIn(u, graph[v], f"Ters bağlantı eksik: {v} -> {u}")
                self.assertEqual(
                    cost,
                    graph[v][u],
                    f"Ters bağlantı maliyetleri eşit olmalıdır: {u}->{v} ({cost}) != {v}->{u} ({graph[v][u]})"
                )

    # ------------------------------------------------------------------
    # 2. SEZGİSEL UYUM: t(u,v) >= Manhattan(u,v) / v_max
    # ------------------------------------------------------------------
    def test_heuristic_admissibility_all_edges(self):
        """Her kenarda geçiş süresi Manhattan mesafesi / v_max değerinden küçük olamaz."""
        for u, neighbors in graph.items():
            xu, yu = nodes[u]["x"], nodes[u]["y"]
            for v, cost in neighbors.items():
                xv, yv = nodes[v]["x"], nodes[v]["y"]
                manhattan = abs(xu - xv) + abs(yu - yv)
                min_sure = manhattan / V_MAX
                self.assertGreaterEqual(
                    cost, min_sure,
                    f"Sezgisel uyum ihlali: {u}->{v}: t={cost}s < Manhattan/v_max={min_sure}s"
                )

    def test_heuristic_goal_zero_for_multiple_goals(self):
        """Farklı hedefler için h(goal) = 0 olur (koordinat eşitliği)."""
        for goal_node in ["LAB", "AMELIYATHANE", "YOGUN_BAKIM", "ACIL", "K1"]:
            xg = nodes[goal_node]["x"]
            yg = nodes[goal_node]["y"]
            h_goal = (abs(xg - xg) + abs(yg - yg)) / V_MAX
            self.assertEqual(h_goal, 0.0, f"h({goal_node}) = 0 olmalıdır.")

    def test_heuristic_consistency_all_edges(self):
        """Her kenarda sezgisel tutarlılık: h(u) <= cost(u,v) + h(v) (hedef = LAB için)."""
        x_goal = nodes["LAB"]["x"]
        y_goal = nodes["LAB"]["y"]
        for u, neighbors in graph.items():
            xu, yu = nodes[u]["x"], nodes[u]["y"]
            h_u = (abs(xu - x_goal) + abs(yu - y_goal)) / V_MAX
            for v, cost in neighbors.items():
                xv, yv = nodes[v]["x"], nodes[v]["y"]
                h_v = (abs(xv - x_goal) + abs(yv - y_goal)) / V_MAX
                self.assertLessEqual(
                    h_u, cost + h_v,
                    f"Sezgisel tutarlılık ihlali: h({u})={h_u} > cost({u},{v})={cost} + h({v})={h_v}"
                )

    # ------------------------------------------------------------------
    # 3. ACIL'DEN ERİŞİLEBİLİRLİK (yeni düğümler)
    # ------------------------------------------------------------------
    def test_new_nodes_reachable_from_acil(self):
        """AMELIYATHANE ve YOGUN_BAKIM, ACIL'den en az bir geçerli rota ile erişilebilir."""
        # Manuel rota izleme ile doğrula (üretim arama algoritması kullanılmaz)
        g = create_scenario()  # kapalı bağlantı yok

        # ACIL → K1 → K3 → K4 → AMELIYATHANE
        rota_ameliyat = ["ACIL", "K1", "K3", "K4", "AMELIYATHANE"]
        cost = _route_cost(g, rota_ameliyat)
        self.assertEqual(cost, 10 + 10 + 10 + 10,
                         f"AMELIYATHANE rotası beklenen 40 s, hesaplanan: {cost} s")

        # ACIL → K1 → K3 → YOGUN_BAKIM
        rota_yb = ["ACIL", "K1", "K3", "YOGUN_BAKIM"]
        cost_yb = _route_cost(g, rota_yb)
        self.assertEqual(cost_yb, 10 + 10 + 10,
                         f"YOGUN_BAKIM rotası beklenen 30 s, hesaplanan: {cost_yb} s")

    # ------------------------------------------------------------------
    # 4. MEVCUT ÜÇ LAB SENARYOSUNUN KORUNMASI
    # ------------------------------------------------------------------
    def test_lab_scenario_normal(self):
        """Normal senaryo: ACIL→K1→K3→K4→K5→LAB = 60 s."""
        g = create_scenario()
        path = ["ACIL", "K1", "K3", "K4", "K5", "LAB"]
        self.assertEqual(_route_cost(g, path), 60)

    def test_lab_scenario_k3_k4_blocked(self):
        """K3–K4 kapalı: ACIL→K1→K2→K5→LAB = 70 s."""
        g = create_scenario([("K3", "K4")])
        path = ["ACIL", "K1", "K2", "K5", "LAB"]
        self.assertEqual(_route_cost(g, path), 70)
        # K3-K4 gerçekten kapalı
        self.assertNotIn("K4", g["K3"])
        self.assertNotIn("K3", g["K4"])

    def test_lab_scenario_k5_lab_blocked(self):
        """K5–LAB kapalı: LAB erişilemez (komşuluğu boş)."""
        g = create_scenario([("K5", "LAB")])
        self.assertNotIn("LAB", g["K5"])
        self.assertEqual(g["LAB"], {})

    # ------------------------------------------------------------------
    # 5. SENARYO KOPYASI ANA GRAFI ETKİLEMEZ
    # ------------------------------------------------------------------
    def test_scenario_copy_does_not_affect_main_graph(self):
        """Senaryo kopyasının değiştirilmesi ana grafı etkilemiyor."""
        scenario_graph = create_scenario()

        self.assertEqual(scenario_graph, graph)
        self.assertIsNot(scenario_graph, graph)

        # Kopyada değişiklik ana grafı bozmamalı
        scenario_graph["ACIL"]["K1"] = 999
        scenario_graph["YENI_DUGUM"] = {"K1": 50}

        self.assertEqual(graph["ACIL"]["K1"], 10)
        self.assertNotIn("YENI_DUGUM", graph)

        # Koridor kapatma ana grafı bozmamalı
        _ = create_scenario([("K3", "K4")])
        self.assertIn("K4", graph["K3"])
        self.assertIn("K3", graph["K4"])

    def test_blocked_edge_removes_both_directions(self):
        """Koridor kapatılınca iki yön de kaldırılıyor."""
        scenario_graph = create_scenario([("K3", "K4")])
        self.assertNotIn("K4", scenario_graph["K3"])
        self.assertNotIn("K3", scenario_graph["K4"])
        # Diğer komşuluklar zarar görmemiş
        self.assertIn("K1", scenario_graph["K3"])
        self.assertEqual(scenario_graph["K3"]["K1"], 10)
        self.assertIn("K5", scenario_graph["K4"])
        self.assertEqual(scenario_graph["K4"]["K5"], 20)

    def test_node_preserved_when_all_connections_removed(self):
        """LAB bağlantısı kapatılsa bile LAB düğümü korunuyor."""
        scenario_graph = create_scenario([("K5", "LAB")])
        self.assertIn("LAB", scenario_graph)
        self.assertEqual(scenario_graph["LAB"], {})
        self.assertNotIn("LAB", scenario_graph["K5"])

    # ------------------------------------------------------------------
    # 6. GEÇERSİZ GİRDİLER
    # ------------------------------------------------------------------
    def test_invalid_edge_raises_value_error(self):
        """Geçersiz bağlantı girdisi ValueError üretiyor."""
        # Graf içinde olmayan düğüm
        with self.assertRaises(ValueError):
            create_scenario([("OLMAYAN_DUGUM", "K1")])
        with self.assertRaises(ValueError):
            create_scenario([("ACIL", "GECERSIZ")])

        # Düğümler geçerli ama doğrudan bağlantı yok
        with self.assertRaises(ValueError):
            create_scenario([("ACIL", "LAB")])
        with self.assertRaises(ValueError):
            create_scenario([("DEPO", "LAB")])
        # Yeni düğümler arasında doğrudan bağlantı yok
        with self.assertRaises(ValueError):
            create_scenario([("AMELIYATHANE", "YOGUN_BAKIM")])

        # Hatalı tuple/liste formatı
        with self.assertRaises(ValueError):
            create_scenario(["K1"])
        with self.assertRaises(ValueError):
            create_scenario([("K1", "K2", 10)])

        # str olmayan düğüm kimlikleri
        with self.assertRaises(ValueError):
            create_scenario([([" K1"], "K2")])
        with self.assertRaises(ValueError):
            create_scenario([("ACIL", ["K1"])])
        with self.assertRaises(ValueError):
            create_scenario([({" id": "K1"}, "K2")])
        with self.assertRaises(ValueError):
            create_scenario([(1, 2)])

    # ------------------------------------------------------------------
    # 7. GRAF BOYUTU
    # ------------------------------------------------------------------
    def test_graph_size(self):
        """Graf 10 düğüm, 12 yönsüz kenar (24 komşuluk kaydı) içermeli."""
        self.assertEqual(len(nodes), 10)
        total_records = sum(len(v) for v in graph.values())
        self.assertEqual(total_records, 24)   # 12 kenar x 2 yön
        undirected = total_records // 2
        self.assertEqual(undirected, 12)


if __name__ == "__main__":
    unittest.main()
