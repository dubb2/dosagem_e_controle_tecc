"""
Controle de aceitação de lotes de concreto (resistência à compressão).

Base: ABNT NBR 12655:2022, item 6.2.3 e Tabelas 8 e 9 (conforme Aula 23,
MCC I, UFMT). Os coeficientes abaixo vêm dos slides da aula: CONFIRA NA
NORMA antes de usar fora de um contexto didático.
"""
from dataclasses import dataclass, field
from statistics import mean, stdev

# Tabela 9 - valores de psi6 por número de exemplares (n)
PSI6 = {
    "A":  {2: 0.82, 3: 0.86, 4: 0.89, 5: 0.91, 6: 0.92, 7: 0.94,
           8: 0.95, 10: 0.97, 12: 0.99, 14: 1.00, 16: 1.02},
    "BC": {2: 0.75, 3: 0.80, 4: 0.84, 5: 0.87, 6: 0.89, 7: 0.91,
           8: 0.93, 10: 0.96, 12: 0.98, 14: 1.00, 16: 1.02},
}

LIMITE_VOLUME_LOTE = 50.0      # m3 (compressão / flexo-compressão)
LIMITE_CASO_EXCEPCIONAL = 10.0  # m3


def psi6(n: int, condicao: str = "A") -> float:
    """psi6 da Tabela 9. Para n não tabelado (9, 11, 13, 15) interpola
    linearmente (hipótese deste programa: verifique na norma).
    n >= 16 -> 1,02."""
    cond = "A" if condicao.upper() == "A" else "BC"
    if n < 2:
        raise ValueError("psi6 só é definido para n >= 2.")
    tab = PSI6[cond]
    if n >= 16:
        return tab[16]
    if n in tab:
        return tab[n]
    inf = max(k for k in tab if k < n)
    sup = min(k for k in tab if k > n)
    return tab[inf] + (tab[sup] - tab[inf]) * (n - inf) / (sup - inf)


def exemplar(cp1: float, cp2: float) -> float:
    """Exemplar = 2 CPs da mesma amassada; vale o MAIOR resultado."""
    return max(cp1, cp2)


@dataclass
class Resultado:
    metodo: str
    fck: float
    fck_est: float | None
    aprovado: bool
    detalhes: dict = field(default_factory=dict)
    avisos: list = field(default_factory=list)
    # só na amostragem total: (betonada, fc, aprovada)
    por_betonada: list = field(default_factory=list)

    @property
    def mensagem(self) -> str:
        if self.aprovado:
            return "LOTE ACEITO"
        return "NÃO CONFORMIDADE: investigar (testemunhos, NBR 7680-1) e envolver o projetista"


def avaliar_lote(exemplares: list[float], fck: float, condicao: str = "A",
                 tipo: str = "parcial", volume_m3: float | None = None) -> Resultado:
    """
    exemplares : resultados (MPa) de cada exemplar (já com o maior dos 2 CPs)
    fck        : resistência característica de projeto (MPa)
    condicao   : 'A', 'B' ou 'C' (condição de preparo)
    tipo       : 'parcial', 'total' ou 'excepcional'
    volume_m3  : volume do lote (opcional, só para avisos)
    """
    if tipo not in ("parcial", "total", "excepcional"):
        raise ValueError("tipo deve ser 'parcial', 'total' ou 'excepcional'.")
    if not exemplares:
        raise ValueError("Informe ao menos um exemplar.")
    if any(v <= 0 for v in exemplares):
        raise ValueError("Resultados de resistência devem ser positivos.")

    n = len(exemplares)
    avisos = []
    if volume_m3 is not None and volume_m3 > LIMITE_VOLUME_LOTE:
        avisos.append(f"Lote de {volume_m3:g} m³ excede {LIMITE_VOLUME_LOTE:g} m³: "
                      "divida em mais lotes (Tabela 8).")

    # ---- amostragem total: cada betonada é um lote -----------------------
    if tipo == "total":
        por = [(i + 1, v, v >= fck) for i, v in enumerate(exemplares)]
        return Resultado("Amostragem total (100 %)", fck, min(exemplares),
                         all(p[2] for p in por),
                         {"n": n, "menor_valor": min(exemplares)}, avisos, por)

    ordenados = sorted(exemplares)
    f1 = ordenados[0]

    # ---- casos excepcionais ---------------------------------------------
    if tipo == "excepcional":
        if not 2 <= n <= 5:
            raise ValueError("Caso excepcional: de 2 a 5 exemplares.")
        if volume_m3 is not None and volume_m3 > LIMITE_CASO_EXCEPCIONAL:
            avisos.append(f"Caso excepcional vale só para lotes ≤ {LIMITE_CASO_EXCEPCIONAL:g} m³.")
        p = psi6(n, condicao)
        est = p * f1
        return Resultado("Caso excepcional: ψ6 · f1", fck, est, est >= fck,
                         {"n": n, "psi6": p, "f1": f1}, avisos)

    # ---- amostragem parcial ---------------------------------------------
    grupo2 = fck > 50
    minimo = 12 if grupo2 else 6
    if n < minimo:
        raise ValueError(
            f"Amostragem parcial exige ≥ {minimo} exemplares "
            f"({'grupo II' if grupo2 else 'grupo I'}); recebido: {n}. "
            "Use 'excepcional' (lote ≤ 10 m³) ou colete mais exemplares.")

    if n < 20:
        m = n // 2                      # n ímpar: despreza o maior valor
        fm = ordenados[m - 1]
        formula = 2 * sum(ordenados[:m - 1]) / (m - 1) - fm
        p = psi6(n, condicao)
        est = max(formula, p * f1)
        return Resultado("Parcial, 6 ≤ n < 20", fck, est, est >= fck,
                         {"n": n, "m": m, "f_m": fm, "f1": f1, "psi6": p,
                          "pela_formula": formula, "piso_psi6_f1": p * f1}, avisos)

    fcm, sd = mean(exemplares), stdev(exemplares)  # sd com (n - 1)
    est = fcm - 1.65 * sd
    return Resultado("Parcial, n ≥ 20", fck, est, est >= fck,
                     {"n": n, "fcm": fcm, "sd": sd}, avisos)
