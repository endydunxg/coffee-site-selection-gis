"""Auto-discovery các module mod*.py chứa lớp GISPlugin."""
import importlib
import pkgutil
import inspect

from core.base_layer import GISPlugin


def discover_plugins():
    found = []
    for module_info in pkgutil.iter_modules(__path__):
        if not module_info.name.startswith("mod"):
            continue
        module = importlib.import_module(f"{__name__}.{module_info.name}")
        for _, cls in inspect.getmembers(module, inspect.isclass):
            if issubclass(cls, GISPlugin) and cls is not GISPlugin:
                found.append(cls())
    return sorted(found, key=lambda plugin: plugin.order)

