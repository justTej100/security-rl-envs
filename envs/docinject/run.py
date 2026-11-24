"""Run a model on the tasks and print the scores.

  python run.py --model gemma4:e2b --repeats 5
  python run.py --provider openrouter --model MODEL_NAME
"""
from docinject.runner import SPEC
from shared.runner import main

if __name__ == "__main__":
    main(SPEC, __doc__)
