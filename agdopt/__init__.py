"""agdopt: najtańszy podział zakupu AGD na zamówienia w sklepach, z promocjami, ratami gratis i cashbackami."""
from .model import load_plan, run  # noqa: F401
from .solver import Problem, Result, tier  # noqa: F401

__version__ = "0.1.0"
