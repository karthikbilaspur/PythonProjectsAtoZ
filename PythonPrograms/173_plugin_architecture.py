"""
Plugin Architecture using entry_points
Core app discovers and loads plugins registered under group 'myapp.plugins'
"""
import sys
from importlib.metadata import entry_points

class PluginApp:
    def __init__(self):
        self.plugins = {}
        self.load_plugins()

    def load_plugins(self):
        """Discover and load all plugins registered via entry_points"""
        try:
            # Python 3.10+ style
            eps = entry_points(group='myapp.plugins')
        except TypeError:
            # Python 3.8-3.9 fallback
            eps = entry_points().get('myapp.plugins', [])

        for ep in eps:
            try:
                plugin_cls = ep.load() # This imports the actual plugin class/func
                plugin_instance = plugin_cls()
                self.plugins[ep.name] = plugin_instance
                print(f"[✓] Loaded plugin: {ep.name} from {ep.value}")
            except Exception as e:
                print(f"[✗] Failed to load plugin {ep.name}: {e}", file=sys.stderr)

    def run_all(self, *args, **kwargs):
        """Run the 'execute' method on all loaded plugins"""
        if not self.plugins:
            print("No plugins found. Install some with: pip install <plugin-package>")
            return

        print(f"\nRunning {len(self.plugins)} plugin(s):")
        for name, plugin in self.plugins.items():
            print(f"\n--- {name} ---")
            if hasattr(plugin, 'execute'):
                plugin.execute(*args, **kwargs)
            else:
                print(f"Plugin {name} has no execute() method")

    def run_plugin(self, name, *args, **kwargs):
        """Run a specific plugin by name"""
        if name in self.plugins:
            self.plugins[name].execute(*args, **kwargs)
        else:
            print(f"Plugin '{name}' not found. Available: {list(self.plugins.keys())}")

def main():
    app = PluginApp()
    app.run_all(message="Hello from core app")

if __name__ == "__main__":
    main()