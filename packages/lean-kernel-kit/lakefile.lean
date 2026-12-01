import Lake
open Lake DSL

package «lean-kernel-kit» where
  version := v!"0.1.0"

@[default_target]
lean_lib «LeanKernelKit» where
  roots := #[`LeanKernelKit]
