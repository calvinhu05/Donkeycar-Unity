set -e
source ~/miniconda3/etc/profile.d/conda.sh; conda activate splat
S=/mnt/c/Users/YOUR_NAME/track_day_splat_model/scripts
python -I $S/undistort.py ~/splat/data/track_day/all ~/splat/track_day
python -I $S/masks.py ~/splat/track_day
echo PREP_DONE
