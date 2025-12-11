import random
import time
from qiskit import QuantumCircuit, transpile
from qiskit_aer import AerSimulator
from qiskit_aer.noise import NoiseModel, depolarizing_error

# ------------------------------
# Function: Create Random Circuit
# ------------------------------
def make_random_circuit(nq, depth):
    """Generate a random quantum circuit with H and CX gates."""
    qc = QuantumCircuit(nq)
    for _ in range(depth):
        q = random.randrange(nq)
        qc.h(q)
        if nq > 1 and random.random() < 0.5:
            a, b = random.sample(range(nq), 2)
            qc.cx(a, b)
    qc.measure_all()
    return qc


# ------------------------------
# Step 1: Create Random Circuit
# ------------------------------
nq = 4          # number of qubits

depth = 5       # logical circuit depth
qc = make_random_circuit(nq, depth)

# print("Original Circuit Depth:", qc.depth())
# print("\nOriginal Circuit:")
# print(qc)


# ------------------------------
# Step 2: Define Noise Model
# ------------------------------
noise_model = NoiseModel()

# Example depolarizing errors for 1- and 2-qubit gates
single_qubit_error = depolarizing_error(0.02, 1)
two_qubit_error = depolarizing_error(0.05, 2)

# Add noise to common operations
noise_model.add_all_qubit_quantum_error(single_qubit_error, ['h', 'rx', 'ry', 'rz'])
noise_model.add_all_qubit_quantum_error(two_qubit_error, ['cx'])

# clear


# ------------------------------
# Step 3: Backend with Noise
# ------------------------------
backend = AerSimulator(noise_model=noise_model)


# ------------------------------
# Step 4: Simulate BEFORE Transpilation (with Timing)
# ------------------------------
start_before = time.time()
result_before = backend.run(qc, shots=1024).result()
end_before = time.time()
counts_before = result_before.get_counts()

execution_time_before = end_before - start_before


# ------------------------------
# Step 5: Transpile WITH Noise Model (Optimization)
# ------------------------------
optimized_qc = transpile(qc, backend=backend, optimization_level=3)

#,print(" Optimized Circuit Depth:", optimized_qc.depth(),)
#print(", Optimized Circuit:")
#print(optimized_qc)


# ------------------------------
# Step 6: Simulate AFTER Transpilation (with Timing)
# ------------------------------
#print("\n--- Running simulation AFTER transpilation ---")
start_after = time.time()
result_after = backend.run(optimized_qc, shots=1024).result()
end_after = time.time()
counts_after = result_after.get_counts()

execution_time_after = end_after - start_after
#print(f"⏱️ Simulation time after transpilation: {execution_time_after:.3f} seconds")


# ------------------------------
# Step 7: Estimate Circuit Execution Duration
# ------------------------------
gate_times = {'h': 50e-9, 'cx': 300e-9, 'measure': 500e-9}  # seconds

def estimate_circuit_time(qc):
    total_time = 0.0
    for operation, _, _ in qc.data:
        if operation.name in gate_times:
            total_time += gate_times[operation.name]
    return total_time

logical_time_before = estimate_circuit_time(qc)
logical_time_after = estimate_circuit_time(optimized_qc)


# ------------------------------
# Step 7.1: Print both circuits in one row in terminal (FIXED)
# ------------------------------
from qiskit.visualization import circuit_drawer

# Get text drawings and convert to plain strings
orig_str = str(circuit_drawer(qc, output='text', fold=500))
opt_str  = str(circuit_drawer(optimized_qc, output='text', fold=500))

# Split into list of lines
orig_lines = orig_str.split("\n")
opt_lines  = opt_str.split("\n")

# Normalize line counts (pad with spaces)
max_lines = max(len(orig_lines), len(opt_lines))
orig_lines += [""] * (max_lines - len(orig_lines))
opt_lines  += [""] * (max_lines - len(opt_lines))

# Print side-by-side in terminal with optimized depth heading
print("\n=== CIRCUIT COMPARISON (SIDE-BY-SIDE) ===")
print(f"Orignal dept Count: {qc.depth()}                                       Optimized Depth Count: {optimized_qc.depth()}\n")

# Adjust the left column width if your circuit is wider/narrower
left_width = max(len(line) for line in orig_lines) + 2

for l1, l2 in zip(orig_lines, opt_lines):
    print(l1.ljust(left_width) + "   ||   " + l2)



# ------------------------------
# Step 8: Summary
# ------------------------------
print("\n=== SUMMARY ===")
print(f"Original Depth:        {qc.depth()}")
print(f"Optimized Depth:       {optimized_qc.depth()}")
print(f"Noise Elements:        {len(noise_model.to_dict()['errors'])}")
print(f"Optimization Time Before: {execution_time_before:.3f} s")
print(f"Optimization Time After:  {execution_time_after:.3f} s")
print(f"Estimated Circuit Time Before: {logical_time_before*1e6:.2f} µs")
print(f"Estimated Circuit Time After:  {logical_time_after*1e6:.2f} µs")
