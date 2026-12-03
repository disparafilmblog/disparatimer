#!/bin/bash
# DisparaTimer — doble clic en el Mac.
# © 2026 Jesús Rodríguez de Medina (Disparafilm)
# Basado en el trabajo original de Juan Carlos Viso (visogonzalez)
# Copyright (C) 2024 Juan Carlos Viso (visogonzalez)
# Licencia: GNU GPL v3.0 únicamente. Ver LICENSE en la raíz del repositorio.
# https://github.com/visogonzalez/DisparaTimer
# App Android: https://play.google.com/store/apps/details?id=com.ebookfrenzy.disparafilmtimer

cd "$(dirname "$0")" || exit 1
export PATH="/usr/local/bin:/opt/homebrew/bin:$PATH"

echo "DisparaTimer — instalación"
echo ""

if ! command -v python3 >/dev/null 2>&1; then
  echo "En este Mac no está Python 3, y el instalador lo necesita para copiar el programa."
  echo "1. Abre Chrome."
  echo "2. Entra en https://www.python.org/downloads/macos/"
  echo "3. Descarga e instala la versión que te ofrezca."
  echo "4. Vuelve a hacer doble clic en este archivo."
  echo ""
  read -r -p "Pulsa Enter para cerrar. "
  exit 1
fi

python3 "./instalar.py"
exit $?
