# The Tidy Witch

**Jogo 3D de exploração e organização em primeira pessoa, desenvolvido em Python com OpenGL moderno.**

Projeto acadêmico da disciplina de Computação Gráfica da Universidade Federal do Ceará (UFC) — Campus Russas.

## Sobre o projeto

The Tidy Witch é um jogo ambientado no quarto de uma bruxa, com estética low-poly e temática de fantasia. O jogador utiliza uma varinha mágica para levitar e organizar objetos e uma vassoura para limpar manchas de sujeira, descobrir itens escondidos e desbloquear acessórios de personalização.

## Funcionalidades

- Exploração tridimensional em primeira pessoa, com movimentação pelo teclado e controle de câmera pelo mouse.
- Colisões simplificadas com o ambiente e seleção de objetos por interseção entre raio e AABB.
- Varinha mágica com levitação, transporte de objetos e iluminação própria.
- Vassoura com animação de limpeza e personalização de cabo, cerdas e laço.
- 20 manchas de sujeira interativas, que revelam 11 objetos organizáveis e 9 acessórios colecionáveis.
- Organização por categoria, com posições de encaixe específicas para cada objeto.
- Modelos 3D das ferramentas equipadas, posicionados em relação à câmera.
- Iluminação Phong por fragmento, fontes pontuais e materiais emissivos.
- Texturas aplicadas ao cenário e ao quadro escondido.
- HUD com mira central, legendas contextuais, animações de transparência e contadores de progresso.

## Como instalar e executar

### Pré-requisitos

- Python 3 compatível com as dependências do projeto.
- GPU e driver gráfico com suporte a **OpenGL 4.6 Core Profile** e GLSL 4.60.
- Ambiente gráfico com suporte ao GLFW.
- Git (opcional, para clonar o repositório).

### 1. Obter o código

```bash
git clone -b feat/legendas https://github.com/AtlasM30/The-Tidy-Witch.git
cd The-Tidy-Witch
```

O comando acima obtém a branch que contém a versão final analisada. Caso ela já tenha sido integrada à `main`, utilize `git clone https://github.com/AtlasM30/The-Tidy-Witch.git`.

Também é possível baixar o ZIP pelo GitHub, extrair seu conteúdo e abrir o terminal na pasta que contém `main.py` e `requirements.txt`.

### 2. Criar um ambiente virtual (recomendado)

**Windows (PowerShell):**

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**Linux (Bash):**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Instalar as dependências

Com o ambiente virtual ativado:

```bash
python -m pip install -r requirements.txt
```

### 4. Iniciar o jogo

```bash
python main.py
```

Execute o comando na raiz do projeto e mantenha as pastas `models/`, `fonts/` e `shaders/` junto ao código. A aplicação abrirá uma janela gráfica com o quarto da bruxa.

Caso a janela não seja criada, verifique o suporte do driver a OpenGL 4.6. Se houver erro de importação, confira se as dependências foram instaladas no mesmo ambiente Python utilizado para executar o jogo.

## Controles

| Controle             | Ação                                                                |
| -------------------- | ------------------------------------------------------------------- |
| W, A, S, D           | Movimentar a personagem                                             |
| Mouse                | Orientar a câmera                                                   |
| 1                    | Equipar a varinha                                                   |
| 2                    | Equipar a vassoura após adquiri-la                                  |
| E ou clique esquerdo | Interagir, pegar, organizar, coletar ou limpar, conforme o contexto |
| Q                    | Soltar o objeto levitado                                            |
| F ou clique direito  | Alternar a luz da varinha                                           |
| Esc                  | Liberar ou capturar o cursor                                        |

Na bancada de personalização, as teclas `1`, `2` e `3` alternam, respectivamente, cabo, cerdas e laço entre as opções desbloqueadas. Pressione `E` ou `Esc` para sair desse modo.

## Como jogar

1. Aponte para a vassoura na bancada e pressione `E` para adquiri-la.
2. Pressione `2` para equipar a vassoura e interaja com as manchas de sujeira para limpá-las.
3. Após a animação de limpeza, o item escondido será revelado.
4. Utilize a varinha (`1`) para pegar e transportar os objetos organizáveis até seus destinos.
5. Colete os acessórios revelados e utilize a bancada para personalizar a vassoura.
6. Acompanhe as instruções e os contadores do HUD para completar os objetivos.

### Objetos e destinos

| Categoria   | Quantidade | Destino                         |
| ----------- | ---------: | ------------------------------- |
| Livros      |          3 | Estante                         |
| Poções      |          3 | Bancada de alquimia             |
| Pergaminhos |          2 | Escrivaninha                    |
| Cristais    |          2 | Cesto                           |
| Quadro      |          1 | Suporte na parede acima da cama |
| **Total**   |     **11** |                                 |

Além dos objetos organizáveis, existem nove acessórios para personalização. O progresso da organização e da coleta aparece no HUD; o título da janela também acompanha a limpeza.

## Tecnologias utilizadas

