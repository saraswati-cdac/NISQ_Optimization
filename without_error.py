from qiskit.circuit import QuantumCircuit
from qiskit.transpiler import PassManager
from qiskit.transpiler.passes.optimization.my_depth_reduction import MyDepthReduction
# from qiskit.transpiler.passes.optimization.my_general_gate import GeneralDepthReduction
# Build a test circuit
qc = QuantumCircuit(2)
qc.h(0)
qc.h(0)
qc.h(0)
qc.x(0)
qc.x(0)
qc.x(0)
qc.cx(0, 1)
qc.cx(0, 1)
qc.cx(0, 1)
qc.cx(0, 1)
qc.measure_all()

print("Original depth:", qc.depth())

# Run with custom PassManager
pm = PassManager([MyDepthReduction()])
optimized_qc = pm.run(qc)

print("Optimized depth:", optimized_qc.depth())

print("\nOriginal circuit:")
print(qc)
print("Optimized depth:", optimized_qc.depth())
print("\nOptimized circuit:")
print(optimized_qc)
