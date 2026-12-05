"""Varinha em primeira pessoa: um modelo OBJ renderizado como os demais.

`models/magic_wand.obj` e desenhado pelo mesmo shader e iluminacao do quarto
(Phong, velas e luz da propria varinha). Ele fica preso a camera: a cada quadro
a matriz do modelo e `inverse(view) * pose_na_camera`, e o buffer de
profundidade e limpo antes, para a varinha nunca atravessar paredes/moveis.

Esta classe tambem guarda a animacao (balanco e recuo ao lancar feitico), a
posicao da ponta na tela (usada pela luz da varinha) e o brilho aditivo no
cristal, que continua sendo um efeito 2D por cima do modelo.
"""
import math
import os
from pathlib import Path

import glm
from OpenGL.GL import *
import OpenGL.GL.shaders as gls

from model import Model

# ---------------------------------------------------------------------------
# Pose da varinha no espaco da camera (olho em 0,0,0 olhando para -Z)
# ---------------------------------------------------------------------------
WAND_FILE = "magic_wand.obj"
WAND_SCALE = 2.1                          # o OBJ tem ~0.68 m; aqui aparece maior
CRYSTAL_LOCAL = glm.vec3(0.0, 0.615, 0.0)  # centro do cristal no modelo (y)
TIP_CAMERA = glm.vec3(0.29, -0.023, -0.90)  # onde o centro do cristal fica
AXIS_CAMERA = glm.normalize(glm.vec3(-0.40, 0.45, -0.80))  # base -> ponta
FALLBACK_TIP_NDC = (0.314, -0.044)        # usado antes da projecao ser informada
GLOW_COLOR = (.66, .46, 1.0)
GLOW_RADIUS = .20   # meia-altura do halo em unidades NDC


