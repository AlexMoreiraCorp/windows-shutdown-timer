#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
case "${OSTYPE:-}" in
  msys*|cygwin*) ;;
  *) echo 'Use Git Bash no Windows; este aplicativo depende de APIs Windows.' >&2; exit 1 ;;
esac
command -v python >/dev/null 2>&1 || { echo 'Instale Python 3 para Windows com pip e Tkinter.' >&2; exit 1; }
echo 'Conferindo Python e Tkinter...'
python -c 'import sys, tkinter; assert sys.platform == "win32", "Use Python para Windows"; print(sys.version.split()[0])'
echo 'Instalando as dependencias no Python selecionado...'
python -m pip install -r requirements.txt
echo 'Preparacao concluida. Para abrir manualmente: python app.py'
echo 'Nenhum aplicativo foi aberto e nenhum desligamento foi agendado.'
