# from qiskit.transpiler.basepasses import TransformationPass

# class MyDepthReduction(TransformationPass):
#     """Custom pass to reduce circuit depth by canceling redundant H gates."""

#     def run(self, dag):
        
#         for node in list(dag.op_nodes()):
#             if node.name == "h":
#                 successors = list(dag.successors(node))
#                 if len(successors) == 1 and successors[0].name == "h":
#                     # Cancel H–H pairs
#                     dag.remove_op_node(successors[0])
#                     dag.remove_op_node(node)
#         return dag
from qiskit.transpiler.basepasses import TransformationPass

class MyDepthReduction(TransformationPass):
    """Custom pass to reduce circuit depth by canceling redundant consecutive gates."""

    def __init__(self):
        super().__init__()
        # Define gates that cancel when applied twice
        self.cancel_gates = {"h", "x", "y", "z", "sx", "cx"}

    def run(self, dag):
        for node in list(dag.op_nodes()):
            if node.name in self.cancel_gates:
                successors = list(dag.successors(node))
                if len(successors) == 1 and successors[0].name == node.name:
                    # Cancel identical consecutive gates
                    dag.remove_op_node(successors[0])
                    dag.remove_op_node(node)
        return dag
