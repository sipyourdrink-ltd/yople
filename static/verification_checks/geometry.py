"""Offline fixture checks for fictional environmental map representations."""

import math
from fractions import Fraction

from .core import is_json_value, json_equal


class Underspecified(ValueError):
    """The small fixture contract cannot establish a decision."""


def guarded(function):
    def check(inputs):
        try:
            require(type(inputs) is dict and is_json_value(inputs))
            result = function(inputs)
            require(is_json_value(result))
            return result
        except (Underspecified, ArithmeticError, TypeError, KeyError, ValueError, IndexError):
            return {"status": "hold"}

    return check


def require(condition):
    if not condition:
        raise Underspecified


def numeric(value):
    require(type(value) in (int, float) and math.isfinite(value))
    return value


def integer(value):
    require(type(value) is int)
    return value


def vector(values, length=None):
    require(isinstance(values, list))
    require(length is None or len(values) == length)
    return [numeric(value) for value in values]


def nullable_number(value):
    return None if value is None else numeric(value)


def compared(actual, claimed, **evidence):
    return {"status": "match" if json_equal(actual, claimed) else "review", **evidence}


@guarded
def envelope(inputs):
    require(inputs["scope"] == "fictional-nonwrapping-2d")
    points = [vector(point, 2) for point in inputs["points"]]
    require(points and max(p[0] for p in points) - min(p[0] for p in points) < 180)
    require(all(-180 <= x <= 180 and -90 <= y <= 90 for x, y in points))
    box = vector(inputs["reported_bbox"], 4)
    expected = [min(p[0] for p in points), min(p[1] for p in points),
                max(p[0] for p in points), max(p[1] for p in points)]
    # The fixture contract requires a tight enclosure of all points.
    return compared(expected, box, tight_bbox=expected)


@guarded
def winding(inputs):
    require(inputs["simple_closed_verified"] is True)
    rings = inputs["rings"]
    require(isinstance(rings, list) and rings)
    directions = []
    for ring in rings:
        points = [vector(p, 2) for p in ring]
        require(len(points) >= 4 and points[0] == points[-1])
        signed_double_area = numeric(sum(a[0]*b[1]-b[0]*a[1] for a, b in zip(points, points[1:])))
        require(signed_double_area != 0)
        directions.append("ccw" if signed_double_area > 0 else "cw")
    wrong = [i for i, direction in enumerate(directions)
             if direction != ("ccw" if i == 0 else "cw")]
    return compared(wrong, [], reversed_ring_indices=wrong)


@guarded
def decimal_uncertainty(inputs):
    require(inputs["source"] == "independent-fractional-error-bound")
    numeric(inputs["decimal_places"])
    error = numeric(inputs["bound_units"])
    claimed = numeric(inputs["claimed_bound_units"])
    require(error >= 0 and claimed >= 0)
    return {"status": "match" if claimed >= error else "review", "minimum_bound_units": error}


@guarded
def point_area_domain(inputs):
    width, height = [integer(v) for v in inputs["dimensions"]]
    require(width > 0 and height > 0)
    typ = inputs["raster_type"]
    require(typ in ("PixelIsArea", "PixelIsPoint"))
    if typ == "PixelIsPoint":
        expected = [0, 0, width-1, height-1]
    else:
        expected = [0, 0, width, height]
    return compared(expected, vector(inputs["reported_domain"], 4), raster_domain=expected)


@guarded
def affine_cell_area(inputs):
    require(inputs["crs_unit"] == "metre" and inputs["raster_type"] == "PixelIsArea")
    a, b, c, d = vector(inputs["matrix"], 4)
    area = numeric(abs(a*d - b*c))
    require(area > 0)
    require(numeric(inputs["reported_area_m2"]) >= 0)
    return compared(area, inputs["reported_area_m2"], cell_area_m2=area)


@guarded
def transform_tags(inputs):
    tags = inputs["present_tags"]
    require(isinstance(tags, list) and all(isinstance(tag, str) for tag in tags))
    require(inputs["geometry"] in ("sheared", "axis_aligned"))
    matrix = "ModelTransformationTag" in tags
    scale = "ModelPixelScaleTag" in tags
    tiepoint = "ModelTiepointTag" in tags
    if matrix and scale:
        problem = "matrix_and_scale"
    elif inputs["geometry"] == "sheared" and not matrix:
        problem = "matrix_required_for_affine_encoding"
    elif not matrix and not (scale and tiepoint):
        problem = "incomplete_affine_encoding"
    else:
        problem = None
    return compared(problem, None, conflict=problem)


@guarded
def holdout_residual(inputs):
    require(inputs["controls"] == "independent" and inputs["unit"] == "metre")
    predicted = inputs["predicted"]
    certified = inputs["certified"]
    require(isinstance(predicted, list) and isinstance(certified, list))
    require(len(predicted) == len(certified) and len(predicted) > 0)
    squares = []
    for first, second in zip(predicted, certified):
        px, py = vector(first, 2)
        cx, cy = vector(second, 2)
        squares.append(numeric((px-cx)**2+(py-cy)**2))
    threshold = numeric(inputs["rms_limit"])
    require(threshold >= 0)
    rms_squared = numeric(sum(squares)/len(squares))
    threshold_squared = numeric(threshold**2)
    return {"status": "match" if rms_squared <= threshold_squared else "review",
            "rms_squared_m2": rms_squared, "count": len(squares)}


