#version 460 core

// Fragment shader do HUD 2D. Um unico programa desenha tres tipos de elemento:
//   mode 0: letra do atlas da fonte (canal vermelho = cobertura)
//   mode 1: painel retangular de cantos arredondados com contorno
//   mode 2: ponto da mira, com contorno escuro

in vec2 uv;
out vec4 fragColor;

uniform int mode;
uniform sampler2D fontAtlas;
uniform vec4 color;          // cor do texto / do preenchimento / do ponto
uniform vec4 outlineColor;   // cor do contorno do painel
uniform vec2 halfSizePx;     // meio tamanho do painel, em pixels
uniform float radius;        // raio dos cantos (painel) ou do ponto (mira), em pixels
uniform float outline;       // espessura do contorno, em pixels
uniform float alpha;         // opacidade geral (fade)

// Distancia com sinal ate um retangulo de cantos arredondados centrado na origem.
float roundBoxDistance(vec2 p, vec2 halfSize, float r)
{
    vec2 q = abs(p) - halfSize + r;
    return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r;
}

void main()
{
    if (mode == 0) {
        float coverage = texture(fontAtlas, uv).r;
        fragColor = vec4(color.rgb, color.a * coverage * alpha);
    }
    else if (mode == 1) {
        float d = roundBoxDistance(uv, halfSizePx, radius);
        float edge = max(fwidth(d), 0.0001);
        float inside = 1.0 - smoothstep(-edge, edge, d);                  // forma inteira
        float core = 1.0 - smoothstep(-edge, edge, d + outline);          // sem o contorno
        vec4 c = mix(outlineColor, color, core);
        fragColor = vec4(c.rgb, c.a * inside * alpha);
    }
    else {
        float d = length(uv);
        float edge = max(fwidth(d), 0.0001);
        float dot_ = 1.0 - smoothstep(radius - edge, radius + edge, d);
        float ring = 1.0 - smoothstep(radius + outline - edge, radius + outline + edge, d);
        if (ring <= 0.0) discard;
        vec3 c = mix(vec3(0.05, 0.03, 0.08), color.rgb, dot_);
        fragColor = vec4(c, max(ring * 0.85, dot_));
    }
}
