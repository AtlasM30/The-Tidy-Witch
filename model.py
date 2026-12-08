
import ctypes
import glm
from PIL import Image
from OpenGL.GL import *
from model_loader import load_obj, find_emissive_anchors


class Model:

    def __init__(self, path, texture_path=None, texture_materials=None):

        # Carrega o OBJ/MTL: vértices, faces e o buffer pronto para a GPU
        vertices, faces, render_vertices = load_obj(
            path,
            textured=texture_path is not None,
            texture_materials=texture_materials
        )

        # Vértices originais (para colisão)
        self.vertices = [
            glm.vec3(v[0], v[1], v[2])
            for v in vertices
        ]

        # Base de cada malha "flame": de lá sai a luz da vela
        self.flame_anchors = [
            glm.vec3(*c) for c in find_emissive_anchors(render_vertices)
        ]

        # Quantidade de vértices a desenhar
        self.qtdVertices = len(render_vertices)

        # Transformações do objeto (posição, rotação em graus, escala)
        self.position = glm.vec3(0.0, 0.0, 0.0)

        self.rotation = glm.vec3(0.0, 0.0, 0.0)

        self.scale = glm.vec3(1.0, 1.0, 1.0)

        # Textura difusa (opcional)
        self.textureId = None
        if texture_path is not None:
            with Image.open(texture_path) as image:
                # Pillow só decodifica o PNG; a inversão vertical (v -> 1 - v) é feita no vertexShader.glsl
                image = image.convert("RGB")
                width, height = image.size
                image_data = image.tobytes()

            # Cria a textura na GPU: repetição ativada e filtro NEAREST (pixels nítidos)
            self.textureId = glGenTextures(1)
            glBindTexture(GL_TEXTURE_2D, self.textureId)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_NEAREST)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_NEAREST)
            unpack_alignment = glGetIntegerv(GL_UNPACK_ALIGNMENT)
            glPixelStorei(GL_UNPACK_ALIGNMENT, 1)
            glTexImage2D(
                GL_TEXTURE_2D,
                0,
                GL_RGB,
                width,
                height,
                0,
                GL_RGB,
                GL_UNSIGNED_BYTE,
                image_data
            )
            glPixelStorei(GL_UNPACK_ALIGNMENT, unpack_alignment)
            glBindTexture(GL_TEXTURE_2D, 0)

        # VAO: guarda a configuração dos atributos de vértice
        self.vaoId = glGenVertexArrays(1)
        glBindVertexArray(self.vaoId)

        # VBO: buffer com os vértices na GPU
        self.vboId = glGenBuffers(1)
        glBindBuffer(GL_ARRAY_BUFFER, self.vboId)

        # Envia os vértices para a GPU
        glBufferData(
            GL_ARRAY_BUFFER,
            render_vertices.nbytes,
            render_vertices,
            GL_STATIC_DRAW
        )

        # 15 floats por vértice (deve bater com model_loader.load_obj):
        # posição(3) cor(3) normal(3) material(3) st(2) usa_textura(1)
        stride = 15 * 4

        # Posição: X, Y, Z (location 0)
        glEnableVertexAttribArray(0)
        glVertexAttribPointer(
            0, 3, GL_FLOAT, GL_FALSE, stride, ctypes.c_void_p(0)
        )

        # Cor difusa: R, G, B
        glEnableVertexAttribArray(1)
        glVertexAttribPointer(
            1, 3, GL_FLOAT, GL_FALSE, stride, ctypes.c_void_p(3 * 4)
        )

        # Normal da face (Phong)
        glEnableVertexAttribArray(2)
        glVertexAttribPointer(
            2, 3, GL_FLOAT, GL_FALSE, stride, ctypes.c_void_p(6 * 4)
        )

        # material: emissivo, ks (especular), ns (brilho)
        glEnableVertexAttribArray(3)
        glVertexAttribPointer(
            3, 3, GL_FLOAT, GL_FALSE, stride, ctypes.c_void_p(9 * 4)
        )
        
        # Coordenadas de textura ST
        glEnableVertexAttribArray(4)
        glVertexAttribPointer(
            4, 2, GL_FLOAT, GL_FALSE, stride, ctypes.c_void_p(12 * 4)
        )

        # Indicador de uso de textura
        glEnableVertexAttribArray(5)
        glVertexAttribPointer(
            5, 1, GL_FLOAT, GL_FALSE, stride, ctypes.c_void_p(14 * 4)
        )

        # Desvincula VBO e VAO
        glBindBuffer(GL_ARRAY_BUFFER, 0)
        glBindVertexArray(0)

    # Define a posição do objeto
    def setPosition(self, x, y, z):

        self.position = glm.vec3(x, y, z)

    # Define a rotação em graus (X, Y, Z)
    def setRotation(self, x, y, z):

        self.rotation = glm.vec3(x, y, z)

    # Define a escala
    def setScale(self, x, y, z):

        self.scale = glm.vec3(x, y, z)

    # Matriz model: T * Rx * Ry * Rz * S
    def getModelMatrix(self):

        M = glm.mat4(1.0)

        # Translação
        M = glm.translate(M, self.position)

        # Rotação em X
        M = glm.rotate(
            M,
            glm.radians(self.rotation.x),
            glm.vec3(1.0, 0.0, 0.0)
        )

        # Rotação em Y
        M = glm.rotate(
            M,
            glm.radians(self.rotation.y),
            glm.vec3(0.0, 1.0, 0.0)
        )

        # Rotação em Z
        M = glm.rotate(
            M,
            glm.radians(self.rotation.z),
            glm.vec3(0.0, 0.0, 1.0)
        )

        # Escala
        M = glm.scale(M, self.scale)

        return M

    # Desenha o modelo: textura (se houver) e VAO
    def draw(self):

        glActiveTexture(GL_TEXTURE0)
        glBindTexture(GL_TEXTURE_2D, self.textureId or 0)
        glBindVertexArray(self.vaoId)

        glDrawArrays(
            GL_TRIANGLES,
            0,
            self.qtdVertices
        )

        glBindVertexArray(0)

    # Libera textura, buffer e VAO da GPU
    def destroy(self):

        if self.textureId is not None:
            glDeleteTextures(1, [self.textureId])
        glDeleteBuffers(1, [self.vboId])
        glDeleteVertexArrays(1, [self.vaoId])
       
    # Caixa do modelo no mundo (minX, maxX, minZ, maxZ), usada nas colisões
    def getBoundsXZ(self):

        M = self.getModelMatrix()

        minX = float("inf")
        maxX = float("-inf")
        minZ = float("inf")
        maxZ = float("-inf")

        for vertex in self.vertices:

            # Vértice no mundo
            transformed = M * glm.vec4(vertex, 1.0)

            minX = min(minX, transformed.x)
            maxX = max(maxX, transformed.x)

            minZ = min(minZ, transformed.z)
            maxZ = max(maxZ, transformed.z)

        return minX, maxX, minZ, maxZ
