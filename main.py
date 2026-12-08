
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

# Variáveis globais
shaderId = None
camera = None
models = []
game = None
wand = None
broom_hud = None
caption_hud = None
counter_hud = None
ending_hud = None
crosshair_hud = None
lighting = None

# Matriz de projeção
projection = None

# Localização dos uniforms
modelLoc = None
viewLoc = None
projectionLoc = None
highlightLoc = None

# Controle do mouse
lastX = 1280 / 2
lastY = 720 / 2

firstMouse = True
mouseCaptured = True


# Configurações iniciais
def init():

    global shaderId, camera, models, projection, game, wand, broom_hud, caption_hud, counter_hud, ending_hud, crosshair_hud, lighting
    global modelLoc, viewLoc, projectionLoc, highlightLoc

    # Configurações OpenGL
    glClearColor(0.2, 0.2, 0.2, 1.0)
    glEnable(GL_DEPTH_TEST)

    here = os.path.dirname(
        os.path.abspath(__file__)
    )

    # Carregando shaders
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

    # Compilando shaders
    vsId = gls.compileShader(
        vsSource,
        GL_VERTEX_SHADER
    )

    fsId = gls.compileShader(
        fsSource,
        GL_FRAGMENT_SHADER
    )

    shaderId = gls.compileProgram(vsId, fsId)

    # Localização dos uniforms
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

    # Montando a cena
    models = build_scene(here)

    # Criando a câmera
    camera = Camera()

    # Colisões dos móveis
    # Compatível com as posições e rotações do scene.py
    for model in models:
        if getattr(model, "collision", False):
            camera.addObstacle(*model.getBoundsXZ())

    game = GameState(models, camera)
    wand = WandHUD()
    broom_hud = BroomHUD(game.broom)
    caption_hud = CaptionHUD()
    counter_hud = CaptionHUD(font_size=26, align="left", anchor="topleft")
    ending_hud = CaptionHUD(font_size=48, align="center", anchor="center")
    crosshair_hud = CrosshairHUD()

    # Luzes: chamas das velas (detectadas nos modelos) + ponta da varinha
    lighting = LightingSystem(models, here)
    lighting.bind(shaderId)

    # Projeção em perspectiva
    projection = glm.perspective(
        glm.radians(60.0),
        1280 / 720,
        0.1,
        100.0
    )
    wand.set_projection(projection)


# Processando teclado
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


# Movimentação do mouse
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


# ESC para capturar/liberar mouse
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


def toggle_wand_light():
    on = lighting.toggle_wand_light()
    game.message = 'Luz da varinha ligada.' if on else 'Luz da varinha apagada.'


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


# Renderização
def render():

    glClear(
        GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT
    )

    glUseProgram(shaderId)

    # Matriz View
    view = camera.getViewMatrix()

    glUniformMatrix4fv(
        viewLoc,
        1,
        GL_FALSE,
        glm.value_ptr(view)
    )

    # Matriz Projection
    glUniformMatrix4fv(
        projectionLoc,
        1,
        GL_FALSE,
        glm.value_ptr(projection)
    )

    # Câmera, luz ambiente e luzes pontuais (modelo de Phong)
    lighting.upload(shaderId, camera, view, projection)

    # Renderizando todos os modelos
    for model in models:
        if hasattr(model, 'custom_visible') and not model.custom_visible:
            continue

        M = model.getModelMatrix()

        glUniformMatrix4fv(
            modelLoc,
            1,
            GL_FALSE,
            glm.value_ptr(M)
        )

        if model is game.aimed:
            if game.held is not None and model.destination_type != game.held.item_type:
                glUniform3f(highlightLoc, 1.25, 0.65, 0.65)
            else:
                glUniform3f(highlightLoc, 1.30, 1.22, 0.70)
        elif model is game.held:
            glUniform3f(highlightLoc, 1.20, 1.02, 1.40)
        else:
            glUniform3f(highlightLoc, 1.0, 1.0, 1.0)

        if getattr(model, 'cleaned', False) or getattr(model, 'collected', False):
            continue
        if not getattr(model, 'revealed', True):
            continue
        if model is game.cleaning.aimed:
            glUniform3f(highlightLoc, 1.50, 1.12, 1.65)
        model.draw()

    # Varinha: modelo OBJ preso a camera, com o mesmo shader e iluminacao.
    wand.set_projection(projection)
    if not game.broom.active:
        if game.equipped == 'wand':
            wand.draw_model(view, modelLoc, highlightLoc)
        else:
            broom_hud.draw_model(view, modelLoc, highlightLoc)

    # Brilho 2D da ponta da varinha / HUD da vassoura.
    glUseProgram(0)
    if not game.broom.active:
        if game.equipped == 'wand':
            wand.draw()
        else:
            broom_hud.draw()

    # Legenda breve (ex.: ao pegar/clicar no quadro).
    _, _, vp_w, vp_h = glGetIntegerv(GL_VIEWPORT)
    caption_hud.draw(game.caption_text, game.caption_alpha(), vp_w, vp_h)

    # Contadores fixos no canto superior esquerdo.
    counter_hud.draw(game.counter_text(), 1.0, vp_w, vp_h)

    # Final do jogo: mensagem temporaria no centro da tela.
    ending_hud.draw(game.ending_text(), game.ending_alpha(), vp_w, vp_h)

    # Mira no centro da tela (oculta na tela de personalizacao da vassoura).
    if not game.broom.active:
        crosshair_hud.draw(vp_w, vp_h, aimed=game.aimed is not None)


# Função principal
def main():
    global projection

    if not glfw.init():
        raise RuntimeError("Erro ao inicializar GLFW")

    # OpenGL 4.6 Core Profile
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

    # Sincronização vertical
    glfw.swap_interval(1)

    # Ajustando viewport
    width, height = glfw.get_framebuffer_size(window)
    glViewport(0, 0, width, height)

    # Inicializando jogo
    init()

    # Callbacks
    glfw.set_cursor_pos_callback(
        window,
        mouse_callback
    )

    glfw.set_key_callback(
        window,
        key_callback
    )
    glfw.set_mouse_button_callback(window, mouse_button_callback)

    # Capturando mouse
    glfw.set_input_mode(
        window,
        glfw.CURSOR,
        glfw.CURSOR_DISABLED
    )

    # Controle de tempo
    lastFrame = glfw.get_time()

    # Loop principal
    while not glfw.window_should_close(window):

        currentFrame = glfw.get_time()

        deltaTime = currentFrame - lastFrame
        lastFrame = currentFrame

        glfw.poll_events()

        processInput(window, deltaTime)
        game.update(deltaTime)
        wand.update(deltaTime)
        broom_hud.update(deltaTime)
        lighting.update(deltaTime, wand,
                        game.equipped == 'wand' and not game.broom.active)

        width, height = glfw.get_framebuffer_size(window)
        if width > 0 and height > 0:
            glViewport(0, 0, width, height)
            projection = glm.perspective(glm.radians(60.0), width / height, 0.1, 100.0)
            wand.set_projection(projection)
            render()

        glfw.swap_buffers(window)

    # Liberando recursos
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
