# 🤖 Robô Contador de Histórias

Projeto de um robô interativo capaz de contar histórias utilizando síntese de voz e expressões faciais animadas.

O sistema integra o **ROS 2**, o **Kokoro TTS** e uma interface gráfica desenvolvida em Python com Pygame. Durante a narração, o robô reproduz a fala e altera suas expressões faciais de acordo com as emoções identificadas no texto.

## 🛠️ Tecnologias utilizadas

- **Python 3.12:** ambiente de execução do Kokoro TTS.
- **ROS 2 Lyrical:** comunicação entre os componentes do robô.
- **Kokoro TTS:** síntese de voz.
- **Pygame:** renderização e animação das expressões faciais.
- **Colcon:** compilação dos pacotes ROS 2.

---

# ⚙️ Configuração do ambiente

## 1. Kokoro TTS

O Kokoro utiliza um ambiente virtual Python 3.12 separado.

Para habilitar o ambiente:

```bash
source ~/robot_tts/.venv-kokoro312/bin/activate
```

Para desativar o ambiente:

```bash
deactivate
```

> **Observação:** o ambiente virtual contém as dependências necessárias para executar o sistema de síntese de voz.

## 2. Compilação do projeto

Acesse o workspace:

```bash
cd ~/robot_ws
```

Carregue o ambiente ROS 2:

```bash
source ~/ros2_lyrical/install/setup.bash
```

Compile o pacote `robot_face`:

```bash
colcon build --packages-select robot_face --symlink-install
```

Após a compilação, carregue o workspace:

```bash
source ~/robot_ws/install/setup.bash
```

---

# ▶️ Executando o projeto

Para executar o sistema, utilize quatro terminais.

## Terminal 1 — Executar o nó facial

Carregue os ambientes:

```bash
source ~/ros2_lyrical/install/setup.bash
source ~/robot_ws/install/setup.bash
```

Execute o nó:

```bash
ros2 run robot_face face_node
```

Esse nó é responsável pela interface facial, animações e integração com o sistema de narração.

## Terminal 2 — Monitorar o status

Carregue os ambientes:

```bash
source ~/ros2_lyrical/install/setup.bash
source ~/robot_ws/install/setup.bash
```

Acompanhe o tópico de status:

```bash
ros2 topic echo /robot_face/status
```

Esse comando permite acompanhar as informações de execução e os estados da narração.

## Terminal 3 — Enviar uma história

Carregue os ambientes:

```bash
source ~/ros2_lyrical/install/setup.bash
source ~/robot_ws/install/setup.bash
```

Desabilite a expansão de histórico do Bash:

```bash
set +H
```

### Opção 1: Enviar uma história de um arquivo `.txt`

Para enviar o conteúdo de um arquivo de história:

```bash
ros2 topic pub --once /robot_face/speak std_msgs/msg/String "{data: \"$(cat ~/robot_ws/historias/story1.txt)\"}"
```

O conteúdo do arquivo será enviado ao robô para ser narrado.

Para utilizar outra história, basta alterar o nome do arquivo.

### Opção 2: Enviar um trecho diretamente pelo terminal

Para testar a narração com uma frase simples:

```bash
ros2 topic pub --once /robot_face/speak std_msgs/msg/String "{data: 'Olá! Eu sou um robozinho contador de histórias. Hoje vamos descobrir uma aventura muito especial!'}"
```

### Opção 3: Testar expressões emocionais

O sistema permite inserir marcações emocionais no texto para alterar a expressão facial durante a narração.

Exemplo:

```bash
ros2 topic pub --once /robot_face/speak std_msgs/msg/String "{data: '[alegre] Certo dia, ele encontrou uma árvore enorme, carregada de maçãs vermelhas e brilhantes.

[surpresa] Mas havia algo estranho: todas as maçãs estavam no alto dos galhos, muito longe do alcance de Tito.

[triste] Tito tentou alcançar uma delas, mas suas pequenas patas não conseguiam subir pelo tronco.

[raiva] Depois de tantas tentativas sem sucesso, Tito ficou muito irritado e começou a bater as patinhas no chão.

[neutra] Quando percebeu que estava ficando cada vez mais frustrado, decidiu parar um pouco e respirar tranquilamente.'}"
```

**Marcações emocionais disponíveis:**

| Marcação | Emoção |
|---|---|
| `[neutra]` | Neutra |
| `[alegre]` | Alegria |
| `[triste]` | Tristeza |
| `[surpresa]` | Surpresa |
| `[curiosa]` | Curiosidade |
| `[raiva]` | Raiva |

As marcações são utilizadas pelo sistema para controlar as expressões faciais durante a fala.

## Terminal 4 — Encerrar o nó

Para solicitar o encerramento do `face_node`:

```bash
pkill -TERM -f 'ros2 run robot_face face_node'
```

Outra alternativa é utilizar `Ctrl + C` no terminal em que o nó está sendo executado.

---

# 📡 Tópicos ROS 2

Os principais tópicos utilizados pelo projeto são:

| Tópico | Função |
|---|---|
| `/robot_face/speak` | Recebe o texto que será narrado. |
| `/robot_face/control` | Recebe comandos de controle. |
| `/robot_face/expression` | Recebe comandos de expressão facial. |
| `/robot_face/status` | Publica informações sobre o estado do sistema. |

Para visualizar os tópicos disponíveis:

```bash
ros2 topic list
```

---

# 📁 Organização do projeto

O workspace principal está localizado em:

```text
~/robot_ws/
```

Estrutura simplificada:

```text
robot_ws/
├── src/
│   ├── robot_face/
│   │   └── ...
│   └── robot_kokoro/
│       └── ...
│
├── historias/
│   ├── story1.txt
│   ├── story2.txt
│   └── ...
│
├── build/
├── install/
└── log/
```

---

# 💡 Observações

- Sempre carregue o ambiente ROS 2 antes de executar os comandos `ros2`.
- Após modificar o código do pacote, execute novamente a compilação.
- As histórias podem ser armazenadas em arquivos `.txt`, facilitando a criação e edição de novas narrativas.
- As marcações emocionais devem ser inseridas no texto para indicar as mudanças de expressão durante a narração.
- O sistema utiliza comunicação por tópicos ROS 2 para integrar a interface facial e a síntese de voz.

---

**Projeto desenvolvido como parte de uma Iniciação Científica, com foco em robótica interativa, síntese de voz e interação humano-robô.**