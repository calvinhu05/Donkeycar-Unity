set -e
S=/mnt/c/Users/YOUR_NAME/track_day_splat_model/scripts; T=~/splat/track_day
rm -rf ~/splat/outputs/track_day
date; echo "== train"
T=$T EXP=track_day bash $S/train_track.sh
echo "== finish"; date
T=$T EXP=track_day bash $S/finish.sh
cp $T/transforms_car.json $T/phone_pinhole.json /mnt/c/Users/YOUR_NAME/track_day_splat_model/
echo PIPELINE_DONE; date
