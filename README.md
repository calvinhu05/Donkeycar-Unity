# Donkeycar-Unity: real tracks as Gaussian splats in the DonkeyCar simulator

Real-world tracks, recorded with the robocar's own camera (plus phone video), turned into metric Gaussian splats and
built into a drivable DonkeyCar simulator (sdsandbox, Unity 6). DonkeyCar can drive, record and run models in it
exactly as in the stock sim.

| Track (menu button) | When | Source | Lap | Held-out quality |
|---|---|---|---|---|
| `track_day` | 2026-12-13, daytime, yellow-centerline tape | 2 car runs (3,449 keyframes) + 2 phone videos (673 frames) | 44 m | PSNR 24.0, SSIM 0.68, LPIPS 0.38 |
| `dataset1` | 2026-12-07, night | ROS 2 bag, 15 min of laps (2,529 frames) + phone video (307 frames, tone-matched) | 43 m | PSNR 25.1, SSIM 0.73, LPIPS 0.36 |

![day track: real (left) vs splat (right)](tracks/track_day/render_check_real_vs_splat.jpg)

## Download

The splats and the game builds are too big for git. They are in the
[**tracks-2026-12-14 release**](https://github.com/calvinhu05/Donkeycar-Unity/releases/tag/tracks-2026-12-14):

| File | What |
|---|---|
| `DonkeycarSim_SplatTracks_Windows.zip` | The simulator for Windows (`donkey_sim.exe`). |
| `DonkeycarSim_SplatTracks_Mac.zip` | The same simulator for macOS (`DonkeycarSim_SplatTracks.app`, Intel + Apple silicon). |
| `track_day_splat_metric.ply` | Day splat (meters, +z up). Only needed to rebuild the game or view the splat. |
| `dataset1_splat_metric.ply` | Night splat (meters, +z up). |

The builds also contain `track2`, an older night track of the same courtyard.

## Play

**Windows:** unzip and run `donkey_sim.exe` (Windows 10/11, a DirectX 12 GPU). Click **track_day** (day) or **dataset1** (night).

**macOS:** unzip and, because the app is not signed by an Apple developer, run once in Terminal in that folder:
```
xattr -cr DonkeycarSim_SplatTracks.app                     # remove the "downloaded" quarantine flag
chmod +x DonkeycarSim_SplatTracks.app/Contents/MacOS/*     # make sure the program is marked runnable
```
If macOS still says the app "is damaged", also run `codesign --force --deep -s - DonkeycarSim_SplatTracks.app`.
Any Apple silicon Mac should be fine (16 GB memory recommended). The Mac build was made on Windows and has not been
tested on a Mac yet.

## Drive with DonkeyCar

1. Copy `unity/splat_track_kit/donkey/donkey_track2.py` into your `mycar/` folder.
2. Append `unity/splat_track_kit/donkey/myconfig_sim_additions.py` to `mycar/myconfig.py`.
3. In `myconfig.py` set:
   ```python
   DONKEY_SIM_PATH = r"C:\path\to\DonkeycarSim_SplatTracks\donkey_sim.exe"   # Mac: .../DonkeycarSim_SplatTracks.app/Contents/MacOS/donkey_sim
   SIM_TRACK = "track_day"                                                 # or "dataset1"
   ```
4. `python manage.py drive`, then open http://localhost:8887.

To check a build quickly: start the sim, load a track, then run
`python unity/splat_track_kit/tools/sim_lap_test.py track_day`. It drives one lap on the centerline and saves camera frames.

The sim camera matches the real car: 160x120, 0.27 m above the floor, pitched about 2.5 deg down. In Unity everything
is scaled 8x (sdsandbox convention: 8 units = 1 m).

## Make your own track

[**docs/HOW_TO_MAKE_A_UNITY_GAME_FROM_A_SPLAT.md**](docs/HOW_TO_MAKE_A_UNITY_GAME_FROM_A_SPLAT.md) is the full how-to,
from recording to game build: recording tips, keyframes, COLMAP poses and metric scale, splat training, track files,
the Unity project setup, scene creation, the alignment check, Windows/macOS builds and testing.

## Repo layout

```
docs/HOW_TO_MAKE_A_UNITY_GAME_FROM_A_SPLAT.md   the how-to
tracks/track_day/       day splat: poses, world frame, eval, render checks, README, every pipeline script
tracks/dataset1_night/  night splat: poses, world frame, eval, render checks, README, pipeline scripts
unity/sdsim_changes/    everything added or changed in the sdsandbox Unity project (copy over a fresh sdsandbox `sdsim`)
unity/splat_track_kit/  track-file generator, lap test, DonkeyCar config, the original GUIDE.md
tools/splat-setup.sh    WSL2 setup for nerfstudio / gsplat / COLMAP 3.11
```

## Credits

- [sdsandbox](https://github.com/tawnkramer/sdsandbox) (DonkeyCar simulator, MIT).
- [UnityGaussianSplatting](https://github.com/aras-p/UnityGaussianSplatting) by Aras Pranckevičius (MIT), included as a local package.
- [nerfstudio](https://github.com/nerfstudio-project/nerfstudio) / [gsplat](https://github.com/nerfstudio-project/gsplat) and [COLMAP](https://colmap.github.io/).
