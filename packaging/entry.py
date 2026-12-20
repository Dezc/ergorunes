"""Point d'entrée de l'exécutable PyInstaller (ErgoRunes.exe)."""

import sys

from ergorunes.__main__ import main

if __name__ == "__main__":
    sys.exit(main())
