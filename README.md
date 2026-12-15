# ARA 698 · Barramento de Eventos

![Demonstração do rio: barcos-eventos descendo a correnteza entre as comportas, rumo às peneiras](assets/demo.gif)

<p align="center"><img src="assets/logo.svg" width="110" alt="Logo do ARA 698: barco-evento de vela vermelha descendo o rio, com uma peneira na margem"></p>

**Eventos de todos os sistemas num rio único e filtrável — publica, assina com filtro, repete o que passou e recolhe o que encalhou.**

Cada sistema solta seus eventos como barcos no mesmo rio: `pedido.criado`,
`sistema.erro`, `estoque.baixo`. Quem se interessa põe uma **peneira**
(assinante com filtro de tópico, fonte, severidade mínima e trecho) e
retém só os barcos que casam. O que ninguém retém — ou cuja entrega
falha mesmo depois do retry — encalha na **dead-letter**, com motivo e
número de tentativas, em vez de sumir correnteza abaixo. E a comporta do
**replay** deixa repetir o rio a partir de qualquer ponto.

É o agente **698** da família ARA **6xx de Automação & Integrações**:
Python só com a biblioteca padrão, local e privado, sem nuvem, sem
conta, sem telemetria, zero dependências.

## O que ele faz

- **Publica/assina com filtros** — padrão de tópico com curinga
  (`pedido.*`, `*`), fonte exata, severidade mínima
  (`info` < `aviso` < `erro` < `critico`) e trecho contido no payload.
- **Sequência e replay** — cada evento ganha um número de sequência;
  `replay` repete a partir de uma sequência, com os mesmos filtros.
- **Dead-letter honesta** — evento sem nenhum assinante interessado e
  entrega que falha após o retry (3 tentativas por padrão) vão para a
  dead-letter com motivo (`sem-assinante`/`entrega-falhou`) e tentativas.
- **Métricas do rio** — eventos, entregas, retries, dead-letter e
  contagens por tópico, fonte, severidade e assinante.
- **Máscara de segredos** — `token`, `senha`, `api_key` e afins viram
  `***` recursivamente antes de o evento ser guardado.
- **Validação** — tópico fora do formato, fonte vazia e severidade
  desconhecida são recusados com explicação.

## Demo (saída real, determinística e offline)

```text
$ ./bin/ara698 demo
ARA 698 · Barramento de Eventos — rio único e filtrável (demo offline, 2026-12-15)
#1 pedido.criado [info] de loja → auditoria, pedidos
#2 pedido.pago [info] de pagamentos → auditoria, pedidos
#3 estoque.baixo [aviso] de estoque → auditoria · dead-letter: legado-quebrado
#4 sistema.erro [erro] de api → auditoria, alertas
#5 pedido.enviado [info] de logistica → auditoria, pedidos
#6 clima.alerta [aviso] de sensores → auditoria
#7 sistema.critico [critico] de api → auditoria, alertas
#8 newsletter.enviada [info] de marketing → auditoria
replay de pedido.*: 3 eventos
total: 8 eventos, 13 entregas, 2 retries, 1 na dead-letter
segredo do payload mascarado como *** antes de guardar
```

As quatro peneiras da demo: `auditoria` (tudo), `pedidos` (`pedido.*`),
`alertas` (severidade ≥ erro) e `legado-quebrado` (`estoque.*`, com
falha simulada para mostrar retry e dead-letter).

![Print do rio com os oito barcos-eventos, as comportas e as peneiras](assets/print.png)

![Gráfico de barcos retidos por peneira na demo](assets/grafico.svg)

## Como rodar

Requer Python 3.10+. Sem `pip install`: zero dependências.

```bash
./bin/ara698 demo                             # rio simulado
./bin/ara698 publicar exemplo/eventos.json    # suas peneiras, seus eventos
./bin/ara698 replay 'pedido.*'                # repete só os pedidos da demo
./bin/ara698 grafico assets/grafico.svg       # gráfico determinístico
./bin/ara698 serve                            # rio em http://127.0.0.1:6980
./bin/ara698 --version
make check                                    # testes + gráfico byte a byte
```

O arquivo de exemplo declara `assinantes` (nome, padrão de tópico,
severidade mínima…) e `eventos` (tópico, fonte, severidade, payload) —
ver `exemplo/eventos.json`.

## API (só 127.0.0.1:6980)

| Rota | O que devolve |
|---|---|
| `GET /` | o rio com comportas, peneiras e barcos-eventos |
| `GET /api/health` | `{"ok":true,"agente":"ara698","porta":6980}` |
| `GET /api/demo` | linhas e métricas da demo |
| `GET /api/metricas` | métricas do rio ao vivo |
| `GET /api/replay?desde=1&topico=pedido.*&severidade=info` | eventos repetidos com filtro |
| `GET /api/dead-letter` | eventos encalhados, com motivo e tentativas |
| `POST /api/publicar` | `{"topico":"pedido.criado","fonte":"loja","payload":{...}}` → entregas e dead-letter |
| `POST /api/assinar` | põe uma peneira nova no rio |

## Testes

```bash
python3 -m unittest discover -s tests -v
```

Cobrem filtros combinados, dead-letter sem assinante, retry até
encalhar, replay com filtros, validações, máscara de segredos,
demo/gráfico determinísticos, servidor (health/demo/publicar/replay/
página) e a CLI no exemplo. O CI (`.github/workflows/ci.yml`,
ubuntu-24.04) roda testes, demo, exemplo e o diff do gráfico.

## Privacidade

Local e privado por construção: o servidor escuta só em
`127.0.0.1:6980`, o barramento vive em memória, não há CDN, telemetria
nem chamada de rede — nenhum evento é enviado para sistema nenhum de
verdade. Segredos no payload são mascarados antes de serem guardados
ou exibidos.

## Licença

MIT — Copyright (c) 2026 allyxzs. Ver [LICENSE](LICENSE).
