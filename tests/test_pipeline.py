"""
tests/test_pipeline.py

Automated test suite for both conversion pipelines.
Run from the project root:
    python tests/test_pipeline.py

Requirements: Flask server NOT needed – tests modules directly.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import ast
import unittest

from modules.ast_parser import parse_python_code
from modules.flowchart_renderer import render_flowchart
from modules.flowchart_graph import build_graph
from modules.code_generator import generate_python_code


class TestAstParser(unittest.TestCase):
    """Tests for Module B: Python code → graph."""

    def _parse(self, code):
        result = parse_python_code(code)
        self.assertTrue(result['valid'], msg=result.get('error'))
        self.assertIsNotNone(result['graph'])
        return result

    def test_simple_print(self):
        r = self._parse('print("Hello, World!")')
        node_types = [n['type'] for n in r['graph']['nodes']]
        self.assertIn('io', node_types)

    def test_variable_assignment(self):
        r = self._parse('x = 42')
        node_types = [n['type'] for n in r['graph']['nodes']]
        self.assertIn('process', node_types)

    def test_input_output(self):
        r = self._parse('name = input("Name: ")\nprint(name)')
        node_types = [n['type'] for n in r['graph']['nodes']]
        self.assertIn('io', node_types)

    def test_arithmetic(self):
        r = self._parse('a = 5\nb = 3\nc = a + b\nprint(c)')
        graph = r['graph']
        self.assertGreater(len(graph['nodes']), 2)

    def test_if_else(self):
        code = 'x = 10\nif x > 5:\n    print("Big")\nelse:\n    print("Small")'
        r = self._parse(code)
        node_types = [n['type'] for n in r['graph']['nodes']]
        self.assertIn('decision', node_types)

    def test_nested_if(self):
        code = ('score = 85\n'
                'if score >= 90:\n'
                '    print("A")\n'
                'elif score >= 75:\n'
                '    print("B")\n'
                'else:\n'
                '    print("C")\n')
        r = self._parse(code)
        decisions = [n for n in r['graph']['nodes'] if n['type'] == 'decision']
        self.assertGreaterEqual(len(decisions), 1)

    def test_while_loop(self):
        code = 'i = 0\nwhile i < 5:\n    i += 1\n'
        r = self._parse(code)
        node_types = [n['type'] for n in r['graph']['nodes']]
        self.assertIn('decision', node_types)
        # Should have a back-edge
        back_edges = [e for e in r['graph']['edges'] if e['label'] == 'YES']
        self.assertGreater(len(back_edges), 0)

    def test_for_loop(self):
        code = 'for i in range(10):\n    print(i)\n'
        r = self._parse(code)
        node_types = [n['type'] for n in r['graph']['nodes']]
        self.assertIn('decision', node_types)

    def test_nested_loops(self):
        code = ('for i in range(3):\n'
                '    for j in range(3):\n'
                '        print(i * j)\n')
        r = self._parse(code)
        decisions = [n for n in r['graph']['nodes'] if n['type'] == 'decision']
        self.assertGreaterEqual(len(decisions), 2)

    def test_function_definition(self):
        code = ('def greet(name):\n'
                '    print("Hello,", name)\n'
                'greet("Alice")\n')
        r = self._parse(code)
        self.assertIsNotNone(r['graph'])

    def test_invalid_python_syntax(self):
        result = parse_python_code('def foo(:\n    pass\n')
        self.assertFalse(result['valid'])
        self.assertIsNotNone(result['error'])

    def test_empty_code(self):
        r = self._parse('')
        # Empty module → just START and END nodes
        self.assertGreaterEqual(len(r['graph']['nodes']), 2)


class TestCodeGenerator(unittest.TestCase):
    """Tests for Module A code generation from a manually constructed graph."""

    def _build_linear_graph(self, symbol_sequence):
        """Helper: build a linear graph from (type, text) pairs."""
        nodes = []
        edges = []
        for i, (sym_type, text) in enumerate(symbol_sequence):
            nodes.append({
                'id': f'node_{i}',
                'type': sym_type,
                'text': text,
                'center': (0, i * 100),
                'bbox': (0, i * 100, 100, 50),
            })
            if i > 0:
                edges.append({
                    'from': f'node_{i-1}',
                    'to': f'node_{i}',
                    'label': '',
                })
        graph = build_graph(
            nodes,
            edges,
        )
        return graph

    def test_start_process_end(self):
        sym = [
            ('start_end', 'Start'),
            ('process', 'x = 5'),
            ('start_end', 'End'),
        ]
        g = self._build_linear_graph(sym)
        result = generate_python_code(g)
        self.assertIn('x = 5', result['code'])

    def test_io_symbols(self):
        sym = [
            ('start_end', 'Start'),
            ('io', 'Input num'),
            ('io', 'Output num'),
            ('start_end', 'End'),
        ]
        g = self._build_linear_graph(sym)
        result = generate_python_code(g)
        code = result['code']
        self.assertIn('input', code.lower())
        self.assertIn('print', code.lower())

    def test_syntax_validation(self):
        """Generated code must pass ast.parse()."""
        sym = [
            ('start_end', 'Start'),
            ('process', 'result = 42'),
            ('io', 'Output result'),
            ('start_end', 'End'),
        ]
        g = self._build_linear_graph(sym)
        result = generate_python_code(g)
        self.assertTrue(result['syntax_valid'])
        # Directly validate
        try:
            ast.parse(result['code'])
        except SyntaxError as e:
            self.fail(f'Generated code has syntax error: {e}')


class TestFlowchartRenderer(unittest.TestCase):
    """Tests for Graphviz rendering (skipped if graphviz not installed)."""

    def setUp(self):
        try:
            import graphviz
            self.graphviz_available = True
        except ImportError:
            self.graphviz_available = False

    def _simple_graph(self):
        return {
            'nodes': [
                {'id': 'n1', 'type': 'start_end', 'text': 'Start',   'source': ''},
                {'id': 'n2', 'type': 'process',   'text': 'x = 5',   'source': 'x = 5'},
                {'id': 'n3', 'type': 'decision',  'text': 'x > 0?',  'source': 'x > 0'},
                {'id': 'n4', 'type': 'io',        'text': 'print(x)', 'source': 'print(x)'},
                {'id': 'n5', 'type': 'start_end', 'text': 'End',     'source': ''},
            ],
            'edges': [
                {'from': 'n1', 'to': 'n2', 'label': ''},
                {'from': 'n2', 'to': 'n3', 'label': ''},
                {'from': 'n3', 'to': 'n4', 'label': 'YES'},
                {'from': 'n3', 'to': 'n5', 'label': 'NO'},
                {'from': 'n4', 'to': 'n5', 'label': ''},
            ],
            'start_node': 'n1',
            'end_nodes': ['n5'],
        }

    def test_svg_rendering(self):
        if not self.graphviz_available:
            self.skipTest('graphviz package not installed')
        graph = self._simple_graph()
        try:
            svg, _ = render_flowchart(graph, output_format='svg', output_dir='/tmp')
            self.assertIsNotNone(svg)
            self.assertIn('<svg', svg)
        except RuntimeError as e:
            if 'system binaries' in str(e).lower() or 'dot' in str(e).lower():
                self.skipTest(f'Graphviz system binaries not installed: {e}')
            raise

    def test_all_node_types_rendered(self):
        if not self.graphviz_available:
            self.skipTest('graphviz package not installed')
        graph = self._simple_graph()
        try:
            svg, _ = render_flowchart(graph, output_format='svg', output_dir='/tmp')
            if svg:
                # Check all node IDs appear in the SVG
                for node in graph['nodes']:
                    self.assertIn(node['id'], svg)
        except RuntimeError:
            self.skipTest('Graphviz system binaries not installed')


class TestEndToEndCodeToFlowchart(unittest.TestCase):
    """Integration test: Python code → graph → SVG."""

    def test_if_else_pipeline(self):
        code = 'x = int(input("Enter: "))\nif x > 0:\n    print("Pos")\nelse:\n    print("Neg")\n'
        result = parse_python_code(code)
        self.assertTrue(result['valid'])
        graph = result['graph']
        # Decision node present
        decisions = [n for n in graph['nodes'] if n['type'] == 'decision']
        self.assertGreaterEqual(len(decisions), 1)
        # YES and NO edges present
        labels = [e['label'] for e in graph['edges']]
        self.assertIn('YES', labels)
        self.assertIn('NO', labels)

    def test_while_loop_pipeline(self):
        code = 'n = 1\nwhile n <= 5:\n    n += 1\n'
        result = parse_python_code(code)
        self.assertTrue(result['valid'])
        graph = result['graph']
        decisions = [n for n in graph['nodes'] if n['type'] == 'decision']
        self.assertGreaterEqual(len(decisions), 1)


if __name__ == '__main__':
    print('=' * 60)
    print('AI Bidirectional Flowchart – Test Suite')
    print('=' * 60)
    loader = unittest.TestLoader()
    suite  = loader.loadTestsFromModule(sys.modules[__name__])
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    sys.exit(0 if result.wasSuccessful() else 1)
