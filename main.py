
import glfw
import os
import glm

from OpenGL.GL import *
import OpenGL.GL.shaders as gls

from camera import Camera
from scene import build_scene
from game_state import GameState
from wand_hud import WandHUD
from broom_hud import BroomHUD
from caption_hud import CaptionHUD
from crosshair_hud import CrosshairHUD
from lighting import LightingSystem

# Estado global, preenchido em init()
shaderId = None         # programa do shader principal (mundo)
camera = None           # câmera em primeira pessoa
models = []             # todos os modelos da cena
game = None             # estado do jogo (itens, limpeza, legendas)
wand = None             # varinha na mão
broom_hud = None        # vassoura na mão
caption_hud = None      # legenda inferior
counter_hud = None      # contadores (canto superior esquerdo)
ending_hud = None       # mensagem final (centro)
crosshair_hud = None    # mira (centro)
lighting = None         # luzes das velas e da varinha

projection = None       # matriz de projeção em perspectiva

# Locais dos uniforms do shader principal
modelLoc = None
viewLoc = None
projectionLoc = None
highlightLoc = None

# Controle do mouse
lastX = 1280 / 2        # última posição do mouse
lastY = 720 / 2

firstMouse = True       # ignora o primeiro movimento (evita salto da câmera)
mouseCaptured = True    # mouse preso à janela (ESC alterna)


# Cria shaders, cena, câmera, HUDs e luzes
def init():

    global shaderId, camera, models, projection, game, wand, broom_hud, caption_hud, counter_hud, ending_hud, crosshair_hud, lighting
    global modelLoc, viewLoc, projectionLoc, highlightLoc

    # Cor de fundo e teste de profundidade
    glClearColor(0.2, 0.2, 0.2, 1.0)
    glEnable(GL_DEPTH_TEST)

    here = os.path.dirname(
        os.path.abspath(__file__)
    )

    # Lê, compila e liga os shaders do mundo
    with open(
        os.path.join(here, "shaders", "vertexShader.glsl"),
        "r"
    ) as file:
        vsSource = file.read()

    with open(
        os.path.join(here, "shaders", "fragmentShader.glsl"),
        "r"
    ) as file:
        fsSource = file.read()

    # Compila vertex e fragment shader e liga o programa
    vsId = gls.compileShader(
        vsSource,
        GL_VERTEX_SHADER
    )

    fsId = gls.compileShader(
        fsSource,
        GL_FRAGMENT_SHADER
    )

    shaderId = gls.compileProgram(vsId, fsId)

    # Locais dos uniforms: matrizes model/view/projection e realce
    modelLoc = glGetUniformLocation(
        shaderId, "model"
    )

    viewLoc = glGetUniformLocation(
        shaderId, "view"
    )

    projectionLoc = glGetUniformLocation(
        shaderId, "projection"
    )

    highlightLoc = glGetUniformLocation(shaderId, "highlight")

    # Monta a cena (todos os OBJ)
    models = build_scene(here)

    # Câmera em primeira pessoa
    camera = Camera()

    # Obstáculos de colisão da câmera: móveis marcados com collision
    for model in models:
        if getattr(model, "collision", False):
            camera.addObstacle(*model.getBoundsXZ())

    # Jogo e HUDs (varinha, vassoura, legenda, contador, final, mira)
    game = GameState(models, camera)
    wand = WandHUD()
    broom_hud = BroomHUD(game.broom)
    caption_hud = CaptionHUD()
    counter_hud = CaptionHUD(font_size=26, align="left", anchor="topleft")
    ending_hud = CaptionHUD(font_size=48, align="center", anchor="center")
    crosshair_hud = CrosshairHUD()

    # Luzes: chamas das velas (achadas nos modelos) e ponta da varinha
    lighting = LightingSystem(models, here)
    lighting.bind(shaderId)

    # Projeção em perspectiva (FOV 60°); refeita a cada quadro com o tamanho da janela
    projection = glm.perspective(
        glm.radians(60.0),
        1280 / 720,
        0.1,
        100.0
    )
    wand.set_projection(projection)


# Teclado: WASD move a câmera
def processInput(window, deltaTime):
    if game.broom.active:
        return

    if glfw.get_key(window, glfw.KEY_W) == glfw.PRESS:
        camera.move("FORWARD", deltaTime)

    if glfw.get_key(window, glfw.KEY_S) == glfw.PRESS:
        camera.move("BACKWARD", deltaTime)

    if glfw.get_key(window, glfw.KEY_A) == glfw.PRESS:
        camera.move("LEFT", deltaTime)

    if glfw.get_key(window, glfw.KEY_D) == glfw.PRESS:
        camera.move("RIGHT", deltaTime)


