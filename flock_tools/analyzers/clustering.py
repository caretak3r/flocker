import math
from typing import Optional

from .. import db as db_mod

EARTH_RADIUS_M = 6_371_000


def haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (math.sin(dlat / 2) ** 2 +
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) *
         math.sin(dlon / 2) ** 2)
    return 2 * EARTH_RADIUS_M * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def dbscan_cluster(points: list[dict], eps_m: float = 50, min_pts: int = 2) -> dict:
    clusters = {}
    visited = set()
    assigned = set()
    cluster_id = 0

    for i, p in enumerate(points):
        if i in visited:
            continue
        visited.add(i)

        neighbors = [j for j, q in enumerate(points)
                     if j != i and haversine(p["lat"], p["lon"], q["lat"], q["lon"]) < eps_m]

        if len(neighbors) < min_pts - 1:
            continue

        member_indexes = [i]
        assigned.add(i)
        seed = set(neighbors)

        while seed:
            j = seed.pop()
            if j not in visited:
                visited.add(j)
                q = points[j]
                q_neighbors = [k for k, r in enumerate(points)
                               if k != j and haversine(
                                   q["lat"], q["lon"], r["lat"], r["lon"]
                               ) < eps_m]

                if len(q_neighbors) >= min_pts - 1:
                    seed.update(q_neighbors)

            if j not in assigned:
                assigned.add(j)
                member_indexes.append(j)

        members = [points[index] for index in member_indexes]

        lat_center = sum(m["lat"] for m in members) / len(members)
        lon_center = sum(m["lon"] for m in members) / len(members)
        radius = max(haversine(m["lat"], m["lon"], lat_center, lon_center) for m in members)

        clusters[cluster_id] = {
            "center": (lat_center, lon_center),
            "count": len(members),
            "radius_m": radius,
            "members": members,
            "device_types": list(set(m.get("device_type", "?") for m in members)),
        }
        cluster_id += 1

    return clusters


def get_deployment_clusters(eps_m: float = 50,
                            min_pts: int = 2,
                            source: Optional[str] = None) -> dict:
    cameras = db_mod.get_cameras(source=source, limit=50_000)
    points = [c for c in cameras if c.get("lat") and c.get("lon")]
    return dbscan_cluster(points, eps_m=eps_m, min_pts=min_pts)


def cluster_summary(eps_m: float = 50, min_pts: int = 2,
                    source: Optional[str] = None) -> str:
    clusters = get_deployment_clusters(eps_m, min_pts, source)
    cameras = db_mod.get_cameras(source=source, limit=50_000)

    clustered = sum(c["count"] for c in clusters.values())
    total = len([c for c in cameras if c.get("lat") and c.get("lon")])
    unclustered = total - clustered

    lines = []
    lines.append(f"Cameras with coords: {total}")
    lines.append(f"Clustered:            {clustered} ({clustered / max(total, 1) * 100:.0f}%)")
    lines.append(f"Unclustered:          {unclustered}")
    lines.append(f"Clusters:             {len(clusters)}")
    lines.append("")

    if clusters:
        lines.append("Largest clusters:")
        sorted_c = sorted(clusters.items(), key=lambda x: x[1]["count"], reverse=True)
        for cid, c in sorted_c[:20]:
            lat, lon = c["center"]
            line = (f"  #{cid}: {c['count']} cams @ ({lat:.4f}, {lon:.4f})  "
                    f"r={c['radius_m']:.0f}m  {set(c['device_types'])}")
            if c["count"] > 3 and c["radius_m"] < 200:
                line += "  <-- likely HOA/complex"
            lines.append(line)

    return "\n".join(lines)
