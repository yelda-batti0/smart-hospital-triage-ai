"""
Hastane Navigasyon Grafı ve Ortam Modeli (Rol 2)

Bu modül, numune taşıma robotunun navigasyon alt modülü için ortak hastane
grafını, düğüm koordinatlarını ve koridor kapatma senaryosu üreticisini tanımlar.
docs/ARAYUZ_SOZLESMELERI.md (Bölüm 1) ve docs/SENARYO_VE_VARSAYIMLAR.md sözleşmelerine
uygun olarak hazırlanmıştır.

Ortak harita notu:
    Bu grafın ACIL→LAB varsayılan rotası numune taşıma robotuna ait örnek senaryodur.
    Arama algoritmaları grafı, başlangıcı ve hedefi parametre olarak alarak farklı
    rota isteklerini (ör. ACIL→AMELIYATHANE) de karşılayabilir. Arama fonksiyonlarının
    imzası: bfs/dfs/ucs(graph, start, goal) ve
    greedy_best_first/a_star(graph, start, goal, heuristic, nodes).
"""

# 1. Düğümler ve koordinat bilgileri (metre cinsinden x, y; kat = 0)
#    Koordinatlar ve süreler simülasyon tasarımı değerleridir.
nodes = {
    "ACIL":         {"name": "Acil servis numune teslim noktası",   "x":   0.0, "y":  0.0, "floor": 0},
    "K1":           {"name": "Acil çıkış kavşağı",                  "x":   0.0, "y": 10.0, "floor": 0},
    "K2":           {"name": "Kuzey koridor kavşağı",               "x": -10.0, "y": 10.0, "floor": 0},
    "K3":           {"name": "Orta koridor kavşağı",                "x":  10.0, "y": 10.0, "floor": 0},
    "K4":           {"name": "Güney koridor kavşağı",               "x":  10.0, "y": 20.0, "floor": 0},
    "K5":           {"name": "Laboratuvar yaklaşım kavşağı",        "x":   0.0, "y": 30.0, "floor": 0},
    "LAB":          {"name": "Laboratuvar numune kabul noktası",    "x":   0.0, "y": 40.0, "floor": 0},
    "DEPO":         {"name": "Malzeme deposu",                      "x": -20.0, "y": 10.0, "floor": 0},
    # Entegrasyon için eklenen düğümler (simülasyon konumları):
    "AMELIYATHANE": {"name": "Ameliyathane",                        "x":  20.0, "y": 20.0, "floor": 0},
    "YOGUN_BAKIM":  {"name": "Yoğun bakım ünitesi",                 "x":  20.0, "y": 10.0, "floor": 0},
}

# 2. Ortak graf komşuluk sözlüğü (graph[u] = {v: gecis_suresi_saniye})
#    Bütün bağlantılar çift yönlü (yönsüz) ve iki yönde eşit pozitif süre maliyetine sahiptir.
#    Sezgisel uyum: her kenarda t(u,v) >= (|x_u - x_v| + |y_u - y_v|) / v_max
#    burada v_max = 1 m/s. Bu koşul hem mevcut hem yeni bağlantılarda sağlanmıştır.
graph = {
    "ACIL":         {"K1": 10},
    "K1":           {"ACIL": 10, "K2": 15, "K3": 10, "K5": 65},
    "K2":           {"K1": 15, "K5": 35, "DEPO": 10},
    "K3":           {"K1": 10, "K4": 10, "YOGUN_BAKIM": 10},
    "K4":           {"K3": 10, "K5": 20, "AMELIYATHANE": 10, "YOGUN_BAKIM": 20},
    "K5":           {"K1": 65, "K2": 35, "K4": 20, "LAB": 10},
    "LAB":          {"K5": 10},
    "DEPO":         {"K2": 10},
    "AMELIYATHANE": {"K4": 10},
    "YOGUN_BAKIM":  {"K3": 10, "K4": 20},
}

# 3. Varsayılan başlangıç ve hedef düğümleri (numune taşıma örnek senaryosu)
#    Bu değerler yalnızca örnek varsayılanlardır. Arama çağrıları grafı, başlangıcı
#    ve hedefi parametre olarak almalıdır; örnek: search(graph, start, goal).
#    Haritadaki geçerli herhangi bir düğüm başlangıç veya hedef olabilir.
start = "ACIL"
goal = "LAB"


def create_scenario(blocked_edges=None):
    """
    Ana grafı değiştirmeden, kapalı bağlantıların çıkarıldığı bağımsız bir çalışma kopyası döndürür.

    Parametreler:
        blocked_edges (list[tuple[str, str]] | None): Kapatılacak bağlantı çiftleri,
            örneğin [("K3", "K4")]. None veya boş liste verilirse grafın tam kopyası döner.

    Döndürür:
        dict[str, dict[str, int]]: Her düğümün ve komşuluk sözlüğünün ayrı kopyalandığı yeni graf.

    Hatalar:
        ValueError: Geçersiz düğüm kimliği veya haritada mevcut olmayan bir bağlantı verilirse.
    """
    # Ana grafı değiştirmemek için her düğümün komşuluk sözlüğünü bağımsız kopyala
    scenario_graph = {node_id: dict(neighbors) for node_id, neighbors in graph.items()}

    if not blocked_edges:
        return scenario_graph

    for edge in blocked_edges:
        if not isinstance(edge, (tuple, list)) or len(edge) != 2:
            raise ValueError(f"Geçersiz bağlantı formatı: {edge}. (düğüm1, düğüm2) biçiminde olmalıdır.")

        u, v = edge

        # Düğüm kimliklerinin türünü sözlük kontrolünden önce doğrula (hash edilemeyen türleri önle)
        if not isinstance(u, str) or not isinstance(v, str):
            raise ValueError(
                f"Geçersiz düğüm kimliği türü: ({type(u).__name__}, {type(v).__name__}). "
                f"Düğüm kimlikleri 'str' olmalıdır."
            )

        # Düğümlerin varlığını kontrol et
        if u not in graph or v not in graph:
            raise ValueError(f"Geçersiz düğüm kimliği: '{u}' veya '{v}' graf içinde bulunamadı.")

        # Bağlantının ana haritada mevcut olup olmadığını kontrol et
        if v not in graph[u] or u not in graph[v]:
            raise ValueError(f"Haritada bulunmayan bağlantı kapatılamaz: ({u}, {v})")

        # Bağlantıyı iki yönde de kaldır (düğümler korunur)
        scenario_graph[u].pop(v, None)
        scenario_graph[v].pop(u, None)

    return scenario_graph
