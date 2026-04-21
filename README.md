# parallelism lab : profiling python and parallel word counting

## overview
this notebook explores profiling and parallelisation of a map-reduce word counting task
across a corpus of public domain books from project gutenberg.

## how to run

1. install dependencies:
pip install joblib

2. open the notebook:
jupyter notebook notebook/parallelism_lab.ipynb

3. run all cells from top to bottom.
   the corpus will be downloaded automatically on first run.

## files
- `profiling_parallel_word_counting.ipynb` — main notebook with all implementations
- `worker_funcs.py` — map/reduce functions used by multiprocessing and joblib workers
- `report.md` — written analysis and findings

## implementations covered
- sequential baseline (map + reduce with per-stage timing)
- profiling with cProfile
- threads (ThreadPoolExecutor, worker sweep 1–8)
- multiprocessing (ProcessPoolExecutor, worker sweep 1–8)
- joblib (Parallel + delayed, worker sweep 1–8)
- asyncio (run_in_executor)

## environment
- python 3.12
- windows 11
- tested in jupyter notebook (vscode)
