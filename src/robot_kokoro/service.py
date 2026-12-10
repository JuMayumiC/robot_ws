
import json
import sys
import time
import threading

# O stdout será reservado exclusivamente para as mensagens JSON.
# Mensagens comuns e logs serão enviados ao stderr.
PROTOCOL_OUT = sys.stdout
sys.stdout = sys.stderr

from .tts import KokoroTTS
from .player import AudioPlayer


class KokoroService:

    def __init__(self):
        self.tts = KokoroTTS()
        self.player = AudioPlayer()

        self.state = "idle"
        self.stop_requested = False

        self.lock = threading.Lock()
        self.output_lock = threading.Lock()
        self.worker = None

    def emit(self, event, **kwargs):
        message = {
            "event": event,
            **kwargs
        }

        with self.output_lock:
            print(
                json.dumps(message, ensure_ascii=False),
                file=PROTOCOL_OUT,
                flush=True
            )

    def speak(self, text):

        if not isinstance(text, str) or not text.strip():
            self.emit("error", message="O texto está vazio.")
            return

        with self.lock:

            if self.state in ("generating", "playing", "paused"):
                self.emit(
                    "error",
                    message="O Kokoro já está ocupado."
                )
                return

            self.state = "generating"
            self.stop_requested = False

        self.emit("accepted", status="generating")

        self.worker = threading.Thread(
            target=self._generate_and_play,
            args=(text,),
            daemon=True
        )

        self.worker.start()

    def _generate_and_play(self, text):

        try:
            audio_file = self.tts.synthesize(text)

            # Recupera os intervalos identificados durante
            # a geração do áudio.
            silence_intervals = self.tts.silence_intervals
            emotion_intervals = self.tts.emotion_intervals

            with self.lock:

                if self.stop_requested:
                    self.state = "idle"
                    self.stop_requested = False
                    stopped = True

                else:
                    self.player.start(audio_file)
                    self.state = "playing"
                    stopped = False

            if stopped:
                self.emit("stopped")
                return

            # Envia os intervalos de silêncio e emoção para a face.
            self.emit(
                "playback_started",
                silence_intervals=silence_intervals,
                emotion_intervals=emotion_intervals
            )

            while True:

                with self.lock:

                    process = self.player.process

                    finished = (
                        process is None
                        or process.poll() is not None
                    )

                    if finished:
                        was_stopped = self.stop_requested
                        self.state = "idle"
                        self.stop_requested = False

                if finished:
                    if was_stopped:
                        self.emit("stopped")
                    else:
                        self.emit("finished")
                    break

                time.sleep(0.1)

        except Exception as error:

            with self.lock:
                self.state = "error"
                self.stop_requested = False

            self.emit(
                "error",
                message=str(error)
            )

    def pause(self):

        with self.lock:

            if self.state != "playing":
                self.emit(
                    "error",
                    message="Não existe áudio em reprodução."
                )
                return

            self.player.pause()
            self.state = "paused"

        self.emit("paused")

    def resume(self):

        with self.lock:

            if self.state != "paused":
                self.emit(
                    "error",
                    message="Não existe áudio pausado."
                )
                return

            self.player.resume()
            self.state = "playing"

        self.emit("resumed")

    def stop(self):

        with self.lock:

            if self.state == "generating":
                self.stop_requested = True
                self.emit("stop_requested")
                return

            if self.state not in ("playing", "paused"):
                self.emit(
                    "error",
                    message="Não existe áudio para interromper."
                )
                return

            self.stop_requested = True
            self.player.stop()

        self.emit("stop_requested")

    def status(self):

        with self.lock:
            current_state = self.state

        self.emit("status", status=current_state)

    def handle_command(self, message):

        command = message.get("command")

        if command == "speak":
            self.speak(message.get("text"))

        elif command == "pause":
            self.pause()

        elif command == "resume":
            self.resume()

        elif command == "stop":
            self.stop()

        elif command == "status":
            self.status()

        elif command == "shutdown":
            # self.stop()
            return False

        else:
            self.emit(
                "error",
                message=f"Comando desconhecido: {command}"
            )

        return True

    def run(self):

        self.emit("ready", status="idle")

        for line in sys.stdin:

            try:
                message = json.loads(line)

                if not self.handle_command(message):
                    break

            except json.JSONDecodeError:
                self.emit(
                    "error",
                    message="Comando JSON inválido."
                )

        with self.lock:
            if self.state in ("playing", "paused"):
                self.player.stop()

            self.stop_requested = True

        if self.worker is not None:
            self.worker.join()

        self.emit("shutdown")


def main():
    service = KokoroService()
    service.run()


if __name__ == "__main__":
    main()
