from pathlib import Path

import numpy as np
from OpenGL.GL import *
from PIL import Image

# Pasta do atlas e das métricas
FONT_DIR = Path(__file__).resolve().parent / "fonts"
# Caractere usado quando a letra não existe no atlas
FALLBACK = "?"

# Fonte bitmap
class HudFont:
    def __init__(self):
        # Lê as métricas (ignora linhas vazias e comentários)
        lines = [l for l in (FONT_DIR / "hud_font.txt").read_text(encoding="utf-8").splitlines()
                 if l.strip() and not l.startswith("#")]
        # Linha 1: célula, colunas, margens e altura acima/abaixo da linha de base
        head = lines[0].split()
        (self.cell_w, self.cell_h, self.cols,
         self.pad_x, self.pad_y, self.ascent, self.descent) = (int(v) for v in head)
        # Linha 2: avanço horizontal de cada letra
        self.advance = [float(v) for v in lines[1].split()]
        self.size = self.ascent + self.descent         # corpo do atlas, em pixels
        # Caracteres do atlas, na ordem da grade (ASCII e Latin-1)
        self.codes = list(range(32, 127)) + list(range(160, 256))
        # Caractere -> posição na grade
        self.index = {chr(c): i for i, c in enumerate(self.codes)}

        # Decodifica o PNG (1 canal) para criar a textura
        with Image.open(FONT_DIR / "hud_font.png") as image:
            image = image.convert("L")
            self.atlas_w, self.atlas_h = image.size
            data = image.tobytes()
        # Textura do atlas na GPU (com mipmaps e bordas fixas)
        self.texture = glGenTextures(1)
        glBindTexture(GL_TEXTURE_2D, self.texture)
        previous = glGetIntegerv(GL_UNPACK_ALIGNMENT)
        glPixelStorei(GL_UNPACK_ALIGNMENT, 1)
        glTexImage2D(GL_TEXTURE_2D, 0, GL_R8, self.atlas_w, self.atlas_h, 0,
                     GL_RED, GL_UNSIGNED_BYTE, data)
        glPixelStorei(GL_UNPACK_ALIGNMENT, previous)
        glGenerateMipmap(GL_TEXTURE_2D)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR_MIPMAP_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        glBindTexture(GL_TEXTURE_2D, 0)

    # -- medidas (em pixels de tela, para um corpo `px`) --------------------
    # Posição do caractere no atlas
    def _glyph(self, ch):
        return self.index.get(ch, self.index[FALLBACK])

    # Largura de uma linha, em pixels
    def line_width(self, line, px):
        scale = px / self.size
        return sum(self.advance[self._glyph(ch)] for ch in line) * scale

    # Altura de uma linha (corpo + espaçamento)
    def line_height(self, px):
        return px + 4.0 * px / self.size

    def measure(self, text, px):
        """(largura, altura) do bloco de texto, com varias linhas separadas por \\n."""
        lines = text.split("\n")
        width = max(self.line_width(l, px) for l in lines)
        height = self.line_height(px) * len(lines) - 4.0 * px / self.size
        return width, height

    # -- geometria ----------------------------------------------------------
    def layout(self, text, px, left, top, align="center", block_width=None):
        """Quadrilateros das letras.

        Devolve um array (n, 4) de floats: x, y em pixels (origem no canto
        superior esquerdo da tela, y para baixo) e u, v no atlas, 6 vertices por
        letra. `left`/`top` e o canto do bloco; `align` alinha cada linha dentro
        de `block_width`.
        """
        # Fator entre o corpo pedido e o corpo do atlas
        scale = px / self.size
        # Largura do bloco, usada para alinhar cada linha
        width = block_width if block_width is not None else self.measure(text, px)[0]
        out = []
        y = top
        for line in text.split("\n"):
            # Início da linha: centralizada no bloco ou à esquerda
            x = left + (width - self.line_width(line, px)) / 2.0 if align == "center" else left
            for ch in line:
                i = self._glyph(ch)
                # Célula da letra na grade e UV correspondente no atlas
                col, row = i % self.cols, i // self.cols
                u0, v0 = col * self.cell_w / self.atlas_w, row * self.cell_h / self.atlas_h
                u1, v1 = u0 + self.cell_w / self.atlas_w, v0 + self.cell_h / self.atlas_h
                # Quadrado da letra em pixels (inclui a margem do atlas)
                x0, y0 = x - self.pad_x * scale, y - self.pad_y * scale
                x1, y1 = x0 + self.cell_w * scale, y0 + self.cell_h * scale
                # Dois triângulos por letra
                out += [(x0, y0, u0, v0), (x1, y0, u1, v0), (x1, y1, u1, v1),
                        (x0, y0, u0, v0), (x1, y1, u1, v1), (x0, y1, u0, v1)]
                x += self.advance[i] * scale
            y += self.line_height(px)
        return np.array(out, dtype=np.float32).reshape(-1, 4)

    # Libera a textura
    def destroy(self):
        glDeleteTextures(1, [self.texture])
