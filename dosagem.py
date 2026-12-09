"""
Dosagem experimental de concreto - método IPT/EPUSP (Helene & Terzian).

A partir de 3 (ou mais) traços de laboratório ajusta as três leis:
  Abrams   : fc = k1 / k2**(a/c)
  Lyse     : m  = k3 + k4 * (a/c)
  Molinari : C  = 1000 / (k5 + k6 * m)        (C em kg/m3)
e resolve o traço para a resistência de dosagem fcj = fck + 1,65 * sd.

m = (areia + brita) / cimento, em massa. alpha = teor de argamassa seca,
(1 + a) / (1 + m), fixado em laboratório.

PROJETO DIDÁTICO: valores de sd (NBR 12655) e limites de durabilidade
(NBR 6118) estão abaixo como constantes; CONFIRA nas edições vigentes.
"""
import math
from dataclasses import dataclass, field

SD = {"A": 4.0, "B": 5.5, "C": 7.0}                       # MPa
# classe de agressividade -> (a/c máximo, fck mínimo em MPa), concreto armado
CAA = {"I": (0.65, 20.0), "II": (0.60, 25.0),
       "III": (0.55, 30.0), "IV": (0.45, 40.0)}
DENS_PADRAO = {"cimento": 3100.0, "areia": 2630.0,
               "brita": 2700.0, "agua": 1000.0}           # kg/m3


@dataclass
class TracoLab:
    m: float                      # agregados totais / cimento (massa)
    ac: float                     # relação água/cimento
    fc28: float                   # MPa
    rho_fresco: float | None = None   # kg/m3 (opcional)


def resistencia_dosagem(fck: float, condicao: str = "A") -> float:
    """fcj = fck + 1,65 * sd."""
    c = condicao.upper()
    if c not in SD:
        raise ValueError("Condição de preparo deve ser A, B ou C.")
    return fck + 1.65 * SD[c]


def _linreg(x, y):
    n = len(x)
    mx, my = sum(x) / n, sum(y) / n
    sxx = sum((a - mx) ** 2 for a in x)
    if sxx == 0:
        raise ValueError("Os traços de laboratório precisam ter valores diferentes.")
    sxy = sum((a - mx) * (b - my) for a, b in zip(x, y))
    slope = sxy / sxx
    inter = my - slope * mx
    syy = sum((b - my) ** 2 for b in y)
    ss_res = sum((b - (inter + slope * a)) ** 2 for a, b in zip(x, y))
    r2 = 1.0 if syy == 0 else 1 - ss_res / syy
    return slope, inter, r2


def _agregados(m: float, alpha: float):
    a = alpha * (1 + m) - 1
    return a, m - a                  # areia, brita (por kg de cimento)


def consumo_lab(t: TracoLab, alpha: float, dens: dict) -> float:
    """Consumo de cimento (kg/m3) de um traço de laboratório."""
    if t.rho_fresco:
        return t.rho_fresco / (1 + t.m + t.ac)
    a, p = _agregados(t.m, alpha)
    if a <= 0 or p <= 0:
        raise ValueError(f"Traço m={t.m}: teor de argamassa {alpha} gera "
                         "areia ou brita negativa. Revise alpha ou m.")
    vol = (1 / dens["cimento"] + a / dens["areia"]
           + p / dens["brita"] + t.ac / dens["agua"])
    return 1 / vol


@dataclass
class Leis:
    k1: float; k2: float; k3: float; k4: float; k5: float; k6: float
    r2_abrams: float; r2_lyse: float; r2_molinari: float
    ac_min: float; ac_max: float; m_min: float; m_max: float

    def fc(self, ac): return self.k1 / self.k2 ** ac
    def m(self, ac): return self.k3 + self.k4 * ac
    def consumo(self, m): return 1000 / (self.k5 + self.k6 * m)
    def ac_para(self, fc): return (math.log(self.k1) - math.log(fc)) / math.log(self.k2)


def ajustar_leis(tracos: list[TracoLab], alpha: float, dens: dict | None = None) -> Leis:
    dens = dens or DENS_PADRAO
    if len(tracos) < 3:
        raise ValueError("O método exige ao menos 3 traços de laboratório.")
    if not 0 < alpha < 1:
        raise ValueError("Teor de argamassa (alpha) deve estar entre 0 e 1.")
    if any(t.fc28 <= 0 or t.ac <= 0 or t.m <= 0 for t in tracos):
        raise ValueError("m, a/c e fc28 devem ser positivos.")
    ac = [t.ac for t in tracos]
    ms = [t.m for t in tracos]

    b, a0, r2a = _linreg(ac, [math.log(t.fc28) for t in tracos])
    if b >= 0:
        raise ValueError("Dados incoerentes: a resistência deveria cair com o a/c.")
    k4, k3, r2l = _linreg(ac, ms)
    if k4 <= 0:
        raise ValueError("Dados incoerentes: m deveria crescer com o a/c.")
    cs = [consumo_lab(t, alpha, dens) for t in tracos]
    k6, k5, r2m = _linreg(ms, [1000 / c for c in cs])
    return Leis(math.exp(a0), math.exp(-b), k3, k4, k5, k6, r2a, r2l, r2m,
                min(ac), max(ac), min(ms), max(ms))


@dataclass
class Dosagem:
    fck: float; fcj: float; sd: float
    ac_abrams: float; ac: float; limitado_por_caa: bool
    fc_previsto: float; m: float
    cimento: float; areia: float; brita: float; agua: float   # kg/m3
    traco: tuple                                              # 1 : a : p : a/c
    avisos: list = field(default_factory=list)

    @property
    def traco_texto(self):
        _, a, p, x = self.traco
        return f"1 : {a:.2f} : {p:.2f} : {x:.2f}"


def dosar(leis: Leis, fck: float, condicao: str, alpha: float,
          caa: str | None = None, dens: dict | None = None) -> Dosagem:
    avisos = []
    fcj = resistencia_dosagem(fck, condicao)
    if fcj >= leis.k1:
        raise ValueError(f"fcj = {fcj:.1f} MPa não é atingível pela curva de Abrams "
                         f"ajustada (limite teórico k1 = {leis.k1:.1f} MPa).")
    ac_abrams = leis.ac_para(fcj)
    ac, limitado = ac_abrams, False
    if caa:
        if caa not in CAA:
            raise ValueError("CAA deve ser I, II, III ou IV.")
        ac_max, fck_min = CAA[caa]
        if ac_abrams > ac_max:
            ac, limitado = ac_max, True
            avisos.append(f"a/c de Abrams ({ac_abrams:.2f}) excede o máximo da CAA {caa} "
                          f"({ac_max:.2f}): adotado {ac_max:.2f} (resistência fica acima de fcj).")
        if fck < fck_min:
            avisos.append(f"fck = {fck:g} MPa é menor que o mínimo da CAA {caa} "
                          f"({fck_min:g} MPa).")
    if not leis.ac_min * 0.95 <= ac <= leis.ac_max * 1.05:
        avisos.append(f"a/c = {ac:.2f} está fora da faixa ensaiada "
                      f"({leis.ac_min:.2f} a {leis.ac_max:.2f}): extrapolação, confirme em laboratório.")
    m = leis.m(ac)
    a, p = _agregados(m, alpha)
    if a <= 0 or p <= 0:
        raise ValueError("Traço resultante com areia ou brita negativa: revise os dados.")
    C = leis.consumo(m)
    return Dosagem(fck, fcj, SD[condicao.upper()], ac_abrams, ac, limitado,
                   leis.fc(ac), m, C, a * C, p * C, ac * C, (1.0, a, p, ac), avisos)
