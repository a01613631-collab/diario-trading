"""Estructuras de datos y algoritmos que usa el detector y el panel.

- MedianaMovil: mediana de una ventana deslizante con dos montículos -> O(log w) por paso.
- top_k: los k mayores o menores con un montículo -> O(n log k), sin ordenar todo.
- rango: búsqueda binaria sobre una lista ordenada -> O(log n) para encontrar un rango.
"""
import heapq
from bisect import bisect_left, bisect_right
from collections import Counter
from typing import Callable, Iterable


class MedianaMovil:
    """Mediana de un multiconjunto que cambia (se agregan y quitan valores).

    Idea: dos montículos.
      - `bajos`: montículo de MÁXIMOS con la mitad menor (Python solo trae min-heap,
        así que se guardan los valores negados).
      - `altos`: montículo de MÍNIMOS con la mitad mayor.
    Invariante: todo valor de `bajos` <= todo valor de `altos`, y `bajos` tiene
    el mismo número de elementos que `altos` o uno más. La mediana está en las cimas.

    Quitar un valor de en medio de un montículo es caro, así que se usa BORRADO PEREZOSO:
    se anota en `pendientes` y se saca de verdad solo cuando llega a la cima.

    Costos: agregar y quitar O(log w) amortizado; mediana O(1); w = tamaño de la ventana.
    """

    def __init__(self) -> None:
        self.bajos: list[float] = []   # valores negados (max-heap)
        self.altos: list[float] = []   # min-heap
        self.pendientes: Counter = Counter()  # valores borrados que siguen físicamente en un montículo
        self.n_bajos = 0  # tamaños LÓGICOS (sin contar los pendientes de borrar)
        self.n_altos = 0

    def __len__(self) -> int:
        return self.n_bajos + self.n_altos

    def _podar(self, monticulo: list[float], negado: bool) -> None:
        """Saca de la cima los valores marcados como borrados."""
        while monticulo:
            valor = -monticulo[0] if negado else monticulo[0]
            if self.pendientes[valor] == 0:
                break
            self.pendientes[valor] -= 1
            heapq.heappop(monticulo)

    def _balancear(self) -> None:
        if self.n_bajos > self.n_altos + 1:
            heapq.heappush(self.altos, -heapq.heappop(self.bajos))
            self.n_bajos -= 1
            self.n_altos += 1
            self._podar(self.bajos, True)
        elif self.n_bajos < self.n_altos:
            heapq.heappush(self.bajos, -heapq.heappop(self.altos))
            self.n_altos -= 1
            self.n_bajos += 1
            self._podar(self.altos, False)

    def agregar(self, valor: float) -> None:
        if not self.bajos or valor <= -self.bajos[0]:
            heapq.heappush(self.bajos, -valor)
            self.n_bajos += 1
        else:
            heapq.heappush(self.altos, valor)
            self.n_altos += 1
        self._balancear()

    def quitar(self, valor: float) -> None:
        """Quita UNA aparición de `valor` (debe estar en la ventana)."""
        self.pendientes[valor] += 1
        if self.bajos and valor <= -self.bajos[0]:
            self.n_bajos -= 1
            if valor == -self.bajos[0]:
                self._podar(self.bajos, True)
        else:
            self.n_altos -= 1
            if self.altos and valor == self.altos[0]:
                self._podar(self.altos, False)
        self._balancear()

    def mediana(self) -> float:
        if len(self) == 0:
            raise ValueError("ventana vacía")
        if self.n_bajos > self.n_altos:
            return -self.bajos[0]
        return (-self.bajos[0] + self.altos[0]) / 2


def top_k(pares: Iterable[tuple], k: int, mayores: bool = True,
          clave: Callable = lambda par: par[1]) -> list[tuple]:
    """Los k elementos con la clave más alta (o más baja) usando un montículo de tamaño k.
    O(n log k) en lugar de O(n log n) de ordenar todo. Empates: se respeta el orden de entrada."""
    return (heapq.nlargest if mayores else heapq.nsmallest)(k, pares, key=clave)


def rango(ordenada: list, desde, hasta, clave: Callable) -> list:
    """Elementos con desde <= clave(x) <= hasta, en una lista YA ORDENADA por `clave`.
    Dos búsquedas binarias: O(log n) para ubicar el rango (+ O(r) para copiar los r resultados)."""
    i = bisect_left(ordenada, desde, key=clave)
    j = bisect_right(ordenada, hasta, key=clave)
    return ordenada[i:j]
