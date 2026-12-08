#version 460 core

// Vertex shader do HUD 2D (legendas, contadores e mira).
// a_pos ja vem em coordenadas NDC. a_uv tem dois usos, conforme o modo do
// fragment shader: coordenada do atlas da fonte (texto) ou posicao local em
// pixels, com origem no centro da forma (painel e mira).

layout(location = 0) in vec2 a_pos;
layout(location = 1) in vec2 a_uv;

out vec2 uv;

void main()
{
    uv = a_uv;
    gl_Position = vec4(a_pos, 0.0, 1.0);
}
