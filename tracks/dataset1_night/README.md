# dataset1 night track: Gaussian splat of the courtyard at night

This is the splat the game's **dataset1** scene loads (release asset `dataset1_splat_metric.ply`). It combines:

- **Car:** a ROS 2 MCAP bag recorded on the car on 2026-12-07: 15 min, 326 m of repeated laps. 2,529 keyframes come
  from `/oak/rgb/image_raw` (640x400). Depth is `/oak/stereo/image_raw` (16UC1 mm, aligned to RGB) and the
  calibration is `/oak/rgb/camera_info`. The sharpest frame every 12 cm or 5 deg was kept.
- **Phone:** a walk-through video of the track (2026-12-08). 307 of its 450 frames were registered into the car's
  COLMAP model, so they share its metric world frame.

The phone frames were ~2.3x brighter than the car's night frames (floor V 140 vs 62). Left as they were, the floor away
from the car's line came out phone-bright. They were tone-matched to the car camera first (per-channel CDF matching on
the lower half of the images). The day track's `scripts/tonematch.py` is the later, gain-only version of this step,
which keeps shadows better.

## Files
| File | What |
|---|---|
| `world_frame.json` | World frame: 1.648 m per COLMAP unit (depth rel.MAD 10.5%), camera height 0.255 m. |
| `camera_pinhole.json` | Car camera after undistortion: 640x400, fx=fy=238.17 (HFOV 107 deg). |
| `transforms.json` | The 2,836 training poses (2,529 car + 307 phone, `v5932_*`), world frame, OpenGL c2w, per-frame intrinsics. |
| `eval.json` | Held-out frames (every 10th): **PSNR 25.1, SSIM 0.73, LPIPS 0.36**. |
| `render_check_real_vs_splat.jpg` | Real photo (left) vs. PLY render (right) at held-out car poses. |
| `uturn_old_vs_combo.jpg` | The U-turn, car-only splat vs. this one: the phone frames clean up the floor off the car's line. |
| `contact_sheet.jpg` | 16 car keyframes across the run. |
| `scripts/` | The car-side pipeline (bag extraction, undistort, masks, COLMAP, align, train, export). |

World frame: **+z up, floor z = 0, meters**. The driven path spans 18.7 x 5.0 m and is planar to 2.3 cm rms. The
released .ply had floaters above the scene swept out (`_swept`).

## Rebuilding (WSL, `conda activate splat`)
1. `~/splat/bagenv/bin/python scripts/extract_frames.py TAR ~/splat/data/dataset1`: sharpest frame every 12 cm or
   5 deg, with depth (`bagenv` is a separate venv with mcap + rosbags). It reads the bag inside the tar directly.
2. `python scripts/undistort.py ~/splat/data/dataset1 ~/splat/dataset1`, then `python scripts/masks.py ~/splat/dataset1`.
3. `bash scripts/colmap_run.sh`: all 2,529 frames registered, 0.80 px. The mapper takes about 2 h.
4. `python scripts/align.py ~/splat/dataset1 ~/splat/data/dataset1 ~/splat/dataset1/colmap/sparse/0`
5. Phone frames: extract, undistort, tone-match, then register them into the model (see the day track's
   `phone_*.sh` / `register_phone.sh` and the how-to). Give each frame its own intrinsics in `transforms.json`:
   nerfstudio uses the top-level `fl_x`/`w`/`h` for every frame if they are present.
6. `bash scripts/train_track.sh` (about 20 min), then `bash scripts/finish.sh`. The scripts take env `T`/`EXP`/`W`.

## Notes
- The near ground still has brush-stroke streaks at night, because the camera sits 25 cm up and sees it at grazing
  angles and the night frames are noisy. The day track is sharper.
- The depth scale makes the path 17% longer than the car's `/odometry/filtered` (389 vs 326 m). The depth scale agrees
  with the camera mount height, so the car's wheel odometry probably under-reports distance by about 15%.
