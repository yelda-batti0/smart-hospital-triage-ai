"""
Hastane Grafı ve Koridor Kapatma Modeli Testleri (Rol 2)
"""

import os
import sys
import unittest

# Proje ana dizinini Python arama yoluna ekle
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.search.hospital_graph import nodes, graph, start, goal, create_scenario


class TestHospitalGraph(unittest.TestCase):
    """Hastane grafı ve create_scenario fonksiyonu için test senaryoları."""

    def test_nodes_and_edges_validity(self):
        """Bütün komşular geçerli düğümler; maliyetler pozitif ve ters bağlantılar eşit."""
        # Başlangıç ve hedef düğümlerinin varlığı
        self.assertIn(start, nodes)
        self.assertIn(goal, nodes)
        self.assertEqual(start, "ACIL")
        self.assertEqual(goal, "LAB")

        # Düğümlerin alanları ve koordinat tipleri
        for node_id, data in nodes.items():
            self.assertIn("name", data)
            self.assertIn("x", data)
            self.assertIn("y", data)
            self.assertIn("floor", data)
            self.assertEqual(data["floor"], 0)
            self.assertIsInstance(data["x"], (int, float))
            self.assertIsInstance(data["y"], (int, float))

        # Grafın geçerliliği, pozitif maliyetler ve simetri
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

    def test_scenario_copy_does_not_affect_main_graph(self):
        """Senaryo kopyasının değiştirilmesi ana grafı etkilemiyor."""
        scenario_graph = create_scenario()

        # Orijinal graf ile kopya eşit olmalı ancak farklı bellek adreslerinde bulunmalı
        self.assertEqual(scenario_graph, graph)
        self.assertIsNot(scenario_graph, graph)

        # Kopyada yapılan değişiklik ana grafı değiştirmemeli
        scenario_graph["ACIL"]["K1"] = 999
        scenario_graph["YENI_DUGUM"] = {"K1": 50}

        self.assertEqual(graph["ACIL"]["K1"], 10)
        self.assertNotIn("YENI_DUGUM", graph)

        # create_scenario içinde kapalı koridor verilse bile ana graf bozulmamalı
        _ = create_scenario([("K3", "K4")])
        self.assertIn("K4", graph["K3"])
        self.assertIn("K3", graph["K4"])

    def test_blocked_edge_removes_both_directions(self):
        """Koridor kapatılınca iki yön de kaldırılıyor."""
        # K3 - K4 koridorunu kapat
        scenario_graph = create_scenario([("K3", "K4")])

        # İki yönlü silindiğini doğrula
        self.assertNotIn("K4", scenario_graph["K3"])
        self.assertNotIn("K3", scenario_graph["K4"])

        # Diğer komşulukların zarar görmediğini doğrula
        self.assertIn("K1", scenario_graph["K3"])
        self.assertEqual(scenario_graph["K3"]["K1"], 10)
        self.assertIn("K5", scenario_graph["K4"])
        self.assertEqual(scenario_graph["K4"]["K5"], 20)

    def test_node_preserved_when_all_connections_removed(self):
        """LAB bağlantısı kapatılsa bile LAB düğümü korunuyor."""
        # LAB sadece K5'e bağlıdır; K5-LAB bağlantısını kapat
        scenario_graph = create_scenario([("K5", "LAB")])

        # Düğüm anahtarı korunmalı, komşuluğu boş sözlük olmalı
        self.assertIn("LAB", scenario_graph)
        self.assertEqual(scenario_graph["LAB"], {})
        self.assertNotIn("LAB", scenario_graph["K5"])

    def test_invalid_edge_raises_value_error(self):
        """Geçersiz bağlantı girdisi ValueError üretiyor."""
        # 1. Graf içinde olmayan düğüm verilirse
        with self.assertRaises(ValueError):
            create_scenario([("OLMAYAN_DUGUM", "K1")])

        with self.assertRaises(ValueError):
            create_scenario([("ACIL", "GECERSIZ")])

        # 2. Düğümler geçerli ama aralarında doğrudan bağlantı yoksa
        with self.assertRaises(ValueError):
            create_scenario([("ACIL", "LAB")])

        with self.assertRaises(ValueError):
            create_scenario([("DEPO", "LAB")])

        # 3. Hatalı tuple/liste formatı verilirse
        with self.assertRaises(ValueError):
            create_scenario(["K1"])

        with self.assertRaises(ValueError):
            create_scenario([("K1", "K2", 10)])

        # 4. Hash edilemeyen veya str olmayan düğüm kimlikleri (ör. liste, sözlük, int)
        with self.assertRaises(ValueError):
            create_scenario([(["K1"], "K2")])

        with self.assertRaises(ValueError):
            create_scenario([("ACIL", ["K1"])])

        with self.assertRaises(ValueError):
            create_scenario([({"id": "K1"}, "K2")])

        with self.assertRaises(ValueError):
            create_scenario([(1, 2)])


if __name__ == "__main__":
    unittest.main()
