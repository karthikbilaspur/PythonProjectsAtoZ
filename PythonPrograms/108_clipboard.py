#!/usr/bin/env python3
"""
Clipboard Manager
Monitors clipboard, saves history, search, pin items, export.
Requires: pip install pyperclip pillow keyboard
Usage: python clipboard_manager.py
Hotkeys: Ctrl+Shift+V = show menu, Ctrl+Shift+C = copy last, Ctrl+Shift+X = exit
"""

import pyperclip
import time
import os
import sys
import json
import hashlib
import argparse
from datetime import datetime
from collections import deque
import threading
import base64

try:
    from PIL import ImageGrab, Image
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

try:
    import keyboard
    KEYBOARD_AVAILABLE = True
except ImportError:
    KEYBOARD_AVAILABLE = False

# === CONFIG ===
SAVE_FOLDER = "clipboard_history"
MAX_HISTORY = 100 # Max items to keep
POLL_INTERVAL = 0.5 # Seconds between clipboard checks
SAVE_IMAGES = True # Save images from clipboard
MAX_IMAGE_SIZE_MB = 5 # Skip images larger than this
AUTO_START_MONITOR = True
# === END CONFIG ===

class ClipboardItem:
    def __init__(self, content, item_type="text", pinned=False):
        self.content = content
        self.item_type = item_type # "text" or "image"
        self.timestamp = datetime.now().isoformat()
        self.hash = self._make_hash(content)
        self.pinned = pinned
        self.filename = None

    def _make_hash(self, content):
        if isinstance(content, str):
            return hashlib.md5(content.encode('utf-8')).hexdigest()[:12]
        else:
            return hashlib.md5(content).hexdigest()[:12]

    def to_dict(self):
        return {
            "content": self.content if self.item_type == "text" else None,
            "item_type": self.item_type,
            "timestamp": self.timestamp,
            "hash": self.hash,
            "pinned": self.pinned,
            "filename": self.filename
        }

    @classmethod
    def from_dict(cls, data):
        item = cls(data["content"] or "", data["item_type"], data["pinned"])
        item.timestamp = data["timestamp"]
        item.hash = data["hash"]
        item.filename = data["filename"]
        return item

    def preview(self, max_len=60):
        if self.item_type == "image":
            return f"[IMAGE] {self.filename} {self.timestamp[:19]}"
        text = self.content.replace("\n", " ").replace("\r", "")
        if len(text) > max_len:
            text = text[:max_len] + "..."
        pin = "📌 " if self.pinned else ""
        return f"{pin}{text}"

