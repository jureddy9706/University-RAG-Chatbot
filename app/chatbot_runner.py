"""Submit the example questions to a running chatbot API."""
import argparse
from pathlib import Path

import requests

from .utils import load_questions


def run_batch(filepath="questions.txt", base_url="http://127.0.0.1:8000"):
    failures = 0
    for question in load_questions(filepath):
        try:
            response = requests.post(
                f"{base_url.rstrip('/')}/ask",
                data={"question": question}, timeout=150,
            )
            response.raise_for_status()
            print(f"{question}\n{response.json()['answer']}\n")
        except (requests.RequestException, KeyError, ValueError) as error:
            failures += 1
            print(f"Failed: {question}: {error}")
    return failures


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--questions", default=str(Path(__file__).resolve().parent.parent / "questions.txt"))
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    args = parser.parse_args()
    raise SystemExit(bool(run_batch(args.questions, args.base_url)))
