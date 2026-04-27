"""
159_metaclass_example.py
Understanding metaclasses by building one

Metaclass = class of a class. It controls class creation.
Flow: class Foo: ...  ->  Meta.__new__ -> Meta.__init__ -> Foo is created

Run: python 159_metaclass_example.py
"""
from typing import Any, Dict, Type, List

# ==================== REGISTRY ====================
# Global registry to show metaclass can collect all subclasses
PLUGIN_REGISTRY: Dict[str, Type] = {}

# ==================== THE METACLASS ====================
class AutoRegisterMeta(type):
    """
    A metaclass that:
    1. Auto-registers every class created with it
    2. Enforces class name ends with 'Plugin'
    3. Injects a `plugin_id` attribute
    4. Adds a `describe()` method to every class
    """
    
    def __new__(mcs, name: str, bases: tuple, namespace: Dict[str, Any]):
        """
        __new__ runs before the class is created.
        This is where you can modify the class dict before type.__new__ makes it.
        """
        print(f"[Meta.__new__] Creating class {name}")
        
        # 1. Enforce naming convention, but skip base class
        if not name.endswith("Plugin") and name != "BasePlugin":
            raise TypeError(f"Class {name} must end with 'Plugin' to use AutoRegisterMeta")

        # 2. Inject attributes into the class namespace
        namespace["plugin_id"] = name.lower()
        namespace["created_by_meta"] = True
        
        # 3. Inject a method if not already defined
        if "describe" not in namespace:
            def describe(self):
                return f"Plugin {self.__class__.__name__} with id={self.plugin_id}"
            namespace["describe"] = describe

        # 4. Actually create the class object
        cls = super().__new__(mcs, name, bases, namespace)
        return cls

    def __init__(cls, name: str, bases: tuple, namespace: Dict[str, Any]):
        """
        __init__ runs after the class object is created.
        Good for registration or post-processing.
        """
        print(f"[Meta.__init__] Initializing class {name}")
        super().__init__(name, bases, namespace)
        
        # 5. Auto-register, but skip the base class itself
        if name != "BasePlugin":
            PLUGIN_REGISTRY[cls.plugin_id] = cls
            print(f"[Meta.__init__] Registered {name} as '{cls.plugin_id}'")

    def __call__(cls, *args, **kwargs):
        """
        __call__ runs when you instantiate: obj = MyPlugin()
        This is how you control instance creation.
        """
        print(f"[Meta.__call__] Creating instance of {cls.__name__}")
        # You could add singleton logic here, or arg validation
        instance = super().__call__(*args, **kwargs)
        return instance

# ==================== USING THE METACLASS ====================
class BasePlugin(metaclass=AutoRegisterMeta):
    """Base class. All plugins inherit from this to get metaclass behavior."""
    pass

class DatabasePlugin(BasePlugin):
    """A plugin for database operations"""
    def connect(self):
        return "Connected to DB"

class CachePlugin(BasePlugin):
    """A plugin for caching"""
    def get(self, key: str):
        return f"cache[{key}]"

    # Override the injected describe method
    def describe(self):
        return f"Custom desc for {self.__class__.__name__}"

# This would fail: class BadName(BasePlugin): pass
# TypeError: Class BadName must end with 'Plugin'

# ==================== DEMO ====================
def main():
    print("\n=== Registry after class definitions ===")
    for pid, cls in PLUGIN_REGISTRY.items():
        print(f" {pid} -> {cls}")

    print("\n=== Instantiate and use ===")
    db = DatabasePlugin()
    cache = CachePlugin()

    print(db.describe())     # Uses injected method
    print(cache.describe())  # Uses overridden method
    print(db.connect())
    print(cache.get("user:1"))

    print("\n=== Introspection ===")
    print(f"type(DatabasePlugin) = {type(DatabasePlugin)}") # AutoRegisterMeta
    print(f"type(type) = {type(type)}")                     # type
    print(f"DatabasePlugin.plugin_id = {DatabasePlugin.plugin_id}")
    print(f"DatabasePlugin.created_by_meta = {DatabasePlugin.created_by_meta}")

if __name__ == "__main__":
    main()