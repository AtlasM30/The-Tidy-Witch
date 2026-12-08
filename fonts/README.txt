Atlas de fonte do HUD (legendas e contadores).

hud_font.png  - canal unico (0-255), grade de 16 colunas com os caracteres de codigo 32-126 e 160-255 (Latin-1,
                inclui todos os acentos do portugues).
hud_font.txt  - tamanho da celula, margens e avanco horizontal de cada caractere.

Gerado a partir da fonte DejaVu Sans Bold (licenca livre Bitstream Vera/DejaVu, que permite uso, copia e
redistribuicao). Em execucao o jogo apenas CARREGA este PNG como textura e desenha cada letra como um
quadrilatero texturizado em OpenGL (shaders/hudVertex.glsl e hudFragment.glsl): nenhuma biblioteca
externa desenha texto.
