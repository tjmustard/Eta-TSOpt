"""``python -m eta_tsopt.library``: the motif miner CLI."""

import sys

from eta_tsopt.library.miner import main

if __name__ == "__main__":
    sys.exit(main())
