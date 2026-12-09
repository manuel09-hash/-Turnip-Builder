#!/usr/bin/env python3
import sys

path = "src/freedreno/vulkan/tu_cmd_buffer.cc"
with open(path, "r") as f:
    s = f.read()

marker = "tu_cs_barrier_relax"
if marker in s:
    print(f"  {path}: V10 Ampere compute barrier relax - already applied")
    sys.exit(0)

anchor = """      cache->flush_bits |= TU_CMD_FLAG_CACHE_CLEAN;
      cache->pending_flush_bits &= ~TU_CMD_FLAG_CACHE_CLEAN;
   }"""

if anchor not in s:
    print(f"  ERROR: {path}: anchor absent for V10 compute barrier relax", file=sys.stderr)
    sys.exit(1)

inject = anchor + """

   static int tu_cs_barrier_relax = -1;
   if (tu_cs_barrier_relax < 0) {
      const char *e = getenv("TU_CS_BARRIER_RELAX");
      tu_cs_barrier_relax = e ? atoi(e) : 1;
   }
   if (tu_cs_barrier_relax > 0 &&
       srcStage == VK_PIPELINE_STAGE_2_COMPUTE_SHADER_BIT) {
      if (cache->flush_bits & TU_CMD_FLAG_WAIT_FOR_IDLE) {
         cache->flush_bits &= ~TU_CMD_FLAG_WAIT_FOR_IDLE;
         cache->flush_bits |= TU_CMD_FLAG_WAIT_MEM_WRITES;
      }
      cache->flush_bits &= ~TU_CMD_FLAG_CACHE_CLEAN;
      if (tu_cs_barrier_relax >= 2) {
         cache->flush_bits &= ~TU_CMD_FLAG_CACHE_INVALIDATE;
      }
   }"""

with open(path, "w") as f:
    f.write(s.replace(anchor, inject, 1))
print(f"  {path}: V10 Ampere compute barrier relax (TU_CS_BARRIER_RELAX) - OK")
