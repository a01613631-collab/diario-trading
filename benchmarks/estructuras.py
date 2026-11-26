"""Mide el antes y el después de cada mejora de estructuras de datos.

    python -m benchmarks.estructuras

Cada medición es el mejor de 3 intentos (time.perf_counter), en milisegundos.
"""
import random
import sqlite3
import statistics
import tempfile
import time
from bisect import bisect_left
from pathlib import Path

from app.estructuras import MedianaMovil, rango, top_k


def medir(fn, intentos=3):
    mejor = float("inf")
    for _ in range(intentos):
        t = time.perf_counter()
        fn()
        mejor = min(mejor, time.perf_counter() - t)
    return mejor * 1000


def operaciones(n, rnd):
    """n operaciones ordenadas por entrada, con su cierre; ~45% pérdidas."""
    ops, t = [], 0
    for i in range(n):
        t += rnd.randint(30, 3000)
        ops.append({"id": i, "entrada": t, "salida": t + rnd.randint(10, 600), "perdio": rnd.random() < .45})
    return ops


# 1) Revancha: siguiente entrada tras cada pérdida
def revancha_lineal(ops):
    for p in ops:
        if p["perdio"]:
            next((o for o in ops if o["entrada"] >= p["salida"] and o is not p), None)


def revancha_binaria(ops):
    entradas = [o["entrada"] for o in ops]
    for p in ops:
        if p["perdio"]:
            bisect_left(entradas, p["salida"])


# 2) Mediana de ventana deslizante
def mediana_ordenando(datos, w):
    for i in range(1, len(datos)):
        statistics.median(datos[max(0, i - w):i])


def mediana_monticulos(datos, w):
    m = MedianaMovil()
    for i in range(1, len(datos)):
        m.agregar(datos[i - 1])
        if i - 1 - w >= 0:
            m.quitar(datos[i - 1 - w])
        m.mediana()


# 3) Caché por huella con y sin índice
def base_cache(n, indice):
    ruta = Path(tempfile.mkdtemp()) / "b.db"
    con = sqlite3.connect(ruta)
    con.execute("CREATE TABLE h (id INTEGER PRIMARY KEY, huella TEXT, texto TEXT)")
    con.executemany("INSERT INTO h (huella, texto) VALUES (?, ?)", ((f"{i:064x}", "x" * 200) for i in range(n)))
    if indice:
        con.execute("CREATE INDEX ih ON h(huella)")
    con.commit()
    return con


def consultas(con, claves):
    for k in claves:
        con.execute("SELECT texto FROM h WHERE huella = ?", (k,)).fetchone()


# 5) Rango de fechas: filtrar todo vs dos búsquedas binarias
def rango_lineal(fechas, consultas_):
    for a, b in consultas_:
        [f for f in fechas if a <= f <= b]


def rango_binario(fechas, consultas_):
    for a, b in consultas_:
        rango(fechas, a, b, clave=lambda f: f)


def main():
    rnd = random.Random(42)
    filas = []

    for n in (1_000, 5_000):
        ops = operaciones(n, rnd)
        filas.append(("Revancha: siguiente entrada", f"n = {n:,}", "recorrido O(n²)", medir(lambda: revancha_lineal(ops), 1),
                      "búsqueda binaria O(n log n)", medir(lambda: revancha_binaria(ops))))

    datos = [rnd.uniform(100, 1000) for _ in range(20_000)]
    for w in (20, 200, 1_000):
        filas.append(("Mediana en ventana deslizante", f"n = 20,000 · w = {w:,}", "copiar y ordenar O(n·w log w)",
                      medir(lambda: mediana_ordenando(datos, w), 1), "dos montículos O(n log w)", medir(lambda: mediana_monticulos(datos, w))))

    n = 50_000
    sin, con = base_cache(n, False), base_cache(n, True)
    claves = [f"{rnd.randrange(n):064x}" for _ in range(500)]
    filas.append(("Caché de la IA por huella", f"{n:,} filas · 500 consultas", "sin índice O(n) por consulta",
                  medir(lambda: consultas(sin, claves)), "índice árbol B O(log n)", medir(lambda: consultas(con, claves))))

    pares = [(f"T{i}", rnd.uniform(-1000, 1000)) for i in range(200_000)]
    filas.append(("Top 3 activos", "200,000 elementos", "ordenar todo O(n log n)",
                  medir(lambda: sorted(pares, key=lambda p: p[1], reverse=True)[:3]), "montículo O(n log k)", medir(lambda: top_k(pares, 3))))

    fechas = sorted(f"2026-{rnd.randint(1, 12):02d}-{rnd.randint(1, 28):02d} {rnd.randint(0, 23):02d}:00" for _ in range(100_000))
    qs = [tuple(sorted((rnd.choice(fechas), rnd.choice(fechas)))) for _ in range(200)]
    filas.append(("Rango de fechas", "100,000 fechas · 200 consultas", "filtrar todo O(n)",
                  medir(lambda: rango_lineal(fechas, qs), 1), "búsqueda binaria O(log n + r)", medir(lambda: rango_binario(fechas, qs))))

    print(f"| Mejora | Tamaño | Antes | ms | Después | ms | Veces más rápido |")
    print("| --- | --- | --- | --- | --- | --- | --- |")
    for mejora, tam, antes, t0, despues, t1 in filas:
        print(f"| {mejora} | {tam} | {antes} | {t0:,.2f} | {despues} | {t1:,.2f} | {t0 / t1:,.1f}× |")


if __name__ == "__main__":
    main()
