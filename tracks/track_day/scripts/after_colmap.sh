# Runs everything after colmap_run.sh: align (car-only, metric) -> register phone frames -> train -> export.
set -e
source ~/miniconda3/etc/profile.d/conda.sh; conda activate splat
export CUDA_HOME=/usr/local/cuda-12.8; export PATH="$HOME/.local/bin:$CUDA_HOME/bin:$PATH"
S=/mnt/c/Users/YOUR_NAME/track_day_splat_model/scripts; T=~/splat/track_day; U=~/splat/track_day_phone_ud
until grep -q COLMAP_DONE $T/colmap_run.log; do pgrep -f "colmap_match_map.sh|colmap_run.sh|colmap_map_fast.sh" >/dev/null || { sleep 30; grep -q COLMAP_DONE $T/colmap_run.log || { echo "colmap stopped without COLMAP_DONE"; exit 1; }; }; sleep 60; done
M=$(for m in $T/colmap/sparse/*/; do echo "$(colmap model_analyzer --path $m 2>&1 | grep -oP 'Registered images: \K\d+') $m"; done | sort -n | tail -1 | cut -d' ' -f2)
echo "== largest car model: $M"; date
python -I $S/align.py $T ~/splat/data/track_day/all $M
cp $T/transforms.json $T/transforms_car.json
echo "== add phone frames"; date
cp $U/images/*.jpg $T/images/; cp $U/masks/*.png $T/masks/; cp $U/masks_colmap/*.png $T/masks_colmap/; cp $U/phone_pinhole.json $T/
T=$T CAR=$M bash $S/register_phone.sh
python -I $S/add_phone_frames.py $T $T/colmap_ext/sparse
echo "== train"; date
T=$T EXP=track_day bash $S/train_track.sh
echo "== finish"; date
T=$T EXP=track_day bash $S/finish.sh
cp $T/transforms_car.json $T/phone_pinhole.json /mnt/c/Users/YOUR_NAME/track_day_splat_model/
echo PIPELINE_DONE; date