@guarded
def packed_validity(inputs):
    raw = vector(inputs["raw"])
    fill = numeric(inputs["fill"])
    lo, hi = vector(inputs["valid_range"], 2)
    scale = numeric(inputs["scale"])
    offset = numeric(inputs["offset"])
    require(lo <= hi and not lo <= fill <= hi)
    claimed = inputs["reported_values"]
    require(isinstance(claimed, list) and len(claimed) == len(raw))
    claimed = [nullable_number(value) for value in claimed]
    values = [None if value == fill or not lo <= value <= hi else numeric(value*scale + offset)
              for value in raw]
    return compared(values, claimed, unpacked_values=values)


@guarded
def actual_range(inputs):
    # Decoded valid values are a different input artifact from the range attribute.
    require(inputs["state"] == "fully_decoded")
    raw = inputs["decoded"]
    require(isinstance(raw, list))
    values = [numeric(value) for value in raw if value is not None]
    actual = [min(values), max(values)] if values else None
    claimed = inputs["reported_actual_range"]
    require(claimed is None or len(vector(claimed, 2)) == 2)
    return compared(actual, claimed, actual_range=actual)


@guarded
def flag_meaning(inputs):
    reading = integer(inputs["raw_flag"])
    flags = inputs["definitions"]
    require(reading >= 0 and isinstance(flags, list) and len(flags) > 0)
    result = []
    for flag in flags:
        mask = integer(flag["mask"])
        value = integer(flag["value"])
        meaning = flag["meaning"]
        require(mask > 0 and value >= 0 and (value & mask) == value and isinstance(meaning, str))
        if reading & mask == value:
            result.append(meaning)
    claimed = inputs["reported_meanings"]
    require(isinstance(claimed, list) and all(isinstance(v, str) for v in claimed))
    return compared(sorted(result), sorted(claimed), meanings=result)


@guarded
def cell_method_order(inputs):
    require(inputs["layout"] == "time-rows-area-columns-equal-weights")
    rows = [vector(row) for row in inputs["values"]]
    require(rows and rows[0] and all(len(row) == len(rows[0]) for row in rows))
    method = inputs["cell_methods"]
    require(method in ("area-max-then-time-mean", "time-mean-then-area-max"))
    if method == "area-max-then-time-mean":
        actual = sum(max(row) for row in rows)/len(rows)
    else:
        actual = max(numeric(sum(column)/len(column)) for column in zip(*rows))
    return compared(numeric(actual), numeric(inputs["reported_value"]), value=actual)


@guarded
def gathered_grid(inputs):
    require(inputs["dimension_order"] == "row-column")
    rows, columns = [integer(v) for v in inputs["shape"]]
    require(0 < rows <= 64 and 0 < columns <= 64)
    indexes = [integer(i) for i in inputs["gathered"]]
    values = vector(inputs["values"])
    require(len(indexes) == len(values) and len(indexes) == len(set(indexes)))
    require(all(0 <= i < rows*columns for i in indexes))
    grid = [[None for _ in range(columns)] for _ in range(rows)]
    for index, value in zip(indexes, values):
        row, column = divmod(index, columns)
        grid[row][column] = value
    claimed = inputs["reported_grid"]
    require(isinstance(claimed, list) and len(claimed) == rows
            and all(isinstance(row, list) and len(row) == columns for row in claimed))
    claimed = [[nullable_number(value) for value in row] for row in claimed]
    return compared(grid, claimed, grid=grid)


@guarded
def temperature_difference(inputs):
    mode = inputs["units_metadata"]
    require(mode in ("temperature: difference", "temperature: on_scale"))
    require(inputs["from_unit"] == "degC" and inputs["to_unit"] == "K")
    source = numeric(inputs["value"])
    # Differences preserve the supplied value. On-scale conversion adds the exact
    # decimal constant and converts to a finite JSON number once, without rounding
    # to a fixed number of decimal places.
    if mode == "temperature: difference":
        actual = source
    else:
        actual = numeric(float(Fraction(str(source)) + Fraction("273.15")))
    return compared(actual, numeric(inputs["reported_K"]), kelvin=actual)


@guarded
def mesh_indices(inputs):
    start = integer(inputs["start_index"])
    fill = integer(inputs["fill"])
    nodes = integer(inputs["node_count"])
    raw = [integer(value) for value in inputs["face"]]
    require(start in (0, 1) and nodes > 0 and not start <= fill < start+nodes)
    actual = []
    for value in raw:
        if value == fill:
            continue
        require(0 <= value-start < nodes)
        actual.append(value-start)
    require(len(actual) >= 3 and len(actual) == len(set(actual)))
    require(raw[:len(actual)] == [value+start for value in actual])
    claimed = [integer(i) for i in inputs["reported_zero_based_nodes"]]
    return compared(actual, claimed, zero_based_nodes=actual)


