"""Vassoura em primeira pessoa"""
import math

import glm
from OpenGL.GL import *

PARTS = ('cabo', 'cerdas', 'laco')       # ordem de desenho

# Pose da vassoura no espaço da câmera (olho em 0,0,0 olhando para -Z)
BROOM_SCALE = 0.85                         # as pecas medem ~2 m; em maos, menor
HEAD_LOCAL_Y = 0.15                        # centro da cabeca de cerdas no modelo
HEAD_CAMERA = glm.vec3(-0.24, 0.05, -1.15)  # onde o centro da cabeca aparece
AXIS_CAMERA = glm.normalize(glm.vec3(0.75, -0.60, 0.15))  # cabeca -> cabo
HAND_CAMERA = glm.vec3(0.55, -0.55, -0.70)  # ponto da mao (pivo do arco ao varrer)
SWEEP_SECONDS = 0.45

# Vassoura na mão
class BroomHUD:
    def __init__(self, customization):
        # Escolhas da bancada (BroomCustomization)
        self.customization = customization
        self.elapsed = 0.0
        # Tempo desde o último arco de varrer (começa alto: parada)
        self.cast_elapsed = 10.0

        # Pose base: origem local das pecas -> espaco da camera.
        # Gira o eixo Y das peças (cabeça -> cabo) até AXIS_CAMERA
        up = glm.vec3(0.0, 1.0, 0.0)
        axis = glm.cross(up, AXIS_CAMERA)
        angle = math.acos(max(-1.0, min(1.0, glm.dot(up, AXIS_CAMERA))))
        pose = glm.translate(glm.mat4(1.0), HEAD_CAMERA)
        if glm.length(axis) > 1e-6:
            pose = glm.rotate(pose, angle, glm.normalize(axis))
        pose = glm.scale(pose, glm.vec3(BROOM_SCALE))
        # A origem da pose fica no centro da cabeça de cerdas
        self.pose = glm.translate(pose, glm.vec3(0.0, -HEAD_LOCAL_Y, 0.0))

    # -- animacao ---------------------------------------------------------
    def cast(self):
        """Chamado no clique com a vassoura equipada: inicia o arco de varrer."""
        self.cast_elapsed = 0.0

    # Avança os tempos (dt limitado a 0.1 s)
    def update(self, dt):
        dt = min(max(float(dt), 0.0), .1)
        self.elapsed += dt
        self.cast_elapsed += dt

    def _animation(self):
        # Balanço leve parado
        bob = math.sin(self.elapsed * 2.0) * .004
        m = glm.translate(glm.mat4(1.0), glm.vec3(0.0, bob, 0.0))
        # Progresso do arco de varrer (0..1)
        p = self.cast_elapsed / SWEEP_SECONDS
        if p < 1.0:
            swing = math.sin(p * 2.0 * math.pi) * 20.0     # varre p/ um lado e p/ o outro
            dip = math.sin(p * math.pi) * 8.0               # abaixa a cabeca ao varrer
            m = glm.translate(m, HAND_CAMERA)
            m = glm.rotate(m, glm.radians(swing), glm.vec3(0, 1, 0))
            m = glm.rotate(m, glm.radians(dip), glm.vec3(1, 0, 0))
            m = glm.translate(m, -HAND_CAMERA)
        return m

    def camera_matrix(self):
        """Pecas -> espaco da camera (com animacao)."""
        return self._animation() * self.pose

    # -- desenho ----------------------------------------------------------
    def visible_pieces(self):
        """Modelos das variantes escolhidas (ex.: laco 'none' nao desenha nada)."""
        selection = self.customization.selection
        parts = self.customization.parts
        return [parts[(part, selection[part])]
                for part in PARTS if (part, selection[part]) in parts]

    def draw_model(self, view, model_loc, highlight_loc):
        """Desenha as pecas com o shader do mundo (ja em uso), por cima de tudo."""
        glClear(GL_DEPTH_BUFFER_BIT)            # nunca atravessa paredes/moveis
        # Câmera -> mundo: a vassoura acompanha o olhar
        world = glm.inverse(view) * self.camera_matrix()
        glUniformMatrix4fv(model_loc, 1, GL_FALSE, glm.value_ptr(world))
        glUniform3f(highlight_loc, 1.0, 1.0, 1.0)
        for piece in self.visible_pieces():
            piece.draw()

    def draw(self, *unused):
        """Sem efeitos 2D"""

    def destroy(self):
        """Os modelos pertencem a cena (lista `models`) e sao liberados la."""
