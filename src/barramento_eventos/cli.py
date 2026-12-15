"""CLI do ARA 698 Barramento de Eventos."""
import json
import sys

from .core import Assinante, Barramento, ErroBarramento, barramento_demo, linhas_demo

VERSAO = "ara698 1.0.0"
USO = """ARA 698 · Barramento de Eventos — eventos de todos os sistemas num rio único e filtrável

uso: ara698 <comando>
  demo                       rio simulado determinístico (offline)
  publicar <arquivo.json>    assina as peneiras e publica os eventos do arquivo
  replay [padrão]            repete os eventos da demo que casam com o padrão
  grafico <arquivo.svg>      grava o gráfico determinístico da demo
  serve                      sobe o rio em 127.0.0.1:6980
  --version                  versão"""


def gerar_grafico():
    rio, _ = barramento_demo()
    m = rio.metricas()
    dados = sorted(m["recebidos_por_assinante"].items())
    largura, altura = 760, 100 + len(dados) * 46
    maximo = max([v for _, v in dados] + [1])
    linhas = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{largura}" height="{altura}" '
        f'viewBox="0 0 {largura} {altura}">',
        f'<rect width="{largura}" height="{altura}" fill="#dcebf0"/>',
        '<text x="24" y="36" font-family="Georgia,serif" font-size="21" fill="#17384a">'
        'ARA 698 · barcos retidos por peneira (demo)</text>',
        '<text x="24" y="58" font-family="monospace" font-size="12" fill="#4a6b7a">'
        f"{m['eventos']} eventos · {m['entregas']} entregas · "
        f"{m['dead_letter']} na dead-letter</text>",
    ]
    for i, (nome, valor) in enumerate(dados):
        y = 78 + i * 46
        w = round(valor / maximo * 360)
        linhas.append(f'<text x="24" y="{y + 16}" font-family="monospace" font-size="14" '
                      f'fill="#17384a">{nome}</text>')
        linhas.append(f'<rect x="300" y="{y}" width="{w}" height="20" rx="9" fill="#31556e"/>')
        linhas.append(f'<text x="{308 + w}" y="{y + 16}" font-family="monospace" '
                      f'font-size="13" fill="#17384a">{valor}</text>')
    linhas.append("</svg>")
    return "\n".join(linhas) + "\n"


def _publicar_arquivo(caminho):
    with open(caminho, encoding="utf-8") as f:
        dados = json.load(f)
    rio = Barramento()
    for a in dados.get("assinantes", []):
        rio.assinar(Assinante(
            nome=a["nome"], padrao_topico=a.get("padrao_topico", "*"),
            fonte=a.get("fonte"), severidade_minima=a.get("severidade_minima", "info"),
            contem=a.get("contem"), falhar=bool(a.get("falhar", False))))
    for e in dados.get("eventos", []):
        r = rio.publicar(e["topico"], e["fonte"], e.get("payload") or {},
                         e.get("severidade", "info"))
        destino = ", ".join(r["entregues"]) or "—"
        extra = f" · dead-letter: {', '.join(r['dead_letter'])}" if r["dead_letter"] else ""
        print(f"#{r['evento']['sequencia']} {e['topico']} → {destino}{extra}")
    m = rio.metricas()
    print(f"total: {m['eventos']} eventos, {m['entregas']} entregas, "
          f"{m['dead_letter']} na dead-letter")


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    comando = args[0] if args else ""
    try:
        if comando == "demo":
            print("\n".join(linhas_demo()))
        elif comando == "publicar" and len(args) > 1:
            _publicar_arquivo(args[1])
        elif comando == "replay":
            rio, _ = barramento_demo()
            padrao = args[1] if len(args) > 1 else "*"
            for e in rio.replay(padrao_topico=padrao):
                print(f"#{e['sequencia']} {e['topico']} [{e['severidade']}] de {e['fonte']}")
        elif comando == "grafico" and len(args) > 1:
            with open(args[1], "w", encoding="utf-8") as f:
                f.write(gerar_grafico())
            print(f"gráfico gravado em {args[1]}")
        elif comando == "serve":
            from .server import servir
            servir()
        elif comando in ("--version", "-v"):
            print(VERSAO)
        else:
            print(USO)
            return 0 if comando in ("", "--help", "-h") else 2
    except (ErroBarramento, OSError, KeyError, ValueError) as erro:
        print(f"erro: {erro}", file=sys.stderr)
        return 1
    return 0