class ClipboardManager:
    def __init__(self):
        self.history = deque(maxlen=MAX_HISTORY)
        self.running = False
        self.last_hash = None
        self.lock = threading.Lock()
        self.db_path = os.path.join(SAVE_FOLDER, "history.json")
        self.img_folder = os.path.join(SAVE_FOLDER, "images")
        self.setup_folders()
        self.load_history()

    def setup_folders(self):
        if not os.path.exists(SAVE_FOLDER):
            os.makedirs(SAVE_FOLDER)
        if SAVE_IMAGES and PIL_AVAILABLE and not os.path.exists(self.img_folder):
            os.makedirs(self.img_folder)

    def save_history(self):
        """Save history to JSON"""
        with self.lock:
            data = [item.to_dict() for item in self.history]
            try:
                with open(self.db_path, "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=2, ensure_ascii=False)
            except Exception as e:
                print(f"Error saving history: {e}")

    def load_history(self):
        """Load history from JSON"""
        if not os.path.exists(self.db_path):
            return
        try:
            with open(self.db_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                for item_data in data:
                    item = ClipboardItem.from_dict(item_data)
                    self.history.append(item)
            print(f"Loaded {len(self.history)} items from history")
        except Exception as e:
            print(f"Error loading history: {e}")

    def add_text(self, text):
        """Add text to history if new"""
        if not text or not text.strip():
            return False
        item = ClipboardItem(text.strip(), "text")
        return self._add_item(item)

    def add_image(self, img):
        """Add PIL Image to history if new"""
        if not SAVE_IMAGES or not PIL_AVAILABLE:
            return False
        try:
            # Convert to bytes to check size and hash
            from io import BytesIO
            buf = BytesIO()
            img.save(buf, format="PNG")
            img_bytes = buf.getvalue()

            size_mb = len(img_bytes) / 1024 / 1024
            if size_mb > MAX_IMAGE_SIZE_MB:
                return False

            item = ClipboardItem(img_bytes, "image")
            if item.hash == self.last_hash:
                return False

            # Save image to disk
            filename = f"img_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{item.hash[:6]}.png"
            filepath = os.path.join(self.img_folder, filename)
            img.save(filepath, "PNG")
            item.filename = filename
            item.content = None # Don't store bytes in memory/json

            return self._add_item(item)
        except Exception as e:
            print(f"Error saving image: {e}")
            return False

    def _add_item(self, item):
        """Add item to history, handle duplicates and pinning"""
        with self.lock:
            if item.hash == self.last_hash:
                return False

            # Remove old unpinned duplicate if exists
            self.history = deque([x for x in self.history if x.hash!= item.hash or x.pinned], maxlen=MAX_HISTORY)

            self.history.appendleft(item)
            self.last_hash = item.hash
            self.save_history()
            print(f"[{datetime.now().strftime('%H:%M:%S')}] Saved: {item.preview()}")
            return True

    def get_clipboard_content(self):
        """Try to get text first, then image"""
        # Text
        try:
            text = pyperclip.paste()
            if text:
                return "text", text
        except:
            pass

        # Image
        if SAVE_IMAGES and PIL_AVAILABLE:
            try:
                img = ImageGrab.grabclipboard()
                if isinstance(img, Image.Image):
                    return "image", img
            except:
                pass

        return None, None

    def monitor(self):
        """Main monitoring loop"""
        self.running = True
        print(f"Clipboard monitor started. Polling every {POLL_INTERVAL}s")
        print(f"History: {len(self.history)} items. Max: {MAX_HISTORY}")
        if KEYBOARD_AVAILABLE:
            print("Hotkeys: Ctrl+Shift+V=menu, Ctrl+Shift+C=copy last, Ctrl+Shift+X=exit")
        print("Press Ctrl+C to stop\n")

        while self.running:
            try:
                content_type, content = self.get_clipboard_content()
                if content_type == "text":
                    self.add_text(content)
                elif content_type == "image":
                    self.add_image(content)
            except Exception as e:
                print(f"Monitor error: {e}")

            time.sleep(POLL_INTERVAL)

    def stop(self):
        self.running = False
        print("\nStopping clipboard monitor...")

    def list_history(self, limit=20, show_pinned_first=True):
        """Print history to console"""
        with self.lock:
            items = list(self.history)
            if show_pinned_first:
                items.sort(key=lambda x: (not x.pinned, x.timestamp), reverse=False)
                items = items[::-1] # newest first within groups

            print(f"\nClipboard History - {len(items)} items (showing {min(limit, len(items))})")
            print("-" * 80)
            for i, item in enumerate(items[:limit], 1):
                dt = datetime.fromisoformat(item.timestamp).strftime("%m-%d %H:%M")
                print(f"{i:3}. [{dt}] {item.preview(65)}")
            print("-" * 80)

    def search(self, query):
        """Search history for text"""
        query = query.lower()
        results = []
        with self.lock:
            for i, item in enumerate(self.history):
                if item.item_type == "text" and query in item.content.lower():
                    results.append((i + 1, item))
        return results

    def get_item(self, index):
        """Get item by 1-based index"""
        with self.lock:
            if 1 <= index <= len(self.history):
                return list(self.history)[index - 1]
        return None

    def copy_item(self, index):
        """Copy item back to clipboard"""
        item = self.get_item(index)
        if not item:
            print(f"Invalid index: {index}")
            return False

        try:
            if item.item_type == "text":
                pyperclip.copy(item.content)
                print(f"Copied to clipboard: {item.preview()}")
            elif item.item_type == "image" and item.filename:
                filepath = os.path.join(self.img_folder, item.filename)
                if os.path.exists(filepath) and PIL_AVAILABLE:
                    img = Image.open(filepath)
                    # Copying image to clipboard is OS-specific and hard
                    # For now, just print path
                    print(f"Image path copied: {filepath}")
                    pyperclip.copy(filepath)
                else:
                    print("Image file not found")
                    return False
            return True
        except Exception as e:
            print(f"Copy error: {e}")
            return False

    def pin_item(self, index):
        item = self.get_item(index)
        if item:
            with self.lock:
                item.pinned = not item.pinned
                self.save_history()
            status = "pinned" if item.pinned else "unpinned"
            print(f"Item {index} {status}: {item.preview()}")

    def delete_item(self, index):
        with self.lock:
            if 1 <= index <= len(self.history):
                items = list(self.history)
                item = items.pop(index - 1)
                # Delete image file if exists
                if item.item_type == "image" and item.filename:
                    filepath = os.path.join(self.img_folder, item.filename)
                    try:
                        if os.path.exists(filepath):
                            os.remove(filepath)
                    except:
                        pass
                self.history = deque(items, maxlen=MAX_HISTORY)
                self.save_history()
                print(f"Deleted: {item.preview()}")
                return True
        return False

    def clear_history(self, keep_pinned=True):
        with self.lock:
            if keep_pinned:
                self.history = deque([x for x in self.history if x.pinned], maxlen=MAX_HISTORY)
                print(f"Cleared history. Kept {len(self.history)} pinned items.")
            else:
                # Delete all image files
                if os.path.exists(self.img_folder):
                    for f in os.listdir(self.img_folder):
                        try:
                            os.remove(os.path.join(self.img_folder, f))
                        except:
                            pass
                self.history.clear()
                print("Cleared all history.")
            self.save_history()

    def export_text(self, filepath):
        """Export all text items to file"""
        with self.lock:
            lines = []
            for item in self.history:
                if item.item_type == "text":
                    dt = datetime.fromisoformat(item.timestamp).strftime("%Y-%m-%d %H:%M:%S")
                    lines.append(f"[{dt}] {item.content}\n{'='*60}\n")
        try:
            with open(filepath, "w", encoding="utf-8") as f:
                f.writelines(lines)
            print(f"Exported {len(lines)} text items to {filepath}")
        except Exception as e:
            print(f"Export error: {e}")

def interactive_menu(manager):
    """CLI menu for when hotkey pressed"""
    while True:
        print("\n=== Clipboard Manager ===")
        print("1. List history")
        print("2. Search")
        print("3. Copy item #")
        print("4. Pin/Unpin item #")
        print("5. Delete item #")
        print("6. Clear history")
        print("7. Export to TXT")
        print("8. Continue monitoring")
        print("9. Exit")
        choice = input("Choice: ").strip()

        if choice == "1":
            limit = input("How many? [20]: ").strip()
            limit = int(limit) if limit.isdigit() else 20
            manager.list_history(limit)
        elif choice == "2":
            query = input("Search for: ").strip()
            results = manager.search(query)
            if results:
                print(f"\nFound {len(results)} results:")
                for idx, item in results[:20]:
                    print(f"{idx:3}. {item.preview()}")
            else:
                print("No results")
        elif choice == "3":
            idx = input("Item # to copy: ").strip()
            if idx.isdigit():
                manager.copy_item(int(idx))
        elif choice == "4":
            idx = input("Item # to pin/unpin: ").strip()
            if idx.isdigit():
                manager.pin_item(int(idx))
        elif choice == "5":
            idx = input("Item # to delete: ").strip()
            if idx.isdigit():
                manager.delete_item(int(idx))
        elif choice == "6":
            keep = input("Keep pinned items? [Y/n]: ").strip().lower()
            manager.clear_history(keep!= "n")
        elif choice == "7":
            path = input("Export path [clipboard_export.txt]: ").strip()
            manager.export_text(path or "clipboard_export.txt")
        elif choice == "8":
            break
        elif choice == "9":
            manager.stop()
            sys.exit(0)

def setup_hotkeys(manager):
    if not KEYBOARD_AVAILABLE:
        return
    try:
        keyboard.add_hotkey('ctrl+shift+v', lambda: threading.Thread(target=interactive_menu, args=(manager,)).start())
        keyboard.add_hotkey('ctrl+shift+c', lambda: manager.copy_item(1))
        keyboard.add_hotkey('ctrl+shift+x', lambda: manager.stop())
    except Exception as e:
        print(f"Hotkey setup failed: {e}")

def main():
    parser = argparse.ArgumentParser(description="Clipboard Manager")
    parser.add_argument("--no-monitor", action="store_true", help="Don't start monitor, just show menu")
    parser.add_argument("--list", type=int, nargs="?", const=20, help="List N items and exit")
    parser.add_argument("--search", type=str, help="Search and exit")
    parser.add_argument("--export", type=str, help="Export to TXT and exit")
    args = parser.parse_args()

    manager = ClipboardManager()

    if args.list:
        manager.list_history(args.list)
        return
    if args.search:
        results = manager.search(args.search)
        for idx, item in results:
            print(f"{idx:3}. {item.preview()}")
        return
    if args.export:
        manager.export_text(args.export)
        return

    if not args.no_monitor:
        if KEYBOARD_AVAILABLE:
            setup_hotkeys(manager)
        else:
            print("Note: Install 'keyboard' for hotkeys: pip install keyboard\n")

        # Run monitor in thread so we can still Ctrl+C
        t = threading.Thread(target=manager.monitor, daemon=True)
        t.start()
        try:
            while manager.running:
                time.sleep(0.1)
        except KeyboardInterrupt:
            manager.stop()
    else:
        interactive_menu(manager)

if __name__ == "__main__":
    main()