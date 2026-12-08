"""Bancada, personalizacao e vassoura"""
import glm
from interaction import ray_aabb, world_aabb

# Variantes de cada parte: (variante, acessório necessário; None = sempre disponível)
OPTIONS = {
    'cabo': [('basic', None), ('magic', 'cabo'), ('moon', 'cabo_moon'), ('ember', 'cabo_ember')],
    'cerdas': [('basic', None), ('magic', 'cerdas'), ('forest', 'cerdas_forest'), ('starlight', 'cerdas_starlight')],
    'laco': [('none', None), ('magic', 'laco'), ('lunar', 'laco_lunar'), ('golden', 'laco_golden')],
}
# Nomes mostrados para cada variante
LABELS = {'basic': 'padrao', 'none': 'sem laco', 'magic': 'encantado', 'moon': 'lunar',
          'ember': 'brasas', 'forest': 'floresta', 'starlight': 'estelar',
          'lunar': 'lunar', 'golden': 'dourado'}

# Bancada de personalização: escolhe cabo, cerdas e laço da vassoura
class BroomCustomization:
    def __init__(self, models, camera):
        self.camera = camera
        # Modelo da bancada (alvo da mira para abrir o menu)
        self.station = next(m for m in models if getattr(m, 'interaction_kind', None) == 'custom_station')
        # Peças da vassoura: (parte, variante) -> modelo
        self.parts = {(m.broom_part, m.broom_variant): m for m in models if hasattr(m, 'broom_part')}
        # Menu aberto
        self.active = False
        # Mira apontando para a bancada
        self.targeted = False
        # Vassoura básica já pega
        self.acquired = False
        # Variante escolhida de cada parte
        self.selection = {'cabo': 'basic', 'cerdas': 'basic', 'laco': 'none'}
        # Câmera de antes do menu (restaurada ao sair)
        self._saved_camera = None
        # Texto de ajuda para o jogador
        self.notice = 'Pegue a vassoura na bancada com E.'
        self.refresh_visible()

    # Mostra só a variante escolhida de cada parte
    def refresh_visible(self):
        for (part, variant), model in self.parts.items():
            model.custom_visible = self.selection[part] == variant

    # Atualiza se a mira está na bancada
    def update_target(self, held):
        if self.active or held is not None:
            self.targeted = False
            return
        bounds = world_aabb(self.station)
        self.targeted = bounds is not None and ray_aabb(
            self.camera.position, self.camera.front, *bounds, max_distance=3.3
        ) is not None

    # Pega a vassoura básica
    def acquire(self):
        self.acquired = True
        self.notice = 'Vassoura obtida! Tecla 2 equipa; 1 volta para a varinha.'

    # Abre o menu: guarda a câmera e olha para a bancada
    def enter(self):
        if self.active or not self.acquired:
            return False
        self.active = True
        self._saved_camera = (glm.vec3(self.camera.position), self.camera.yaw,
                              self.camera.pitch, glm.vec3(self.camera.front))
        # Posição fixa diante da bancada
        self.camera.position = glm.vec3(1.35, 1.70, .53)
        target = glm.vec3(1.32, 1.27, 2.22)
        self.camera.front = glm.normalize(target - self.camera.position)
        self.notice = '1: cabo | 2: cerdas | 3: laco | E/ESC: voltar'
        return True

    # Fecha o menu e restaura a câmera
    def exit(self):
        if not self.active:
            return
        self.active = False
        if self._saved_camera:
            pos, yaw, pitch, front = self._saved_camera
            self.camera.position = pos
            self.camera.yaw, self.camera.pitch, self.camera.front = yaw, pitch, front
        self._saved_camera = None

    # Troca a variante de uma parte (teclas 1/2/3)
    def toggle(self, key, unlocked):
        # Tecla -> parte da vassoura
        mapping = {'1': 'cabo', '2': 'cerdas', '3': 'laco'}
        if not self.active or key not in mapping:
            return False
        part = mapping[key]
        options = OPTIONS[part]
        current = next(i for i,(variant,_) in enumerate(options) if variant == self.selection[part])
        # Cicla apenas pelas opcoes ja desbloqueadas, mantendo a padrao.
        for step in range(1, len(options)+1):
            variant, requirement = options[(current+step) % len(options)]
            if requirement is None or requirement in unlocked:
                self.selection[part] = variant
                self.refresh_visible()
                self.notice = f'{part.upper()}: {LABELS[variant]} | 1 cabo / 2 cerdas / 3 laco / E sair'
                return True
        return False

    # Texto da barra do menu de personalização
    def menu_status(self, unlocked):
        choices = ' | '.join(f'{part}: {LABELS[self.selection[part]]}' for part in ('cabo','cerdas','laco'))
        return f'[PERSONALIZACAO] {choices} | {self.notice} | 1/2/3 alternar; E sair'
