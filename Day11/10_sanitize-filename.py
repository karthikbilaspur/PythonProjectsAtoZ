### **10_sanitize_filename.py**
#!/usr/bin/env python3
import sys

def sanitize(name: str) -> str:
    safe = "".join(c for c in name if c.isalnum() or c in "._- ").strip()
    safe = safe.replace(" ", "_")
    return safe or "unnamed"

def main():
    if len(sys.argv)!= 2:
        print("Usage: python 10_sanitize_filename.py 'unsafe name?.txt'")
        sys.exit(1)

    result = sanitize(sys.argv[1])
    print(result)

if __name__ == "__main__":
    main()
