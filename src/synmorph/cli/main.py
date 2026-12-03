# SPDX-License-Identifier: AGPL-3.0-or-later
"""Command line interface.

The CLI is the same code path as the GUI (ARCH-0005); it is not a wrapper around a
separate implementation.
"""

from __future__ import annotations

import argparse
import json
import sys

from synmorph import __version__
from synmorph.stages.ingest import ingest


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="meshhelper",
        description="Hybrid 3D reconstruction from structured-light scans and photography.",
    )
    parser.add_argument("--version", action="version", version=f"meshhelper {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    inspect_cmd = sub.add_parser("inspect", help="summarise a PLY file without writing anything")
    inspect_cmd.add_argument("path")
    inspect_cmd.add_argument(
        "--max-points",
        type=int,
        default=500_000,
        help="sample at most this many vertices (default: 500000)",
    )

    ingest_cmd = sub.add_parser("ingest", help="read a PLY file and store it as an artifact")
    ingest_cmd.add_argument("path")
    ingest_cmd.add_argument("--store", required=True, help="artifact store directory")
    ingest_cmd.add_argument(
        "--max-points",
        type=int,
        default=None,
        help="sample at most this many vertices (default: all)",
    )

    surface_cmd = sub.add_parser(
        "surface", help="reconstruct a surface from a scan and export it"
    )
    surface_cmd.add_argument("path")
    surface_cmd.add_argument("--out", required=True, help="output mesh path (.stl, .ply, .obj)")
    surface_cmd.add_argument("--depth", type=int, default=9, help="Poisson octree depth")
    surface_cmd.add_argument(
        "--max-points",
        type=int,
        default=300_000,
        help="sample at most this many vertices (default: 300000)",
    )
    surface_cmd.add_argument(
        "--density-quantile",
        type=float,
        default=0.02,
        help="trim the lowest-density vertices, which Poisson inferred rather than measured",
    )
    surface_cmd.add_argument(
        "--deep-checks", action="store_true", help="also run the slow self-intersection test"
    )
    surface_cmd.add_argument(
        "--fill-holes",
        type=float,
        default=None,
        metavar="PERIMETER",
        help="close boundary loops up to this perimeter (model units); default: report only",
    )
    surface_cmd.add_argument("--store", default=None, help="optional artifact store directory")

    return parser


def main(argv: list | None = None) -> int:
    args = _build_parser().parse_args(argv)

    try:
        if args.command == "inspect":
            from synmorph.io.ply import read_cloud
            from synmorph.stages.qa import summarise

            cloud = read_cloud(args.path, max_points=args.max_points)
            summary = summarise(cloud)
            summary["source"] = str(args.path)
        elif args.command == "ingest":
            summary = ingest(args.path, args.store, max_points=args.max_points)
        elif args.command == "surface":
            from synmorph.core.artifacts import ArtifactStore, sha256_file
            from synmorph.io.ply import read_cloud
            from synmorph.stages.export import export_mesh
            from synmorph.stages.repair import repair
            from synmorph.stages.surface import measure, reconstruct

            cloud = read_cloud(args.path, max_points=args.max_points)
            mesh, stats = reconstruct(
                cloud,
                depth=args.depth,
                density_quantile=args.density_quantile,
                deep_checks=args.deep_checks,
            )
            mesh, repair_report = repair(mesh, max_perimeter=args.fill_holes)
            written = export_mesh(mesh, args.out)
            summary = {
                "source": str(args.path),
                "points_used": cloud.points,
                "stride": cloud.stride,
                "output": str(written),
                "output_sha256": sha256_file(written),
                "output_bytes": written.stat().st_size,
                "parameters": {
                    "depth": args.depth,
                    "density_quantile": args.density_quantile,
                    "max_points": args.max_points,
                },
                "mesh": stats,
                "repair": repair_report,
            }
            if repair_report.get("filled_faces"):
                summary["mesh_after_repair"] = measure(mesh)
            if written.suffix.lower() == ".stl":
                from synmorph.stages.export import verify_export

                summary["export_check"] = verify_export(written)
            if args.store:
                store = ArtifactStore(args.store)
                digest = store.put_file(written)
                summary["artifact"] = {
                    "kind": "mesh",
                    "schema": "mesh.v1",
                    "version": "1.0",
                    "sha256": digest,
                    "path": str(store.object_path(digest)),
                    "producer": "stages.surface",
                }
                summary["manifest"] = str(
                    store.write_manifest("surface", {"stage": "surface", "measurements": summary})
                )
        else:  # pragma: no cover - argparse enforces the set
            return 2
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2

    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
