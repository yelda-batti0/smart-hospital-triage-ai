"""Rol 4 (Bilgili Arama Algoritmaları) birim testleri."""

import unittest

from src.search import hospital_graph
from src.search.uninformed_search import ucs
from src.search.informed_search import (
    manhattan_distance,
    sld_distance,
    calculate_heuristic,
    greedy_best_first,
    a_star,
    _build_path_and_cost,
)


class TestInformedSearch(unittest.TestCase):

    def test_heuristic_zero_at_goal(self):
        """Hedef düğümün kendisine olan sezgisel mesafesi 0 olmalıdır: h(hedef) = 0."""
        for node in hospital_graph.nodes:
            self.assertEqual(manhattan_distance(node, node), 0)
            self.assertEqual(sld_distance(node, node), 0)
            self.assertEqual(calculate_heuristic(node, node, "manhattan"), 0)
            self.assertEqual(calculate_heuristic(node, node, "sld"), 0)

    def test_both_heuristics_work(self):
        """Hem Manhattan hem SLD sezgisel fonksiyonları Greedy ve A* ile çalışmalıdır."""
        graf = hospital_graph.create_scenario()
        for metric in ("manhattan", "sld"):
            res_a_star = a_star(graf, "ACIL", "LAB", heuristic=metric)
            res_greedy = greedy_best_first(graf, "ACIL", "LAB", heuristic=metric)

            self.assertTrue(res_a_star["found"])
            self.assertTrue(res_greedy["found"])
            self.assertEqual(res_a_star["total_cost"], 60)

    def test_a_star_matches_ucs_optimal_cost(self):
        """A* algoritması farklı başlangıç-hedef çiftlerinde UCS ile aynı optimal maliyeti bulmalıdır."""
        graf = hospital_graph.create_scenario()
        pairs = [
            ("ACIL", "LAB"),
            ("ACIL", "AMELIYATHANE"),
            ("DEPO", "YOGUN_BAKIM"),
            ("LAB", "DEPO"),
        ]
        for start, goal in pairs:
            ucs_res = ucs(graf, start, goal)
            for metric in ("manhattan", "sld"):
                a_star_res = a_star(graf, start, goal, heuristic=metric)
                self.assertEqual(a_star_res["found"], ucs_res["found"])
                self.assertEqual(a_star_res["total_cost"], ucs_res["total_cost"])

    def test_greedy_can_be_suboptimal(self):
        """Greedy Best-First sadece h(n) değerine baktığı için optimal olmayan yol bulabilir."""
        graf = hospital_graph.create_scenario()
        greedy_res = greedy_best_first(graf, "ACIL", "LAB", heuristic="manhattan")
        a_star_res = a_star(graf, "ACIL", "LAB", heuristic="manhattan")

        self.assertTrue(greedy_res["found"])
        self.assertGreater(greedy_res["total_cost"], a_star_res["total_cost"])

    def test_invalid_node_raises_value_error(self):
        """Geçersiz başlangıç, hedef veya sezgisel adı verildiğinde ValueError fırlatılmalıdır."""
        graf = hospital_graph.create_scenario()

        with self.assertRaises(ValueError):
            a_star(graf, "OLMAYAN", "LAB")
        with self.assertRaises(ValueError):
            a_star(graf, "ACIL", "OLMAYAN")
        with self.assertRaises(ValueError):
            greedy_best_first(graf, "OLMAYAN", "LAB")
        with self.assertRaises(ValueError):
            greedy_best_first(graf, "ACIL", "OLMAYAN")
        with self.assertRaises(ValueError):
            a_star(graf, "ACIL", "LAB", heuristic="gecersiz_metrik")

    def test_blocked_corridor_scenario(self):
        """Kapalı koridor senaryosunda alternatif rota bulunmalı, yol tamamen kapalıysa found=False dönmelidir."""
        # K3-K4 kapatıldığında alternatif en kısa yol ACIL->K1->K2->K5->LAB (70 sn) olmalı
        graf_alt = hospital_graph.create_scenario(blocked_edges=[("K3", "K4")])
        a_star_alt = a_star(graf_alt, "ACIL", "LAB")
        ucs_alt = ucs(graf_alt, "ACIL", "LAB")

        self.assertTrue(a_star_alt["found"])
        self.assertEqual(a_star_alt["total_cost"], ucs_alt["total_cost"])
        self.assertEqual(a_star_alt["total_cost"], 70)

        # K5-LAB kapatıldığında LAB'a ulaşım kalmaz
        graf_kapali = hospital_graph.create_scenario(blocked_edges=[("K5", "LAB")])
        for algo in (a_star, greedy_best_first):
            res = algo(graf_kapali, "ACIL", "LAB")
            self.assertFalse(res["found"])
            self.assertEqual(res["path"], [])
            self.assertIsNone(res["total_cost"])

    def test_build_path_protection_against_cycle_and_broken_chain(self):
        """Ebeveyn zinciri bozuk veya döngülü ise sonsuz döngü yerine ValueError verilmelidir."""
        graf = hospital_graph.create_scenario()

        with self.assertRaises(ValueError):
            _build_path_and_cost(graf, {"K1": "K2", "K2": "K1"}, "ACIL", "K1")

        with self.assertRaises(ValueError):
            _build_path_and_cost(graf, {"LAB": "K5"}, "ACIL", "LAB")


if __name__ == "__main__":
    unittest.main()


    