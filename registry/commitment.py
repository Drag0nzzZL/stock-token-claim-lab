"""SHA-256 over the exact bytes of an approved off-chain review file."""
import argparse
from hashlib import sha256
from pathlib import Path


def commitment(path):
    return "0x" + sha256(Path(path).read_bytes()).hexdigest()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    print(commitment(parser.parse_args().file))
