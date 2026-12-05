"""Mira (ponto) no centro da tela.

O raio de interacao sai do centro da camera, entao o centro da tela e
exatamente onde o clique acerta. O ponto e desenhado por shader num pequeno
quadrilatero (tamanho em pixels, independente da resolucao/proporcao), com
contorno escuro para aparecer sobre qualquer fundo. Fica dourado e um pouco
maior quando ha algo interagivel sob a mira.
"""
import numpy as np
from OpenGL.GL import *
import OpenGL.GL.shaders as gls

# Ajustes rapidos
DOT_RADIUS_PX = 4.0         # raio do ponto
DOT_RADIUS_AIMED_PX = 6.0   # raio quando ha um alvo
OUTLINE_PX = 1.8            # espessura do contorno escuro
COLOR_IDLE = (1.0, 1.0, 1.0)
COLOR_AIMED = (1.0, 0.78, 0.30)

_VERTEX = """
#version 460 core
layout(location = 0) in vec2 a_pos;
out vec2 local;
uniform vec2 halfSizeNdc;
uniform vec2 halfSizePx;
void main() {
    local = a_pos * halfSizePx;                 // posicao em pixels do centro
    gl_Position = vec4(a_pos * halfSizeNdc, 0.0, 1.0);
}
"""

_FRAGMENT = """
#version 460 core
in vec2 local;
uniform float radius;
uniform float outline;
uniform vec3 dotColor;
out vec4 fragColor;
void main() {
    float d = length(local);
    float edge = fwidth(d);
    float inner = 1.0 - smoothstep(radius - edge, radius + edge, d);
    float outer = 1.0 - smoothstep(radius + outline - edge, radius + outline + edge, d);
    if (outer <= 0.0) discard;
    vec3 color = mix(vec3(0.05, 0.03, 0.08), dotColor, inner);
    fragColor = vec4(color, max(outer * 0.85, inner));
}
"""


class CrosshairHUD:
    def __init__(self):
        self.program = gls.compileProgram(
            gls.compileShader(_VERTEX, GL_VERTEX_SHADER),
            gls.compileShader(_FRAGMENT, GL_FRAGMENT_SHADER),
        )
        names = ("halfSizeNdc", "halfSizePx", "radius", "outline", "dotColor")
        self.loc = {n: glGetUniformLocation(self.program, n) for n in names}
        quad = np.array([-1, -1, 1, -1, 1, 1, -1, -1, 1, 1, -1, 1], dtype=np.float32)
        self.vao = glGenVertexArrays(1)
        self.vbo = glGenBuffers(1)
        glBindVertexArray(self.vao)
        glBindBuffer(GL_ARRAY_BUFFER, self.vbo)
        glBufferData(GL_ARRAY_BUFFER, quad.nbytes, quad, GL_STATIC_DRAW)
        glEnableVertexAttribArray(0)
        glVertexAttribPointer(0, 2, GL_FLOAT, GL_FALSE, 8, None)
        glBindBuffer(GL_ARRAY_BUFFER, 0)
        glBindVertexArray(0)

    def draw(self, screen_w, screen_h, aimed=False):
        if screen_w <= 0 or screen_h <= 0:
            return
        radius = DOT_RADIUS_AIMED_PX if aimed else DOT_RADIUS_PX
        half = radius + OUTLINE_PX + 2.0        # margem para a suavizacao
        glDisable(GL_DEPTH_TEST)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glUseProgram(self.program)
        glUniform2f(self.loc["halfSizeNdc"], 2.0 * half / screen_w, 2.0 * half / screen_h)
        glUniform2f(self.loc["halfSizePx"], half, half)
        glUniform1f(self.loc["radius"], radius)
        glUniform1f(self.loc["outline"], OUTLINE_PX)
        glUniform3f(self.loc["dotColor"], *(COLOR_AIMED if aimed else COLOR_IDLE))
        glBindVertexArray(self.vao)
        glDrawArrays(GL_TRIANGLES, 0, 6)
        glBindVertexArray(0)
        glUseProgram(0)
        glDisable(GL_BLEND)
        glEnable(GL_DEPTH_TEST)

    def destroy(self):
        glDeleteBuffers(1, [self.vbo])
        glDeleteVertexArrays(1, [self.vao])
        glDeleteProgram(self.program)
