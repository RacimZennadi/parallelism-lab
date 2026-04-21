# Profiling Python and Parallel Word Counting: Final Report

## Introduction
The main goal of this lab was to explore two core programming concepts: profiling python code to identify genuine performance bottlenecks, and testing different parallelisation methods to see if adding more workers actually speeds up a task. To test this, we chose a classic map and reduce problem: counting word frequencies across a corpus of text files.

## Setting Up the Corpus and Logic
We started by downloading a small corpus of public domain books from Project Gutenberg, treating each book as an independent chunk of data. We kept tokenization simple by converting the text to lowercase and using a basic regular expression to extract words. We built a map function to count words in a single file and a reduce function to merge these partial counts into one global dictionary. 

Because we worked inside a Jupyter Notebook on Windows, we faced a technical issue where worker processes crashed during spawning. Windows does not support process forking. To solve this, we used the `%%writefile` magic command to save our map and reduce functions into a separate `worker_funcs.py` file, importing them back into the notebook so the child processes could find them securely.

## Establishing the Sequential Baseline and Profiling
Running the code sequentially gave us the exact vocabulary distribution, allowing us to verify our future parallel tests. For example, the word 'the' appeared exactly 39,452 times in the corpus. Our sequential execution averaged **0.3073 seconds** over three runs. Across those runs, the sequential time ranged from 0.2568s to 0.3754s (a variance of roughly 15%), which is typical of a system where OS file caching warms up after the first run. This demonstrates exactly why we must always report averages rather than single measurements.

We profiled the execution using `cProfile` to understand where the time was being spent. The results proved that our pipeline was heavily CPU-bound. Extracting words with the regular expression (`re.findall`) took up the vast majority of the time (0.177s), followed by counting element frequencies (0.067s). File reading operations via `TextIOWrapper.read` were nearly instantaneous (0.008s). This told us that our optimisations needed to focus strictly on CPU processing rather than disk reading.

## Exploring Parallel Execution Methods

With the baseline set, we tested different parallelisation structures. To properly observe the scaling behaviour, we swept across 1, 2, 4, and 8 worker counts for the Threaded, Multiprocessing, and Joblib implementations.

| Workers | Threads | Multiprocessing | Joblib |
| :---: | :---: | :---: | :---: |
| **1** | 0.2494s | 0.5057s | 0.2720s |
| **2** | 0.2607s | 0.3907s | 0.6332s |
| **4** | 0.3306s | 0.3344s | 0.6093s |
| **8** | 0.3153s | 0.3777s | 0.3954s |
| **Sequential** | N/A | **0.3073s** | N/A |

### Threads
We implemented a threading approach using `ThreadPoolExecutor`. Because our tokenization method is entirely CPU-bound, the Python Global Interpreter Lock (GIL) prevented true parallel execution. This is confirmed by our sweep: adding more threads (from 1 to 2, 4, and 8 workers) produces no time improvement and actually increases the execution time slightly. This is the exact expected GIL signature on a CPU-bound task, as the administrative waste of managing thread context switching actively hurts performance.

### Multiprocessing
Next, we used `ProcessPoolExecutor` to bypass the GIL by assigning separate memory spaces to each worker. The fact that exactly 1 worker process (0.5057s) is drastically slower than the sequential baseline (0.3073s) is a very telling result: the process startup and memory allocation overhead alone costs around 0.2 seconds before doing any parallel work! While adding 4 workers managed to drop the processing time slightly to 0.3344s, the time penalty of serializing (pickling) the large word dictionaries and transferring them via Inter-Process Communication (IPC) meant it still couldn't comprehensively beat the raw sequential execution.

### Joblib
We tested the `joblib` library to observe a highly abstracted syntax. While the console logs showed that later runs on the same kernel executed exceptionally fast (around 0.11s), this is a misleading metric caused by "warm-pool" execution where the process pool is already initialised from a previous iteration. In a genuine single-run scenario, which is what typically occurs in production, the initialization of Joblib makes it one of the slowest methods on the board (e.g., 0.63s for 2 workers).

### Asyncio
Finally, we explored execution using `asyncio`. It is worth noting that asyncio provides concurrency (managing multiple tasks) but not parallelism (executing them simultaneously) — which is exactly why it offers no benefit for CPU-bound work like ours. Because `asyncio` is engineered for I/O-bound tasks with blocking operations rather than intense CPU calculation, it provided no distinct benefit here (averaging 0.3645 seconds). In fact, our specific asyncio implementation simply delegates the mapping work to a background pool via `run_in_executor`. This effectively means it is just running threads wrapped in async syntax. Because it is subject to the exact same GIL limitations as our thread-based version, the similar slow timings are perfectly explained.

## Conclusion and Empirical Findings
Through this exercise, we observed several crucial realities about parallel programming:

1. **Did parallelisation save time?** For strict singular runs, no. The communication and starting overhead made the parallel versions almost consistently slower than the sequential baseline. We only see an apparent speedup in warm-pool conditions.
2. **The impact of chunk granularity:** We chunked by book (7 chunks). If we had chunked the data by line (resulting in thousands of tiny tasks), the communication overhead (task dispatching and dictionary merging) would have catastrophically dominated the execution time to the point of making parallelisation completely counterproductive.
3. **The "parallel is always faster" myth:** This lab firmly dispels the assumption that adding more workers guarantees a faster result. Total runtime is a strict trade-off between the size of the CPU calculation and the cost of communication overhead. If a task takes fractions of a second sequentially, dividing it up simply adds administrative waste. Parallelisation is only beneficial when the core computation massively outweighs the cost of IPC and process creation. This also illustrates Amdahl's law in practice: even if we perfectly parallelised the map phase, the sequential reduce phase (which we observed taking around 0.011s) sets a hard ceiling on achievable speed-up.
