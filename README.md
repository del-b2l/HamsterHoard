# HamsterHoard 🐹

**Colonies, Cheeks, and Convergence: a hybrid MPI + OpenMP island-model genetic algorithm for the Traveling Salesman Problem**

<p align="left">
  <img src="docs/images/HamsterHoard.gif" width="350" alt="Godot visualization of HamsterHoard: hamsters walking along the best route found so far">
</p>

HamsterHoard solves the Traveling Salesman Problem (TSP) with a genetic algorithm (GA) written in C++. Each **MPI process** is an island (a hamster colony) with its own population, and **OpenMP threads** share the work inside each island. A Godot 4.7 application shows the best route improving live.

**Headline result (1,500 cities, 2-core laptop):** the best configuration (4 MPI ranks × 1 thread) is **2.87× faster** than the sequential baseline, and splitting the population across islands gave routes about **9% shorter**.

## Features

- Genetic algorithm for the TSP: tournament selection (4 candidates), ordered crossover, swap/inversion mutation (probability 0.25), and elitism
- MPI island model with ring migration of the best route (default: every 25 generations)
- OpenMP parallel fitness evaluation and offspring generation inside each island
- Sequential, OpenMP-only, MPI-only, and hybrid MPI + OpenMP execution
- JSON snapshots that the Godot visualization reads
- Headless benchmark scripts and a graph script (runtime, speedup, efficiency, solution quality)

## Architecture

<p align="center">
  <img src="docs/images/island_ring_illust.png" width="640" alt="Island-model design: MPI ranks in a ring, each with OpenMP threads inside, passing their best route to the next island">
</p>

1. **C++ engine** (`engine/`): runs the GA. All islands use the same city set but start from different random populations. Every 25 generations each island sends its best route to the next island in the ring (`MPI_Sendrecv`), and the received route replaces the weakest member if it is better.
2. **MPI + OpenMP**: MPI gives one island per process. OpenMP parallelizes the two heavy loops inside each island (fitness evaluation and offspring generation), with one random number generator per thread.
3. **Godot visualization** (`godot/`): starts the engine, reads its JSON snapshot twice a second, and draws the cities and the best route. Hamster sprites walk along the route.

The engine writes a snapshot every 5 generations when `--output` is set. Benchmarks run without `--output`, so file writing never affects timing.

## Requirements

Developed and tested on Windows.

- Windows 10 or 11
- Visual Studio Build Tools with the MSVC C++ compiler
- CMake
- Microsoft MPI (runtime and SDK)
- Godot 4.7
- Python 3 with `pandas` and `matplotlib` (only for the graph script)

Check that these work in your terminal:

```bat
cmake --version
cl
mpiexec
```

## Build the engine

Open the **x64 Native Tools Command Prompt for VS**, then:

```bat
cd /d path\to\HamsterHoard
cmake -S engine -B engine/build
cmake --build engine/build --config Release
```

The executable is created at `engine/build/Release/hamsterhoard.exe`. Always benchmark the **Release** build.

## Run the engine

```bat
:: Sequential
engine\build\Release\hamsterhoard.exe --cities 80 --population 120 --generations 200 --threads 1 --seed 42

:: OpenMP only (2 threads)
engine\build\Release\hamsterhoard.exe --cities 80 --population 120 --generations 200 --threads 2 --seed 42

:: MPI only (2 ranks)
mpiexec -n 2 engine\build\Release\hamsterhoard.exe --cities 80 --population 60 --generations 200 --threads 1 --seed 42

:: Hybrid (2 ranks x 2 threads)
mpiexec -n 2 engine\build\Release\hamsterhoard.exe --cities 80 --population 60 --generations 200 --threads 2 --seed 42
```

The `--population` value is **per rank**, so the total population is ranks × population per rank.

| Option | Default | Meaning |
|---|---:|---|
| `--cities` | 80 | Number of random cities |
| `--population` | 120 | Population per MPI rank |
| `--generations` | 200 | Number of generations |
| `--threads` | 1 | OpenMP threads per rank |
| `--migration-interval` | 25 | Generations between migrations |
| `--migration-count` | 1 | Routes sent per migration |
| `--seed` | 42 | Random seed |
| `--delay-ms` | 0 | Pause after each generation, to slow the run for the visualization. Leave at 0 for benchmarks |
| `--output` | none | Path for JSON snapshots (used by Godot) |
| `--csv` | none | Append the final result to a CSV file |

## Run the visualization

1. Build the engine (above).
2. Open `godot/project.godot` in Godot 4.7 and run it.
3. In the left panel, set MPI ranks, OpenMP threads per rank, cities, population per rank and generations, then press **Start**.

The panel's **C++ executable** and **MPI launcher** fields default to `engine/build/Release/hamsterhoard.exe` and `mpiexec.exe`. Change them if your paths differ.

## Benchmarking

Two workloads were used. The total population is fixed and split evenly across MPI ranks, so every configuration does the same amount of work per generation.

