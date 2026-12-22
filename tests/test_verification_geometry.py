"""Regression checks for typed geometry claims and finite arithmetic."""

import unittest

from static.check_verification import evaluate


class VerificationGeometry(unittest.TestCase):
    def test_boolean_grid_claim_is_not_a_numeric_match(self):
        fixture = {
            "dimension_order": "row-column",
            "shape": [2, 2],
            "gathered": [0, 3],
            "values": [1, 0],
            "reported_grid": [[1.0, None], [None, 0]],
        }
        workflow = "geometry-cf-gathered-grid-index"
        self.assertEqual(evaluate(workflow, fixture),
                         {"status": "match", "grid": [[1, None], [None, 0]]})
        fixture["reported_grid"] = [[True, None], [None, False]]
        self.assertEqual(evaluate(workflow, fixture), {"status": "hold"})
        fixture["reported_grid"] = [[1, None], [None, "0"]]
        self.assertEqual(evaluate(workflow, fixture), {"status": "hold"})

    def test_boolean_tile_indexes_and_packed_values_are_invalid(self):
        tiles = {
            "form": "regular-tile-matrix",
            "matrix_shape": [2, 2],
            "limits": [0, 1, 0, 1],
            "requested_indices": [[1, 0]],
            "reported_available": [[True, False]],
        }
        self.assertEqual(evaluate("geometry-tile-matrix-limit-membership", tiles), {"status": "hold"})
        packed = {
            "raw": [1, 0], "fill": -1, "valid_range": [0, 1],
            "scale": 1, "offset": 0, "reported_values": [True, False],
        }
        self.assertEqual(evaluate("geometry-cf-packed-validity", packed), {"status": "hold"})

    def test_temperature_keeps_declared_decimal_precision(self):
        fixture = {
            "from_unit": "degC", "to_unit": "K", "units_metadata": "temperature: difference",
            "value": 2.555, "reported_K": 2.555,
        }
        workflow = "geometry-cf-temperature-difference"
        self.assertEqual(evaluate(workflow, fixture), {"status": "match", "kelvin": 2.555})
        self.assertEqual(evaluate(workflow, {**fixture, "reported_K": 2.56}),
                         {"status": "review", "kelvin": 2.555})
        absolute = {**fixture, "units_metadata": "temperature: on_scale", "reported_K": 275.705}
        self.assertEqual(evaluate(workflow, absolute), {"status": "match", "kelvin": 275.705})

    def test_nominal_tile_resolution_preserves_positive_small_values(self):
        fixture = {
            "reference_pixel_mm": 0.28, "scale_denominator": 1e-12,
            "metres_per_unit": 1, "reported_units_per_cell": 2.8e-16,
        }
        workflow = "geometry-tile-nominal-resolution"
        self.assertEqual(evaluate(workflow, fixture), {"status": "match", "units_per_cell": 2.8e-16})
        self.assertEqual(evaluate(workflow, {**fixture, "reported_units_per_cell": 0}),
                         {"status": "review", "units_per_cell": 2.8e-16})
        ratio = {**fixture, "scale_denominator": 1e-320, "metres_per_unit": 1e-320,
                 "reported_units_per_cell": 0.00028}
        self.assertEqual(evaluate(workflow, ratio), {"status": "match", "units_per_cell": 0.00028})
        underflow = {**fixture, "scale_denominator": 5e-324, "metres_per_unit": 1e308}
        self.assertEqual(evaluate(workflow, underflow), {"status": "hold"})

    def test_nonfinite_input_and_derived_geometry_hold(self):
        cases = {
            "geometry-raster-affine-cell-area": {
                "crs_unit": "metre", "raster_type": "PixelIsArea",
                "matrix": [1e308, 0, 0, 2], "reported_area_m2": 1,
            },
            "geometry-geojson-ring-winding": {
                "simple_closed_verified": True,
                "rings": [[[0, 0], [1e308, 0], [1e308, 1e308], [0, 1e308], [0, 0]]],
            },
            "geometry-cf-packed-validity": {
                "raw": [1e308], "fill": -1, "valid_range": [0, 1e308],
                "scale": 2, "offset": 0, "reported_values": [1],
            },
            "geometry-affine-heldout-residual": {
                "controls": "independent", "unit": "metre", "predicted": [[1e154, 0], [1e154, 0]],
                "certified": [[0, 0], [0, 0]], "rms_limit": 1e154,
            },
            "geometry-cf-cell-method-order": {
                "layout": "time-rows-area-columns-equal-weights",
                "cell_methods": "time-mean-then-area-max",
                "values": [[-1e308, 2], [-1e308, 2]], "reported_value": 2,
            },
            "geometry-cf-interpolation-discontinuity": {
                "mapping": "cf-linear-with-declared-adjacent-break", "tie_indexes": [0, 2],
                "tie_values": [-1e308, 1e308], "target_index": 1, "reported_value": 0,
            },
            "geometry-tile-nominal-resolution": {
                "reference_pixel_mm": 0.28, "scale_denominator": 1e308,
                "metres_per_unit": 1e-10, "reported_units_per_cell": 0,
            },
            "geometry-cf-gathered-grid-index": {
                "dimension_order": "row-column", "shape": [1, 1], "gathered": [0],
                "values": [1], "reported_grid": [[float("inf")]],
            },
        }
        for workflow, fixture in cases.items():
            with self.subTest(workflow=workflow):
                self.assertEqual(evaluate(workflow, fixture), {"status": "hold"})


if __name__ == "__main__":
    unittest.main()
