# Phone-only COLMAP model on all undistorted, tone-matched phone frames (intrinsics fixed). Only ~50 phone frames
# registered into the car model (1.6 m vs 0.27 m viewpoints), so the phone model is snapped in by sim3 instead.
set -e
export PATH="$HOME/.local/bin:$PATH"
U=${U:-~/splat/track_day_phone_ud}; cd $U
PY=~/miniconda3/envs/splat/bin/python
PP=$($PY -c "import json;d=json.load(open('phone_pinhole.json'))['p1'];print(f\"{d['fl_x']},{d['fl_y']},{d['cx']},{d['cy']}\")")
rm -rf colmap; mkdir -p colmap/sparse
date; echo "== phone features (PINHOLE $PP)"
colmap feature_extractor --database_path colmap/database.db --image_path images --ImageReader.mask_path masks_colmap \
  --ImageReader.camera_model PINHOLE --ImageReader.single_camera 1 --ImageReader.camera_params "$PP" \
  --SiftExtraction.use_gpu 1 --SiftExtraction.max_num_features 4096 > colmap/feat.log 2>&1
colmap sequential_matcher --database_path colmap/database.db --SiftMatching.use_gpu 1 --SequentialMatching.overlap 12 > colmap/seq.log 2>&1
$PY -I /mnt/c/Users/YOUR_NAME/track_day_splat_model/scripts/loop_pairs.py images colmap/loop_pairs.txt --k 15 --min-gap 20
colmap matches_importer --database_path colmap/database.db --match_list_path colmap/loop_pairs.txt --match_type pairs --SiftMatching.use_gpu 1 > colmap/pairs.log 2>&1
date; echo "== phone mapper"
colmap mapper --database_path colmap/database.db --image_path images --output_path colmap/sparse \
  --Mapper.ba_refine_focal_length 0 --Mapper.ba_refine_principal_point 0 --Mapper.ba_refine_extra_params 0 --Mapper.num_threads -1 > colmap/mapper.log 2>&1
for m in colmap/sparse/*/; do echo "$m"; colmap model_analyzer --path $m 2>&1 | grep -E 'Registered images|Mean reprojection'; done
date; echo PHONE_MODEL_DONE
