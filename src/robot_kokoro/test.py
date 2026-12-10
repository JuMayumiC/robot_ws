
from kokoro import KPipeline
import soundfile as sf
import numpy as np

from pathlib import Path


def main():

    print("Inicializando Kokoro...")

    # Português brasileiro
    pipeline = KPipeline(lang_code="p")

    texto = """
    Era uma vez, em uma floresta muito distante,
    uma pequena raposa chamada Luna.

    O que será que existe além das montanhas?

    De repente, uma pequena luz apareceu entre as árvores!
    """

    print("Gerando áudio...")

    generator = pipeline(
        texto,
        voice="pf_dora",
        speed=1.0,
        split_pattern=r"\n+"
    )

    audio_segments = []

    for index, (graphemes, phonemes, audio) in enumerate(generator):
        print(f"Trecho {index + 1}: {graphemes}")

        audio = audio.detach().cpu().numpy()
        audio_segments.append(audio.reshape(-1))

    if not audio_segments:
        raise RuntimeError("Nenhum áudio foi gerado.")

    audio_complete = np.concatenate(audio_segments)

    # Salvar dentro da pasta output do Kokoro
    base_dir = Path(__file__).resolve().parent
    output_dir = base_dir / "output"
    output_dir.mkdir(parents=True, exist_ok=True)

    output_file = output_dir / "kokoro_teste.wav"

    sf.write(output_file, audio_complete, 24000)

    print(f"\nÁudio salvo em: {output_file}")
    print("Teste concluído!")


if __name__ == "__main__":
    main()
