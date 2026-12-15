# How to make a Unity driving game from a Gaussian splat

This is the full pipeline used for the tracks in this repo. It turns a camera recording of a track into a
metric Gaussian splat, then into a drivable scene in the DonkeyCar simulator (sdsandbox, Unity 6), and finally into a
Windows (or macOS) game build that DonkeyCar can drive and record in.

```
 car camera (OAK-D) and/or phone video
        |  1. pick sharp keyframes
        v
 undistorted frames + person masks
        |  2. COLMAP: camera poses
        v
 metric world frame (depth scale, floor z = 0)      <- 3. align
        |  4. nerfstudio splatfacto training
        v
 track_splat_metric.ply  (meters, +z up)
        |  5. make_unity_track_files.py  (centerline, start pose, capture poses)
        v
 Unity: sdsandbox project + splat plugin + SplatTrackBuilder
        |  6. create scene -> 7. check alignment -> 8. build
        v
 donkey_sim.exe  ->  9. drive / record with DonkeyCar
```

Paths below are the ones used on the original PC (`C:\Users\<you>\...`, WSL home `~`). Change them to match yours.
Every script named here is in this repo under `tracks/<track>/scripts/` (the day track has the most complete set),
`unity/splat_track_kit/` or `tools/`.

---

## 0. Prerequisites

