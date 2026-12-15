"""Núcleo do ARA 698 Barramento de Eventos.

Barramento local: publica e assina eventos com filtros (tópico com
curinga, fonte, severidade mínima, trecho), replay a partir de uma
sequência, dead-letter para evento sem assinante ou com entrega
falhando após retry, e métricas. Tudo em memória e offline; segredos
no payload são mascarados antes de guardar.
"""
from __future__ import annotations

import fnmatch
import re
from dataclasses import dataclass, field

SEVERIDADES = {"info": 0, "aviso": 1, "erro": 2, "critico": 3}
_CHAVES_SECRETAS = re.compile(r"senha|token|secret|segredo|api[-_]?key|autoriza", re.I)
_TOPICO_VALIDO = re.compile(r"^[a-z0-9]+(?:[.\-_][a-z0-9]+)*$")


class ErroBarramento(ValueError):
    pass


def mascarar(valor):
    if isinstance(valor, list):
        return [mascarar(v) for v in valor]
    if isinstance(valor, dict):
        return {k: ("***" if _CHAVES_SECRETAS.search(str(k)) else mascarar(v))
                for k, v in valor.items()}
    return valor


@dataclass
class Evento:
    sequencia: int
    topico: str
    fonte: str
    severidade: str
    payload: dict
    criado_em: str

    def para_dict(self):
        return {"sequencia": self.sequencia, "topico": self.topico,
                "fonte": self.fonte, "severidade": self.severidade,
                "payload": self.payload, "criado_em": self.criado_em}


@dataclass
class Assinante:
    nome: str
    padrao_topico: str = "*"
    fonte: str | None = None
    severidade_minima: str = "info"
    contem: str | None = None
    falhar: bool = False  # simulação: entrega sempre falha (para DLQ/retry)
    recebidos: list = field(default_factory=list)

    def aceita(self, evento: Evento) -> bool:
        if not fnmatch.fnmatchcase(evento.topico, self.padrao_topico):
            return False
        if self.fonte and evento.fonte != self.fonte:
            return False
        if SEVERIDADES[evento.severidade] < SEVERIDADES[self.severidade_minima]:
            return False
        if self.contem and self.contem.lower() not in str(evento.payload).lower():
            return False
        return True


class Barramento:
    def __init__(self, max_tentativas=3):
        if max_tentativas < 1:
            raise ErroBarramento("max_tentativas precisa ser >= 1")
        self.max_tentativas = max_tentativas
        self.assinantes: list[Assinante] = []
        self.eventos: list[Evento] = []
        self.dead_letter: list[dict] = []
        self._sequencia = 0
        self._entregas = 0
        self._retries = 0

    def assinar(self, assinante: Assinante) -> Assinante:
        if not assinante.nome.strip():
            raise ErroBarramento("assinante sem nome")
        if any(a.nome == assinante.nome for a in self.assinantes):
            raise ErroBarramento(f"assinante {assinante.nome!r} já existe")
        if assinante.severidade_minima not in SEVERIDADES:
            raise ErroBarramento(f"severidade mínima inválida: {assinante.severidade_minima}")
        self.assinantes.append(assinante)
        return assinante

    def publicar(self, topico, fonte, payload=None, severidade="info",
                 criado_em="2026-12-15T13:00:00-03:00") -> dict:
        topico = str(topico).strip().lower()
        if not _TOPICO_VALIDO.match(topico):
            raise ErroBarramento(f"tópico inválido: {topico!r} (use letras, números e pontos)")
        if not str(fonte).strip():
            raise ErroBarramento("evento sem fonte")
        if severidade not in SEVERIDADES:
            raise ErroBarramento(f"severidade inválida: {severidade}")
        self._sequencia += 1
        evento = Evento(self._sequencia, topico, str(fonte).strip(), severidade,
                        mascarar(payload or {}), criado_em)
        self.eventos.append(evento)
        interessados = [a for a in self.assinantes if a.aceita(evento)]
        entregues, mortos = [], []
        if not interessados:
            self.dead_letter.append({"evento": evento.para_dict(),
                                     "motivo": "sem-assinante", "assinante": None,
                                     "tentativas": 0})
            mortos.append("sem-assinante")
        for assinante in interessados:
            tentativas = 0
            while tentativas < self.max_tentativas:
                tentativas += 1
                if not assinante.falhar:
                    assinante.recebidos.append(evento.sequencia)
                    self._entregas += 1
                    entregues.append(assinante.nome)
                    break
                if tentativas < self.max_tentativas:
                    self._retries += 1
            else:
                self.dead_letter.append({"evento": evento.para_dict(),
                                         "motivo": "entrega-falhou",
                                         "assinante": assinante.nome,
                                         "tentativas": tentativas})
                mortos.append(assinante.nome)
        return {"evento": evento.para_dict(), "entregues": entregues,
                "dead_letter": mortos}

    def replay(self, desde_sequencia=1, padrao_topico="*", severidade_minima="info"):
        if severidade_minima not in SEVERIDADES:
            raise ErroBarramento(f"severidade mínima inválida: {severidade_minima}")
        return [e.para_dict() for e in self.eventos
                if e.sequencia >= desde_sequencia
                and fnmatch.fnmatchcase(e.topico, padrao_topico)
                and SEVERIDADES[e.severidade] >= SEVERIDADES[severidade_minima]]

    def metricas(self):
        por_topico, por_fonte, por_severidade = {}, {}, {}
        for e in self.eventos:
            por_topico[e.topico] = por_topico.get(e.topico, 0) + 1
            por_fonte[e.fonte] = por_fonte.get(e.fonte, 0) + 1
            por_severidade[e.severidade] = por_severidade.get(e.severidade, 0) + 1
        return {
            "eventos": len(self.eventos),
            "assinantes": len(self.assinantes),
            "entregas": self._entregas,
            "retries": self._retries,
            "dead_letter": len(self.dead_letter),
            "por_topico": dict(sorted(por_topico.items())),
            "por_fonte": dict(sorted(por_fonte.items())),
            "por_severidade": {k: por_severidade.get(k, 0) for k in SEVERIDADES},
            "recebidos_por_assinante": {a.nome: len(a.recebidos) for a in self.assinantes},
        }


