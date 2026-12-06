"""Legenda na tela (HUD 2D) para falas curtas, como a do quadro.

O texto e desenhado uma vez com Pillow numa textura RGBA (caixa escura
arredondada + texto) e exibido num quadrilatero em coordenadas NDC, com
blending e opacidade controlada pelo GameState (fade de entrada/saida).
Usa shader proprio, sem depender do pipeline dos modelos.
"""
import ctypes
import numpy as np
from OpenGL.GL import *
import OpenGL.GL.shaders as gls
from PIL import Image, ImageDraw, ImageFont

_VERTEX = """
#version 460 core
layout(location = 0) in vec2 a_pos;
layout(location = 1) in vec2 a_uv;
out vec2 uv;
void main() {
    uv = a_uv;
    gl_Position = vec4(a_pos, 0.0, 1.0);
}
"""

_FRAGMENT = """
#version 460 core
in vec2 uv;
uniform sampler2D captionTexture;
uniform float alpha;
out vec4 fragColor;
void main() {
    vec4 t = texture(captionTexture, uv);
    fragColor = vec4(t.rgb, t.a * alpha);
}
"""

_FONT_CANDIDATES = (
    "arialbd.ttf", "Arial Bold.ttf", "arial.ttf", "segoeui.ttf",
    "DejaVuSans-Bold.ttf", "DejaVuSans.ttf", "LiberationSans-Bold.ttf",
    "/System/Library/Fonts/Helvetica.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
)


def _load_font(size):
    for name in _FONT_CANDIDATES:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    try:
        return ImageFont.load_default(size)     # Pillow >= 10.1
    except TypeError:
        return ImageFont.load_default()


def _render_caption(text, font_size=34, align="center"):
    """Caixa escura arredondada com o texto (aceita varias linhas com \n)."""
    font = _load_font(font_size)
    lines = text.split("\n")
    probe = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    ascent, descent = font.getmetrics()
    line_h = ascent + descent + 4
    widths = []
    for line in lines:
        left, _, right, _ = probe.textbbox((0, 0), line, font=font)
        widths.append((left, right - left))
    text_w = max(w for _, w in widths)
    text_h = line_h * len(lines) - 4
    pad_x, pad_y = 30, 18
    width, height = text_w + 2 * pad_x, text_h + 2 * pad_y
    image = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((0, 0, width - 1, height - 1), radius=18,
                           fill=(18, 10, 28, 205),
                           outline=(214, 158, 74, 255), width=2)
    for i, line in enumerate(lines):
        left, w = widths[i]
        x = pad_x + ((text_w - w) // 2 if align == "center" else 0)
        draw.text((x - left, pad_y + i * line_h), line, font=font,
                  fill=(255, 244, 214, 255))
    return image


class CaptionHUD:
    def __init__(self, font_size=34, align="center", anchor="bottom"):
        """anchor: "bottom" (centrada no terco inferior) ou "topleft" (contador)."""
        self.font_size = font_size
        self.align = align
        self.anchor = anchor
        self.program = gls.compileProgram(
            gls.compileShader(_VERTEX, GL_VERTEX_SHADER),
            gls.compileShader(_FRAGMENT, GL_FRAGMENT_SHADER),
        )
        self.alpha_loc = glGetUniformLocation(self.program, "alpha")
        self.texture_loc = glGetUniformLocation(self.program, "captionTexture")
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
        self.texture = None
        self.text = None
        self.size = (1, 1)

    def _set_text(self, text):
        image = _render_caption(text, self.font_size, self.align)
        self.size = image.size
        data = image.tobytes()          # linha 0 = topo da imagem
        if self.texture is None:
            self.texture = glGenTextures(1)
        glBindTexture(GL_TEXTURE_2D, self.texture)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        previous = glGetIntegerv(GL_UNPACK_ALIGNMENT)
        glPixelStorei(GL_UNPACK_ALIGNMENT, 1)
        glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, image.width, image.height, 0,
                     GL_RGBA, GL_UNSIGNED_BYTE, data)
        glPixelStorei(GL_UNPACK_ALIGNMENT, previous)
        glBindTexture(GL_TEXTURE_2D, 0)
        self.text = text

    def draw(self, text, alpha, screen_w, screen_h):
        if not text or alpha <= 0.0 or screen_w <= 0 or screen_h <= 0:
            return
        if text != self.text:
            self._set_text(text)
        # Tamanho em pixels -> NDC; centrada, no terco inferior da tela.
        half_w = self.size[0] / screen_w
        half_h = self.size[1] / screen_h
        if self.anchor == "topleft":
            margin = 18.0                    # pixels ate a borda da janela
            cx = -1.0 + 2.0 * margin / screen_w + half_w
            cy = 1.0 - 2.0 * margin / screen_h - half_h
        else:
            cx, cy = 0.0, -0.58
        x0, x1, y0, y1 = cx - half_w, cx + half_w, cy - half_h, cy + half_h
        quad = np.array([
            x0, y0, 0.0, 1.0,   x1, y0, 1.0, 1.0,   x1, y1, 1.0, 0.0,
            x0, y0, 0.0, 1.0,   x1, y1, 1.0, 0.0,   x0, y1, 0.0, 0.0,
        ], dtype=np.float32)

        glDisable(GL_DEPTH_TEST)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glUseProgram(self.program)
        glUniform1f(self.alpha_loc, float(alpha))
        glUniform1i(self.texture_loc, 0)
        glActiveTexture(GL_TEXTURE0)
        glBindTexture(GL_TEXTURE_2D, self.texture)
        glBindVertexArray(self.vao)
        glBindBuffer(GL_ARRAY_BUFFER, self.vbo)
        glBufferSubData(GL_ARRAY_BUFFER, 0, quad.nbytes, quad)
        glDrawArrays(GL_TRIANGLES, 0, 6)
        glBindBuffer(GL_ARRAY_BUFFER, 0)
        glBindVertexArray(0)
        glBindTexture(GL_TEXTURE_2D, 0)
        glUseProgram(0)
        glDisable(GL_BLEND)
        glEnable(GL_DEPTH_TEST)

    def destroy(self):
        if self.texture is not None:
            glDeleteTextures(1, [self.texture])
        glDeleteBuffers(1, [self.vbo])
        glDeleteVertexArrays(1, [self.vao])
        glDeleteProgram(self.program)
