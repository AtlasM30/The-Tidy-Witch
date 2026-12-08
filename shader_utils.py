"""Lê os shaders de shaders/ e compila/liga o programa."""
from pathlib import Path

from OpenGL.GL import GL_FRAGMENT_SHADER, GL_VERTEX_SHADER
import OpenGL.GL.shaders as gls

# Pasta dos shaders
SHADER_DIR = Path(__file__).resolve().parent / "shaders"


# Lê o texto de um arquivo de shader
def read_shader(filename):
    return (SHADER_DIR / filename).read_text(encoding="utf-8")


def load_program(vertex_file, fragment_file):
    # Compila cada etapa e liga o programa
    return gls.compileProgram(
        gls.compileShader(read_shader(vertex_file), GL_VERTEX_SHADER),
        gls.compileShader(read_shader(fragment_file), GL_FRAGMENT_SHADER),
    )
