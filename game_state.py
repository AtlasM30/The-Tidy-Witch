"""Estado das mecanicas da Sprint 3, sem dependencia de renderizacao."""
import math
import glm
from interaction import aim_at, horizontal_floor_hit, world_aabb
from cleaning import CleaningSystem
from broom_customization import BroomCustomization
from organization_slots import place_item
 
 
# Legenda ao pegar um item: aonde levar (E guarda no destino apontado).
PLACEMENT_HINTS = {
    'livro': 'Leve até a estante',
    'pocao': 'Leve até a bancada de alquimia',
    'pergaminho': 'Leve até a escrivaninha',
    'cristal': 'Coloque no cesto, perto do tapete',
    'quadro': 'Pendure na tábua da parede, acima da cama',
}
 
 
class GameState:
    def __init__(self, models, camera):
        self.models = models
        self.camera = camera
        self.held = None
        self.equipped = 'wand'
        self.aimed = None
        self.message = 'Aponte para um item e pressione E ou clique.'
        self.total = sum(getattr(m, 'interaction_kind', '') == 'item' for m in models)
        self.accessory_total = sum(getattr(m, 'interaction_kind', '') == 'accessory' for m in models)
        self.unlocked_accessories = set()
        self.collected_accessories = 0
        self.organized = 0
        self.used_slots = {key: 0 for key in ("livro", "pocao", "pergaminho", "cristal", "quadro")}
        self.elapsed = 0.0
        # Legenda breve na tela (ex.: ao pegar/clicar no quadro).
        self.caption_text = ''
        self.caption_time = 0.0
        self.caption_total = self.CAPTION_SECONDS   # duracao da legenda atual (fade)
        # Final do jogo: mensagem centralizada e temporaria.
        self.ending_time = 0.0
        self.ending_shown = False
        self._was_targeting_bench = False
        self._broom_tip_shown = False
        # Primeira instrucao do jogo: pegar a vassoura na bancada.
        self.show_caption('Pegue a vassoura na bancada: aponte para ela e pressione E', 7.0)
        self._held_offset = glm.vec3(0.0)
        self.cleaning = CleaningSystem([m for m in models if getattr(m, "interaction_kind", None) == "dirt"])
        self.broom = BroomCustomization(models, camera)
 
    CAPTION_SECONDS = 3.2
    ENDING_TEXT = 'Você concluiu o jogo, parabéns'
    ENDING_SECONDS = 6.0          # quanto tempo a mensagem final fica na tela
    CAPTION_FADE_IN = 0.15
    CAPTION_FADE_OUT = 0.45
 
    def show_caption(self, text, seconds=None):
        """Mostra uma legenda por alguns segundos (reinicia se ja visivel)."""
        self.caption_text = text
        self.caption_total = seconds or self.CAPTION_SECONDS
        self.caption_time = self.caption_total
 
    def caption_alpha(self):
        """Opacidade 0..1 da legenda atual, com fade de entrada e saida."""
        if self.caption_time <= 0.0 or not self.caption_text:
            return 0.0
        shown = self.caption_total - self.caption_time
        fade_in = min(1.0, max(0.0, shown / self.CAPTION_FADE_IN))
        fade_out = min(1.0, self.caption_time / self.CAPTION_FADE_OUT)
        return min(fade_in, fade_out)
 
    def is_complete(self):
        """O jogo termina quando todos os itens estao guardados (inclui o escondido)
        e todos os acessorios (colecionaveis) foram coletados."""
        return (self.total > 0 and self.organized >= self.total
                and self.collected_accessories >= self.accessory_total)

    def ending_text(self):
        return self.ENDING_TEXT if self.ending_time > 0.0 else ''

    def ending_alpha(self):
        """Opacidade 0..1 da mensagem final (fade de entrada e de saida)."""
        if self.ending_time <= 0.0:
            return 0.0
        shown = self.ENDING_SECONDS - self.ending_time
        fade_in = min(1.0, max(0.0, shown / self.CAPTION_FADE_IN))
        fade_out = min(1.0, self.ending_time / self.CAPTION_FADE_OUT)
        return min(fade_in, fade_out)

    def _face_camera(self, item):
        """Gira o item (so em Y, em pe) para a frente dele olhar o jogador."""
        front = self.camera.front
        item.setRotation(0.0, math.degrees(math.atan2(-front.x, -front.z)), 0.0)
 
    def update(self, dt):
        self.elapsed += min(dt, 0.1)
        if self.caption_time > 0.0:
            self.caption_time = max(0.0, self.caption_time - min(dt, 0.1))
        if self.ending_time > 0.0:
            self.ending_time = max(0.0, self.ending_time - min(dt, 0.1))
        # Checado todo quadro: vale tanto para o ultimo item guardado quanto
        # para o ultimo acessorio coletado, o que vier por ultimo.
        if self.is_complete() and not self.ending_shown:
            self.ending_shown = True
            self.ending_time = self.ENDING_SECONDS
            self.caption_time = 0.0          # a mensagem final fica sozinha na tela
        if self.broom.active:
            self.aimed = None
            return
        self.broom.update_target(self.held)
        # Ao mirar a bancada antes de ter a vassoura, lembra o que fazer.
        if self.broom.targeted and not self.broom.acquired and not self._was_targeting_bench:
            self.show_caption('Pressione E para pegar a vassoura')
        self._was_targeting_bench = self.broom.targeted
        self.aimed = aim_at(self.models, self.camera, self.held) if self.equipped == 'wand' else None
        self.cleaning.update(self.camera, dt, enabled=(self.equipped == 'broom' and
                                                         self.held is None and self.aimed is None))
        for patch in self.cleaning.newly_cleaned:
            hidden = getattr(patch, 'hidden_item', None)
            if hidden is not None:
                hidden.revealed = True
                hidden.reveal_elapsed = 0.0
                self.message = f'Voce revelou: {hidden.display_name}! Pressione E para interagir.'
        for model in self.models:
            if getattr(model, 'revealed', True) and hasattr(model, 'reveal_elapsed') and model.reveal_elapsed < 0.65:
                model.reveal_elapsed = min(0.65, model.reveal_elapsed + min(dt, .1))
                # Animacao simples de surgimento: item sobe e assenta no piso.
                t = model.reveal_elapsed / 0.65
                model.position.y = model.reveal_ground_y + .18 * math.sin(math.pi*t)
        if self.held is not None:
            if getattr(self.held, 'faces_camera', False):
                # Quadro: acompanha o olhar do jogador; o centro da caixa muda
                # com a rotacao, entao o deslocamento e recalculado.
                self._face_camera(self.held)
                bounds = world_aabb(self.held)
                self._held_offset = (bounds[0] + bounds[1]) * 0.5 - self.held.position
            # A caixa do item e centralizada no ponto magico na frente da camera.
            target = (self.camera.position + self.camera.front * 1.45
                      + glm.vec3(0.0, -0.28 + 0.045*math.sin(self.elapsed*3.2), 0.0))
            desired = target - self._held_offset
            alpha = 1.0 - math.exp(-12.0 * max(0.0, min(dt, 0.1)))
            self.held.position = glm.mix(self.held.position, desired, alpha)
 
    def equip(self, tool):
        if self.broom.active:
            return False
        if self.held is not None and tool == 'broom':
            self.message = 'Solte ou organize o objeto antes de equipar a vassoura.'
            return False
        if tool == 'broom' and not self.broom.acquired:
            self.message = 'Primeiro pegue a vassoura basica na bancada com E.'
            return False
        self.equipped = tool
        if tool == 'broom' and not self._broom_tip_shown:
            self._broom_tip_shown = True
            self.show_caption('Aponte para uma mancha de sujeira e clique para varrer', 4.5)
        self.message = 'Vassoura equipada: limpe as manchas com E.' if tool == 'broom' else 'Varinha equipada: levite e organize objetos com E.'
        return True
 
    def interact(self):
        if self.broom.active:
            self.broom.exit()
            self.message = 'Personalizacao encerrada. Os acessorios equipados foram mantidos.'
            return
        if self.held is None and self.aimed is None and self.broom.targeted:
            if not self.broom.acquired:
                self.broom.acquire()
                self.show_caption('Vassoura obtida! Tecla 2 equipa a vassoura; 1 volta à varinha', 4.5)
                self.message = 'Vassoura basica adquirida! 1: varinha | 2: vassoura. E na bancada para personalizar.'
            else:
                self.broom.enter()
            return
        if self.held is None:
            if self.equipped == 'broom':
                if self.cleaning.start():
                    self.message = 'Limpando com a vassoura encantada!'
                else:
                    self.message = 'Com a vassoura, aponte para uma mancha. Tecla 1 equipa a varinha.'
                return
            if self.aimed is None:
                self.message = 'Nenhum item ao alcance. Para limpar, equipe a vassoura (2).'
                return
            item = self.aimed
            if getattr(item, 'organized', False) and getattr(item, 'caption', None):
                # Quadro ja pendurado: clicar mostra a legenda de novo.
                self.show_caption(item.caption)
                self.message = f'{item.display_name}: olhe o quadro.'
                return
            if item.interaction_kind == 'accessory':
                item.collected = True
                self.unlocked_accessories.add(item.accessory_type)
                self.collected_accessories += 1
                self.show_caption(f'Acessório desbloqueado: {item.display_name}')
                self.message = f'Acessorio desbloqueado: {item.display_name}!'
                self.aimed = None
                return
            self.held = item
            if getattr(item, 'faces_camera', False):
                self._face_camera(item)
            hint = PLACEMENT_HINTS.get(item.item_type, 'Leve até o destino correto e pressione E')
            if getattr(item, 'caption', None):
                # Quadro: a fala dele primeiro e, na linha de baixo, onde levar.
                self.show_caption(f'{item.caption}\n{hint}')
            else:
                self.show_caption(hint)
            # Offset do centro da caixa em relacao a origem do OBJ.
            bounds = world_aabb(item)
            center = (bounds[0] + bounds[1]) * 0.5
            self._held_offset = center - item.position
            target_name = {
                'livro': 'estante',
                'pocao': 'bancada de alquimia',
                'pergaminho': 'escrivaninha',
                'cristal': 'cesto no corredor central, perto do tapete',
                'quadro': 'tabua na parede leste, acima da cama',
            }.get(item.item_type, 'destino correto')
            self.message = f'{item.display_name} levitando! Leve ate {target_name} e pressione E.'
            return
 
        destination = self.aimed
        if destination is None:
            self.message = 'Aponte para o local correto ou pressione Q para soltar.'
            return
        if destination.destination_type != self.held.item_type:
            self.message = f'Destino incorreto! {self.held.display_name} nao pertence aqui.'
            self.show_caption('Não é aqui. ' + PLACEMENT_HINTS.get(self.held.item_type, 'Procure o destino correto'))
            return
        item_type = self.held.item_type
        slot_index = self.used_slots.get(item_type, 0)
        try:
            final_position, final_rotation = place_item(self.held, slot_index)
        except ValueError:
            self.message = 'Todos os espacos deste destino estao ocupados.'
            return
        self.held.setPosition(*final_position)
        self.held.setRotation(*final_rotation)
        self.used_slots[item_type] = slot_index + 1
        self.held.organized = True
        self.held = None
        self.organized += 1
        if self.organized == self.total:
            self.message = 'Organizacao concluida! Continue limpando e descobrindo acessorios.'
        else:
            self.message = f'Item guardado! Progresso: {self.organized}/{self.total}'
        self.aimed = None
 
    def counter_text(self):
        """Texto dos contadores fixos: itens guardados e acessórios coletados."""
        return (f'Itens guardados: {self.organized}/{self.total}\n'
                f'Acessórios: {self.collected_accessories}/{self.accessory_total}')
 
    def drop(self):
        if self.held is None:
            self.message = 'Voce nao esta segurando um objeto.'
            return
        hit = horizontal_floor_hit(self.camera.position, self.camera.front)
        if hit is None:
            self.message = 'Olhe para um ponto livre do chao para soltar o item.'
            return
        # Reutiliza os limites e as colisoes simples que ja existem na camera.
        if not self.camera.canMoveTo(hit.x, hit.z):
            self.message = 'Nao e possivel soltar o item nesse local.'
            return
        if getattr(self.held, 'faces_camera', False):
            # Quadro solto volta a ficar deitado no chao, foto para cima.
            self.held.setRotation(-90.0, 0.0, 0.0)
            self.held.setPosition(hit.x, hit.y + 0.03, hit.z + 0.31)
        else:
            self.held.setPosition(hit.x, hit.y + 0.03, hit.z)
        self.held = None
        self.aimed = None
        self.message = 'Item solto. Aponte e pressione E para pega-lo novamente.'
 
    def status(self):
        if self.broom.active:
            return self.broom.menu_status(self.unlocked_accessories)
        progress = (f'Objetos {self.organized}/{self.total} | '
                    f'Limpeza {self.cleaning.cleaned}/{self.cleaning.total} | '
                    f'Acessorios {self.collected_accessories}/{self.accessory_total}')
        if self.held:
            if self.aimed:
                label = 'DESTINO CORRETO' if self.aimed.destination_type == self.held.item_type else 'DESTINO ERRADO'
            else:
                label = 'Encontre o destino'
            return f'{self.message} | {label} | E: colocar  Q: soltar | {progress}'
        if self.broom.targeted and self.aimed is None:
            action = 'pegar vassoura' if not self.broom.acquired else 'personalizar'
            return f'[BANCADA DA VASSOURA] E/clique: {action} | {progress}'
        if self.cleaning.aimed is not None:
            return f'[SUJEIRA MAGICA] E/clique: limpar com VASSOURA | {progress}'
        if self.aimed:
            if getattr(self.aimed, 'organized', False) and getattr(self.aimed, 'caption', None):
                action = 'ver legenda'
            else:
                action = 'coletar' if self.aimed.interaction_kind == 'accessory' else 'levitar'
            return f'[{self.aimed.display_name}] E/clique: {action} | {progress}'
        return f'[{self.equipped.upper()}] {self.message} | 1 varinha / 2 vassoura | {progress}'
 