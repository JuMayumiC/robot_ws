
# Kokoro TTS

Módulo de síntese de voz utilizando Kokoro.

## Estrutura

- output/: arquivos de áudio gerados.
- config.py: configurações de voz e emoções.
- tts.py: síntese de texto.
- player.py: reprodução e controle de áudio.
- demo.py: demonstração com a história da Luna.
- test.py: teste independente da biblioteca.

## Requisitos

- Linux
- Python 3.12
- PyTorch
- Kokoro 0.9.4
- NumPy
- SoundFile
- aplay (alsa-utils)

## Instalação

Instale as dependências Python:

```bash
pip install -r requirements.txt
```

Instale também a versão CPU do PyTorch, conforme a plataforma.

## Configuração

As configurações estão em config.py.

- Idioma: português brasileiro.
- Voz: pf_dora.
- Velocidade padrão: 1.0.
- Taxa de amostragem: 24000 Hz.

O módulo possui perfis emocionais:
neutra, alegre, triste, surpresa e curiosa.

## Uso

A partir da pasta do projeto:

```bash
python -m kokoro.demo
```

Para gerar áudio:

```python
from kokoro.tts import KokoroTTS

tts = KokoroTTS()
arquivo = tts.synthesize("Olá! Este é um teste.")
```

Os arquivos gerados ficam em output/.
