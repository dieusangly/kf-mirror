import io
import json
import math
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch
from scripts.knowledge_engineering.build_semantic_clusters import main
from knowledge_foundry.semantic_clusters import similarity_matrix, cluster_members, refine_clusters


class SemanticClustersTests(unittest.TestCase):
    def test_saved_groups_compute_only_required_pairs_with_identical_values(self):
        vectors = {'A': [1., .2, .3], 'B': [.8, .1, .4], 'C': [0., 1., 0.], 'D': [0., 0., 1.]}
        full = similarity_matrix(vectors)
        with patch('knowledge_foundry.semantic_clusters.math.fsum', wraps=math.fsum) as products:
            saved = similarity_matrix(vectors, groups=[['B', 'A'], ['C'], ['D']])
        self.assertEqual(saved, {('A', 'B'): full[('A', 'B')]})
        self.assertEqual(products.call_count, 1)

    def test_grouped_scores_still_validate_singletons_and_unused_vectors(self):
        for invalid in ([0., 0.], [float('nan'), 0.], [True, 0.], [1., 0., 0.]):
            with self.subTest(vector=invalid), self.assertRaises(ValueError):
                similarity_matrix({'A': [1., 0.], 'B': invalid}, groups=[['A'], ['B']])

    def test_dog_d_cross_document_vectors_cluster_while_cat_stays_separate(self):
        vectors = {'dog-D-doc-A': [1, 0, 0], 'dog-D-doc-B': [.99, .05, 0], 'cat-doc-A': [0, 0, 1]}
        scores = similarity_matrix(vectors)
        expected = [['cat-doc-A'], ['dog-D-doc-A', 'dog-D-doc-B']]
        self.assertEqual(cluster_members(vectors, scores, .8), expected)
        self.assertEqual(cluster_members(reversed(vectors), scores, .8), expected)

    def test_all_members_constraint_prevents_similarity_chaining(self):
        scores = similarity_matrix({'A': [1, 0], 'B': [.8, .6], 'C': [.28, .96]})
        self.assertEqual(cluster_members(['C', 'B', 'A'], scores, .75), [['A', 'B'], ['C']])

    def test_size_partition_makes_progress_when_threshold_does_not(self):
        ids = ['A', 'B', 'C', 'D', 'E']
        scores = similarity_matrix({key: [1, 0] for key in ids})
        events = []
        groups, splits = refine_clusters([ids], scores, .8, lambda members: len(members) <= 2,
                                        on_progress=events.append)
        self.assertEqual(groups, [['A', 'B'], ['C', 'D'], ['E']])
        self.assertEqual(len(splits), 1)
        self.assertEqual([e['state'] for e in events],
                         ['checking_semantic_clusters_fit_claim_generation'] * 2 +
                         ['splitting_oversized_semantic_clusters'] * 2)
        self.assertEqual(events[0]['completed'], 0)
        self.assertEqual(events[1]['completed'], 1)
        self.assertEqual(events[2]['status'], 'started')
        self.assertEqual(events[3]['status'], 'complete')
        self.assertEqual(events[3]['resulting_clusters'], len(groups))
        self.assertEqual(splits[0]['reason'], 'claim_generation_input_budget_exceeded')
        self.assertEqual(sorted(x for group in groups for x in group), ids)

    def test_oversized_singleton_terminates_with_diagnostic(self):
        scores = similarity_matrix({'A': [1, 0]})
        with self.assertRaisesRegex(ValueError, 'oversized structural chunk: A'):
            refine_clusters([['A']], scores, .8, lambda _: False)


class StructuralChunksAndSemanticClustersCliTests(unittest.TestCase):
    def test_cli_passes_explicit_inputs_and_reports_failure(self):
        report = {'status': 'complete', 'structural_chunks': 3, 'semantic_clusters': 2}
        out = io.StringIO()
        with patch('scripts.knowledge_engineering.build_semantic_clusters.prepare_claim_context', return_value=report) as prepare, redirect_stdout(out):
            self.assertEqual(main(['--chunked-dir', 'chunks', '--output-dir', 'fresh', '--cache-dir', 'cache']), 0)
        self.assertEqual(json.loads(out.getvalue()), report)
        self.assertEqual(str(prepare.call_args.args[0]), 'chunks')
        self.assertEqual(prepare.call_args.kwargs['workers'], 4)
        stderr = io.StringIO()
        with patch('scripts.knowledge_engineering.build_semantic_clusters.prepare_claim_context', side_effect=ValueError('oversized structural chunk')), \
                redirect_stderr(stderr), self.assertRaises(SystemExit) as error:
            main(['--chunked-dir', 'chunks', '--output-dir', 'fresh'])
        self.assertEqual(error.exception.code, 2)
        self.assertIn('structural chunks and semantic clusters build failed: oversized structural chunk', stderr.getvalue())
        self.assertNotIn('claim context preparation', stderr.getvalue())

    def test_cli_forwards_workers_and_rejects_invalid_count_before_loading(self):
        with patch('scripts.knowledge_engineering.build_semantic_clusters.prepare_claim_context', return_value={}) as prepare, redirect_stdout(io.StringIO()):
            main(['--chunked-dir', 'chunks', '--output-dir', 'fresh', '--workers', '8'])
        self.assertEqual(prepare.call_args.kwargs['workers'], 8)
        stderr = io.StringIO()
        with redirect_stderr(stderr), self.assertRaises(SystemExit) as error:
            main(['--chunked-dir', 'missing', '--output-dir', 'fresh', '--workers', '0'])
        self.assertEqual(error.exception.code, 2)
        self.assertIn('workers must be a positive integer', stderr.getvalue())
