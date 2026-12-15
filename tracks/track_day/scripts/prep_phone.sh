set -e
source ~/miniconda3/etc/profile.d/conda.sh; conda activate splat
S=/mnt/c/Users/YOUR_NAME/track_day_splat_model/scripts; P=~/splat/data/track_day_phone; U=~/splat/track_day_phone_ud
rm -rf $U
python -I $S/phone_undistort.py $P $P/calib/sparse/0 $U
python -I $S/masks.py $U
echo PHONE_PREP_DONE
