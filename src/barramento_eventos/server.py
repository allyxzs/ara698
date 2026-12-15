"""Servidor HTTP do ARA 698 — só 127.0.0.1:6980, biblioteca padrão."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from .core import Assinante, Barramento, ErroBarramento, barramento_demo, linhas_demo
from .web import pagina

PORTA = 6980


def _rio_inicial():
    rio, _ = barramento_demo()
    return rio


def criar_servidor(porta=PORTA):
    rio = _rio_inicial()

    class Manipulador(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def _json(self, status, corpo):
            dados = json.dumps(corpo, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("content-type", "application/json; charset=utf-8")
            self.send_header("content-length", str(len(dados)))
            self.end_headers()
            self.wfile.write(dados)

        def do_GET(self):
            url = urlparse(self.path)
            if url.path == "/":
                dados = pagina().encode("utf-8")
                self.send_response(200)
                self.send_header("content-type", "text/html; charset=utf-8")
                self.send_header("content-length", str(len(dados)))
                self.end_headers()
                self.wfile.write(dados)
            elif url.path == "/api/health":
                self._json(200, {"ok": True, "agente": "ara698", "porta": PORTA})
            elif url.path == "/api/demo":
                demo, _ = barramento_demo()
                self._json(200, {"linhas": linhas_demo(), "metricas": demo.metricas()})
            elif url.path == "/api/metricas":
                self._json(200, rio.metricas())
            elif url.path == "/api/replay":
                q = parse_qs(url.query)
                try:
                    eventos = rio.replay(
                        desde_sequencia=int(q.get("desde", ["1"])[0]),
                        padrao_topico=q.get("topico", ["*"])[0],
                        severidade_minima=q.get("severidade", ["info"])[0])
                    self._json(200, {"eventos": eventos})
                except (ErroBarramento, ValueError) as erro:
                    self._json(422, {"erro": str(erro)})
            elif url.path == "/api/dead-letter":
                self._json(200, {"dead_letter": rio.dead_letter})
            else:
                self._json(404, {"erro": "rota não encontrada"})

        def do_POST(self):
            url = urlparse(self.path)
            tamanho = int(self.headers.get("content-length") or 0)
            bruto = self.rfile.read(tamanho) if tamanho else b"{}"
            try:
                entrada = json.loads(bruto.decode("utf-8") or "{}")
                if url.path == "/api/publicar":
                    resultado = rio.publicar(
                        entrada.get("topico", ""), entrada.get("fonte", ""),
                        entrada.get("payload") or {},
                        entrada.get("severidade", "info"))
                    self._json(200, resultado)
                elif url.path == "/api/assinar":
                    assinante = rio.assinar(Assinante(
                        nome=str(entrada.get("nome", "")),
                        padrao_topico=str(entrada.get("padrao_topico", "*")),
                        fonte=entrada.get("fonte"),
                        severidade_minima=str(entrada.get("severidade_minima", "info")),
                        contem=entrada.get("contem")))
                    self._json(201, {"assinante": assinante.nome,
                                     "padrao_topico": assinante.padrao_topico})
                else:
                    self._json(404, {"erro": "rota não encontrada"})
            except ErroBarramento as erro:
                self._json(422, {"erro": str(erro)})
            except (ValueError, UnicodeDecodeError) as erro:
                self._json(400, {"erro": f"JSON inválido: {erro}"})

    return ThreadingHTTPServer(("127.0.0.1", porta), Manipulador)


def servir():
    servidor = criar_servidor()
    print(f"ARA 698 Barramento de Eventos em http://127.0.0.1:{PORTA} (só local)")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass
