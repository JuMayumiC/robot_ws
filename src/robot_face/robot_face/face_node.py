
import json
import queue
import subprocess
import threading
from pathlib import Path

import pygame
import rclpy

from rclpy.node import Node
from std_msgs.msg import String

from .renderer import Renderer
from .animator import Animator
from .expressions import (
    NORMAL,
    HAPPY,
    SAD,
    ANGRY,
)


# ==========================================================
# CAMINHOS
# ==========================================================

SOURCE_DIR = Path.home() / "robot_ws" / "src"

KOKORO_PYTHON = (
    Path.home()
    / "robot_tts"
    / ".venv-kokoro312"
    / "bin"
    / "python"
)


# ==========================================================
# EXPRESSÕES ASSOCIADAS ÀS EMOÇÕES DO KOKORO
# ==========================================================

SPEECH_EXPRESSIONS = {
    "neutra": ("normal", NORMAL),
    "alegre": ("happy", HAPPY),
    "triste": ("sad", SAD),
    "surpresa": ("happy", HAPPY),
    "curiosa": ("normal", NORMAL),
    "raiva": ("angry", ANGRY),
}


class FaceNode(Node):

    def __init__(self):

        super().__init__("robot_face_node")

        # ==================================================
        # FACE
        # ==================================================

        self.renderer = Renderer()
        self.animator = Animator(self.renderer.state)

        self.current_expression = "normal"
        self.last_speech_expression = None

        # ==================================================
        # COMUNICAÇÃO ROS 2
        # ==================================================

        self.speak_sub = self.create_subscription(
            String,
            "/robot_face/speak",
            self.speak_callback,
            10
        )

        self.control_sub = self.create_subscription(
            String,
            "/robot_face/control",
            self.control_callback,
            10
        )

        self.expression_sub = self.create_subscription(
            String,
            "/robot_face/expression",
            self.expression_callback,
            10
        )

        self.status_pub = self.create_publisher(
            String,
            "/robot_face/status",
            10
        )

        # ==================================================
        # SERVIÇO KOKORO
        # ==================================================

        self.service_ready = False

        self.service_events = queue.Queue()

        self.service_lock = threading.Lock()

        self.service_process = None

        self.start_kokoro_service()

        self.get_logger().info(
            "Nó da face iniciado."
        )

    # ======================================================
    # PUBLICAÇÃO DE ESTADO
    # ======================================================

    def publish_status(self, event, **kwargs):

        message = {
            "event": event,
            "expression": self.current_expression,
            **kwargs
        }

        ros_message = String()
        ros_message.data = json.dumps(
            message,
            ensure_ascii=False
        )

        self.status_pub.publish(ros_message)

    # ======================================================
    # INICIAR KOKORO
    # ======================================================

    def start_kokoro_service(self):

        if not KOKORO_PYTHON.is_file():

            raise FileNotFoundError(
                f"Python do Kokoro não encontrado: {KOKORO_PYTHON}"
            )

        self.service_process = subprocess.Popen(
            [
                str(KOKORO_PYTHON),
                "-m",
                "robot_kokoro.service"
            ],
            cwd=str(SOURCE_DIR),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=None,
            text=True,
            bufsize=1
        )

        self.reader_thread = threading.Thread(
            target=self.read_kokoro_events,
            daemon=True
        )

        self.reader_thread.start()

        self.get_logger().info(
            "Processo do Kokoro iniciado."
        )

    # ======================================================
    # LER EVENTOS DO KOKORO
    # ======================================================

    def read_kokoro_events(self):

        process = self.service_process

        if process is None:
            return

        for line in process.stdout:

            try:
                event = json.loads(line)
                self.service_events.put(event)

            except json.JSONDecodeError:

                self.service_events.put({
                    "event": "error",
                    "message": "Resposta JSON inválida do Kokoro."
                })

        self.service_events.put({
            "event": "service_exited"
        })

    # ======================================================
    # ENVIAR COMANDOS AO KOKORO
    # ======================================================

    def send_kokoro_command(self, command, **kwargs):

        process = self.service_process

        if process is None or process.poll() is not None:

            self.get_logger().error(
                "O processo do Kokoro não está ativo."
            )

            self.publish_status(
                "error",
                message="O processo do Kokoro não está ativo."
            )

            return False

        message = {
            "command": command,
            **kwargs
        }

        try:

            with self.service_lock:

                process.stdin.write(
                    json.dumps(message, ensure_ascii=False)
                    + "\n"
                )

                process.stdin.flush()

            return True

        except (BrokenPipeError, OSError) as error:

            self.get_logger().error(
                f"Falha ao enviar comando ao Kokoro: {error}"
            )

            self.publish_status(
                "error",
                message=str(error)
            )

            return False

    # ======================================================
    # CALLBACK: FALAR
    # ======================================================

    def speak_callback(self, message):

        text = message.data.strip()

        if not text:
            self.publish_status(
                "error",
                message="A história está vazia."
            )
            return

        if not self.service_ready:

            self.publish_status(
                "error",
                message="O Kokoro ainda não está pronto."
            )
            return

        self.send_kokoro_command(
            "speak",
            text=text
        )

    # ======================================================
    # CALLBACK: CONTROLE
    # ======================================================

    def control_callback(self, message):

        command = message.data.strip().lower()

        if command not in (
            "pause",
            "resume",
            "stop",
            "status"
        ):

            self.publish_status(
                "error",
                message=f"Controle desconhecido: {command}"
            )

            return

        self.send_kokoro_command(command)

    # ======================================================
    # CALLBACK: EXPRESSÃO
    # ======================================================

    def expression_callback(self, message):

        expression = message.data.strip().lower()

        expressions = {
            "normal": NORMAL,
            "happy": HAPPY,
            "sad": SAD,
            "angry": ANGRY,
            "raiva": ("angry", ANGRY),
        }

        if expression == "sleep":

            self.animator.stop_talking()
            self.last_speech_expression = None

            self.animator.start_sleep()

            self.current_expression = "sleep"

        elif expression == "wake":

            self.animator.stop_sleep()
            self.renderer.state.set_face(*NORMAL)

            self.last_speech_expression = None
            self.current_expression = "normal"

        elif expression in expressions:

            self.animator.stop_sleep()

            self.renderer.state.set_face(
                *expressions[expression]
            )

            self.last_speech_expression = None
            self.current_expression = expression

        else:

            self.publish_status(
                "error",
                message=f"Expressão desconhecida: {expression}"
            )

            return

        self.publish_status(
            "expression_changed"
        )

    # ======================================================
    # ATUALIZAR EXPRESSÃO DURANTE A FALA
    # ======================================================

    def update_speech_expression(self):

        if not self.animator.emotion_intervals:
            return

        elapsed = self.animator.get_talk_elapsed()

        active_emotion = None

        for start, end, emotion in self.animator.emotion_intervals:

            if start <= elapsed < end:

                active_emotion = emotion
                break

        # Se não houver emoção ativa, preserva a expressão atual.
        # Isso evita mudanças durante pausas entre parágrafos.

        if active_emotion is None:
            return

        if active_emotion not in SPEECH_EXPRESSIONS:
            return

        if active_emotion == self.last_speech_expression:
            return

        expression_name, expression = SPEECH_EXPRESSIONS[
            active_emotion
        ]

        self.renderer.state.set_face(*expression)

        self.current_expression = expression_name
        self.last_speech_expression = active_emotion

    # ======================================================
    # RESTAURAR EXPRESSÃO NORMAL
    # ======================================================

    def reset_speech_expression(self):

        self.last_speech_expression = None

        self.renderer.state.set_face(*NORMAL)

        self.current_expression = "normal"

    # ======================================================
    # PROCESSAR EVENTOS DO KOKORO
    # ======================================================

    def process_service_events(self):

        while True:

            try:
                event = self.service_events.get_nowait()

            except queue.Empty:
                break

            event_name = event.get("event")

            # ----------------------------------------------
            # SERVIÇO PRONTO
            # ----------------------------------------------

            if event_name == "ready":

                self.service_ready = True

                self.get_logger().info(
                    "Kokoro pronto para receber histórias."
                )

            # ----------------------------------------------
            # ÁUDIO INICIADO
            # ----------------------------------------------

            elif event_name == "playback_started":

                self.animator.start_talking(
                    event.get("silence_intervals", []),
                    event.get("emotion_intervals", [])
                )

                self.last_speech_expression = None

            # ----------------------------------------------
            # ÁUDIO PAUSADO
            # ----------------------------------------------

            elif event_name == "paused":

                self.animator.pause_talking()

            # ----------------------------------------------
            # ÁUDIO RETOMADO
            # ----------------------------------------------

            elif event_name == "resumed":

                self.animator.resume_talking()

            # ----------------------------------------------
            # ÁUDIO FINALIZADO
            # ----------------------------------------------

            elif event_name in ("finished", "stopped"):

                self.animator.stop_talking()
                self.reset_speech_expression()

            # ----------------------------------------------
            # ERRO
            # ----------------------------------------------

            elif event_name == "error":

                self.animator.stop_talking()
                self.reset_speech_expression()

                self.get_logger().error(
                    event.get("message", "Erro no Kokoro.")
                )

            # ----------------------------------------------
            # SERVIÇO ENCERRADO
            # ----------------------------------------------

            elif event_name == "service_exited":

                self.service_ready = False

                self.animator.stop_talking()
                self.reset_speech_expression()

                self.get_logger().warning(
                    "O processo do Kokoro foi encerrado."
                )

            # ----------------------------------------------
            # PUBLICAR EVENTOS
            # ----------------------------------------------

            self.publish_status(
                event_name,
                **{
                    key: value
                    for key, value in event.items()
                    if key != "event"
                }
            )

    # ======================================================
    # ENCERRAR SERVIÇO
    # ======================================================

    def shutdown_kokoro_service(self):

        process = self.service_process

        if process is None:
            return

        if process.poll() is None:

            try:

                with self.service_lock:

                    process.stdin.write(
                        '{"command":"shutdown"}\n'
                    )

                    process.stdin.flush()

                process.wait(timeout=5)

            except (subprocess.TimeoutExpired, BrokenPipeError, OSError):

                process.terminate()

                try:
                    process.wait(timeout=3)

                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()

        self.service_process = None


