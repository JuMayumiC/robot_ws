
import re
import numpy as np
import soundfile as sf

from pathlib import Path
from kokoro import KPipeline

try:
    from .config import (
        LANG_CODE, VOICE, SPEED, SAMPLE_RATE,
        PARAGRAPH_SILENCE, SPLIT_PATTERN, AUDIO_FILE,
        VOICE_PROFILES,
    )
except ImportError:
    from config import (
        LANG_CODE, VOICE, SPEED, SAMPLE_RATE,
        PARAGRAPH_SILENCE, SPLIT_PATTERN, AUDIO_FILE,
        VOICE_PROFILES,
    )


class KokoroTTS:

    def __init__(self):

        print("Inicializando Kokoro...")

        self.pipeline = KPipeline(lang_code=LANG_CODE)

        # Intervalos de silêncio no áudio.
        # Cada intervalo contém (início, fim), em segundos.
        self.silence_intervals = []

        # Intervalos de emoção no áudio.
        # Cada intervalo contém (início, fim, emoção).
        self.emotion_intervals = []

        print("Kokoro inicializado!")

    # ==================================================
    # TEXTO E EMOÇÕES
    # ==================================================

    def _parse_text(self, text):

        pattern = re.compile(
            r"(\[(?:neutra|alegre|triste|surpresa|curiosa|raiva)\]"
            r"|\n\s*\n+)",
            flags=re.IGNORECASE
        )

        parts = pattern.split(text)

        segments = []
        current_profile = "neutra"
        paragraph_start = True

        for part in parts:

            if not part:
                continue

            if re.fullmatch(r"\n\s*\n+", part):

                current_profile = "neutra"
                paragraph_start = True
                continue

            emotion_match = re.fullmatch(
                r"\[(neutra|alegre|triste|surpresa|curiosa|raiva)\]",
                part,
                flags=re.IGNORECASE
            )

            if emotion_match:

                current_profile = emotion_match.group(1).lower()
                continue

            segment_text = re.sub(
                r"\s*\n\s*",
                " ",
                part
            ).strip()

            if segment_text:

                segments.append((
                    segment_text,
                    current_profile,
                    paragraph_start
                ))

                paragraph_start = False

        return segments

    # ==================================================
    # PAUSAS DE PONTUAÇÃO
    # ==================================================

    def _get_punctuation_pause(self, graphemes):

        text = str(graphemes).strip()

        # Reticências
        if re.search(r"(?:\.{3}|…)[\"'”’)]*$", text):
            return 0.65

        # Vírgula
        if re.search(r",[\"'”’)]*$", text):
            return 0.20

        # Ponto e vírgula ou dois-pontos
        if re.search(r"[;:][\"'”’)]*$", text):
            return 0.30

        # Final de frase
        if re.search(r"[.!?]+[\"'”’)]*$", text):
            return 0.45

        return 0.0

    # ==================================================
    # GERAÇÃO DE ÁUDIO
    # ==================================================

    def _generate_audio(
        self,
        text,
        profile,
        final_pause=True
    ):

        speed = VOICE_PROFILES.get(
            profile,
            {"speed": SPEED}
        )["speed"]

        generator = self.pipeline(
            text,
            voice=VOICE,
            speed=speed,
            split_pattern=SPLIT_PATTERN,
        )

        # Materializa os trechos para saber qual é o último.
        generated_chunks = list(generator)

        audio_parts = []
        silence_intervals = []

        cursor_samples = 0

        for index, (graphemes, phonemes, audio) in enumerate(
            generated_chunks
        ):

            audio = audio.detach().cpu().numpy().reshape(-1)

            if audio.size == 0:
                continue

            audio_parts.append(audio)
            cursor_samples += len(audio)

            pause_duration = self._get_punctuation_pause(
                graphemes
            )

            is_last_chunk = (
                index == len(generated_chunks) - 1
            )

            if is_last_chunk and not final_pause:
                pause_duration = 0.0

            if pause_duration > 0:

                silence_samples = int(
                    SAMPLE_RATE * pause_duration
                )

                start = cursor_samples / SAMPLE_RATE

                silence = np.zeros(
                    silence_samples,
                    dtype=np.float32
                )

                audio_parts.append(silence)

                cursor_samples += silence_samples

                end = cursor_samples / SAMPLE_RATE

                silence_intervals.append((start, end))

        if not audio_parts:
            return np.array([], dtype=np.float32), []

        audio_complete = np.concatenate(audio_parts)

        return audio_complete, silence_intervals

    # ==================================================
    # SÍNTESE COMPLETA
    # ==================================================

    def synthesize(self, text, output_file=AUDIO_FILE):

        if not text.strip():
            raise ValueError("O texto está vazio.")

        segments = self._parse_text(text)

        if not segments:
            raise ValueError(
                "Nenhum trecho válido foi encontrado."
            )

        output_file = Path(output_file)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        print("Gerando áudio...")

        audio_parts = []

        self.silence_intervals = []
        self.emotion_intervals = []

        cursor_samples = 0

        for index, (segment, profile, paragraph_start) in enumerate(
            segments
        ):

            print(
                f"Trecho {index + 1}: "
                f"[{profile}] {segment}"
            )

            # Pausa entre parágrafos
            if paragraph_start and audio_parts:

                silence_samples = int(
                    SAMPLE_RATE * PARAGRAPH_SILENCE
                )

                start = cursor_samples / SAMPLE_RATE

                silence = np.zeros(
                    silence_samples,
                    dtype=np.float32
                )

                audio_parts.append(silence)

                cursor_samples += silence_samples

                end = cursor_samples / SAMPLE_RATE

                self.silence_intervals.append((start, end))

            # Verifica se o próximo trecho começa outro parágrafo.
            next_is_paragraph = (
                index + 1 < len(segments)
                and segments[index + 1][2]
            )

            # A pausa entre parágrafos substitui a pausa
            # de pontuação do último trecho deste parágrafo.
            final_pause = (
                index + 1 < len(segments)
                and not next_is_paragraph
            )

            audio, local_silences = self._generate_audio(
                segment,
                profile,
                final_pause=final_pause
            )

            if audio.size > 0:

                # Início do trecho no áudio completo.
                segment_start = cursor_samples / SAMPLE_RATE

                audio_parts.append(audio)

                # Ajusta os intervalos para o tempo global do WAV.
                offset = cursor_samples / SAMPLE_RATE

                for start, end in local_silences:

                    self.silence_intervals.append((
                        offset + start,
                        offset + end
                    ))

                cursor_samples += len(audio)

                # Final do trecho no áudio completo.
                segment_end = cursor_samples / SAMPLE_RATE

                # Registra o intervalo e a emoção correspondente.
                self.emotion_intervals.append((
                    segment_start,
                    segment_end,
                    profile
                ))

        if not audio_parts:
            raise RuntimeError(
                "O Kokoro não gerou nenhum áudio."
            )

        audio_complete = np.concatenate(audio_parts)

        sf.write(
            output_file,
            audio_complete,
            SAMPLE_RATE,
        )

        print(f"\nÁudio salvo em: {output_file}")

        print("\nPausas identificadas:")

        for start, end in self.silence_intervals:

            print(
                f"  {start:.2f}s até {end:.2f}s "
                f"({end - start:.2f}s)"
            )

        print(
            f"\nTotal de pausas: {len(self.silence_intervals)}"
        )

        print("\nIntervalos de emoção:")

        for start, end, emotion in self.emotion_intervals:

            print(
                f"  {start:.2f}s até {end:.2f}s "
                f"-> {emotion}"
            )

        return output_file

    # ==================================================
    # FALA DIRETA
    # ==================================================

    def speak(self, text):

        try:
            from .player import play_audio
        except ImportError:
            from player import play_audio

        audio_file = self.synthesize(text)

        play_audio(audio_file)