# Mouse: olhar ao redor
def mouse_callback(window, xpos, ypos):

    global lastX, lastY, firstMouse

    if not mouseCaptured or game.broom.active:
        return

    if firstMouse:

        lastX = xpos
        lastY = ypos

        firstMouse = False
        return

    xoffset = xpos - lastX
    yoffset = lastY - ypos

    lastX = xpos
    lastY = ypos

    camera.processMouseMovement(
        xoffset,
        yoffset
    )


# Teclas: 1/2 equipa, E interage, Q solta, F luz da varinha, ESC solta o mouse
def key_callback(window, key, scancode, action, mods):

    global mouseCaptured, firstMouse

    if action == glfw.PRESS and mouseCaptured:
        if game.broom.active:
            if key in (glfw.KEY_E, glfw.KEY_ESCAPE):
                game.broom.exit()
                firstMouse = True
                return
            if key in (glfw.KEY_1, glfw.KEY_2, glfw.KEY_3):
                game.broom.toggle(str(key - glfw.KEY_0), game.unlocked_accessories)
                return
            return
        if key == glfw.KEY_1:
            game.equip('wand')
        elif key == glfw.KEY_2:
            game.equip('broom')
        elif key == glfw.KEY_E:
            before = game.broom.active
            game.interact()
            if not before and not game.broom.active:
                (broom_hud if game.equipped == 'broom' else wand).cast()
        elif key == glfw.KEY_Q:
            game.drop()
        elif key == glfw.KEY_F:
            toggle_wand_light()

    if key == glfw.KEY_ESCAPE and action == glfw.PRESS:

        mouseCaptured = not mouseCaptured

        glfw.set_input_mode(
            window,
            glfw.CURSOR,
            glfw.CURSOR_DISABLED
            if mouseCaptured else glfw.CURSOR_NORMAL
        )

        firstMouse = True


# Liga/apaga a luz da varinha e avisa no texto do jogo
def toggle_wand_light():
    on = lighting.toggle_wand_light()
    game.message = 'Luz da varinha ligada.' if on else 'Luz da varinha apagada.'


# Mouse: botão esquerdo interage, botão direito liga/apaga a luz da varinha
def mouse_button_callback(window, button, action, mods):
    # Botão direito: liga/desliga a luz da varinha
    if (mouseCaptured and button == glfw.MOUSE_BUTTON_RIGHT
            and action == glfw.PRESS and not game.broom.active):
        toggle_wand_light()
        return
    if mouseCaptured and button == glfw.MOUSE_BUTTON_LEFT and action == glfw.PRESS:
        game.interact()
        if not game.broom.active:
            (broom_hud if game.equipped == 'broom' else wand).cast()