# ==========================================================
# PROGRAMA PRINCIPAL
# ==========================================================

def main(args=None):

    rclpy.init(args=args)

    node = None
    clock = None
    running = True

    try:

        node = FaceNode()

        clock = pygame.time.Clock()

        while rclpy.ok() and running:

            # ----------------------------------------------
            # EVENTOS DO PYGAME
            # ----------------------------------------------

            for event in pygame.event.get():

                if event.type == pygame.QUIT:
                    running = False

                elif (
                    event.type == pygame.KEYDOWN
                    and event.key == pygame.K_ESCAPE
                ):
                    running = False

            # ----------------------------------------------
            # ROS 2
            # ----------------------------------------------

            rclpy.spin_once(
                node,
                timeout_sec=0.01
            )

            # ----------------------------------------------
            # EVENTOS DO KOKORO
            # ----------------------------------------------

            node.process_service_events()

            # ----------------------------------------------
            # EXPRESSÕES E ANIMAÇÃO
            # ----------------------------------------------

            node.update_speech_expression()

            node.animator.update()

            # ----------------------------------------------
            # RENDERIZAÇÃO
            # ----------------------------------------------

            node.renderer.draw()

            clock.tick(60)

    except KeyboardInterrupt:
        pass

    finally:

        if node is not None:

            node.shutdown_kokoro_service()
            node.destroy_node()

        pygame.quit()

        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
