from pathlib import Path

# Diretório principal do módulo Kokoro
BASE_DIR = Path(__file__).resolve().parent

# Diretório de saída
OUTPUT_DIR = BASE_DIR / "output"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Configurações da voz
LANG_CODE = "p"
VOICE = "pf_dora"
SPEED = 1.0
SAMPLE_RATE = 24000

# Perfis de expressão
VOICE_PROFILES = {
    "neutra": {"speed": 1.00},
    "alegre": {"speed": 1.08},
    "triste": {"speed": 0.88},
    "surpresa": {"speed": 1.12},
    "curiosa": {"speed": 0.96},
    "raiva": {"speed": 1.04},
}

# Pausas e divisão do texto
PARAGRAPH_SILENCE = 0.5
SPLIT_PATTERN = r"\n\n+"

# Arquivo de áudio padrão
AUDIO_FILE = OUTPUT_DIR / "historia_luna_kokoro.wav"