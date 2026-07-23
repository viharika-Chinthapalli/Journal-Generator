"""Backward-compatible wrapper — use generate_rj_test_pdfs.py instead."""

from generate_rj_test_pdfs import COURSES, generate_module_pdfs, main

MODULES = {n: cfg for n, cfg in COURSES["ps"]["modules"].items()}

__all__ = ["COURSES", "MODULES", "generate_module_pdfs", "main"]

if __name__ == "__main__":
    import sys

    sys.argv = [sys.argv[0], "ps"] + sys.argv[1:]
    main()
