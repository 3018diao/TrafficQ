# TrafficQ

Finds driving patterns and near-collisions in vehicle trajectories recorded at a road
intersection, and lets a multimodal LLM write a report on each result.

Built by a team of two to three people at a hackathon.

![Vehicle trajectories at one intersection, coloured by cluster](docs/clusters.png)

## What it does

| Step | Method | Script |
|---|---|---|
| Group vehicles that drive the same way | DTW distance between trajectories, then DBSCAN | `parse_vehicle_trajectories.py` |
| Find near-collisions | Time bins, KD-tree search, Haversine check | `collisionDetect.py` |
| Describe each vehicle's motion | Speed, acceleration, stops and turns | `vehicleAnsys.py` |
| Animate near-collisions on a map | Matplotlib and OpenStreetMap tiles | `vehicle_trajectory_video.py` |
| Write reports from images and videos | Qwen-VL (`qwen-vl-max`) | `llm_png_anlyze.py`, `llm_video_analyze.py` |

On one recording with 450 vehicles and 142,235 positions, the detector reports 10 events in
which two tracks come within 3 m of each other. See the
[detection result](docs/example_collision_report.json) and an
[LLM report](docs/example_llm_report.md) on one of them.

## How near-collision detection works

1. Positions are sorted into time bins of 0.1 s. Each bin is searched together with its two
   neighbours, so events at a bin edge are not lost.
2. Longitude and latitude are projected to local metres, and a KD-tree returns the pairs within
   the search radius.
3. Each pair must belong to different vehicles, be at most 0.1 s apart, and be closer than 3 m
   by the Haversine formula.
4. Hits of the same two vehicles within 0.5 s are merged, keeping the closest one.

## How clustering works

Comparing every pair of trajectories with DTW is slow, so trajectories are downsampled and the
distances are computed in parallel with `fastdtw`. They go into DBSCAN, which needs no preset
number of clusters and leaves unusual trajectories unclustered. Pairs whose centres lie more than
600 m apart are skipped; this only helps on areas larger than a single intersection.

## Run it

```bash
pip install -r requirements.txt
```

The recordings are not included. The scripts expect JSON in this shape:

```json
{"data": {"entities": {"edges": [{"node": {
  "id": "vehicle-1",
  "class": {"name": "car", "color": "72deee"},
  "trajectory": [
    {"time": "2023-09-24T00:00:00.016482+00:00", "coordinateLongLat": [10.5364, 52.2757]}
  ]
}}]}}}
```

With such a file saved as `data.json`:

```bash
python sort_trajectory.py data.json                 # writes data_sorted.json
python parse_vehicle_trajectories.py data_sorted.json
python collisionDetect.py data_sorted.json          # writes collision_report.json
python vehicleAnsys.py data_sorted.json
python vehicle_trajectory_video.py collision_report.json data_sorted.json --output square_videos
```

The LLM reports need an Alibaba Cloud Model Studio key:

```bash
export DASHSCOPE_API_KEY=...
python llm_video_analyze.py    # reads square_videos/
python llm_png_anlyze.py       # reads single_vehicle_clusters/
```

`getData.py` downloads trajectories from the GraphQL API used at the hackathon. It reads
`TRAFFIC_API_URL`, `TRAFFIC_API_USER` and `TRAFFIC_API_PASSWORD` from the environment.

Run the tests with `python -m pytest tests`.

## Limitations

- Each vehicle is a single point, so distances are between points, not between vehicle bodies.
  Two tracks less than 1 m apart may also be one vehicle that was tracked twice.
- Severity depends on distance only. Speed and direction are not used.
- The LLM reports have not been checked against ground truth.
