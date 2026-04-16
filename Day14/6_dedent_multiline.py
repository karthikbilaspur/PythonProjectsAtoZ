# What it does: Clean up indented triple-quoted strings with textwrap.dedent.

#!/usr/bin/env python3
import textwrap

def main():
    messy = """
        This is a multiline
        string with weird
        indentation from code.
    """
    print("Before:")
    print(repr(messy))
    print("\nAfter dedent:")
    print(textwrap.dedent(messy).strip())

if __name__ == "__main__":
    main()