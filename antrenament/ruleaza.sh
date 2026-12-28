#!/bin/sh
# Ruleaza un script cu Python-ul si bibliotecile din oMLX (nu modifica aplicatia).
R=/Applications/oMLX.app/Contents/Resources
export PYTHONHOME="$R/Python/cpython-3.11" PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 PYTHONPATH="$R:$R/Python/framework-mlx-base/lib/python3.11/site-packages"
exec "$R/Python/cpython-3.11/bin/python3" "$@"
