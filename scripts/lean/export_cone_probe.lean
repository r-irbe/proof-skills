import Lean

set_option autoImplicit false

open Lean

structure ProbeConfig where
  sourcePath? : Option System.FilePath := none
  oleanDir? : Option System.FilePath := none
  modules : Array Name := #[]
  runtimeRoots : Array Name := #[]
  proofRoots : Array Name := #[]
  autoRoots : Array Name := #[]
  deriving Inhabited

private def parseArgs (args : List String) : IO ProbeConfig := do
  let cleaned := match args with
    | "--" :: rest => rest
    | _ => args
  let rec go (xs : List String) (cfg : ProbeConfig) : IO ProbeConfig := do
    match xs with
    | [] => pure cfg
    | "--source" :: p :: rest => go rest { cfg with sourcePath? := some p }
    | "--olean-dir" :: p :: rest => go rest { cfg with oleanDir? := some p }
    | "--module" :: m :: rest => go rest { cfg with modules := cfg.modules.push m.toName }
    | "--runtime-root" :: r :: rest => go rest { cfg with runtimeRoots := cfg.runtimeRoots.push r.toName }
    | "--proof-root" :: r :: rest => go rest { cfg with proofRoots := cfg.proofRoots.push r.toName }
    | "--root" :: r :: rest => go rest { cfg with autoRoots := cfg.autoRoots.push r.toName }
    | flag :: _ => throw <| IO.userError s!"Unknown or incomplete argument: {flag}"
  go cleaned {}

private def isNativeNatPrimitive (n : Name) : Bool :=
  n == ``Nat.add || n == ``Nat.sub || n == ``Nat.mul || n == ``Nat.pow ||
  n == ``Nat.div || n == ``Nat.mod || n == ``Nat.beq || n == ``Nat.ble ||
  n == ``Nat.blt || n == ``Nat.land || n == ``Nat.lor || n == ``Nat.xor ||
  n == ``Nat.shiftLeft || n == ``Nat.shiftRight || n == ``Nat.gcd ||
  n == ``Nat.log2 || n == ``Nat.succ || n == ``Nat.pred

private def returnsDecidable (e : Expr) : Bool :=
  let rec tail (t : Expr) : Expr :=
    match t with
    | .forallE _ _ b _ => tail b
    | _ => t
  (tail e).getAppFn.isConstOf ``Decidable

private def isCoreOrStdModule (env : Environment) (n : Name) : Bool :=
  match env.getModuleIdxFor? n with
  | some idx =>
    if h : idx.toNat < env.header.moduleNames.size then
      let m := env.header.moduleNames[idx.toNat].toString
      m == "Init" || m.startsWith "Init." || m == "Std" || m.startsWith "Std."
    else
      false
  | none => false

private def isComputableRuntimePrimitive (env : Environment) (targetNames : NameSet) (n : Name) : Bool :=
  if isNativeNatPrimitive n then
    true
  else if targetNames.contains n then
    false
  else if n == ``ite || n == ``dite || n == ``Decidable.decide then
    true
  else
    match env.find? n with
    | some (.defnInfo v) =>
      !Lean.isNoncomputable env n &&
      isCoreOrStdModule env n &&
      returnsDecidable v.type
    | _ => false

private def constDeps (ci : ConstantInfo) : Array Name :=
  let tyDeps := ci.type.getUsedConstants
  let valDeps := match ci with
    | .defnInfo v => v.value.getUsedConstants
    | .thmInfo v => v.value.getUsedConstants
    | .opaqueInfo v => v.value.getUsedConstants
    | _ => #[]
  tyDeps ++ valDeps

def collectExportCone (env : Environment) (rootDecl : Name) : Array Name := Id.run do
  let mut visited : NameSet := {}
  let mut order : Array Name := #[]
  let mut stack : List Name := [rootDecl]
  while !stack.isEmpty do
    match stack with
    | [] => break
    | c :: rest =>
      stack := rest
      if visited.contains c then
        continue
      visited := visited.insert c
      order := order.push c
      if let some ci := env.find? c then
        for dep in constDeps ci do
          if !visited.contains dep then
            stack := dep :: stack
  return order

