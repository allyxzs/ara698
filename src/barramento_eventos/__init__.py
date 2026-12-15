"""ARA 698 Barramento de Eventos — rio local, filtrável e offline."""
from .core import Assinante, Barramento, ErroBarramento, barramento_demo, linhas_demo

__version__ = "1.0.0"
__all__ = ["Assinante", "Barramento", "ErroBarramento", "barramento_demo", "linhas_demo"]
