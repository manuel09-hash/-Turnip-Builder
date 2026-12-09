#!/usr/bin/env python3
import sys

path = "src/freedreno/ir3/ir3_nir.c"
with open(path, "r") as f:
    s = f.read()

marker = "ir3_cs_l1_cache"
if marker in s:
    print(f"  {path}: V9 compute L1 cache - already applied")
    sys.exit(0)

anchor = "      progress |= OPT(s, nir_opt_fp_math_ctrl);"
if anchor not in s:
    print(f"  ERROR: {path}: anchor absent for V9 compute L1 cache", file=sys.stderr)
    sys.exit(1)

inject = """      static int ir3_cs_l1_cache = -1;
      if (ir3_cs_l1_cache < 0) {
         const char *e = getenv("IR3_CS_L1_CACHE");
         ir3_cs_l1_cache = e ? atoi(e) : 1;
      }
      if (ir3_cs_l1_cache && s->info.stage == MESA_SHADER_COMPUTE) {
         nir_foreach_function (function, s) {
            if (!function->impl)
               continue;
            nir_foreach_block (block, function->impl) {
               nir_foreach_instr (instr, block) {
                  if (instr->type != nir_instr_type_intrinsic)
                     continue;
                  nir_intrinsic_instr *intr = nir_instr_as_intrinsic(instr);
                  if ((intr->intrinsic == nir_intrinsic_load_ssbo ||
                       intr->intrinsic == nir_intrinsic_load_global) &&
                      nir_intrinsic_has_access(intr)) {
                     enum gl_access_qualifier acc = nir_intrinsic_access(intr);
                     acc &= ~(ACCESS_COHERENT | ACCESS_VOLATILE);
                     if (ir3_cs_l1_cache >= 2)
                        acc |= ACCESS_NON_WRITEABLE | ACCESS_CAN_REORDER;
                     nir_intrinsic_set_access(intr, acc);
                  }
               }
            }
         }
      }
""" + anchor

with open(path, "w") as f:
    f.write(s.replace(anchor, inject, 1))
print(f"  {path}: V9 compute L1 cache (IR3_CS_L1_CACHE) - OK")