# Desenha o mundo e, por cima, os HUDs
def render():

    glClear(
        GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT
    )

    # Shader do mundo: view, projection e luzes uma vez por quadro
    glUseProgram(shaderId)

    view = camera.getViewMatrix()

    glUniformMatrix4fv(
        viewLoc,
        1,
        GL_FALSE,
        glm.value_ptr(view)
    )

    glUniformMatrix4fv(
        projectionLoc,
        1,
        GL_FALSE,
        glm.value_ptr(projection)
    )

    # Câmera, luz ambiente e luzes pontuais (Phong)
    lighting.upload(shaderId, camera, view, projection)

    for model in models:
        if hasattr(model, 'custom_visible') and not model.custom_visible:
            continue

        # Uniform model: posição, rotação e escala de cada modelo
        M = model.getModelMatrix()

        glUniformMatrix4fv(
            modelLoc,
            1,
            GL_FALSE,
            glm.value_ptr(M)
        )

        # Realce (multiplicador de cor): alvo mirado, destino errado ou item levitando
        if model is game.aimed:
            if game.held is not None and model.destination_type != game.held.item_type:
                glUniform3f(highlightLoc, 1.25, 0.65, 0.65)
            else:
                glUniform3f(highlightLoc, 1.30, 1.22, 0.70)
        elif model is game.held:
            glUniform3f(highlightLoc, 1.20, 1.02, 1.40)
        else:
            glUniform3f(highlightLoc, 1.0, 1.0, 1.0)

        # Pula manchas já limpas, acessórios coletados e itens ainda escondidos
        if getattr(model, 'cleaned', False) or getattr(model, 'collected', False):
            continue
        if not getattr(model, 'revealed', True):
            continue
        if model is game.cleaning.aimed:
            glUniform3f(highlightLoc, 1.50, 1.12, 1.65)
        model.draw()

    # Varinha/vassoura: OBJ preso à câmera, mesmo shader e iluminação
    wand.set_projection(projection)
    if not game.broom.active:
        if game.equipped == 'wand':
            wand.draw_model(view, modelLoc, highlightLoc)
        else:
            broom_hud.draw_model(view, modelLoc, highlightLoc)

    # Brilho 2D da ponta da varinha
    # Desenha o brilho 2D sem o shader do mundo
    glUseProgram(0)
    if not game.broom.active:
        if game.equipped == 'wand':
            wand.draw()
        else:
            broom_hud.draw()

    # HUDs 2D: legenda, contador, final e mira (a mira some no menu da vassoura)
    # Tamanho da viewport, usado pelos HUDs
    _, _, vp_w, vp_h = glGetIntegerv(GL_VIEWPORT)
    caption_hud.draw(game.caption_text, game.caption_alpha(), vp_w, vp_h)

    # Contador fixo no canto superior esquerdo
    counter_hud.draw(game.counter_text(), 1.0, vp_w, vp_h)

    # Mensagem final temporária no centro
    ending_hud.draw(game.ending_text(), game.ending_alpha(), vp_w, vp_h)

    if not game.broom.active:
        # Mira no centro (oculta no menu da vassoura)
        crosshair_hud.draw(vp_w, vp_h, aimed=game.aimed is not None)


def main():
    global projection

    # Janela e contexto OpenGL
    if not glfw.init():
        raise RuntimeError("Erro ao inicializar GLFW")

    # Contexto OpenGL 4.6 core
    glfw.window_hint(
        glfw.CONTEXT_VERSION_MAJOR, 4
    )

    glfw.window_hint(
        glfw.CONTEXT_VERSION_MINOR, 6
    )

    glfw.window_hint(
        glfw.OPENGL_PROFILE,
        glfw.OPENGL_CORE_PROFILE
    )

    window = glfw.create_window(
        1280,
        720,
        "The Tidy Witch",
        None,
        None
    )

    if not window:

        glfw.terminate()
        raise RuntimeError("Erro ao criar janela OpenGL")

    glfw.make_context_current(window)

    # VSync
    # Sincronização vertical
    glfw.swap_interval(1)

    width, height = glfw.get_framebuffer_size(window)
    glViewport(0, 0, width, height)

    # Inicializa shaders, cena e HUDs (precisa do contexto ativo)
    init()

    # Callbacks de mouse e teclado
    glfw.set_cursor_pos_callback(
        window,
        mouse_callback
    )

    glfw.set_key_callback(
        window,
        key_callback
    )
    glfw.set_mouse_button_callback(window, mouse_button_callback)

    glfw.set_input_mode(
        window,
        glfw.CURSOR,
        glfw.CURSOR_DISABLED
    )

    # Tempo do quadro anterior (deltaTime deixa o movimento independente do FPS)
    lastFrame = glfw.get_time()

    while not glfw.window_should_close(window):

        currentFrame = glfw.get_time()

        deltaTime = currentFrame - lastFrame
        lastFrame = currentFrame

        glfw.poll_events()

        # Atualiza entrada, jogo, varinha, vassoura e luzes
        processInput(window, deltaTime)
        game.update(deltaTime)
        wand.update(deltaTime)
        broom_hud.update(deltaTime)
        lighting.update(deltaTime, wand,
                        game.equipped == 'wand' and not game.broom.active)

        width, height = glfw.get_framebuffer_size(window)
        # Ajusta viewport e projeção ao tamanho da janela; só desenha se ela tem tamanho
        if width > 0 and height > 0:
            glViewport(0, 0, width, height)
            projection = glm.perspective(glm.radians(60.0), width / height, 0.1, 100.0)
            wand.set_projection(projection)
            render()

        glfw.swap_buffers(window)

    # Libera os recursos da GPU
    for model in models:
        model.destroy()

    wand.destroy()
    broom_hud.destroy()
    caption_hud.destroy()
    counter_hud.destroy()
    ending_hud.destroy()
    crosshair_hud.destroy()
    lighting.destroy()
    glDeleteProgram(shaderId)

    glfw.terminate()


if __name__ == "__main__":
    main()