| Tecnologia          | Finalidade                                                   |
| ------------------- | ------------------------------------------------------------ |
| Python              | Linguagem principal e lógica do jogo                         |
| PyOpenGL            | Acesso às funções do OpenGL                                  |
| PyOpenGL-accelerate | Aceleração de operações do PyOpenGL                          |
| GLFW                | Criação da janela, contexto gráfico e entradas               |
| PyGLM               | Vetores, matrizes e transformações geométricas               |
| NumPy               | Preparação dos dados geométricos                             |
| Pillow              | Leitura e decodificação das imagens utilizadas como texturas |
| GLSL                | Programação dos shaders                                      |
| OBJ / MTL           | Armazenamento dos modelos e materiais                        |

## Implementação gráfica

### Pipeline e transformações

O projeto utiliza o pipeline programável do OpenGL moderno, com VAOs para configuração dos atributos, VBOs para armazenamento de vértices, Vertex Shaders, Fragment Shaders e teste de profundidade. As matrizes Model, View e Projection são utilizadas para posicionar os objetos e projetar o cenário em perspectiva.

### Modelos, materiais e texturas

O carregador implementado no projeto interpreta arquivos OBJ e MTL, preparando posições, normais, cores, propriedades dos materiais e coordenadas de textura. O Pillow decodifica os arquivos de imagem; a transferência dos pixels à GPU, a amostragem e a aplicação das texturas são realizadas pelo OpenGL. A inversão vertical das coordenadas de textura do cenário é tratada no Vertex Shader.

### Iluminação

O Fragment Shader implementa o modelo de Phong, com componentes ambiente, difusa e especular, atenuação de luzes pontuais e tratamento de materiais emissivos. As fontes incluem velas, lanterna e a luz associada à varinha.

### Colisões e interação

As colisões da câmera e a seleção por raio e caixas delimitadoras (AABB) são implementadas no próprio código, sem motor de física externo. A levitação e a limpeza utilizam transformações geométricas e atualização do estado ao longo do tempo.

### Interface (HUD)

As legendas e os contadores utilizam um atlas de caracteres pré-gerado, localizado em `fonts/`. O código calcula o posicionamento, o espaçamento e as coordenadas UV dos caracteres, renderizando cada letra como um quadrilátero texturizado. O fundo e as bordas das legendas são calculados pelo shader.

O Pillow é utilizado apenas para carregar a imagem do atlas, sem `ImageDraw` ou `ImageFont` para desenhar textos durante a execução. A mira é renderizada com geometria própria, VAO, VBO e cálculo de distância no Fragment Shader. Os shaders GLSL ficam em arquivos dedicados na pasta `shaders/`.

## Estrutura do projeto

```text
The-Tidy-Witch/
├── main.py
├── scene.py
├── camera.py
├── model.py
├── model_loader.py
├── lighting.py
├── interaction.py
├── game_state.py
├── cleaning.py
├── organization_slots.py
├── broom_customization.py
├── broom_hud.py
├── wand_hud.py
├── wand.py
├── caption_hud.py
├── crosshair_hud.py
├── hud_font.py
├── shader_utils.py
├── models/
├── fonts/
├── shaders/
├── requirements.txt
├── LEIA_PRIMEIRO.md
└── README.md
```

| Arquivo ou pasta               | Responsabilidade                                                  |
| ------------------------------ | ----------------------------------------------------------------- |
| `main.py`                      | Inicialização, entradas, atualização e laço de renderização       |
| `scene.py`                     | Montagem do cenário, modelos, manchas e itens escondidos          |
| `camera.py`                    | Câmera, movimentação e colisões                                   |
| `model.py`                     | Recursos gráficos, texturas, transformações e desenho dos modelos |
| `model_loader.py`              | Leitura e processamento de OBJ/MTL                                |
| `lighting.py`                  | Fontes de luz e envio dos parâmetros de iluminação                |
| `interaction.py`               | Seleção de objetos e testes de interseção                         |
| `game_state.py`                | Estado do jogo, ferramentas, levitação e progresso                |
| `cleaning.py`                  | Limpeza das manchas e descoberta dos itens                        |
| `organization_slots.py`        | Posições de encaixe dos objetos                                   |
| `broom_customization.py`       | Personalização e desbloqueio de acessórios                        |
| `broom_hud.py` / `wand_hud.py` | Representação e animação das ferramentas equipadas                |
| `caption_hud.py`               | Legendas e contadores na tela                                     |
| `crosshair_hud.py`             | Renderização da mira central                                      |
| `hud_font.py`                  | Carregamento do atlas e informações dos caracteres                |
| `shader_utils.py`              | Leitura, compilação e ligação dos shaders                         |
| `models/`                      | Modelos OBJ, materiais MTL e imagens de textura                   |
| `fonts/`                       | Atlas de caracteres e métricas da fonte                           |
| `shaders/`                     | Código GLSL do cenário, HUD e efeitos                             |

## Contexto acadêmico

O projeto integra conteúdos da disciplina de Computação Gráfica, incluindo transformações geométricas, projeção em perspectiva, câmera, modelos tridimensionais, iluminação, texturização, rasterização e interação com o ambiente virtual.

**Instituição:** Universidade Federal do Ceará — Campus Russas  
**Curso:** Engenharia de Software  
**Disciplina:** Computação Gráfica  
**Professor:** Rafael Ivo  
**Equipe:** Arthur Araújo, José Charles e José Matheus.
