
import pygame

from .asset_manager import AssetManager
from .layout import Layout
from .face_state import FaceState


class Renderer:

    def __init__(self):

        pygame.init()

        self.screen = pygame.display.set_mode(
            (Layout.SCREEN_WIDTH, Layout.SCREEN_HEIGHT)
        )

        pygame.display.set_caption("Robot Face")

        self.assets = AssetManager()
        self.state = FaceState()

        # Cache das imagens redimensionadas
        self.scaled_assets = {}

    def draw_image(self, image, x, y, width, height):

        if image is None:
            return

        # Identifica a imagem e o tamanho desejado
        key = (id(image), width, height)

        # Redimensiona apenas quando necessário
        if key not in self.scaled_assets:

            self.scaled_assets[key] = pygame.transform.smoothscale(
                image,
                (width, height)
            )

        scaled_image = self.scaled_assets[key]

        self.screen.blit(scaled_image, (x, y))

    def draw(self):

        # Fundo da janela
        self.screen.fill((30, 30, 30))

        # =====================
        # FACE BASE
        # =====================

        self.draw_image(
            self.assets.get_face(),
            Layout.FACE_X,
            Layout.FACE_Y,
            Layout.FACE_WIDTH,
            Layout.FACE_HEIGHT
        )

        # =====================
        # SOBRANCELHA ESQUERDA
        # =====================

        self.draw_image(
            self.assets.get_eyebrow(
                "left",
                self.state.current_eyebrow
            ),
            Layout.LEFT_EYEBROW_X,
            (
                Layout.LEFT_EYEBROW_Y
                + self.state.left_eyebrow_base_y
                + self.state.eyebrow_anim_y
            ),
            Layout.EYEBROW_WIDTH,
            Layout.EYEBROW_HEIGHT
        )

        # =====================
        # SOBRANCELHA DIREITA
        # =====================

        self.draw_image(
            self.assets.get_eyebrow(
                "right",
                self.state.current_eyebrow
            ),
            Layout.RIGHT_EYEBROW_X,
            (
                Layout.RIGHT_EYEBROW_Y
                + self.state.right_eyebrow_base_y
                + self.state.eyebrow_anim_y
            ),
            Layout.EYEBROW_WIDTH,
            Layout.EYEBROW_HEIGHT
        )

        # =====================
        # OLHO ESQUERDO
        # =====================

        self.draw_image(
            self.assets.get_eye(
                "left",
                self.state.current_eye
            ),
            Layout.LEFT_EYE_X,
            Layout.LEFT_EYE_Y,
            Layout.EYE_WIDTH,
            Layout.EYE_HEIGHT
        )

        # =====================
        # OLHO DIREITO
        # =====================

        self.draw_image(
            self.assets.get_eye(
                "right",
                self.state.current_eye
            ),
            Layout.RIGHT_EYE_X,
            Layout.RIGHT_EYE_Y,
            Layout.EYE_WIDTH,
            Layout.EYE_HEIGHT
        )

        # =====================
        # BOCA E VISEMAS
        # =====================

        if self.state.current_mouth in ["A", "E", "I", "O", "U"]:

            x = Layout.VISEME_X
            y = Layout.VISEME_Y

            if self.state.current_mouth == "I":
                x = Layout.VISEME_I_X
                y = Layout.VISEME_I_Y

            elif self.state.current_mouth == "U":
                x = Layout.VISEME_U_X
                y = Layout.VISEME_U_Y

            self.draw_image(
                self.assets.get_viseme(
                    self.state.current_mouth
                ),
                x,
                y,
                Layout.VISEME_WIDTH,
                Layout.VISEME_HEIGHT
            )

        else:

            self.draw_image(
                self.assets.get_mouth(
                    self.state.current_mouth
                ),
                Layout.MOUTH_X,
                Layout.MOUTH_Y,
                Layout.MOUTH_WIDTH,
                Layout.MOUTH_HEIGHT
            )

        pygame.display.flip()
