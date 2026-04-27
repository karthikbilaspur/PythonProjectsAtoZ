"""
196_fuzzing_harness.py - Coverage-guided fuzzing with Atheris

Atheris: Python wrapper for libFuzzer. Provides coverage-guided mutation.
Target: toy JSON-ish parser with bugs. Fuzzer finds crashes/UB.
Run: pip install atheris
     python 196_fuzzing_harness.py # run fuzzer
     python 196_fuzzing_harness.py corpus_dir # use corpus
     python 196_fuzzing_harness.py --repro crash-abc # repro crash
"""
import sys
import atheris

# --- 1. Target function with intentional bugs ---
def parse_kv(data: bytes) -> dict:
    """
    Parse simple key=value;key=value format.
    Bugs: 1) no length check -> IndexError
          2) division by zero on 'div=0'
          3) recursion stack overflow on 'recurse'
    Coverage-guided fuzzing will hit these quickly.
    """
    if not data:
        return {}

    s = data.decode('utf-8', errors='ignore')
    result = {}

    for pair in s.split(';'):
        if not pair:
            continue
        if '=' not in pair:
            continue # skip malformed

        k, v = pair.split('=', 1)

        # Bug 1: IndexError if k is empty and we do k[0]
        if k and k[0] == '!': # trigger with "!foo=bar"
            _ = k[100] # IndexError

        # Bug 2: ZeroDivisionError
        if k == 'div':
            x = 1 // int(v) # crashes if v == '0'

        # Bug 3: RecursionError
        if k == 'recurse':
            return parse_kv(data) # infinite recurse

        # Bug 4: Assertion for coverage demo
        if k == 'bad' and v == 'deadbeef':
            assert False, "Found the magic value!"

        result[k] = v

    return result

# --- 2. Fuzzing harness: libFuzzer entry point ---
@atheris.instrument_func # Enable coverage instrumentation
def TestOneInput(data: bytes):
    """
    libFuzzer calls this with mutated inputs.
    Goal: maximize coverage, find crashes.
    Must be fast: no prints, no disk I/O.
    """
    try:
        parse_kv(data)
    except (ValueError, UnicodeDecodeError, IndexError,
            ZeroDivisionError, RecursionError, AssertionError):
        # Expected exceptions: fuzzer counts these as bugs
        raise
    except Exception:
        # Unexpected: let fuzzer know
        raise

# --- 3. Custom mutator example: add dict-like mutations ---
def custom_mutator(data, max_size, seed):
    """
    Optional: custom mutations to speed up finding key=value.
    libFuzzer will still do bit flips, but we bias toward structure.
    """
    import random
    random.seed(seed)
    buf = bytearray(data)

    # 10% chance: insert 'key=value;' pattern
    if random.random() < 0.1 and len(buf) + 8 < max_size:
        k = random.choice([b'foo', b'div', b'!', b'recurse', b'bad'])
        v = random.choice([b'0', b'1', b'deadbeef', b'x' * 10])
        buf.extend(k + b'=' + v + b';')

    # 10% chance: duplicate chunk
    if len(buf) > 2 and random.random() < 0.1:
        i = random.randrange(len(buf))
        buf[i:i] = buf[i:i+1]

    return bytes(buf[:max_size])

# --- 4. Main: setup Atheris + run ---
def main():
    # Setup: instrument all modules for coverage
    atheris.Setup(sys.argv, TestOneInput, custom_mutator=custom_mutator)

    # Add initial corpus to guide fuzzer
    atheris.AddCustomSeed(b"foo=1;bar=2;")
    atheris.AddCustomSeed(b"div=1;")
    atheris.AddCustomSeed(b"a=b;")

    print("Starting Atheris fuzzing. Ctrl-C to stop.")
    print("Corpus:./corpus Crashes:./crashes")
    print("Try: python 196_fuzzing_harness.py -max_len=128 -runs=1000000")

    # Run libFuzzer. It never returns unless -runs=N
    atheris.Fuzz()

if __name__ == "__main__":
    main()

"""
Usage examples:

1. Basic run, 1M iterations:
   python 196_fuzzing_harness.py -runs=1000000

2. Use corpus dir to save interesting inputs:
   mkdir corpus && python 196_fuzzing_harness.py corpus -max_len=256

3. Reproduce a crash:
   python 196_fuzzing_harness.py crash-abc123

4. Minimize corpus:
   python 196_fuzzing_harness.py -merge=1 corpus_new corpus

libFuzzer will print new coverage with: NEW ft: 42...
Crashes saved as crash-<hash> with the input that triggered it.
"""