@guarded
def mesh_value_domain(inputs):
    location = inputs["value_location"]
    require(location in ("face", "edge", "node"))
    names = inputs["dimension_names"]
    require(isinstance(names, dict) and all(location_type in names for location_type in
                                           ("node", "edge", "face")))
    names = [names[loc] for loc in ("node", "edge", "face")]
    require(all(isinstance(v, str) for v in names) and len(set(names)) == 3)
    actual = inputs["dimension_names"][location]
    claimed = inputs["reported_spatial_dimension"]
    require(isinstance(claimed, str))
    return compared(actual, claimed, spatial_dimension=actual)


@guarded
def tile_limits(inputs):
    rows, columns = [integer(v) for v in inputs["matrix_shape"]]
    require(rows > 0 and columns > 0)
    first_row, last_row, first_col, last_col = [integer(v) for v in inputs["limits"]]
    require(0 <= first_row <= last_row < rows and 0 <= first_col <= last_col < columns)
    require(inputs["form"] == "regular-tile-matrix")
    def index_pair(pair):
        require(isinstance(pair, list) and len(pair) == 2)
        return [integer(value) for value in pair]

    allowed = []
    requested = inputs["requested_indices"]
    require(isinstance(requested, list))
    for query in requested:
        row, col = index_pair(query)
        if first_row <= row <= last_row and first_col <= col <= last_col:
            allowed.append(query)
    claimed = inputs["reported_available"]
    require(isinstance(claimed, list))
    claimed = [index_pair(pair) for pair in claimed]
    return compared(allowed, claimed, available=allowed)


@guarded
def tile_resolution(inputs):
    require(inputs["reference_pixel_mm"] == 0.28)
    denom = numeric(inputs["scale_denominator"])
    mpu = numeric(inputs["metres_per_unit"])
    require(denom > 0 and mpu > 0)
    # Compute the decimal ratio exactly, then convert once to a finite JSON
    # number. A positive resolution that underflows to zero is unrepresentable.
    actual = numeric(float(Fraction(str(denom)) * Fraction("0.00028") / Fraction(str(mpu))))
    require(actual > 0)
    return compared(actual, numeric(inputs["reported_units_per_cell"]), units_per_cell=actual)

@guarded
def bounds_dimensions(inputs):
    parent = inputs["coordinate_dims"]
    bounds = inputs["bounds_dims"]
    require(isinstance(parent, list) and isinstance(bounds, list))
    require(all(isinstance(v, str) for v in parent+bounds))
    vertices = inputs["vertices_dim"]
    require(isinstance(vertices, str) and vertices not in parent and len(set(parent)) == len(parent))
    expected = [*parent, vertices]
    return compared(expected, bounds, required_dims=expected)


@guarded
def interpolation_boundary(inputs):
    points = [integer(i) for i in inputs["tie_indexes"]]
    query = integer(inputs["target_index"])
    require(len(points) >= 2 and points == sorted(set(points)) and points[0] <= query <= points[-1])
    require(inputs["mapping"] == "cf-linear-with-declared-adjacent-break")
    values = vector(inputs["tie_values"])
    require(len(values) == len(points))
    if query in points:
        value = values[points.index(query)]
    else:
        for i, (left, right) in enumerate(zip(points, points[1:])):
            if left < query < right:
                require(right-left >= 2)
                value = values[i]+(values[i+1]-values[i])*(query-left)/(right-left)
                break
        else:
            raise Underspecified
    return compared(numeric(value), numeric(inputs["reported_value"]), value=value)


CHECKS = {
    "geometry-geojson-envelope-completeness": envelope,
    "geometry-geojson-ring-winding": winding,
    "geometry-coordinate-uncertainty-declaration": decimal_uncertainty,
    "geometry-geotiff-point-area-domain": point_area_domain,
    "geometry-raster-affine-cell-area": affine_cell_area,
    "geometry-geotiff-affine-tag-conflict": transform_tags,
    "geometry-affine-heldout-residual": holdout_residual,
    "geometry-cf-packed-validity": packed_validity,
    "geometry-cf-actual-range": actual_range,
    "geometry-cf-flag-mask-meaning": flag_meaning,
    "geometry-cf-cell-method-order": cell_method_order,
    "geometry-cf-gathered-grid-index": gathered_grid,
    "geometry-cf-temperature-difference": temperature_difference,
    "geometry-ugrid-connectivity-index": mesh_indices,
    "geometry-ugrid-value-domain": mesh_value_domain,
    "geometry-tile-matrix-limit-membership": tile_limits,
    "geometry-tile-nominal-resolution": tile_resolution,
    "geometry-cf-bounds-dimension-order": bounds_dimensions,
    "geometry-cf-interpolation-discontinuity": interpolation_boundary,
}
