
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

        print("Kokoro inicializado!")

    def _parse_text(self, text):

        pattern = re.compile(
            r"(\[(?:neutra|alegre|triste|surpresa|curiosa)\]"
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

            # Novo parágrafo: reinicia o perfil emocional
            if re.fullmatch(r"\n\s*\n+", part):
                current_profile = "neutra"
                paragraph_start = True
                continue

            # Identifica uma marcação emocional
            emotion_match = re.fullmatch(
                r"\[(neutra|alegre|triste|surpresa|curiosa)\]",
                part,
                flags=re.IGNORECASE
            )

            if emotion_match:
                current_profile = emotion_match.group(1).lower()
                continue

            # Remove quebras de linha simples
            segment_text = re.sub(r"\s*\n\s*", " ", part).strip()

            if segment_text:

                segments.append((
                    segment_text,
                    current_profile,
                    paragraph_start
                ))

                paragraph_start = False

        return segments

    def _generate_audio(self, text, profile):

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

        audio_segments = []

        for graphemes, phonemes, audio in generator:

            audio = audio.detach().cpu().numpy()
            audio_segments.append(audio.reshape(-1))

        if not audio_segments:
            return np.array([], dtype=np.float32)

        return np.concatenate(audio_segments)

    def synthesize(self, text, output_file=AUDIO_FILE):

        if not text.strip():
            raise ValueError("O texto está vazio.")

        segments = self._parse_text(text)

        if not segments:
            raise ValueError("Nenhum trecho válido foi encontrado.")

        output_file = Path(output_file)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        print("Gerando áudio...")

        audio_parts = []

        silence = np.zeros(
            int(SAMPLE_RATE * PARAGRAPH_SILENCE),
            dtype=np.float32
        )

        for index, (segment, profile, paragraph_start) in enumerate(segments):

            print(
                f"Trecho {index + 1}: "
                f"[{profile}] {segment}"
            )

            # Insere pausa somente entre parágrafos
            if paragraph_start and audio_parts:
                audio_parts.append(silence)

            audio = self._generate_audio(segment, profile)

            if audio.size > 0:
                audio_parts.append(audio)

        if not audio_parts:
            raise RuntimeError("O Kokoro não gerou nenhum áudio.")

        audio_complete = np.concatenate(audio_parts)

        # Salva o arquivo WAV
        sf.write(
            output_file,
            audio_complete,
            SAMPLE_RATE,
        )

        print(f"\nÁudio salvo em: {output_file}")

        return output_file

    def speak(self, text):
        try:
            from .player import play_audio
        except ImportError:
            from player import play_audio

        audio_file = self.synthesize(text)
        play_audio(audio_file)
