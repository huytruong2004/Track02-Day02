# Python & ML FAQ

## What is asyncio.gather?
`asyncio.gather(*coros)` runs awaitables concurrently and returns a list of results in the same order. If any coroutine raises, by default the exception propagates and the others are cancelled. Pass `return_exceptions=True` to collect exceptions instead of raising.

## When should I use async/await in Python?
Use async/await for I/O-bound concurrency: HTTP calls, DB queries, file I/O on systems that support it. It's not for CPU-bound work — use `multiprocessing` or `concurrent.futures.ProcessPoolExecutor` for that.

## Difference between list and generator
A list materializes all items in memory. A generator yields one item at a time, lazily. Use generators for large or unbounded sequences to avoid memory blowup.

## What does the @ decorator syntax mean?
`@deco` above a function definition is sugar for `func = deco(func)`. Decorators wrap functions to add behavior (logging, caching, auth) without modifying the function body.

## __init__ vs __new__
`__new__(cls, ...)` creates the instance and returns it. `__init__(self, ...)` initializes an already-created instance. You almost never override `__new__` — only for metaclasses or immutables like `tuple` subclasses.

## What is a context manager?
An object with `__enter__` and `__exit__` methods, used with `with`. Guarantees cleanup runs even on exceptions. `contextlib.contextmanager` lets you write one as a generator.

## When should I use dataclasses?
Use `@dataclass` when you want a class that mostly holds data with auto-generated `__init__`, `__repr__`, and `__eq__`. For runtime validation or serialization, prefer `pydantic.BaseModel`.

## What is the GIL?
The Global Interpreter Lock prevents multiple threads from executing Python bytecode simultaneously in CPython. Threads still help for I/O-bound work but not for CPU-bound. Use processes or extensions that release the GIL (NumPy) for parallel CPU work.

## How do Python imports work?
`import x` looks up `x` in `sys.modules` first, then searches `sys.path`. Once imported, the module object is cached. Circular imports are resolved by order of access, not order of `import` statements.

## What is a virtual environment?
An isolated Python install with its own `site-packages`. Created via `python -m venv .venv`. Activate with `source .venv/bin/activate`. Lets each project pin its own dependencies.

## Train/test split — why?
Splitting data prevents evaluating a model on samples it has seen. Typical split: 80/20 or 70/15/15 (train/val/test). Always split BEFORE feature engineering to avoid leakage.

## What is overfitting?
A model that fits training data too closely, including noise, and generalizes poorly to new data. Symptoms: high training accuracy, low validation accuracy. Mitigations: regularization, more data, simpler model, early stopping.

## Gradient descent intuition
Iteratively move parameters in the direction that decreases the loss. Step size is the learning rate. Too large: divergence. Too small: slow convergence. Variants: SGD, Adam, RMSProp.

## When use logistic regression?
For binary classification with linearly separable features (or after good feature engineering). Fast, interpretable, calibrated probabilities. Baseline before reaching for neural nets.

## What is a confusion matrix?
A 2x2 (or NxN) table of predicted vs actual labels. Cells: TP, FP, FN, TN. Derived metrics: precision, recall, F1, accuracy. Pick the metric that matches the cost of each error type.

## Precision vs recall
Precision = TP / (TP + FP) — of items I called positive, how many were actually positive? Recall = TP / (TP + FN) — of all actual positives, how many did I catch? Trade-off via the classification threshold.

## What does cross-validation do?
Splits training data into K folds, trains on K-1 and evaluates on the held-out fold, K times. Gives a more robust estimate of generalization than a single split. Standard K=5 or 10.

## Embeddings — what and why?
Dense vector representations of items (words, sentences, images) where similar items are nearby in vector space. Enable semantic search, clustering, and as input features for downstream models.

## Vector database vs SQL
Vector DBs (Chroma, Pinecone, FAISS) index high-dimensional vectors for fast nearest-neighbor search. SQL is for exact matches and joins on structured fields. Many systems use both.

## What is RAG?
Retrieval-Augmented Generation: at query time, retrieve relevant chunks from a knowledge base, inject them into the LLM prompt, and let the model answer using that context. Reduces hallucination on domain-specific questions.