def barramento_demo():
    """Rio determinístico da demo: 4 peneiras, 8 barcos-eventos."""
    rio = Barramento()
    rio.assinar(Assinante("auditoria", padrao_topico="*"))
    rio.assinar(Assinante("pedidos", padrao_topico="pedido.*"))
    rio.assinar(Assinante("alertas", padrao_topico="*", severidade_minima="erro"))
    rio.assinar(Assinante("legado-quebrado", padrao_topico="estoque.*", falhar=True))
    publicacoes = [
        ("pedido.criado", "loja", {"pedido": 101, "valor": 259.90}, "info"),
        ("pedido.pago", "pagamentos", {"pedido": 101, "token": "nao-vaza"}, "info"),
        ("estoque.baixo", "estoque", {"sku": "caneca-ara", "restam": 2}, "aviso"),
        ("sistema.erro", "api", {"rota": "/checkout", "codigo": 500}, "erro"),
        ("pedido.enviado", "logistica", {"pedido": 101, "transportadora": "correios"}, "info"),
        ("clima.alerta", "sensores", {"cidade": "São Paulo", "chuva_mm": 42}, "aviso"),
        ("sistema.critico", "api", {"rota": "/login", "codigo": 503}, "critico"),
        ("newsletter.enviada", "marketing", {"campanha": "dezembro"}, "info"),
    ]
    resultados = [rio.publicar(t, f, p, s) for t, f, p, s in publicacoes]
    return rio, resultados


def linhas_demo():
    rio, resultados = barramento_demo()
    linhas = ["ARA 698 · Barramento de Eventos — rio único e filtrável "
              "(demo offline, 2026-12-15)"]
    for r in resultados:
        e = r["evento"]
        destino = ", ".join(r["entregues"]) or "—"
        linha = (f"#{e['sequencia']} {e['topico']} [{e['severidade']}] de {e['fonte']} "
                 f"→ {destino}")
        if r["dead_letter"]:
            linha += f" · dead-letter: {', '.join(r['dead_letter'])}"
        linhas.append(linha)
    m = rio.metricas()
    linhas.append(f"replay de pedido.*: {len(rio.replay(padrao_topico='pedido.*'))} eventos")
    linhas.append(f"total: {m['eventos']} eventos, {m['entregas']} entregas, "
                  f"{m['retries']} retries, {m['dead_letter']} na dead-letter")
    linhas.append("segredo do payload mascarado como *** antes de guardar")
    return linhas