| Benchmark | Cities | Total population | Generations | Seeds | Script |
|---|---:|---:|---:|---|---|
| A (main) | 1,500 | 1,000 | 1,500 | 42–49 (8 runs) | `benchmark/run_benchmark.ps1` |
| B (large) | 5,000 | 2,000 | 1,000 | 42–44 (3 runs) | `benchmark/run_benchmark_large.ps1` |

Configurations are written as MPI ranks × OpenMP threads: 1×1 (sequential baseline), 1×2, 1×4, 2×1, 2×2 and 4×1.

**Method:** a 20 s cooldown between runs, a Release build, no other programs running, and the laptop plugged in. Runtime is the **median** across seeds. Speedup is the 1×1 time of the same seed divided by the configuration's time, then the median is taken. Efficiency is speedup divided by (ranks × threads).

Run a benchmark, then make the graphs:

```powershell
.\benchmark\run_benchmark.ps1
python make_graphs.py results\big\big_benchmark_raw_new.csv
```

`make_graphs.py` writes `runtime.png`, `speedup.png`, `efficiency.png`, `quality.png` and `summary_median.csv` next to the input CSV.

## Results

**Hardware:** Dell Latitude 5289, Intel Core i7-7600U (2 physical cores, 4 logical processors), Windows, MSVC, Release build.

### Benchmark A: 1,500 cities

| Config | Median time (s) | Speedup | Efficiency (%) | Best distance (mean ± std) |
|---|---:|---:|---:|---:|
| 1×1 (baseline) | 36.06 | 1.00 | 100 | 34,062 ± 641 |
| 1×2 | 19.51 | 1.83 | 91 | 33,813 ± 419 |
| 2×1 | 18.70 | 1.91 | 95 | 31,867 ± 353 |
| 1×4 | 13.53 | 2.62 | 65 | 33,999 ± 539 |
| 2×2 | 13.26 | 2.70 | 68 | 32,086 ± 392 |
| 4×1 | 12.44 | 2.87 | 72 | 30,960 ± 279 |

<p align="center">
  <img src="results/big/speedup.png" width="48%" alt="Speedup, Benchmark A">
  <img src="results/big/quality.png" width="48%" alt="Solution quality, Benchmark A">
</p>

### Benchmark B: 5,000 cities

| Config | Median time (s) | Speedup | Efficiency (%) | Best distance (mean ± std) |
|---|---:|---:|---:|---:|
| 1×1 (baseline) | 159.43 | 1.00 | 100 | 165,304 ± 1,183 |
| 1×2 | 95.65 | 1.67 | 84 | 164,691 ± 1,720 |
| 2×1 | 91.76 | 1.73 | 87 | 153,105 ± 1,868 |
| 1×4 | 76.20 | 2.09 | 52 | 164,385 ± 144 |
| 2×2 | 66.80 | 2.38 | 60 | 154,895 ± 641 |
| 4×1 | 72.85 | 2.38 | 59 | 151,156 ± 1,607 |

<p align="center">
  <img src="results/large/speedup.png" width="48%" alt="Speedup, Benchmark B">
  <img src="results/large/quality.png" width="48%" alt="Solution quality, Benchmark B">
</p>

### What the results show

- Scaling is close to ideal up to the 2 physical cores (84–95% efficiency at 2 workers).
- At 4 workers efficiency falls to 52–72%, because the 4 logical processors are 2 cores with Hyper-Threading.
- More islands give shorter routes (about 9% shorter for 4×1 in both benchmarks), while threads alone do not change quality.
- The speedup compares equal work, not equal quality, so it understates the advantage of islands.

All runs stop after a fixed number of generations, so they are not converged and the distances are far from optimal.

## Limitations

- All tests ran on one 2-core laptop. Scaling beyond 4 workers was not tested.
- The problem sizes are smaller than the original proposal (5,000–10,000 cities, 10,000+ individuals per island).
- Migration uses blocking `MPI_Sendrecv`. Each exchange is one small route every 25 generations, so non-blocking communication would have nothing to overlap.
- The Godot visualization is a demonstration and is not part of the performance results.

## Repository structure

```text
HamsterHoard/
├── engine/                  C++ engine (CMakeLists.txt, src/)
├── godot/                   Godot 4.7 project (scenes/, scripts/, assets/)
├── benchmark/               run_benchmark.ps1, run_benchmark_large.ps1
├── results/
│   ├── big/                 Benchmark A data and graphs
│   ├── large/               Benchmark B data and graphs
│   └── old/                 early benchmark runs (archived)
├── docs/
│   └── images/              HamsterHoard.gif, island_ring_illust.png
├── make_graphs.py           builds graphs and summary CSV from raw results
├── README.md
└── .gitignore
```

## Author


★ **Batool Kazmi** / [@del-b2l](https://github.com/del-b2l) (23K-0672)<br>
★ CS 3006 Parallel and Distributed Computing, FAST-NUCES Karachi<br>
★ Instructor: Mr. Muhammad Kashif

## Acknowledgements

★ Sprites used do not belong to me. They're not used for commercial purposes or to make a profit.

## License

Developed for educational purposes.