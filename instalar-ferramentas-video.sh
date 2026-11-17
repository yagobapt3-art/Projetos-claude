#!/usr/bin/env bash
# Instala as ferramentas do editor de vídeo no macOS:
#   Remotion 4 (React 19 + Google Fonts), Node.js 24, faster-whisper (modelo medium),
#   FFmpeg (via imageio-ffmpeg), OpenCV, avconvert (já vem no macOS) e GitHub CLI.
#
# Uso:  bash instalar-ferramentas-video.sh
set -euo pipefail

EDITOR_DIR="$HOME/video-editor"
VENV_DIR="$EDITOR_DIR/.venv"

say() { printf '\n\033[1;34m==> %s\033[0m\n' "$*"; }

if [[ "$(uname)" != "Darwin" ]]; then
  echo "Este script é para macOS (o avconvert só existe no Mac)." >&2
  exit 1
fi

# 1) Homebrew
if ! command -v brew >/dev/null 2>&1; then
  say "Instalando Homebrew"
  /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
  eval "$(/opt/homebrew/bin/brew shellenv 2>/dev/null || /usr/local/bin/brew shellenv)"
fi

# 2) Node.js 24
say "Instalando Node.js 24"
brew install node@24
brew link --overwrite --force node@24
node --version

# 3) Python 3 (para o ambiente do whisper/ffmpeg/opencv)
if ! command -v python3 >/dev/null 2>&1; then
  say "Instalando Python 3"
  brew install python@3.12
fi

# 4) GitHub CLI em ~/.local/bin
say "Instalando GitHub CLI"
brew install gh
mkdir -p "$HOME/.local/bin"
ln -sf "$(brew --prefix)/bin/gh" "$HOME/.local/bin/gh"
gh --version | head -1

# 5) Projeto Remotion em ~/video-editor
say "Criando projeto Remotion em $EDITOR_DIR"
mkdir -p "$EDITOR_DIR"
cd "$EDITOR_DIR"
[[ -f package.json ]] || npm init -y >/dev/null
npm install \
  remotion@^4.0.0 @remotion/cli@^4.0.0 @remotion/google-fonts@^4.0.0 \
  react@^19 react-dom@^19
npm install -D typescript @types/react@^19
npx remotion --version || true

# 6) Ambiente Python: faster-whisper, FFmpeg (imageio-ffmpeg), OpenCV
say "Criando ambiente Python em $VENV_DIR"
python3 -m venv "$VENV_DIR"
"$VENV_DIR/bin/pip" install --upgrade pip
"$VENV_DIR/bin/pip" install "faster-whisper>=1.2,<1.3" imageio-ffmpeg opencv-python

say "Baixando o modelo medium do Whisper (alguns GB, só na primeira vez)"
"$VENV_DIR/bin/python" -c "from faster_whisper import WhisperModel; WhisperModel('medium', device='cpu', compute_type='int8'); print('modelo medium ok')"

FFMPEG_BIN="$("$VENV_DIR/bin/python" -c 'import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())')"
ln -sf "$FFMPEG_BIN" "$HOME/.local/bin/ffmpeg"
"$FFMPEG_BIN" -version | head -1
"$VENV_DIR/bin/python" -c "import cv2; print('OpenCV', cv2.__version__)"

# 7) avconvert (vem com o macOS)
if command -v avconvert >/dev/null 2>&1; then
  echo "avconvert: ok"
else
  echo "Aviso: avconvert não encontrado (instale as Command Line Tools: xcode-select --install)"
fi

# 8) PATH
if ! grep -q '.local/bin' "$HOME/.zshrc" 2>/dev/null; then
  echo 'export PATH="$HOME/.local/bin:$PATH"' >> "$HOME/.zshrc"
fi

say "Pronto!"
cat <<EOF
- Remotion:        $EDITOR_DIR  (npx remotion studio)
- Python (whisper/ffmpeg/opencv): source $VENV_DIR/bin/activate
- GitHub CLI:      faça login com  gh auth login
Abra um novo Terminal para o PATH atualizar.
EOF
