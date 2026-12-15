"""Página do ARA 698: rio com comportas e peneiras filtrando barcos-eventos."""
from .core import barramento_demo

_CORES = {"info": "#31556e", "aviso": "#c98a2d", "erro": "#b5533c", "critico": "#7e1f1f"}


def _barco(e, x, y):
    cor = _CORES[e["severidade"]]
    return f"""
    <g transform="translate({x},{y})">
      <path d="M-52 18 L52 18 L36 38 L-36 38 Z" fill="#8a5a33" stroke="#5d3c1e" stroke-width="2"/>
      <rect x="-3" y="-34" width="6" height="52" fill="#5d3c1e"/>
      <path d="M3 -34 L44 -6 L3 -6 Z" fill="{cor}"/>
      <text y="56" text-anchor="middle" font-family="monospace" font-size="12" fill="#17384a">#{e['sequencia']} {e['topico']}</text>
      <text y="71" text-anchor="middle" font-family="monospace" font-size="10" fill="#4a6b7a">{e['fonte']} · {e['severidade']}</text>
    </g>"""


def pagina():
    rio, _ = barramento_demo()
    barcos = "".join(
        _barco(e.para_dict(), 130 + (i % 4) * 235, 150 + (i // 4) * 175)
        for i, e in enumerate(rio.eventos))
    peneiras = "".join(
        f'<div class="peneira"><strong>{a.nome}</strong><span>filtro {a.padrao_topico}'
        f' · severidade ≥ {a.severidade_minima}</span>'
        f'<em>{len(a.recebidos)} barcos retidos</em></div>'
        for a in rio.assinantes)
    m = rio.metricas()
    return f"""<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ARA 698 · Barramento de Eventos</title>
<style>
  body{{margin:0;background:#dcebf0;color:#17384a;font-family:Georgia,serif}}
  header{{padding:22px 28px 2px}} h1{{margin:0;font-size:30px}}
  header p{{margin:6px 0 0;font-style:italic;color:#4a6b7a}}
  main{{display:flex;flex-wrap:wrap;gap:18px;padding:16px 28px 30px;align-items:flex-start}}
  .rio{{background:linear-gradient(#9fd0dd,#5e9db3 55%,#3d7d96);border:6px solid #6b4a2a;
        border-radius:14px;box-shadow:0 14px 30px #17384a33}}
  .painel{{background:#f7f1df;border:2px solid #6b4a2a;border-radius:8px;padding:16px 18px;width:320px}}
  .painel h2{{margin:0 0 10px;font-size:19px;border-bottom:1px dashed #6b4a2a;padding-bottom:6px}}
  .peneira{{border:2px dashed #8a6d3b;border-radius:6px;padding:8px 10px;margin:8px 0;background:#fffaf0}}
  .peneira strong,.peneira span,.peneira em{{display:block}}
  .peneira span{{font-family:monospace;font-size:12px;color:#4a6b7a}}
  .peneira em{{font-size:13px;color:#b5533c}}
  label{{display:block;font-family:monospace;font-size:12px;margin:10px 0 3px;color:#4a6b7a}}
  input,select{{width:100%;box-sizing:border-box;padding:7px;background:#fffaf0;
    border:1px solid #6b4a2a;border-radius:4px;font-family:monospace}}
  button{{margin-top:14px;width:100%;padding:10px;background:#31556e;color:#f7f1df;
    border:2px solid #17384a;border-radius:4px;font-family:Georgia,serif;font-size:16px;cursor:pointer}}
  pre{{background:#17384a;color:#dcebf0;padding:11px;border-radius:4px;font-size:12px;
       white-space:pre-wrap;min-height:58px}}
  .nota{{font-size:13px;color:#4a6b7a}}
</style></head><body>
<header><h1>ARA 698 · Barramento de Eventos</h1>
<p>Eventos de todos os sistemas num rio único e filtrável — comportas, peneiras e barcos-eventos.</p></header>
<main>
  <svg class="rio" width="980" height="560" viewBox="0 0 980 560" role="img"
       aria-label="Rio com oito barcos-eventos descendo entre comportas">
    <path d="M0 96 Q 245 66 490 96 T 980 96" fill="none" stroke="#ffffff88" stroke-width="5"/>
    <path d="M0 300 Q 245 270 490 300 T 980 300" fill="none" stroke="#ffffff66" stroke-width="5"/>
    <path d="M0 500 Q 245 470 490 500 T 980 500" fill="none" stroke="#ffffff55" stroke-width="5"/>
    <g font-family="monospace" font-size="12" fill="#17384a">
      <rect x="18" y="18" width="150" height="34" fill="#c9a86a" stroke="#6b4a2a" stroke-width="3"/>
      <text x="93" y="40" text-anchor="middle">COMPORTA · entrada</text>
      <rect x="812" y="18" width="150" height="34" fill="#c9a86a" stroke="#6b4a2a" stroke-width="3"/>
      <text x="887" y="40" text-anchor="middle">COMPORTA · replay</text>
    </g>
    {barcos}
    <text x="490" y="540" text-anchor="middle" font-family="monospace" font-size="13" fill="#f7f1df">
      {m['eventos']} eventos · {m['entregas']} entregas · {m['dead_letter']} na dead-letter (margem)</text>
  </svg>
  <section class="painel">
    <h2>Peneiras (assinantes)</h2>
    {peneiras}
    <h2 style="margin-top:18px">Soltar um barco</h2>
    <label for="topico">tópico</label><input id="topico" value="pedido.criado">
    <label for="fonte">fonte</label><input id="fonte" value="loja">
    <label for="sev">severidade</label>
    <select id="sev"><option>info</option><option>aviso</option><option>erro</option><option>critico</option></select>
    <label for="payload">payload (JSON, segredos mascarados)</label>
    <input id="payload" value='{{"pedido":102,"token":"nao-vaza"}}'>
    <button id="publicar" type="button">Publicar no rio</button>
    <pre id="saida">O barco desce e cada peneira retém o que o filtro dela aceita.</pre>
    <p class="nota">Barramento local em memória, servidor só em 127.0.0.1:6980. Nada é enviado para fora.</p>
  </section>
</main>
<script>
document.getElementById('publicar').addEventListener('click', async () => {{
  const saida = document.getElementById('saida');
  let payload = {{}};
  try {{ payload = JSON.parse(document.getElementById('payload').value || '{{}}'); }}
  catch {{ saida.textContent = 'payload não é JSON válido'; return; }}
  const r = await fetch('/api/publicar', {{method:'POST', headers:{{'content-type':'application/json'}},
    body: JSON.stringify({{topico:document.getElementById('topico').value,
      fonte:document.getElementById('fonte').value,
      severidade:document.getElementById('sev').value, payload}})}});
  saida.textContent = JSON.stringify(await r.json(), null, 2);
}});
</script>
</body></html>"""
