# Estimate the phone video's intrinsics from a phone-only COLMAP model on every 3rd phone frame
# (one SIMPLE_RADIAL camera shared by both videos; OPENCV with free distortion made BA fail to converge).
set -e
export PATH="$HOME/.local/bin:$PATH"
P=${P:-~/splat/data/track_day_phone}; cd $P
mkdir -p p1 p2; mv -f p1_*.jpg p1/ 2>/dev/null || true; mv -f p2_*.jpg p2/ 2>/dev/null || true
rm -rf calib; mkdir -p calib/sparse
(cd $P; ls p1/*.jpg p2/*.jpg | awk 'NR%3==1') > calib/list.txt
colmap feature_extractor --database_path calib/db.db --image_path . --image_list_path calib/list.txt --ImageReader.camera_model SIMPLE_RADIAL \
  --ImageReader.single_camera 1 --SiftExtraction.use_gpu 1 --SiftExtraction.max_num_features 8192 > calib/feat.log 2>&1
colmap sequential_matcher --database_path calib/db.db --SiftMatching.use_gpu 1 --SequentialMatching.overlap 8 \
  --SequentialMatching.loop_detection 1 --SequentialMatching.vocab_tree_path ~/.local/share/nerfstudio/vocab_tree.fbow > calib/match.log 2>&1
colmap mapper --database_path calib/db.db --image_path . --output_path calib/sparse --Mapper.num_threads 8 > calib/mapper.log 2>&1
for m in calib/sparse/*/; do echo $m; colmap model_analyzer --path $m 2>&1 | grep -E 'Cameras|Registered images|Mean reprojection'; colmap model_converter --input_path $m --output_path $m --output_type TXT; grep -v '^#' $m/cameras.txt; done