| What | Version used | Notes |
|---|---|---|
| Windows 11 + NVIDIA GPU | RTX 5070 Ti (16 GB) | Training needs about 10-14 GB of VRAM for ~2,500 frames. |
| WSL2 Ubuntu | 26.04 | 15 GB RAM given to WSL (the default is half of the host's 31 GB). |
| nerfstudio + gsplat | nerfstudio 1.1.5, gsplat 1.5.3, torch 2.11 cu128 | In a conda env `splat`. Setup script: `tools/splat-setup.sh` (run it inside Ubuntu). |
| COLMAP | **3.11** (conda-forge, own env) | nerfstudio 1.1.5 needs the 3.x flags. Do not use 3.12+. |
| Unity | **6000.6.12f1** + Unity Hub | Personal license. The Hub must be running for headless (`-batchmode`) builds. |
| sdsandbox | `tawnkramer/sdsandbox` master | The DonkeyCar simulator source (`sdsim` Unity project). |
| Splat plugin | aras-p **UnityGaussianSplatting v2.0.0** | Installed as a local package `Packages/org.nesnausk.gaussian-splatting` (included in `unity/`). |
| DonkeyCar | 5.x + gym-donkeycar | For driving and recording in the sim. |

---

## 1. Record the track

**Car camera (best):** drive several slow laps with the car's own camera. On the robocar, the OAK-D Pro W recorder
(`oak_prow.py` in `~/robocar/mycar_prow/`) writes `splat_runs/run_YYYYMMDD_HHMMSS/` with:
`images/frame_NNNNN.jpg` (1280x800), `depth/frame_NNNNN.png` (16-bit mm, aligned to RGB), `frames.csv` (time,
sharpness, exposure) and `calibration.json` (factory calibration). Depth is what gives the splat **real-world scale**.

Tips:
- Drive 5-10 laps, and use different lanes if the track has them. The splat is only sharp near where the camera went.
- In the current day and night splats, 3 laps were driven on the yellow line and 2 laps on each lane and then the same thing in the opposite direction.
- Drive slowly with steady light. Daytime gives far better results than night (night ISO noise blurs the floor).
- A ROS 2 bag also works (see `tracks/dataset1_night/scripts/extract_frames.py`).

**Phone video (optional, helps the floor):** walk the track holding the phone at chest height and pointed at the
floor. The high, downward view sharpens the lane tape that the low car camera sees at grazing angles.

## 2. Pick keyframes, undistort, mask people

```bash
# car: sharpest frame per window of 6 frames (30 fps -> ~5 fps), done on the Nano to cut the transfer size
python3 select_kf.py > kf_list.txt   # see the day-track README; then stream with tar over ssh
# undistort (OAK factory calibration -> pinhole 1280x800) and person masks (Mask R-CNN)
python undistort.py ~/splat/data/<track>/all ~/splat/<track>
python masks.py ~/splat/<track>
```
- With two car runs, give the frames prefixes (`r1_`, `r2_`, ...) so the names stay unique, and do the same for their depth files.
- Phone: `phone_frames.py OUT 4 p1=video1.mov p2=video2.mov` (sharpest of every 4 frames), `phone_calib.sh` (self-calibrates the
  phone lens with a SIMPLE_RADIAL model), `phone_undistort.py`, `masks.py`, then `tonematch.py`. The tone match is a
  per-channel gain that makes the phone frames look like the car camera. Without it the phone's brighter, colder
  floor gets baked into the splat.

## 3. Camera poses (COLMAP) and the metric world frame

```bash
FRESH=1 bash colmap_match_map.sh   # features (4096/img), GPU sequential matching, retrieval loop-closure pairs
bash colmap_map_fast.sh            # map every 2nd frame, then register the rest
python align.py ~/splat/<track> ~/splat/data/<track>/all ~/splat/<track>/colmap/sparse/0
```
`align.py` takes the scale from the depth maps (meters per COLMAP unit), fits the floor plane from the camera path,
and writes `transforms.json` (nerfstudio format) in a world frame with **+z up, floor at z = 0, in meters**.
Sanity checks it prints: the camera height should match the real mount (about 0.27 m on the robocar), the path should
be planar to a few cm, and the depth rel.MAD should be under 10%.

Phone frames: `register_phone.sh` (only about 50 register directly, because the viewpoints are too different), then
`phone_model.sh` (phone-only model), `merge_phone_sim3.py` (fits a sim3 on the common frames to snap the phone model
into the world frame), `icp_phone.py` (refines it), and finally `subset_for_training.py`.

Lessons learned:
- COLMAP 3.11's `vocab_tree_matcher` and `sequential_matcher --loop_detection` aborted with "database disk image is
  malformed" on this setup. `loop_pairs.py` (CNN retrieval) + `colmap matches_importer` does the same job reliably.
- Global bundle adjustment gets very slow beyond about 1,500 dense frames. Map half the frames and register the rest
  (`colmap_map_fast.sh`).
- If COLMAP splits the model, use the largest `sparse/N` (`model_analyzer`), not always `sparse/0`.

## 4. Train the splat

```bash
bash train_track.sh   # splatfacto, 30k steps, about 12-25 min; keeps the world frame (orientation/center: none)
bash finish.sh        # export, convert to meters (to_metric.py), ns-eval, render check, copy deliverables
```
- WSL's 15 GB RAM holds the cached images for about 2,500 full-resolution frames. Beyond that, ns-train is OOM-killed
  (exit 137). Train on a subset (every 2nd car frame), and keep `ns_train_nopin.py` and the uint8 image cache.
- Check `render_check_real_vs_splat.jpg`: real frames on the left, splat renders on the right, at held-out poses.
- Result: `track_splat_metric.ply`, a standard 3DGS PLY in meters.

## 5. Track files for Unity

```bash
python unity/splat_track_kit/tools/make_unity_track_files.py transforms_car.json OUT_DIR --name <track>
```
It finds clean laps in the car path, averages them into a centerline, and writes:
- `<track>_path.txt`: the centerline for sdsandbox's PathManager (drives the CTE and the lap test);
- `<track>_poses.txt`: every capture pose (for the alignment check camera);
- `<track>_info.json`: the start pose, the size of the invisible floor collider, and the camera height/pitch/FOV.

**Scale:** sdsandbox builds its car 8x life-size (8 Unity units = 1 m), so all track files and the splat are scaled
by 8. Telemetry `pos_*` is divided by 8 again.

## 6. Set up the Unity project (once)

1. Download sdsandbox and open `sdsim` in Unity 6000.6.12f1. Then copy this repo's `unity/sdsim_changes/` over
   the project (same folder layout). This adds:
   - `Packages/org.nesnausk.gaussian-splatting/` (the splat plugin) and `Packages/manifest.json`;
   - `Assets/SplatTrack/` (`Editor/SplatTrackBuilder.cs`: the **Tools > Splat Track** menu and the headless entry point, plus `SplatPoseCheck.cs`);
   - the Unity 6 fixes for `CarSpawner.cs`, `RaceCameras.cs` and `PostProcessingFactory.cs`;
   - the scenes `track_day` and `dataset1`, plus `track2` (an older night track; its scene is the template the builder
     copies, its splat is not published here), the `menu` scene with their buttons, and the track files in
     `Assets/Resources/Track/`.
2. Player settings: **Direct3D12** first in the Windows graphics APIs, and anti-aliasing **off** at every quality
   level (the splat plugin needs both).
3. Put the splat in `Assets/StreamingAssets/<name>.ply` (for this repo's tracks: download `track_day_splat_metric.ply`
   and `dataset1_splat_metric.ply` from the release). The plugin loads it by file name at runtime.

## 7. Create the scene

**In the editor:** Tools > Splat Track > *Create &lt;track&gt; scene (copy of track2)*. It copies `track2.unity` (the
sdsandbox ScenePrefab is already unpacked there, with its meshes hidden), then:
- adds `SplatTrack/Splat` (GaussianSplatRenderer -> your .ply, rotated from +z-up to Unity's +y-up, scaled 8x);
- adds `SplatTrack/GroundCollider` (splats have no physics) and `SplatTrack/CarStart`;
- points PathManager at `<track>_path` and CarSpawner at CarStart;
- adds the scene to Build Settings and a button to the menu scene.

For a new track, add a menu item and a batch method next to `CreateTrackDay()` / `BatchTrackDay()` in
`SplatTrackBuilder.cs`, with your track name and .ply name.

**Very first track only** (when there is no template scene yet): create the scene, drag in `Assets/Scenes/ScenePrefab`,
unpack it completely, run **Tools > Splat Track > Build track objects in open scene**, and turn off the prefab's
visible `world` meshes. This is `GUIDE.md` steps 2-4.

## 8. Check the alignment

Add a camera with the **Splat Pose Check** component and step through **Frame** (0, 500, 1200...). You should see the
real place from the car's capture viewpoints, and the red centerline should sit on the track in the Scene view. If the
view is mirrored or upside down, use **Tools > Splat Track > Use alternate splat orientation**. With this plugin
version the default orientation was right for every track.

## 9. Build the game

**Editor:** File > Build Profiles > Windows > Build, into a new folder.

**Headless:** keep Unity Hub running (it provides the license token; without it the build fails with "No valid Unity
Editor license", exit 198):
```
"C:\Program Files\Unity\Hub\Editor\6000.6.12f1\Editor\Unity.exe" -batchmode -quit ^
  -projectPath C:\...\sdsandbox\sdsim -executeMethod SplatTrackBuilder.BatchTrackDay ^
  -buildOut C:\...\MySim\donkey_sim.exe -logFile build.log
```
Look for `BUILD Succeeded` in the log. The build copies every `.ply` in StreamingAssets, so it is large (~1 GB here).

**macOS build (from Windows):** add the **Mac Build Support (Mono)** module to the editor in Unity Hub, then run the
same command with `-executeMethod SplatTrackBuilder.BatchMac -buildOut C:\...\MySim_Mac\DonkeycarSim_SplatTracks.app`.
It builds the existing scenes as a universal app (Intel + Apple silicon, Metal) and switches the project back to
Windows afterwards. The app is not signed by an Apple developer, so on the Mac run once, in Terminal:
```
xattr -cr DonkeycarSim_SplatTracks.app                     # remove the "downloaded" quarantine flag
chmod +x DonkeycarSim_SplatTracks.app/Contents/MacOS/*     # only needed if the zip tool dropped the permission
codesign --force --deep -s - DonkeycarSim_SplatTracks.app  # only if macOS still says the app is damaged
```

## 10. Test and drive

- Start `donkey_sim.exe`, then click the track's button. Or connect to port 9091 and send
  `{"msg_type":"load_scene","scene_name":"<track>"}`.
- Automatic lap test: `python unity/splat_track_kit/tools/sim_lap_test.py <track>` follows the centerline for a lap
  and saves camera frames (`lap_NN.jpg`).
- DonkeyCar: copy `donkey_track2.py` into `mycar/`, append `myconfig_sim_additions.py` to `myconfig.py`, and set
  `DONKEY_SIM_PATH` to the exe and `SIM_TRACK` to the track name. Then `python manage.py drive` and open
  http://localhost:8887. The camera settings in `GYM_CONF` match the real car (0.27 m high, pitched about 2.5 deg
  down, vertical FOV 80). With a large splat, raise `start_delay` (the sim loads the .ply at startup).

## Limits

- The splat is only accurate near where the camera went. Off the recorded lines, the floor smears.
- Lighting is frozen to the recording, so record day and night separately (this repo has both).
- Fine asphalt texture is lost; lane tape mostly survives. Mix real data into training, and use blur/noise augmentation.
