# Register the undistorted phone frames into the aligned car-only COLMAP model (car intrinsics and world frame kept).
set -e
export PATH="$HOME/.local/bin:$PATH"
T=${T:-~/splat/track_day}; CAR=${CAR:-$T/colmap/sparse/0}; cd $T
PY=~/miniconda3/envs/splat/bin/python
mkdir -p colmap_ext/sparse
cp colmap/database.db colmap_ext/database.db
for f in $(ls images | grep -E '^p[0-9]_' | cut -c1-2 | sort -u); do
  ls images | grep "^${f}_" > colmap_ext/list_$f.txt
  PP=$($PY -c "import json;d=json.load(open('phone_pinhole.json'))['$f'];print(f\"{d['fl_x']},{d['fl_y']},{d['cx']},{d['cy']}\")")
  echo "camera $f PINHOLE $PP ($(wc -l < colmap_ext/list_$f.txt) images)"
  colmap feature_extractor --database_path colmap_ext/database.db --image_path images --image_list_path colmap_ext/list_$f.txt \
    --ImageReader.mask_path masks_colmap --ImageReader.camera_model PINHOLE --ImageReader.single_camera 1 \
    --ImageReader.camera_params "$PP" --SiftExtraction.use_gpu 1 --SiftExtraction.max_num_features 4096 > colmap_ext/feat_$f.log 2>&1
done
cat colmap_ext/list_p*.txt > colmap_ext/new_images.txt
date; echo "== retrieval pairs: each phone frame vs all frames (loop_pairs.py), GPU matching"
~/miniconda3/envs/splat/bin/python -I /mnt/c/Users/YOUR_NAME/track_day_splat_model/scripts/loop_pairs.py images colmap_ext/phone_pairs.txt --query p --k 25 --min-gap 3
colmap matches_importer --database_path colmap_ext/database.db --match_list_path colmap_ext/phone_pairs.txt --match_type pairs \
  --SiftMatching.use_gpu 1 > colmap_ext/pairs.log 2>&1
date; echo "== sequential matching (adds phone-phone neighbours; car pairs already exist and are skipped)"
colmap sequential_matcher --database_path colmap_ext/database.db --SiftMatching.use_gpu 1 --SequentialMatching.overlap 10 > colmap_ext/seq.log 2>&1
date; echo "== register"
colmap image_registrator --database_path colmap_ext/database.db --input_path $CAR --output_path colmap_ext/sparse \
  --Mapper.ba_refine_focal_length 0 --Mapper.ba_refine_principal_point 0 --Mapper.ba_refine_extra_params 0 > colmap_ext/reg.log 2>&1
colmap model_analyzer --path colmap_ext/sparse 2>&1 | grep -E 'Registered images|Points|Mean reprojection'
echo REGISTER_DONE
