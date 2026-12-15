# Track day: Gaussian splat of the new taped track (daytime courtyard)

Built 2026-12-13/14. The new yellow-centerline tape layout in the same courtyard as the night tracks.
The night track of the same courtyard is in `../dataset1_night/`.

## Sources
- Car (OAK-D Pro W, RGB socket 0, 1280x800): `~/robocar/mycar_prow/splat_runs/run_20261213_095234` (1,910 frames) and
  `run_20261213_100231` (18,780 frames) on the Nano's SD card. The sharpest frame in every window of 6 was kept,
  giving 3,449 frames (r1_/r2_ prefixes) with depth.
- Phone: `Downloads\IMG_5991.mov`, `IMG_5992.mov` (1280x720). The sharpest frame in every window of 4 was kept,
  giving 673 frames (p1_/p2_). The phone camera was self-calibrated (f = 581.5 px, HFOV ~95 deg, about no distortion).
  The frames were then tone-matched to the OAK with a per-channel gain, because the phone floor was ~1.7x brighter
  and colder.

## Files
| File | What |
|---|---|
| `track_splat_metric.ply` | The splat (SH degree 3), standard 3DGS PLY. **Units are meters.** Not in git: download `track_day_splat_metric.ply` from the release. |
| `world_frame.json` | 1.694 m per COLMAP unit (depth rel.MAD 8.5%), camera height 0.275 m. |
| `camera_pinhole.json` / `phone_pinhole.json` | Undistorted pinhole intrinsics: car 1280x800, fx 476.9; phone 1280x720, fx 583.2. |
| `transforms_full.json` | All 4,122 poses: 3,449 car + 673 phone. Per-frame intrinsics, world frame, OpenGL c2w. |
| `transforms.json` | The 2,398 frames used for training: every 2nd car frame and all phone frames. |
| `transforms_car.json` | Car frames only. Used for the Unity centerline. |
| `eval.json` | Held-out frames (every 10th): PSNR 24.0, SSIM 0.68, LPIPS 0.38. |
| `render_check_real_vs_splat.jpg` | Real (left) vs PLY render (right) at held-out car poses. |
| `centerline_check.png` | Car path (10 clean laps, 44 m) and the Unity centerline. |

World frame: **+z up, floor z = 0, meters**. The driven path spans 19.5 x 5.3 m and is planar to 3.3 cm rms.

## Viewing
In Ubuntu: `conda activate splat && python /mnt/c/Users/<you>/track_day_splat_model/scripts/view_ply.py /mnt/c/Users/<you>/track_day_splat_model/track_splat_metric.ply /mnt/c/Users/<you>/track_day_splat_model/transforms_car.json`
then open http://localhost:8080.

## Known limits
- The near ground is smoother than the real thing. The asphalt grain is lost, but the white lines and most yellow
  dashes are there. Daytime lighting from that morning is baked in.
- The phone frames were placed by a sim3 fit (4.8 cm median, 0.4 deg) on the 50 phone frames that also registered
  with the car frames. ICP on the sparse points agreed to within 2 cm.

## Pipeline (WSL, `conda activate splat`; scripts in `scripts/`)
1. Car keyframes: a Nano-side selection script and a tar stream into `~/splat/data/track_day`, merged into `all/` with r1_/r2_ names.
2. `undistort.py ~/splat/data/track_day/all ~/splat/track_day`, then `masks.py ~/splat/track_day`.
3. `FRESH=1 colmap_match_map.sh`: features (4096/img), GPU sequential matching, `loop_pairs.py` retrieval pairs with `matches_importer`.
   (COLMAP's vocab_tree_matcher / loop_detection aborted with "database disk image is malformed" here.)
4. `colmap_map_fast.sh`: maps every 2nd car frame (full-set global BA got too slow), then registers the rest.
5. `align.py` (metric scale from depth, floor plane) gives `transforms_car.json`.
6. Phone: `phone_frames.py`, `phone_calib.sh`, `phone_undistort.py`, `masks.py`, `tonematch.py`, `register_phone.sh`
   (50 frames registered), `phone_model.sh` (phone-only model, all 673), `merge_phone_sim3.py`, `icp_phone.py`.
7. `subset_for_training.py` (all 4,122 frames OOM'd ns-train in WSL's 15 GB), `train_finish.sh` (train + `finish.sh`).
