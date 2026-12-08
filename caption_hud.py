"""Legenda 2D"""

import ctypes

import numpy as np
from OpenGL.GL import *

from hud_font import HudFont
from shader_utils import load_program

# Modos do hudFragment.glsl
MODE_TEXT, MODE_PANEL = 0, 1
PAD_X, PAD_Y = 30.0, 18.0          # margem interna do painel, em pixels
PANEL_RADIUS = 18.0
PANEL_FILL = (0.07, 0.04, 0.11, 0.80)
PANEL_OUTLINE = (0.84, 0.62, 0.29, 1.0)
TEXT_COLOR = (1.0, 0.957, 0.839, 1.0)


# Caixa de texto na tela (legenda, contador ou mensagem final)
class CaptionHUD:
    def __init__(self, font_size=34, align="center", anchor="bottom"):
        """anchor: "bottom" (terco inferior), "topleft" (contador) ou "center" (final)."""
        self.font_size = font_size
        self.align = align
        self.anchor = anchor
        # Fonte (atlas) e programa do HUD
        self.font = HudFont()
        self.program = load_program("hudVertex.glsl", "hudFragment.glsl")
        # Uniforms do hudFragment.glsl
        names = ("mode", "fontAtlas", "color", "outlineColor", "halfSizePx",
                 "radius", "outline", "alpha")
        self.loc = {n: glGetUniformLocation(self.program, n) for n in names}
        # VAO/VBO dinâmicos: painel e letras são reenviados a cada desenho
        self.vao = glGenVertexArrays(1)
        self.vbo = glGenBuffers(1)
        glBindVertexArray(self.vao)
        glBindBuffer(GL_ARRAY_BUFFER, self.vbo)
        glBufferData(GL_ARRAY_BUFFER, 16, None, GL_DYNAMIC_DRAW)
        glEnableVertexAttribArray(0)
        glVertexAttribPointer(0, 2, GL_FLOAT, GL_FALSE, 16, ctypes.c_void_p(0))
        glEnableVertexAttribArray(1)
        glVertexAttribPointer(1, 2, GL_FLOAT, GL_FALSE, 16, ctypes.c_void_p(8))
        glBindBuffer(GL_ARRAY_BUFFER, 0)
        glBindVertexArray(0)

    # Envia os vértices e desenha triângulos
    def _upload_and_draw(self, vertices):
        glBindBuffer(GL_ARRAY_BUFFER, self.vbo)
        glBufferData(GL_ARRAY_BUFFER, vertices.nbytes, vertices, GL_DYNAMIC_DRAW)
        glDrawArrays(GL_TRIANGLES, 0, len(vertices))
        glBindBuffer(GL_ARRAY_BUFFER, 0)

    def geometry(self, text, screen_w, screen_h):
        """Dados puros (sem chamadas OpenGL): vertices do painel e das letras.

        Devolve (painel, letras, meio_largura_px, meio_altura_px); cada vertice
        e (x_ndc, y_ndc, u, v).
        """
        # Tamanho do texto e da caixa (texto + margem)
        text_w, text_h = self.font.measure(text, self.font_size)
        box_w, box_h = text_w + 2 * PAD_X, text_h + 2 * PAD_Y
        # Posição da caixa conforme a âncora
        if self.anchor == "topleft":
            left, top = 18.0, 18.0                         # pixels ate a borda da janela
        elif self.anchor == "center":
            left = (screen_w - box_w) / 2.0                # centro exato da tela
            top = (screen_h - box_h) / 2.0
        else:
            left = (screen_w - box_w) / 2.0                # centrada
            top = 0.79 * screen_h - box_h / 2.0            # centro a 79% da altura (terco inferior)

        def ndc(x, y):                                     # pixels (y para baixo) -> NDC
            return 2.0 * x / screen_w - 1.0, 1.0 - 2.0 * y / screen_h

        # Cantos da caixa em NDC
        x0, y0 = ndc(left, top)
        x1, y1 = ndc(left + box_w, top + box_h)
        hw, hh = box_w / 2.0, box_h / 2.0
        # Painel: 2 triângulos; UV = pixels locais a partir do centro (usado no SDF dos cantos)
        panel = np.array([
            x0, y1, -hw, -hh,   x1, y1, hw, -hh,   x1, y0, hw, hh,    # u, v = pixels locais
            x0, y1, -hw, -hh,   x1, y0, hw, hh,    x0, y0, -hw, hh,   # a partir do centro
        ], dtype=np.float32).reshape(-1, 4)

        # Quadrados das letras dentro da caixa
        glyphs = self.font.layout(text, self.font_size, left + PAD_X, top + PAD_Y,
                                  self.align, block_width=text_w)
        # Pixels -> NDC
        glyphs[:, 0], glyphs[:, 1] = ndc(glyphs[:, 0], glyphs[:, 1])
        return panel, glyphs, hw, hh

    # Desenha o painel e, por cima, o texto (alpha = fade)
    def draw(self, text, alpha, screen_w, screen_h):
        if not text or alpha <= 0.0 or screen_w <= 0 or screen_h <= 0:
            return
        panel, glyphs, hw, hh = self.geometry(text, screen_w, screen_h)

        glDisable(GL_DEPTH_TEST)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glUseProgram(self.program)
        glUniform1f(self.loc["alpha"], float(alpha))
        glBindVertexArray(self.vao)

        # 1º passo: painel de fundo
        glUniform1i(self.loc["mode"], MODE_PANEL)
        glUniform4f(self.loc["color"], *PANEL_FILL)
        glUniform4f(self.loc["outlineColor"], *PANEL_OUTLINE)
        glUniform2f(self.loc["halfSizePx"], hw, hh)
        glUniform1f(self.loc["radius"], PANEL_RADIUS)
        glUniform1f(self.loc["outline"], 2.0)
        self._upload_and_draw(panel)

        # 2º passo: letras (cobertura do atlas)
        glUniform1i(self.loc["mode"], MODE_TEXT)
        glUniform4f(self.loc["color"], *TEXT_COLOR)
        glActiveTexture(GL_TEXTURE0)
        glBindTexture(GL_TEXTURE_2D, self.font.texture)
        glUniform1i(self.loc["fontAtlas"], 0)
        self._upload_and_draw(glyphs)

        glBindTexture(GL_TEXTURE_2D, 0)
        glBindVertexArray(0)
        glUseProgram(0)
        glDisable(GL_BLEND)
        glEnable(GL_DEPTH_TEST)

    # Libera fonte, buffers e programa
    def destroy(self):
        self.font.destroy()
        glDeleteBuffers(1, [self.vbo])
        glDeleteVertexArrays(1, [self.vao])
        glDeleteProgram(self.program)

