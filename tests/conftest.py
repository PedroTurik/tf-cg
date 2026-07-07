import os
import sys

# Insere src/ no sys.path para permitir `import mapa`, `import jogo`, etc.
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
