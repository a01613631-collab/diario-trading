"""Estructuras de datos: deben dar EXACTAMENTE lo mismo que la versión simple, solo que más rápido."""
import random
import sqlite3
import statistics

from fastapi.testclient import TestClient

from app import calculos, db, patrones
from app.estructuras import MedianaMovil, rango, top_k
from app.main import app
from app.sintetico import SESGOS, generar


def test_mediana_movil_igual_a_statistics_median():
    rnd = random.Random(7)
    for _ in range(500):
        w = rnd.randint(1, 25)
        datos = [rnd.choice([rnd.randint(0, 5), round(rnd.uniform(0, 50), 1)]) for _ in range(rnd.randint(1, 60))]
        m = MedianaMovil()
        for i, x in enumerate(datos):
            m.agregar(x)
            if i >= w:
                m.quitar(datos[i - w])
            assert m.mediana() == statistics.median(datos[max(0, i - w + 1):i + 1])


def test_mediana_vacia_lanza_error():
    m = MedianaMovil()
    m.agregar(3)
    m.quitar(3)
    assert len(m) == 0
    try:
        m.mediana()
        assert False
    except ValueError:
        pass


def tamano_original(ops):
    """La versión anterior (copiar las 20 previas y sacar su mediana en cada paso), como referencia."""
    ops = sorted(ops, key=lambda o: o["entrada_fecha"])
    casos, oportunidades = [], 0
    for i in range(1, len(ops)):
        if calculos.clasificar(calculos.resultado(ops[i - 1])) != "perdedora":
            continue
        riesgo = calculos.riesgo_inicial(ops[i])
        previos = [r for r in (calculos.riesgo_inicial(o) for o in ops[max(0, i - 20):i]) if r]
        if riesgo is None or len(previos) < 5:
            continue
        oportunidades += 1
        base = statistics.median(previos)
        if riesgo > 1.5 * base:
            casos.append({"ids": [ops[i - 1]["id"], ops[i]["id"]], "detalle": f"riesgo {riesgo:.0f} vs. mediana {base:.0f}"})
    return casos, oportunidades


def test_regla_de_tamano_igual_a_la_version_original():
    for semilla in range(40):
        ops = generar(semilla, set(SESGOS) if semilla % 2 else {"tamano_tras_perder", "sin_stop"})
        assert patrones.tamano_tras_perder(ops) == tamano_original(ops)


def test_top_k():
    pares = {"A": 5, "B": -2, "C": 9, "D": 0, "E": -7}.items()
    assert top_k(pares, 2) == [("C", 9), ("A", 5)]
    assert top_k(pares, 2, mayores=False) == [("E", -7), ("B", -2)]
    s = calculos.estadisticas(generar(3, set()))
    todos = sorted(s["por_activo"].items(), key=lambda p: p[1])
    assert [a["ticker"] for a in s["mejores_activos"]] == [t for t, v in todos[::-1][:3] if v > 0]


def test_rango_igual_a_filtrar_todo():
    ops = sorted(generar(5, set()), key=lambda o: o["entrada_fecha"])
    rnd = random.Random(1)
    for _ in range(200):
        a, b = sorted(rnd.sample([o["entrada_fecha"][:10] for o in ops], 2))
        esperado = [o for o in ops if a <= o["entrada_fecha"][:10] <= b]
        assert rango(ops, a, b + " 23:59", clave=lambda o: o["entrada_fecha"]) == esperado


def test_api_rango_de_fechas():
    c = TestClient(app)
    c.__enter__()
    c.delete("/api/todo")
    c.post("/api/demo")
    todas = c.get("/api/operaciones?tipo=simulada&moneda=MXN").json()
    rango_ops = c.get("/api/operaciones?tipo=simulada&moneda=MXN&desde=2026-02-01&hasta=2026-02-28").json()
    assert rango_ops and rango_ops == [o for o in todas if "2026-02-01" <= o["entrada_fecha"][:10] <= "2026-02-28"]


def test_indices_de_la_migracion_3(tmp_path):
    ruta = tmp_path / "x.db"
    db.inicializar(ruta)
    con = sqlite3.connect(ruta)
    assert con.execute("PRAGMA user_version").fetchone()[0] >= 3
    plan = " ".join(str(f) for f in con.execute("EXPLAIN QUERY PLAN SELECT texto FROM hallazgos_ia WHERE huella = 'x'"))
    assert "idx_hallazgos_huella" in plan  # búsqueda en árbol B, no recorrido completo
    plan = " ".join(str(f) for f in con.execute(
        "EXPLAIN QUERY PLAN SELECT * FROM operaciones WHERE tipo='real' AND moneda='MXN' ORDER BY entrada_fecha DESC"))
    assert "idx_operaciones_grupo" in plan and "TEMP B-TREE" not in plan  # ya sale ordenado: no hay que ordenar