class WandHUD:
    def __init__(self):
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "models", WAND_FILE)
        self.model = Model(path)
        self.cast_elapsed = 10.0
        self.elapsed = 0.0
        self.light_level = 1.0   # 0..1, definido pelo LightingSystem (luz ligada/apagada)
        self.projection = None

        # Pose base: origem do modelo (cabo) -> espaco da camera.
        up = glm.vec3(0.0, 1.0, 0.0)
        axis = glm.cross(up, AXIS_CAMERA)
        angle = math.acos(max(-1.0, min(1.0, glm.dot(up, AXIS_CAMERA))))
        base = TIP_CAMERA - AXIS_CAMERA * (CRYSTAL_LOCAL.y * WAND_SCALE)
        pose = glm.translate(glm.mat4(1.0), base)
        if glm.length(axis) > 1e-6:
            pose = glm.rotate(pose, angle, glm.normalize(axis))
        self.pose = glm.scale(pose, glm.vec3(WAND_SCALE))
        self._init_glow()

    def _init_glow(self):
        # Carrega os shaders externos
        shader_dir = Path(__file__).resolve().parent / "shaders"

        with open(shader_dir / "glow.vert", encoding="utf-8") as f:
            glow_vs = f.read()

        with open(shader_dir / "glow.frag", encoding="utf-8") as f:
            glow_fs = f.read()

        # Compila e vincula os shaders
        self.glow_program = gls.compileProgram(
            gls.compileShader(glow_vs, GL_VERTEX_SHADER),
            gls.compileShader(glow_fs, GL_FRAGMENT_SHADER)
        )

        # Localização das uniforms
        self.glow_center_loc = glGetUniformLocation(
            self.glow_program, 'center'
        )
        self.glow_radius_loc = glGetUniformLocation(
            self.glow_program, 'radius'
        )
        self.glow_color_loc = glGetUniformLocation(
            self.glow_program, 'color'
        )
        self.glow_energy_loc = glGetUniformLocation(
            self.glow_program, 'energy'
        )

        self.glow_vao = glGenVertexArrays(1)


    def _animation(self):
        """Matriz de animacao na camera: balanco leve + recuo ao lancar feitico."""
        cast = max(0., 1. - self.cast_elapsed / .35)
        recoil = math.sin(cast * math.pi)
        bob = math.sin(self.elapsed * 1.8) * .004
        move = glm.vec3(-.06 * recoil, .07 * recoil + bob, .05 * recoil)
        m = glm.translate(glm.mat4(1.0), move)
        # inclina a ponta para cima/esquerda em torno do cristal
        m = glm.translate(m, TIP_CAMERA)
        m = glm.rotate(m, glm.radians(9.0 * recoil), glm.vec3(1, 0, 0))
        m = glm.rotate(m, glm.radians(7.0 * recoil), glm.vec3(0, 0, 1))
        return glm.translate(m, -TIP_CAMERA)

    def camera_matrix(self):
        """Modelo -> espaco da camera (com animacao)."""
        return self._animation() * self.pose

    def set_projection(self, projection):
        self.projection = projection

    def tip_ndc(self):
        """Posicao atual do centro do cristal em NDC (projetando o modelo)."""
        if self.projection is None:
            return FALLBACK_TIP_NDC
        p = self.projection * (self.camera_matrix() * glm.vec4(CRYSTAL_LOCAL, 1.0))
        if p.w <= 1e-6:
            return FALLBACK_TIP_NDC
        return p.x / p.w, p.y / p.w

    def glow_energy(self):
        """Intensidade do brilho: pulso suave + clarão ao lançar feitiço."""
        return self.light_energy(1.2)

    def light_energy(self, cast_boost):
        """Como glow_energy, com força própria para o clarão do feitiço."""
        cast=max(0.,1.-self.cast_elapsed/.35)
        pulse=.85+.15*math.sin(self.elapsed*3.1)+.06*math.sin(self.elapsed*7.3)
        return pulse+cast_boost*cast

    def _draw_glow(self):
        if self.light_level<.01:
            return
        viewport=glGetIntegerv(GL_VIEWPORT)
        w,h=float(viewport[2]),float(viewport[3])
        aspect=w/h if h>0 else 1.0
        tx,ty=self.tip_ndc()
        energy=self.glow_energy()*self.light_level
        radius=GLOW_RADIUS*(.85+.15*min(energy,2.0))
        glUseProgram(self.glow_program)
        glEnable(GL_BLEND)
        glBlendFunc(GL_ONE,GL_ONE)
        glUniform2f(self.glow_center_loc,tx,ty)
        # NDC não considera a proporção da janela: corrige para o halo ficar redondo.
        glUniform2f(self.glow_radius_loc,radius/aspect,radius)
        glUniform3f(self.glow_color_loc,*GLOW_COLOR)
        glUniform1f(self.glow_energy_loc,energy)
        glBindVertexArray(self.glow_vao)
        glDrawArrays(GL_TRIANGLE_STRIP,0,4)
        glBindVertexArray(0)
        glDisable(GL_BLEND)

    def cast(self):
        self.cast_elapsed = 0.0

    def update(self, dt):
        dt = min(max(float(dt), 0.0), .1)
        self.cast_elapsed += dt
        self.elapsed += dt

    def draw_model(self, view, model_loc, highlight_loc):
        """Desenha o OBJ com o shader do mundo (ja em uso), por cima de tudo."""
        glClear(GL_DEPTH_BUFFER_BIT)            # nunca atravessa paredes/moveis
        world = glm.inverse(view) * self.camera_matrix()
        glUniformMatrix4fv(model_loc, 1, GL_FALSE, glm.value_ptr(world))
        glUniform3f(highlight_loc, 1.0, 1.0, 1.0)
        self.model.draw()

    def draw(self):
        """Brilho aditivo na ponta (efeito 2D por cima do modelo)."""
        was_depth = bool(glIsEnabled(GL_DEPTH_TEST))
        was_blend = bool(glIsEnabled(GL_BLEND))
        was_cull = bool(glIsEnabled(GL_CULL_FACE))
        was_mask = bool(glGetBooleanv(GL_DEPTH_WRITEMASK))
        if was_depth: glDisable(GL_DEPTH_TEST)
        if was_blend: glDisable(GL_BLEND)
        if was_cull: glDisable(GL_CULL_FACE)
        glDepthMask(GL_FALSE)
        self._draw_glow()
        glUseProgram(0)
        glDepthMask(GL_TRUE if was_mask else GL_FALSE)
        if was_depth: glEnable(GL_DEPTH_TEST)
        if was_blend: glEnable(GL_BLEND)
        if was_cull: glEnable(GL_CULL_FACE)

    def destroy(self):
        self.model.destroy()
        glDeleteVertexArrays(1, [self.glow_vao])
        glDeleteProgram(self.glow_program)
