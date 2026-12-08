"""Carregamento dos shaders GLSL a partir da pasta `shaders/`.

Todo codigo GLSL do projeto fica em arquivos dentro de `shaders/`; nenhum
arquivo Python contem codigo de shader. Este modulo so le os arquivos e pede ao
OpenGL (via PyOpenGL) para compilar e ligar o programa.
"""
from pathlib import Path

from OpenGL.GL import GL_FRAGMENT_SHADER, GL_VERTEX_SHADER
import OpenGL.GL.shaders as gls

SHADER_DIR = Path(__file__).resolve().parent / "shaders"


def read_shader(filename):
    return (SHADER_DIR / filename).read_text(encoding="utf-8")


def load_program(vertex_file, fragment_file):
    """Compila `shaders/<vertex_file>` e `shaders/<fragment_file>` e liga o programa."""
    return gls.compileProgram(
        gls.compileShader(read_shader(vertex_file), GL_VERTEX_SHADER),
        gls.compileShader(read_shader(fragment_file), GL_FRAGMENT_SHADER),
    )
