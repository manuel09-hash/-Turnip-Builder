#!/usr/bin/env python3
import sys

path = "src/freedreno/ir3/ir3_nir.c"
with open(path, "r") as f:
    s = f.read()

marker = "ir3_cs_fp16"
if marker in s:
    print(f"  {path}: V11 compute-only FP16 - already applied")
    sys.exit(0)

anchor = "      progress |= OPT(s, nir_opt_fp_math_ctrl);"
if anchor not in s:
    print(f"  ERROR: {path}: anchor absent for V11 compute-only FP16", file=sys.stderr)
    sys.exit(1)

inject = """      static int ir3_cs_fp16 = -1;
      if (ir3_cs_fp16 < 0) {
         const char *e = getenv("IR3_CS_FP16");
         ir3_cs_fp16 = e ? atoi(e) : 1;
      }
      static _Thread_local nir_shader *last_cs_fp16_s = NULL;
      if (ir3_cs_fp16 > 0 && s->info.stage == MESA_SHADER_COMPUTE && last_cs_fp16_s != s) {
         last_cs_fp16_s = s;
         nir_foreach_function (function, s) {
            if (!function->impl)
               continue;
            bool changed = false;
            nir_foreach_block (block, function->impl) {
               nir_foreach_instr_safe (instr, block) {
                  if (instr->type != nir_instr_type_alu)
                     continue;
                  nir_alu_instr *alu = nir_instr_as_alu(instr);
                  if (alu->def.bit_size != 32)
                     continue;
                  bool ok = false;
                  switch (alu->op) {
                  case nir_op_fadd:
                  case nir_op_fmul:
                  case nir_op_ffma:
                  case nir_op_fmin:
                  case nir_op_fmax:
                  case nir_op_fsat:
                  case nir_op_fabs:
                  case nir_op_fneg:
                     ok = true;
                     break;
                  case nir_op_frcp:
                  case nir_op_frsq:
                  case nir_op_fsqrt:
                  case nir_op_fexp2:
                  case nir_op_flog2:
                  case nir_op_fsin:
                  case nir_op_fcos:
                     ok = (ir3_cs_fp16 >= 2);
                     break;
                  default:
                     break;
                  }
                  if (!ok)
                     continue;
                  unsigned n = nir_op_infos[alu->op].num_inputs;
                  bool all32 = true;
                  for (unsigned i = 0; i < n; i++) {
                     if (alu->src[i].src.ssa->bit_size != 32) {
                        all32 = false;
                        break;
                     }
                  }
                  if (!all32)
                     continue;
                  nir_builder b = nir_builder_at(nir_before_instr(instr));
                  nir_def *srcs[3] = {NULL, NULL, NULL};
                  for (unsigned i = 0; i < n; i++) {
                     unsigned c = nir_ssa_alu_instr_src_components(alu, i);
                     srcs[i] = nir_f2f16(&b, nir_mov_alu(&b, alu->src[i], c));
                  }
                  nir_def *r16 = nir_build_alu(&b, alu->op, srcs[0],
                                               n > 1 ? srcs <inline-citation-chip>1</inline-citation-chip> : NULL,
                                               n > 2 ? srcs[2] : NULL, NULL);
                  nir_def *r32 = nir_f2f32(&b, r16);
                  nir_def_rewrite_uses(&alu->def, r32);
                  nir_instr_remove(instr);
                  changed = true;
               }
            }
            if (changed) {
               nir_progress(true, function->impl, nir_metadata_control_flow);
               progress = true;
            }
         }
      }
""" + anchor

with open(path, "w") as f:
    f.write(s.replace(anchor, inject, 1))
print(f"  {path}: V11 compute-only FP16 (IR3_CS_FP16) - OK")
