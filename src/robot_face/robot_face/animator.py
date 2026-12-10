
import pygame
import random


class Animator:

    def __init__(self, state):

        self.state = state

        # ==================================================
        # MODO
        # ==================================================

        self.mode = "normal"

        # ==================================================
        # FALA
        # ==================================================

        self.talking = False

        self.talk_timer = 0
        self.talk_speed = 120

        self.viseme_index = 0

        # Intervalos de silêncio recebidos do Kokoro.
        self.silence_intervals = []

        # Intervalos de emoção recebidos do Kokoro.
        # Cada intervalo contém (início, fim, emoção).
        self.emotion_intervals = []

        # Referência temporal do início da reprodução.
        self.talk_start_time = 0

        # Controle de pausa.
        self.talk_paused = False
        self.pause_start_time = 0

        # ==================================================
        # SONO
        # ==================================================

        self.sleep_timer = 0
        self.sleep_speed = 800

        self.sleep_index = 0

        # ==================================================
        # PISCADA
        # ==================================================

        self.blinking = False

        self.blink_timer = 0

        self.next_blink = (
            pygame.time.get_ticks()
            + random.randint(2000, 5000)
        )

        # ==================================================
        # SOBRANCELHAS
        # ==================================================

        self.eyebrow_timer = 0

        self.eyebrow_speed = 120

        self.eyebrow_direction = -1

        self.eyebrow_animation = 0

        self.max_animation = 2

    # ==================================================
    # MODOS
    # ==================================================

    def start_sleep(self):

        self.mode = "sleep"

        self.talking = False

        self.state.set_current_eye("sleepy")

        self.state.set_current_mouth("O")

        self.state.set_eyebrow_pose(2, 2)

        self.sleep_index = 0

        self.sleep_timer = pygame.time.get_ticks()

    def stop_sleep(self):

        self.mode = "normal"

        self.state.set_current_eye(self.state.eye)

        self.state.set_current_mouth(self.state.mouth)

        self.state.reset_eyebrow_pose()

        self.state.reset_eyebrow_animation()

    # ==================================================
    # FALA
    # ==================================================

    def start_talking(
        self,
        silence_intervals=None,
        emotion_intervals=None
    ):

        if self.mode == "sleep":
            return

        self.talking = True

        self.viseme_index = 0

        self.talk_start_time = pygame.time.get_ticks()

        self.talk_timer = self.talk_start_time

        self.talk_paused = False

        self.pause_start_time = 0

        self.silence_intervals = []

        self.emotion_intervals = []

        if silence_intervals:

            self.silence_intervals = sorted(
                [
                    (float(start), float(end))
                    for start, end in silence_intervals
                ],
                key=lambda interval: interval[0]
            )

        if emotion_intervals:

            self.emotion_intervals = sorted(
                [
                    (
                        float(start),
                        float(end),
                        str(emotion).lower()
                    )
                    for start, end, emotion in emotion_intervals
                ],
                key=lambda interval: interval[0]
            )

    def get_talk_elapsed(self):

        if self.talk_paused:

            now = self.pause_start_time

        elif self.talking:

            now = pygame.time.get_ticks()

        else:

            return 0.0

        return max(
            0.0,
            (now - self.talk_start_time) / 1000.0
        )

    def pause_talking(self):

        if not self.talking or self.talk_paused:
            return

        self.talking = False

        self.talk_paused = True

        self.pause_start_time = pygame.time.get_ticks()

    def resume_talking(self):

        if self.mode == "sleep":
            return

        if self.talk_paused:

            now = pygame.time.get_ticks()

            paused_duration = now - self.pause_start_time

            self.talk_start_time += paused_duration

            self.talk_timer += paused_duration

        self.talk_paused = False

        self.talking = True

    def stop_talking(self):

        self.talking = False

        self.talk_paused = False

        self.silence_intervals = []

        self.emotion_intervals = []

        self.state.stop_talking()

    # ==================================================
    # UPDATE
    # ==================================================

    def update(self):

        if self.mode == "sleep":

            self.update_sleep()

            return

        self.update_talking()

        self.update_blink()

        self.update_eyebrows()

    # ==================================================
    # BOCA (FALA)
    # ==================================================

    def update_talking(self):

        if not self.talking:
            return

        now = pygame.time.get_ticks()

        elapsed = self.get_talk_elapsed()

        # Verifica se o áudio está em um intervalo de silêncio.
        in_silence = any(
            start <= elapsed < end
            for start, end in self.silence_intervals
        )

        if in_silence:

            # Durante o silêncio, mantém a boca da expressão atual.
            self.state.set_current_mouth(
                self.state.mouth
            )

            return

        # Fora dos silêncios, anima somente os visemas.
        if now - self.talk_timer >= self.talk_speed:

            sequence = [
                "A",
                "E",
                "O",
                "U",
                "I"
            ]

            self.state.set_current_mouth(
                sequence[self.viseme_index]
            )

            self.viseme_index += 1

            if self.viseme_index >= len(sequence):

                self.viseme_index = 0

            self.talk_timer = now

    # ==================================================
    # SONO
    # ==================================================

    def update_sleep(self):

        now = pygame.time.get_ticks()

        # Mantém os olhos fechados.
        self.state.set_current_eye("sleepy")

        # Respiração da boca (O -> O -> U -> U).
        if now - self.sleep_timer >= self.sleep_speed:

            sequence = [
                "O",
                "O",
                "U",
                "U"
            ]

            self.state.set_current_mouth(
                sequence[self.sleep_index]
            )

            self.sleep_index += 1

            if self.sleep_index >= len(sequence):
                self.sleep_index = 0

            self.sleep_timer = now

        # Movimento suave das sobrancelhas.
        self.update_eyebrows()

    # ==================================================
    # PISCADA
    # ==================================================

    def update_blink(self):

        now = pygame.time.get_ticks()

        if (
            now >= self.next_blink
            and not self.blinking
        ):

            self.state.set_current_eye("blink")

            self.blinking = True

            self.blink_timer = now

        elif self.blinking:

            if now - self.blink_timer >= 150:

                self.state.set_current_eye(
                    self.state.eye
                )

                self.blinking = False

                self.next_blink = (
                    now
                    + random.randint(2000, 5000)
                )

    # ==================================================
    # SOBRANCELHAS
    # ==================================================

    def update_eyebrows(self):

        now = pygame.time.get_ticks()

        if now - self.eyebrow_timer < self.eyebrow_speed:
            return

        self.eyebrow_animation += self.eyebrow_direction

        if self.eyebrow_animation <= -self.max_animation:

            self.eyebrow_direction = 1

        elif self.eyebrow_animation >= self.max_animation:

            self.eyebrow_direction = -1

        self.state.set_eyebrow_animation(
            self.eyebrow_animation
        )

        self.eyebrow_timer = now