def collectActiveRuntimeCone (env : Environment) (rootDecl : Name) (targetNames : NameSet := {}) : Array Name := Id.run do
  let mut visited : NameSet := {}
  let mut order : Array Name := #[]
  let mut stack : List Name := [rootDecl]
  while !stack.isEmpty do
    match stack with
    | [] => break
    | c :: rest =>
      stack := rest
      if visited.contains c then
        continue
      visited := visited.insert c
      order := order.push c
      if isComputableRuntimePrimitive env targetNames c then
        continue
      if let some ci := env.find? c then
        for dep in constDeps ci do
          if !visited.contains dep then
            stack := dep :: stack
  return order

def collectConeAxioms (env : Environment) (cone : Array Name) : Array Name := Id.run do
  let mut out : Array Name := #[]
  for c in cone do
    if let some (.axiomInfo _) := env.find? c then
      out := out.push c
  return out

private def isPropLeakageConst (env : Environment) (c : Name) : Bool :=
  if c == ``Classical.choice || c == ``propext || c == ``Quot.sound then
    true
  else
    match env.find? c with
    | some (.thmInfo _) => true
    | _ => false

def collectPropInCone (env : Environment) (cone : Array Name) : Array Name := Id.run do
  let mut out : Array Name := #[]
  for c in cone do
    if isPropLeakageConst env c then
      out := out.push c
  return out

private def isEmptyDomainExpr (e : Expr) : Bool :=
  let head := e.getAppFn
  head.isConstOf ``False || head.isConstOf ``Empty || head.isConstOf ``PEmpty

private partial def inspectBindersAndConclusion
    (ty : Expr) (val? : Option Expr)
    (unused : Array String) (emptyDom : Array String) :
    (Array String × Array String × Bool) :=
  match ty, val? with
  | .forallE n dom body bi, some (.lam _ _ lamBody _) =>
    let bName := n.toString
    let emptyDom' :=
      if isEmptyDomainExpr dom then emptyDom.push bName else emptyDom
    let unused' :=
      if bi == .default && !body.hasLooseBVar 0 && !lamBody.hasLooseBVar 0 then
        unused.push bName
      else
        unused
    inspectBindersAndConclusion body (some lamBody) unused' emptyDom'
  | .forallE n dom body _, none =>
    let bName := n.toString
    let emptyDom' :=
      if isEmptyDomainExpr dom then emptyDom.push bName else emptyDom
    inspectBindersAndConclusion body none unused emptyDom'
  | _, _ =>
    let rec stripForall (e : Expr) (emptyAcc : Array String) : (Expr × Array String) :=
      match e with
      | .forallE n dom body _ =>
        let emptyAcc' := if isEmptyDomainExpr dom then emptyAcc.push n.toString else emptyAcc
        stripForall body emptyAcc'
      | _ => (e, emptyAcc)
    let (inner, emptyTail) := stripForall ty emptyDom
    (unused, emptyTail, inner.isConstOf ``True)

private def isAutoGeneratedSuffix (n : Name) : Bool :=
  let s := n.toString
  if n.isInternalDetail then true
  else
    let suffixes := [
      ".rec", ".recOn", ".casesOn", ".brecOn", ".bsize", ".below", ".ibelow",
      ".noConfusion", ".noConfusionType", ".inj", ".injEq", ".sizeOf_spec",
      ".ctorIdx", ".elim", ".eq_def", "._unsafe_rec"
    ]
    suffixes.any (fun suf => s.endsWith suf)

private def declKindString (ci : ConstantInfo) : String :=
  match ci with
  | .thmInfo _ => "thm"
  | .defnInfo _ => "def"
  | .opaqueInfo _ => "opaque"
  | .axiomInfo _ => "axiom"
  | .inductInfo _ => "induct"
  | .ctorInfo _ => "ctor"
  | .recInfo _ => "rec"
  | .quotInfo _ => "quot"

private def collectTargetDecls (env : Environment) (targetModIdxs : Option (Array ModuleIdx)) : Array (Name × ConstantInfo) := Id.run do
  let mut out : Array (Name × ConstantInfo) := #[]
  for (name, ci) in env.constants.toList do
    let isTarget := match targetModIdxs with
      | none => (env.getModuleIdxFor? name).isNone
      | some idxs =>
        match env.getModuleIdxFor? name with
        | some idx => idxs.contains idx
        | none => true
    if isTarget then
      out := out.push (name, ci)
  return out.qsort (fun a b => a.1.toString < b.1.toString)

private partial def collectOleanFiles (dir : System.FilePath) : IO (Array System.FilePath) := do
  let mut result : Array System.FilePath := #[]
  for entry in ← dir.readDir do
    if ← entry.path.isDir then
      result := result ++ (← collectOleanFiles entry.path)
    else if entry.path.extension == some "olean" then
      result := result.push entry.path
  return result

