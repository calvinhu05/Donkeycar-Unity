# Matching + mapping for track_day after features exist. The GPU sequential_matcher with built-in loop detection
# aborted (SIGABRT) twice right after its 40-min indexing, so loop closures come from a separate vocab_tree_matcher.
set -e
export PATH="$HOME/.local/bin:$PATH"
T=${T:-~/splat/track_day}; cd $T
if [ "$FRESH" = 1 ]; then
  # two databases went "malformed" at ~7.7 GB with 8192 features/image; 4096 keeps it near 4 GB
  P=$(~/miniconda3/envs/splat/bin/python -c "import json;d=json.load(open('pinhole.json'));print(f\"{d['fl_x']},{d['fl_y']},{d['cx']},{d['cy']}\")")
  date; echo "== features into a fresh database (PINHOLE $P)"
  mv -f colmap/database.db colmap/database.corrupt.db; rm -f colmap/database.db-shm colmap/database.db-wal
  colmap feature_extractor --database_path colmap/database.db --image_path images --image_list_path <(ls images | grep -E '^r[0-9]_') \
    --ImageReader.mask_path masks_colmap --ImageReader.camera_model PINHOLE --ImageReader.single_camera 1 \
    --ImageReader.camera_params "$P" --SiftExtraction.use_gpu 1 --SiftExtraction.max_num_features 4096 > colmap/feat.log 2>&1
  tail -n 1 colmap/feat.log
fi
date; echo "== sequential matching (gpu, no loop detection)"
colmap sequential_matcher --database_path colmap/database.db --SiftMatching.use_gpu 1 \
  --SequentialMatching.overlap 15 --SequentialMatching.quadratic_overlap 1 > colmap/match_seq.log 2>&1
tail -n 1 colmap/match_seq.log
date; echo "== retrieval pairs (loop closures) + GPU matching of them"
# vocab_tree_matcher / sequential loop_detection kept aborting with "database disk image is malformed"
# (the db itself passed quick_check), so loop-closure pairs come from loop_pairs.py instead.
~/miniconda3/envs/splat/bin/python -I /mnt/c/Users/YOUR_NAME/track_day_splat_model/scripts/loop_pairs.py images colmap/loop_pairs.txt --k 15 --min-gap 30
colmap matches_importer --database_path colmap/database.db --match_list_path colmap/loop_pairs.txt --match_type pairs \
  --SiftMatching.use_gpu 1 > colmap/match_loop.log 2>&1
tail -n 1 colmap/match_loop.log
date; echo "== mapper (intrinsics fixed)"
colmap mapper --database_path colmap/database.db --image_path images --output_path colmap/sparse \
  --Mapper.ba_refine_focal_length 0 --Mapper.ba_refine_principal_point 0 --Mapper.ba_refine_extra_params 0 \
  --Mapper.init_min_tri_angle 4 --Mapper.init_max_forward_motion 1.0 --Mapper.init_min_num_inliers 80 \
  --Mapper.tri_min_angle 1.0 --Mapper.num_threads -1 > colmap/mapper.log 2>&1
date; echo "== models"
for m in colmap/sparse/*/; do echo "$m"; colmap model_analyzer --path $m 2>&1 | grep -E 'Registered images|Points|Mean reprojection|Mean track'; done
echo COLMAP_DONE
