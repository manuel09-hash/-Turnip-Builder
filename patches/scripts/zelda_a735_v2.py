#!/usr/bin/env python3
import sys

def patch_file(path, old, new, label):
    with open(path, "r") as f:
        s = f.read()
    if new in s:
        print(f"  {path}: {label} - already applied")
        return
    if old not in s:
        print(f"  ERROR: {path}: anchor absent for {label}", file=sys.stderr)
        sys.exit(1)
    with open(path, "w") as f:
        f.write(s.replace(old, new, 1))
    print(f"  {path}: {label} - OK")

old_ubwc = """   if (cmd->device->physical_device->info->props.ubwc_coherency_quirk &&
       (srcStage &
        (VK_PIPELINE_STAGE_2_VERTEX_SHADER_BIT |
         VK_PIPELINE_STAGE_2_TESSELLATION_CONTROL_SHADER_BIT |
         VK_PIPELINE_STAGE_2_TESSELLATION_EVALUATION_SHADER_BIT |
         VK_PIPELINE_STAGE_2_GEOMETRY_SHADER_BIT |
         VK_PIPELINE_STAGE_2_FRAGMENT_SHADER_BIT |
         VK_PIPELINE_STAGE_2_COMPUTE_SHADER_BIT |
         VK_PIPELINE_STAGE_2_ALL_GRAPHICS_BIT |
         VK_PIPELINE_STAGE_2_ALL_COMMANDS_BIT))) {
      cache->flush_bits |= TU_CMD_FLAG_CACHE_CLEAN;
      cache->pending_flush_bits &= ~TU_CMD_FLAG_CACHE_CLEAN;
   }"""

new_ubwc = """   static int fast_barrier = -1;
   if (fast_barrier < 0) {
      const char *e = getenv("TU_FAST_BARRIER");
      fast_barrier = e ? atoi(e) : 1;
   }
   if (fast_barrier < 2 &&
       cmd->device->physical_device->info->props.ubwc_coherency_quirk &&
       (fast_barrier == 0 ?
        (srcStage &
         (VK_PIPELINE_STAGE_2_VERTEX_SHADER_BIT |
          VK_PIPELINE_STAGE_2_TESSELLATION_CONTROL_SHADER_BIT |
          VK_PIPELINE_STAGE_2_TESSELLATION_EVALUATION_SHADER_BIT |
          VK_PIPELINE_STAGE_2_GEOMETRY_SHADER_BIT |
          VK_PIPELINE_STAGE_2_FRAGMENT_SHADER_BIT |
          VK_PIPELINE_STAGE_2_COMPUTE_SHADER_BIT |
          VK_PIPELINE_STAGE_2_ALL_GRAPHICS_BIT |
          VK_PIPELINE_STAGE_2_ALL_COMMANDS_BIT)) :
        ((srcStage & VK_PIPELINE_STAGE_2_COMPUTE_SHADER_BIT) &&
         (dst_flags & (TU_ACCESS_UCHE_READ | TU_ACCESS_UCHE_INCOHERENT_READ))))) {
      cache->flush_bits |= TU_CMD_FLAG_CACHE_CLEAN;
      cache->pending_flush_bits &= ~TU_CMD_FLAG_CACHE_CLEAN;
   }"""

patch_file("src/freedreno/vulkan/tu_cmd_buffer.cc", old_ubwc, new_ubwc, "narrow ubwc_coherency_quirk CACHE_CLEAN (TU_FAST_BARRIER)")
patch_file("src/freedreno/vulkan/tu_cs.cc", "last_size / 4 > used)", "last_size / 32 > used)", "relax CS BO shrink threshold 4x -> 32x")
