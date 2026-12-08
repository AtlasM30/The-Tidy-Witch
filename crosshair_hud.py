"""Mira (ponto) no centro da tela.

O raio de interacao sai do centro da camera, entao o centro da tela e
exatamente onde o clique acerta. O ponto e desenhado pelo fragment shader
(`shaders/hudFragment.glsl`, modo 2) num pequeno quadrilatero, com tamanho em
pixels independente da resolucao e contorno escuro para aparecer sobre
qualquer fundo. Fica dourado e um pouco maior quando ha algo interagivel sob a
mira. Nenhum codigo GLSL neste arquivo.
"""
import ctypes

import numpy as np
from OpenGL.GL import *

from shader_utils import load_program

# Ajustes rapidos
DOT_RADIUS_PX = 4.0         # raio do ponto
DOT_RADIUS_AIMED_PX = 6.0   # raio quando ha um alvo
OUTLINE_PX = 1.8            # espessura do contorno escuro
COLOR_IDLE = (1.0, 1.0, 1.0)
COLOR_AIMED = (1.0, 0.78, 0.30)
MODE_DOT = 2


class CrosshairHUD:
    def __init__(self):
        self.program = load_program("hudVertex.glsl", "hudFragment.glsl")
        names = ("mode", "color", "radius", "outline", "alpha")
        self.loc = {n: glGetUniformLocation(self.program, n) for n in names}
        self.vao = glGenVertexArrays(1)
        self.vbo = glGenBuffers(1)
        glBindVertexArray(self.vao)
        glBindBuffer(GL_ARRAY_BUFFER, self.vbo)
        glBufferData(GL_ARRAY_BUFFER, 6 * 4 * 4, None, GL_DYNAMIC_DRAW)
        glEnableVertexAttribArray(0)
        glVertexAttribPointer(0, 2, GL_FLOAT, GL_FALSE, 16, ctypes.c_void_p(0))
        glEnableVertexAttribArray(1)
        glVertexAttribPointer(1, 2, GL_FLOAT, GL_FALSE, 16, ctypes.c_void_p(8))
        glBindBuffer(GL_ARRAY_BUFFER, 0)
        glBindVertexArray(0)

    def draw(self, screen_w, screen_h, aimed=False):
        if screen_w <= 0 or screen_h <= 0:
            return
        radius = DOT_RADIUS_AIMED_PX if aimed else DOT_RADIUS_PX
        half = radius + OUTLINE_PX + 2.0          # margem para a suavizacao
        nx, ny = 2.0 * half / screen_w, 2.0 * half / screen_h     # meio tamanho em NDC
        quad = np.array([                          # x, y (NDC), u, v (pixels locais)
            -nx, -ny, -half, -half,   nx, -ny, half, -half,   nx, ny, half, half,
            -nx, -ny, -half, -half,   nx, ny, half, half,    -nx, ny, -half, half,
        ], dtype=np.float32)

        glDisable(GL_DEPTH_TEST)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glUseProgram(self.program)
        glUniform1i(self.loc["mode"], MODE_DOT)
        glUniform4f(self.loc["color"], *(COLOR_AIMED if aimed else COLOR_IDLE), 1.0)
        glUniform1f(self.loc["radius"], radius)
        glUniform1f(self.loc["outline"], OUTLINE_PX)
        glUniform1f(self.loc["alpha"], 1.0)
        glBindVertexArray(self.vao)
        glBindBuffer(GL_ARRAY_BUFFER, self.vbo)
        glBufferData(GL_ARRAY_BUFFER, quad.nbytes, quad, GL_DYNAMIC_DRAW)
        glDrawArrays(GL_TRIANGLES, 0, 6)
        glBindBuffer(GL_ARRAY_BUFFER, 0)
        glBindVertexArray(0)
        glUseProgram(0)
        glDisable(GL_BLEND)
        glEnable(GL_DEPTH_TEST)

    def destroy(self):
        glDeleteBuffers(1, [self.vbo])
        glDeleteVertexArrays(1, [self.vao])
        glDeleteProgram(self.program)