private def loadSourceEnv (srcPath : System.FilePath) : IO (Option Environment × Array String) := do
  let input ← IO.FS.readFile srcPath
  let inputCtx := Parser.mkInputContext input srcPath.toString
  let (header, parserState, messages) ← Parser.parseHeader inputCtx
  let (env, messages) ← Elab.processHeader header {} messages inputCtx
  let cmdState := Elab.Command.mkState env messages {}
  let frontendState ← Elab.IO.processCommands inputCtx parserState cmdState
  let finalMessages := frontendState.commandState.messages
  let mut msgStrings : Array String := #[]
  for msg in finalMessages.toList do
    let txt ← msg.toString
    msgStrings := msgStrings.push txt.trimAscii.toString
  if finalMessages.hasErrors then
    return (none, msgStrings)
  else
    return (some frontendState.commandState.env, msgStrings)

private def analyzeEnvironment
    (env : Environment)
    (targetModIdxs : Option (Array ModuleIdx))
    (cfg : ProbeConfig)
    (elaborationOk : Bool)
    (messages : Array String) : Json := Id.run do
  let targetDecls := collectTargetDecls env targetModIdxs
  let targetNames : NameSet := targetDecls.foldl (fun s (n, _) => s.insert n) {}

  let mut targetDeclJson : Array Json := #[]
  let mut declaredAxioms : Array String := #[]
  let mut autoCandidateRoots : Array (Name × String) := #[]

  for (name, ci) in targetDecls do
    if !isAutoGeneratedSuffix name then
      targetDeclJson := targetDeclJson.push <| Json.mkObj [
        ("name", toJson name.toString),
        ("kind", toJson (declKindString ci))
      ]
    match ci with
    | .axiomInfo _ => declaredAxioms := declaredAxioms.push name.toString
    | .thmInfo _ =>
      if !isAutoGeneratedSuffix name then
        autoCandidateRoots := autoCandidateRoots.push (name, "auto")
    | .defnInfo _ =>
      if !isAutoGeneratedSuffix name then
        autoCandidateRoots := autoCandidateRoots.push (name, "auto")
    | .opaqueInfo _ =>
      if !isAutoGeneratedSuffix name then
        autoCandidateRoots := autoCandidateRoots.push (name, "auto")
    | _ => pure ()

  let explicitRootsSpecified :=
    !cfg.runtimeRoots.isEmpty || !cfg.proofRoots.isEmpty || !cfg.autoRoots.isEmpty

  let mut selectedRoots : Array (Name × String) := #[]
  for r in cfg.runtimeRoots do selectedRoots := selectedRoots.push (r, "runtime")
  for r in cfg.proofRoots do selectedRoots := selectedRoots.push (r, "proof")
  for r in cfg.autoRoots do selectedRoots := selectedRoots.push (r, "auto")
  if !explicitRootsSpecified then
    selectedRoots := autoCandidateRoots

  let csimpState := Compiler.CSimp.ext.getState env
  let mut csimpList : Array Json := #[]
  for (thmName, ci) in targetDecls do
    if csimpState.thmNames.contains thmName then
      csimpList := csimpList.push <| Json.mkObj [
        ("theorem", toJson thmName.toString),
        ("constants", toJson (ci.type.getUsedConstants.map Name.toString))
      ]

  let mut liveSet : NameSet := {}
  let mut rootReports : Array Json := #[]

  for (rootName, role) in selectedRoots do
    let some ci := env.find? rootName | do
      rootReports := rootReports.push <| Json.mkObj [
        ("name", toJson rootName.toString),
        ("role", toJson role),
        ("found", toJson false),
        ("exportConeSize", toJson (0 : Nat)),
        ("exportCone", toJson (#[] : Array String)),
        ("runtimeConeSize", toJson (0 : Nat)),
        ("axioms", toJson (#[] : Array String)),
        ("propInRuntimeCone", toJson (#[] : Array String)),
        ("unusedBinders", toJson (#[] : Array String)),
        ("emptyDomainBinders", toJson (#[] : Array String)),
        ("isTrueConclusion", toJson false)
      ]
      continue
    let exportCone := collectExportCone env rootName
    for c in exportCone do
      liveSet := liveSet.insert c
    let runtimeCone := collectActiveRuntimeCone env rootName targetNames
    let axioms := collectConeAxioms env exportCone
    let propInRuntime :=
      if role == "runtime" then collectPropInCone env runtimeCone else #[]
    let val? := match ci with
      | .thmInfo v => some v.value
      | .defnInfo v => some v.value
      | _ => none
    let (unusedBinders, emptyDomBinders, isTrueConc) :=
      inspectBindersAndConclusion ci.type val? #[] #[]
    let boundedCone := exportCone.map Name.toString
    rootReports := rootReports.push <| Json.mkObj [
      ("name", toJson rootName.toString),
      ("role", toJson role),
      ("found", toJson true),
      ("kind", toJson (declKindString ci)),
      ("exportConeSize", toJson exportCone.size),
      ("exportCone", toJson boundedCone),
      ("runtimeConeSize", toJson runtimeCone.size),
      ("axioms", toJson (axioms.map Name.toString)),
      ("propInRuntimeCone", toJson (propInRuntime.map Name.toString)),
      ("unusedBinders", toJson unusedBinders),
      ("emptyDomainBinders", toJson emptyDomBinders),
      ("isTrueConclusion", toJson isTrueConc)
    ]

  let mut deadDecls : Array String := #[]
  if explicitRootsSpecified then
    for (name, ci) in targetDecls do
      let isCheckable := match ci with
        | .defnInfo _ | .thmInfo _ | .opaqueInfo _ => true
        | _ => false
      let s := name.toString
      let isCompanion := s.endsWith "_csimp" || s.endsWith "_nonvacuous" || csimpState.thmNames.contains name
      if isCheckable && !isAutoGeneratedSuffix name && !isCompanion && targetNames.contains name then
        if !liveSet.contains name then
          deadDecls := deadDecls.push s

  return Json.mkObj [
    ("leanVersion", toJson Lean.versionString),
    ("elaborationOk", toJson elaborationOk),
    ("messages", toJson messages),
    ("targetDecls", Json.arr targetDeclJson),
    ("roots", Json.arr rootReports),
    ("declaredAxioms", toJson declaredAxioms),
    ("deadDecls", toJson deadDecls),
    ("csimpTheorems", Json.arr csimpList)
  ]

unsafe def main (args : List String) : IO Unit := do
  initSearchPath (← findSysroot)
  enableInitializersExecution
  let cfg ← parseArgs args
  match cfg.sourcePath?, cfg.oleanDir? with
  | some srcPath, none =>
    let (env?, messages) ← loadSourceEnv srcPath
    match env? with
    | some env =>
      let report := analyzeEnvironment env none cfg true messages
      IO.println s!"EXPORT_CONE_JSON:{report.compress}"
    | none =>
      let report := Json.mkObj [
        ("leanVersion", toJson Lean.versionString),
        ("elaborationOk", toJson false),
        ("messages", toJson messages),
        ("targetDecls", toJson (#[] : Array Json)),
        ("roots", toJson (#[] : Array Json)),
        ("declaredAxioms", toJson (#[] : Array String)),
        ("deadDecls", toJson (#[] : Array String)),
        ("csimpTheorems", toJson (#[] : Array Json))
      ]
      IO.println s!"EXPORT_CONE_JSON:{report.compress}"
      IO.Process.exit 1
  | none, some oleanDir =>
    let base : System.FilePath := oleanDir
    searchPathRef.modify (base :: ·)
    let mut modNames := cfg.modules
    if modNames.isEmpty then
      let files := (← collectOleanFiles base).qsort (fun a b => a.toString < b.toString)
      let prefixStr := base.toString ++ "/"
      for file in files do
        let rel := (file.toString.dropPrefix prefixStr).toString
        let mname := ((rel.dropEnd 6).toString.replace "/" ".").toName
        modNames := modNames.push mname
    if modNames.isEmpty then
      throw <| IO.userError s!"No .olean modules found under {oleanDir}"
    let imports := modNames.map (fun m => { module := m, importAll := true })
    let env ← importModules imports {} 0 (leakEnv := true) (loadExts := true) (level := .private)
    let mut targetIdxs : Array ModuleIdx := #[]
    for m in modNames do
      if let some idx := env.getModuleIdx? m then
        targetIdxs := targetIdxs.push idx
    let report := analyzeEnvironment env (some targetIdxs) cfg true #[]
    IO.println s!"EXPORT_CONE_JSON:{report.compress}"
  | _, _ =>
    throw <| IO.userError "Specify exactly one of --source <file.lean> or --olean-dir <dir>"
