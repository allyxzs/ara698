import json
import os
import subprocess
import sys
import threading
import unittest
import urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from barramento_eventos.cli import gerar_grafico
from barramento_eventos.core import (Assinante, Barramento, ErroBarramento,
                                     barramento_demo, linhas_demo, mascarar)
from barramento_eventos.server import criar_servidor
from barramento_eventos.web import pagina

RAIZ = os.path.join(os.path.dirname(__file__), "..")


class TestNucleo(unittest.TestCase):
    def test_demo_deterministica_e_totais(self):
        self.assertEqual(linhas_demo(), linhas_demo())
        rio, _ = barramento_demo()
        m = rio.metricas()
        self.assertEqual(m["eventos"], 8)
        # auditoria 8 + pedidos 3 + alertas 2 + legado 0 = 13
        self.assertEqual(m["entregas"], 13)
        self.assertEqual(m["dead_letter"], 1)  # estoque.baixo no legado quebrado
        self.assertEqual(m["retries"], 2)
        self.assertEqual(m["recebidos_por_assinante"]["pedidos"], 3)

    def test_filtros_topico_fonte_severidade_contem(self):
        rio = Barramento()
        rio.assinar(Assinante("a", padrao_topico="pedido.*", fonte="loja"))
        rio.assinar(Assinante("b", severidade_minima="erro"))
        rio.assinar(Assinante("c", contem="caneca"))
        r = rio.publicar("pedido.criado", "loja", {"item": "caneca"}, "info")
        self.assertEqual(r["entregues"], ["a", "c"])
        r = rio.publicar("sistema.erro", "api", {}, "critico")
        self.assertEqual(r["entregues"], ["b"])

    def test_sem_assinante_vai_para_dead_letter(self):
        rio = Barramento()
        rio.assinar(Assinante("so-pedidos", padrao_topico="pedido.*"))
        r = rio.publicar("clima.alerta", "sensores", {}, "aviso")
        self.assertEqual(r["dead_letter"], ["sem-assinante"])
        self.assertEqual(rio.dead_letter[0]["motivo"], "sem-assinante")

    def test_retry_ate_dead_letter(self):
        rio = Barramento(max_tentativas=3)
        rio.assinar(Assinante("quebrado", falhar=True))
        r = rio.publicar("estoque.baixo", "estoque", {}, "aviso")
        self.assertEqual(r["entregues"], [])
        self.assertEqual(rio.dead_letter[0]["tentativas"], 3)
        self.assertEqual(rio.metricas()["retries"], 2)

    def test_replay_com_filtros(self):
        rio, _ = barramento_demo()
        self.assertEqual(len(rio.replay(padrao_topico="pedido.*")), 3)
        self.assertEqual([e["sequencia"] for e in rio.replay(desde_sequencia=7)], [7, 8])
        self.assertEqual(len(rio.replay(severidade_minima="erro")), 2)
        with self.assertRaises(ErroBarramento):
            rio.replay(severidade_minima="urgente")

    def test_validacoes(self):
        rio = Barramento()
        with self.assertRaises(ErroBarramento):
            rio.publicar("Tópico Inválido!", "loja")
        with self.assertRaises(ErroBarramento):
            rio.publicar("ok.topico", "")
        with self.assertRaises(ErroBarramento):
            rio.publicar("ok.topico", "loja", severidade="urgente")
        rio.assinar(Assinante("a"))
        with self.assertRaises(ErroBarramento):
            rio.assinar(Assinante("a"))
        with self.assertRaises(ErroBarramento):
            Barramento(max_tentativas=0)

    def test_mascara_segredos(self):
        self.assertEqual(mascarar({"token": "x", "ok": [{"senha": "y"}]}),
                         {"token": "***", "ok": [{"senha": "***"}]})
        rio, _ = barramento_demo()
        self.assertNotIn("nao-vaza", json.dumps([e.para_dict() for e in rio.eventos]))

    def test_grafico_deterministico(self):
        self.assertEqual(gerar_grafico(), gerar_grafico())
        self.assertIn("auditoria", gerar_grafico())

    def test_pagina_tem_rio_comportas_e_peneiras(self):
        html = pagina()
        for trecho in ("COMPORTA", "peneira", "pedido.criado", "127.0.0.1:6980"):
            self.assertIn(trecho, html)


class TestServidorECli(unittest.TestCase):
    def test_servidor_health_demo_publicar_replay(self):
        servidor = criar_servidor(porta=0)
        porta = servidor.server_address[1]
        fio = threading.Thread(target=servidor.serve_forever, daemon=True)
        fio.start()
        base = f"http://127.0.0.1:{porta}"
        try:
            with urllib.request.urlopen(base + "/api/health") as r:
                self.assertEqual(json.load(r),
                                 {"ok": True, "agente": "ara698", "porta": 6980})
            with urllib.request.urlopen(base + "/api/demo") as r:
                self.assertEqual(json.load(r)["metricas"]["eventos"], 8)
            pedido = urllib.request.Request(
                base + "/api/publicar",
                data=json.dumps({"topico": "pedido.criado", "fonte": "loja",
                                 "payload": {"token": "x"}}).encode(),
                headers={"content-type": "application/json"}, method="POST")
            with urllib.request.urlopen(pedido) as r:
                corpo = json.load(r)
            self.assertIn("pedidos", corpo["entregues"])
            self.assertEqual(corpo["evento"]["payload"]["token"], "***")
            with urllib.request.urlopen(base + "/api/replay?topico=pedido.*") as r:
                self.assertEqual(len(json.load(r)["eventos"]), 4)
            with urllib.request.urlopen(base + "/") as r:
                self.assertIn("Barramento de Eventos", r.read().decode())
        finally:
            servidor.shutdown()

    def test_cli_demo_publicar_exemplo_e_versao(self):
        def rodar(*args):
            return subprocess.run([sys.executable, os.path.join(RAIZ, "bin", "ara698"), *args],
                                  capture_output=True, text=True, check=True).stdout
        self.assertIn("ARA 698", rodar("demo"))
        self.assertIn("ara698 1.0.0", rodar("--version"))
        saida = rodar("publicar", os.path.join(RAIZ, "exemplo", "eventos.json"))
        self.assertIn("total: 3 eventos", saida)
        self.assertIn("pedido.criado", rodar("replay", "pedido.*"))


if __name__ == "__main__":
    unittest.main()
