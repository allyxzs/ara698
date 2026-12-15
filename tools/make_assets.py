#!/usr/bin/env python3
"""Gera assets/logo.svg, print.png e demo.gif do ARA 698 (rio com
comportas e peneiras filtrando barcos-eventos) só com PIL."""
import math
import os

from PIL import Image, ImageDraw, ImageFont

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
BARCOS = [("pedido.criado", (49, 85, 110)), ("pedido.pago", (49, 85, 110)),
          ("estoque.baixo", (201, 138, 45)), ("sistema.erro", (181, 83, 60)),
          ("pedido.enviado", (49, 85, 110)), ("clima.alerta", (201, 138, 45)),
          ("sistema.critico", (126, 31, 31)), ("newsletter", (49, 85, 110))]


def fonte(tamanho, negrito=False):
    nome = "DejaVuSans-Bold.ttf" if negrito else "DejaVuSans.ttf"
    caminho = f"/usr/share/fonts/truetype/dejavu/{nome}"
    return ImageFont.truetype(caminho, tamanho) if os.path.exists(caminho) \
        else ImageFont.load_default()


def barco(d, x, y, rotulo, cor):
    d.polygon([(x - 54, y + 18), (x + 54, y + 18), (x + 38, y + 40), (x - 38, y + 40)],
              fill=(138, 90, 51), outline=(93, 60, 30))
    d.rectangle([x - 3, y - 36, x + 3, y + 18], fill=(93, 60, 30))
    d.polygon([(x + 3, y - 36), (x + 46, y - 6), (x + 3, y - 6)], fill=cor)
    d.text((x, y + 56), rotulo, font=fonte(14, True), fill=(23, 56, 74), anchor="mm")


def peneira(d, x, y, rotulo):
    d.ellipse([x - 58, y - 58, x + 58, y + 58], outline=(107, 74, 42), width=7)
    for dx in range(-40, 41, 16):
        d.line([x + dx, y - 50, x + dx, y + 50], fill=(138, 109, 59), width=2)
        d.line([x - 50, y + dx, x + 50, y + dx], fill=(138, 109, 59), width=2)
    d.text((x, y + 76), rotulo, font=fonte(15, True), fill=(23, 56, 74), anchor="mm")


def cena(deslocamento=0, largura=1100, altura=760):
    img = Image.new("RGB", (largura, altura), (220, 235, 240))
    d = ImageDraw.Draw(img)
    d.text((36, 24), "ARA 698 · Barramento de Eventos", font=fonte(34, True), fill=(23, 56, 74))
    d.text((36, 68), "um rio único e filtrável: comportas, peneiras e barcos-eventos",
           font=fonte(19), fill=(74, 107, 122))
    # rio
    d.rounded_rectangle([30, 120, largura - 30, altura - 110], 18,
                        fill=(94, 157, 179), outline=(107, 74, 42), width=7)
    for faixa in range(4):
        y = 200 + faixa * 118
        pontos = [(40 + i * 12, y + 14 * math.sin(i / 5 + faixa + deslocamento / 6))
                  for i in range(86)]
        d.line(pontos, fill=(255, 255, 255), width=3)
    # comportas
    for x, rotulo in ((70, "COMPORTA"), (largura - 220, "REPLAY")):
        d.rectangle([x, 132, x + 150, 168], fill=(201, 168, 106),
                    outline=(107, 74, 42), width=4)
        d.text((x + 75, 150), rotulo, font=fonte(16, True), fill=(23, 56, 74), anchor="mm")
    for i, (rotulo, cor) in enumerate(BARCOS):
        x = 170 + (i % 4) * 250 + (deslocamento * 4 if i % 2 == 0 else -deslocamento * 3)
        y = 250 + (i // 4) * 210
        barco(d, x, y, rotulo, cor)
    for x, rotulo in ((240, "auditoria *"), (550, "pedidos pedido.*"), (860, "alertas ≥ erro")):
        peneira(d, x, altura - 62, rotulo)
    return img


def main():
    assets = os.path.join(RAIZ, "assets")
    os.makedirs(assets, exist_ok=True)
    cena().save(os.path.join(assets, "print.png"))
    quadros = [cena(deslocamento=i % 12) for i in range(60)]
    quadros[0].save(os.path.join(assets, "demo.gif"), save_all=True,
                    append_images=quadros[1:], duration=250, loop=0)
    logo = """<svg xmlns="http://www.w3.org/2000/svg" width="240" height="240" viewBox="0 0 240 240">
<rect width="240" height="240" rx="24" fill="#5e9db3"/>
<path d="M0 70 Q60 50 120 70 T240 70" fill="none" stroke="#ffffff" stroke-width="5"/>
<path d="M0 180 Q60 160 120 180 T240 180" fill="none" stroke="#ffffff" stroke-width="5"/>
<g><path d="M62 128 L178 128 L156 158 L84 158 Z" fill="#8a5a33" stroke="#5d3c1e" stroke-width="4"/>
<rect x="116" y="58" width="8" height="70" fill="#5d3c1e"/>
<path d="M124 58 L186 104 L124 104 Z" fill="#b5533c"/></g>
<circle cx="52" cy="196" r="30" fill="none" stroke="#6b4a2a" stroke-width="6"/>
<path d="M34 196 H70 M52 178 V214" stroke="#8a6d3b" stroke-width="3"/>
</svg>
"""
    with open(os.path.join(assets, "logo.svg"), "w", encoding="utf-8") as f:
        f.write(logo)
    print("assets do ara698 gerados: logo.svg, print.png, demo.gif")


if __name__ == "__main__":
    main()
