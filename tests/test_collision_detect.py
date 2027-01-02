import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import collisionDetect as cd

LON, LAT = 10.5358, 52.2754
M_LAT = 180 / (math.pi * 6371000)  # degrees of latitude per meter
M_LON = M_LAT / math.cos(math.radians(LAT))


def point(t, east_m, north_m, vehicle):
    return (float(t), LON + east_m * M_LON, LAT + north_m * M_LAT, vehicle)


def test_projection_matches_haversine():
    lon = np.array([LON, LON + 150 * M_LON])
    lat = np.array([LAT, LAT + 80 * M_LAT])
    xy = cd.project_to_meters(lon, lat)
    expected = cd.haversine(lon[0], lat[0], lon[1], lat[1])
    assert abs(np.linalg.norm(xy[0] - xy[1]) - expected) < 0.01


def test_threshold_is_in_meters_in_both_directions():
    points = [
        point(0, 0, 0, "a"), point(0, 2.9, 0, "b"),    # 2.9 m east: event
        point(10, 0, 0, "c"), point(10, 0, 2.9, "d"),  # 2.9 m north: event
        point(20, 0, 0, "e"), point(20, 3.1, 0, "f"),  # 3.1 m: no event
    ]
    events = cd.deduplicate_collisions(
        cd.detect_collisions_optimized(points, distance_threshold=3.0))
    assert {frozenset((a["id"], b["id"])) for a, b, _ in events} == {
        frozenset("ab"), frozenset("cd")}


def test_kd_tree_discards_distant_pairs(monkeypatch):
    """Regression: the radius was in meters but the tree in degrees, so nothing was filtered."""
    candidates = []

    class SpyTree(cd.cKDTree):
        def query_pairs(self, r, **kwargs):
            pairs = super().query_pairs(r, **kwargs)
            candidates.extend(pairs)
            return pairs

    monkeypatch.setattr(cd, "cKDTree", SpyTree)
    points = [point(0, 20 * i, 0, f"v{i}") for i in range(10)]
    assert cd.detect_collisions_optimized(points, distance_threshold=3.0) == []
    assert candidates == []


def test_same_place_at_another_time_is_not_an_event():
    points = [point(0, 0, 0, "a"), point(5, 0, 0, "b")]
    assert cd.detect_collisions_optimized(points, distance_threshold=3.0) == []
