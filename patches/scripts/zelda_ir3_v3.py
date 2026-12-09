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

old_math = """      progress |= OPT(s, nir_opt_fp_math_ctrl);
      progress |= OPT(s, nir_opt_algebraic);"""

new_math = """      static int ir3_fast_math = -1;
      if (ir3_fast_math < 0) {
         const char *e = getenv("IR3_FAST_MATH");
         ir3_fast_math = e ? atoi(e) : 1;
      }
      if (ir3_fast_math) {
         nir_foreach_function (function, s) {
            if (!function->impl)
               continue;
            nir_foreach_block (block, function->impl) {
               nir_foreach_instr (instr, block) {
                  if (instr->type == nir_instr_type_alu)
                     nir_instr_as_alu(instr)->fp_math_ctrl = 0;
               }
            }
         }
      }
      progress |= OPT(s, nir_opt_fp_math_ctrl);
      progress |= OPT(s, nir_opt_algebraic);"""

old_pre = """   /* We always have to expand booleans */
   if (def->bit_size == 1)
      return def->num_components;"""

new_pre = """   /* We always have to expand booleans */
   if (def->bit_size == 1)
      return def->num_components;

   static int ir3_fast_preamble = -1;
   if (ir3_fast_preamble < 0) {
      const char *e = getenv("IR3_FAST_PREAMBLE");
      ir3_fast_preamble = e ? atoi(e) : 1;
   }
   if (ir3_fast_preamble == 1)
      return 0;
   if (ir3_fast_preamble == 2 &&
       (v->type == MESA_SHADER_COMPUTE || v->type == MESA_SHADER_VERTEX))
      return 0;"""

old_unroll = "   .max_unroll_iterations = 32,"
new_unroll = "   .max_unroll_iterations = 8,"

old_sched = """   if (ctx->sy_index - ctx->first_outstanding_sy_index >= 8 && is_sy_producer(instr))
      return true;

   if (ctx->ss_index - ctx->first_outstanding_ss_index >= 8 && is_ss_producer(instr))
      return true;"""

new_sched = """   static int ir3_max_sy = -1;
   if (ir3_max_sy < 0) {
      const char *e = getenv("IR3_MAX_SY");
      ir3_max_sy = e ? atoi(e) : 8;
   }
   if (ctx->sy_index - ctx->first_outstanding_sy_index >= ir3_max_sy && is_sy_producer(instr))
      return true;

   static int ir3_max_ss = -1;
   if (ir3_max_ss < 0) {
      const char *e = getenv("IR3_MAX_SS");
      ir3_max_ss = e ? atoi(e) : 8;
   }
   if (ctx->ss_index - ctx->first_outstanding_ss_index >= ir3_max_ss && is_ss_producer(instr))
      return true;"""

old_wave = """      } else {
         return regs_count * 2 <= compiler->reg_size_vec4 / 4;
      }"""

new_wave = """      } else {
         static int ir3_wave128_div = -1;
         if (ir3_wave128_div < 0) {
            const char *e = getenv("IR3_WAVE128_DIV");
            ir3_wave128_div = e ? atoi(e) : 1;
            if (ir3_wave128_div < 1)
               ir3_wave128_div = 1;
         }
         return regs_count * 2 <= compiler->reg_size_vec4 / ir3_wave128_div;
      }"""

patch_file("src/freedreno/ir3/ir3_nir.c", old_math, new_math, "FP32 fast-math fusion (IR3_FAST_MATH)")
patch_file("src/freedreno/ir3/ir3_nir_opt_preamble.c", old_pre, new_pre, "all-stage wave preamble VS/CS/FS (IR3_FAST_PREAMBLE)")
patch_file("src/freedreno/ir3/ir3_compiler.c", old_unroll, new_unroll, "slim shaders loop unrolling 32->8")
patch_file("src/freedreno/ir3/ir3_sched.c", old_sched, new_sched, "tunable tex/SFU pipelining default 8 (IR3_MAX_SY/SS)")
patch_file("src/freedreno/ir3/ir3.c", old_wave, new_wave, "unlock wave128 for heavy FP32 CS/FS (IR3_WAVE128_DIV)")
