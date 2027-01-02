# Section 1 working notes

Use Ubuntu 24.04 in WSL. Start from the project root.

```bash
cd ~/computer-architecture/ca2026-strbench
export RISCV=$HOME/riscv-none-elf-gcc
export PATH="$PWD/build/venv/bin:$RISCV/bin:$PATH"
export BOOTCAMP_DIR=$PWD/build/hw3-bootcamp
export CPATH=$PWD/build/lz4/include LIBRARY_PATH=$PWD/build/lz4/lib
python3 tests/strbench/collect/test.py
scripts/strbench/verify-reference.sh
make -C software ARCH=rv32im_zicsr TASK=T4 check-rv32emu
```

The Bootcamp checkout uses the student's own source and notebooks without Jupyter checkpoint backups. Those backups otherwise give sbt duplicate class definitions. The original homework tree is untouched.

The pilot prototypes are extracted from the original pilot/test.c. The case manifest reconstructs the original six inputs from the source. The first mismatch used bytes 0 and 1. The last mismatch used 255 and 254. The new harness uses the required byte pattern, swapped next pair, and sign accumulation. The fixed pilot cases do not depend on a seed. Changing the seed invalidates and regenerates the header but does not change those cases.

The original four quiz failures are recorded in results/strbench/quiz-baseline.txt. After completing the 21 routines, the default T4 emulator check passed 19 programs and test-programs passed 26. See results/strbench/quiz-validation.PHPO1M/ for the logs. The reference runner stops on failed checks. After clearance, run scripts/strbench/run-reference.sh smoke first and inspect the single Forward region before running the pilot. The script does not time optimization candidates.

## Baseline provenance

The original working tree was based on 9296999 plus the four quiz files later verified byte-for-byte against the existing quiz commit 9675c41. The runs predate the preparation of the project commits. The compiled pilot source uses repository formatting. The unformatted extracted functions are preserved in software/benchmarks/strbench/pilot/prototypes-original.c.txt.

Run the pilot comparison from the repository root with the original input table.

```bash
mkdir -p build/strbench/comparison
python3 scripts/strbench/compare-pilot.py software/benchmarks/strbench/pilot/proposal.csv results/strbench/pilot.csv build/strbench/comparison
```
