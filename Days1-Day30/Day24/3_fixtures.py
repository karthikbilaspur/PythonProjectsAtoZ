import pytest
import tempfile
import os

@pytest.fixture
def temp_file():
    fd, path = tempfile.mkstemp(text=True)
    os.close(fd)
    with open(path, "w") as f:
        f.write("hello\nworld\n")
    yield path
    os.remove(path)

def test_read_temp_file(temp_file):
    with open(temp_file) as f:
        lines = f.readlines()
    assert len(lines) == 2
    assert lines[0].strip() == "hello"