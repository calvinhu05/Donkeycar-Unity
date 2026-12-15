# Faster mapping for track_day: full-frame mapping hit ~16-min global BAs at 1.2k images. Map every 2nd car frame with
# GPU bundle adjustment and sparser global BA, then register the other half into that model.
set -e
export PATH="$HOME/.local/bin:$PATH"
T=${T:-~/splat/track_day}; cd $T
ls images | grep -E '^r[0-9]_' | awk 'NR%2==1' > colmap/map_half.txt
rm -rf colmap/sparse colmap/snap; mkdir -p colmap/sparse colmap/snap colmap/full
date; echo "== mapper on $(wc -l < colmap/map_half.txt) frames (GPU BA)"
colmap mapper --database_path colmap/database.db --image_path images --output_path colmap/sparse --image_list_path colmap/map_half.txt \
  --Mapper.ba_refine_focal_length 0 --Mapper.ba_refine_principal_point 0 --Mapper.ba_refine_extra_params 0 \
  --Mapper.init_min_tri_angle 4 --Mapper.init_max_forward_motion 1.0 --Mapper.init_min_num_inliers 80 \
  --Mapper.tri_min_angle 1.0 --Mapper.num_threads -1 --Mapper.ba_use_gpu 1 \
  --Mapper.ba_global_images_ratio 1.3 --Mapper.ba_global_points_ratio 1.3 --Mapper.ba_global_max_num_iterations 25 \
  --Mapper.ba_global_max_refinements 2 --Mapper.snapshot_path colmap/snap --Mapper.snapshot_images_freq 400 > colmap/mapper.log 2>&1
for m in colmap/sparse/*/; do echo "$m"; colmap model_analyzer --path $m 2>&1 | grep -E 'Registered images|Points|Mean reprojection'; done
M=$(for m in colmap/sparse/*/; do echo "$(colmap model_analyzer --path $m 2>&1 | grep -oP 'Registered images: \K\d+') $m"; done | sort -n | tail -1 | cut -d' ' -f2)
date; echo "== register the other half into $M"
colmap image_registrator --database_path colmap/database.db --input_path $M --output_path colmap/full \
  --Mapper.ba_refine_focal_length 0 --Mapper.ba_refine_principal_point 0 --Mapper.ba_refine_extra_params 0 > colmap/register_rest.log 2>&1
rm -rf colmap/sparse/*; mv colmap/full colmap/sparse/0
echo "colmap/sparse/0/"; colmap model_analyzer --path colmap/sparse/0 2>&1 | grep -E 'Registered images|Points|Mean reprojection|Mean track'
date; echo COLMAP_DONE
