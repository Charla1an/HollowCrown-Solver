CXX      ?= g++
CXXFLAGS ?= -O2 -std=c++17 -Wall -Wextra

all: cube5_solver

# Regenerate src/cubie_tables.h (only needed if gen_tables.py changes; needs Python 3).
tables:
	python3 gen_tables.py

cube5_solver: src/cube5_solver.cpp src/cubie_tables.h
	$(CXX) $(CXXFLAGS) -o $@ src/cube5_solver.cpp

test: cube5_solver
	python3 gen_tables.py --check
	python3 tests/run_tests.py

bench: cube5_solver
	python3 bench.py --quick

clean:
	rm -f cube5_solver

.PHONY: all tables test clean
